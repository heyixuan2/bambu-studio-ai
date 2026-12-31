"""Slice a model with the Bambu Studio command line and collect its estimate.

The presets are flattened copies of Bambu Studio's own, written unchanged: the start,
end and filament-change G-code in them (bed levelling, vibration compensation, AMS
loading) is what the printer needs and is never edited here.

One project setting is added: the build plate (``curr_bed_type``). Bambu Studio keeps it
in the project, not in a preset, and sets it from the printer's default plate when a
project is created. Left out, the command line assumes a Cool Plate: the wrong bed
temperature, and the start G-code skips the first-layer offset for textured plates.

Print settings the caller changes are applied to the process preset only, and declared, so
that they are still there when the app opens the project (see ``settings.py``).

A project in several filaments is sliced with the filament preset once per colour (see
``multicolor.py``).
"""

from __future__ import annotations

import contextlib
import json
import re
import shutil
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET
import zipfile
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import cast

from bambu_studio_ai._bambu_cli import cli_environment
from bambu_studio_ai.slicing.estimate import (
    Estimate,
    EstimateError,
    estimate_from_3mf,
    parse_result_json,
)
from bambu_studio_ai.slicing.multicolor import (
    project_colours,
    tower_position,
    write_without_settings,
)
from bambu_studio_ai.slicing.nozzles import record_nozzles
from bambu_studio_ai.slicing.print_ready import write_print_ready
from bambu_studio_ai.slicing.profiles import Profile
from bambu_studio_ai.slicing.settings import SettingsError, changed_process, check_project

from . import materials

DEFAULT_TIMEOUT_S = 300.0

#: Model formats the 02.07 command line loads (its own message lists STL, OBJ, AMF,
#: glTF/GLB and FBX; 3MF and PLY were tried and load too).
MODEL_SUFFIXES = (".stl", ".3mf", ".obj", ".amf", ".ply", ".gltf", ".glb", ".fbx")

#: Formats only the Bambu Studio app opens; the command line answers "Unknown file format".
GUI_ONLY_SUFFIXES = (".step", ".stp")

# Relative on purpose: with --outputdir, the command line prefixes the export name with
# that directory even when the name is absolute, and the export then fails.
_EXPORT_NAME = "sliced.3mf"
_VERSION = re.compile(r"^; BambuStudio (\S+)", re.MULTILINE)
_PLATE_GCODE = re.compile(r"Metadata/plate_\d+\.gcode")
_HEADER_BYTES = 512
_OUTPUT_TAIL_LINES = 8


class SliceError(RuntimeError):
    """Bambu Studio ran but did not produce a sliced 3MF."""


@dataclass(frozen=True)
class SliceJob:
    """One model to slice with three flattened presets."""

    model: Path
    output: Path
    machine: Profile
    process: Profile
    filament: Profile
    bed_type: str = ""
    """Build plate, e.g. ``"Textured PEI Plate"``; empty leaves the slicer's default."""
    timeout_s: float = DEFAULT_TIMEOUT_S
    settings: Mapping[str, str] = field(default_factory=dict[str, str])
    """Print settings to change in ``process``, e.g. ``{"wall_loops": "4"}``."""
    print_ready: Path | None = None
    """Also write this ``.gcode.3mf``: the same G-code without the model, which the app
    opens as already sliced, with its Print button enabled."""
    materials: materials.Materials | None = None


@dataclass(frozen=True)
class SliceResult:
    """The sliced project and what it will take to print."""

    output_file: Path
    estimate: Estimate
    bambu_studio_version: str
    """From the G-code header (``"02.07.01.62"``); empty if it has none."""
    seconds: float
    """Wall-clock time the slice took."""
    print_ready_file: Path | None = None
    colours: tuple[str, ...] = ()
    """``#RRGGBB`` of each filament, in slot order; empty for a model without colours."""
    nozzles: Mapping[int, str] = field(default_factory=dict[int, str])
    """``"left"`` or ``"right"`` for each filament slot; empty with a single nozzle."""
    profiles: tuple[str, ...] = ()


def build_command(
    cli: Sequence[str],
    work_dir: Path,
    model: Path,
    colours: Sequence[str] = (),
    files: Sequence[str] = (),
) -> list[str]:
    """The Bambu Studio command line for slicing ``model`` with the presets in ``work_dir``."""
    return [
        *cli,
        "--load-settings",
        f"{work_dir / 'machine.json'};{work_dir / 'process.json'}",
        "--load-filaments",
        # The original single preset remains the fallback for every colour.
        ";".join(files or [str(work_dir / "filament.json")] * max(1, len(colours))),
        *(["--filament-colour", ";".join(colours)] if colours else []),
        "--slice",
        "0",
        "--outputdir",
        str(work_dir),
        "--export-3mf",
        _EXPORT_NAME,
        str(model),
    ]


def run_slice(cli: Sequence[str], job: SliceJob) -> SliceResult:
    """Slice ``job.model`` into ``job.output`` (a Bambu Studio project with G-code).

    The command line writes ``result.json`` and the plate G-code into its working
    directory, so it runs in a scratch folder next to the output, which is removed
    afterwards.

    Raises:
        SliceError: Bambu Studio failed, timed out, or wrote no sliced 3MF.
        SettingsError: a changed setting is unknown or didn't make it into the project.
        PrintReadyError: the project was written, the print-ready file could not be.
        OSError: the output folder is not writable.
    """
    job.output.parent.mkdir(parents=True, exist_ok=True)
    work_dir = Path(tempfile.mkdtemp(prefix=".bambu-slice-", dir=job.output.parent))
    try:
        model, colours = job.model.resolve(), project_colours(job.model)
        if colours:
            model = work_dir / "model.3mf"
            write_without_settings(job.model, model)
        _write_presets(work_dir, job, several=len(colours) > 1)
        files: list[str] = []
        if job.materials:
            for i, profile in enumerate(job.materials.profiles):
                file = work_dir / f"filament{i}.json"
                file.write_text(json.dumps(dict(profile)), encoding="utf-8")
                files.append(str(file))
        command = build_command(cli, work_dir, model, colours, files)
        started = time.monotonic()
        if job.materials and job.materials.sides:
            native = work_dir / "native"
            native.mkdir()
            bootstrap = build_command(cli, work_dir, model, colours, files)
            bootstrap[bootstrap.index("--outputdir") + 1] = str(native)
            _check_and_estimate(native, _run(bootstrap, native, job.timeout_s))
            materials.grouped(job.model, model, native / _EXPORT_NAME, job.machine, job.materials)
        completed = _run(command, work_dir, job.timeout_s)
        seconds = time.monotonic() - started
        estimate, version = _check_and_estimate(work_dir, completed)
        check_project(work_dir / _EXPORT_NAME, job.process, job.settings)
        nozzles = _publish(work_dir, job, colours)
    except SettingsError:
        raise
    except (ValueError, KeyError, IndexError, TypeError, ET.ParseError, zipfile.BadZipFile) as exc:
        raise SliceError(f"Cannot verify project: {exc}") from exc
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)
    return SliceResult(
        output_file=job.output,
        estimate=estimate,
        bambu_studio_version=version,
        seconds=seconds,
        print_ready_file=job.print_ready,
        profiles=tuple(job.materials.names) if job.materials else (),
        colours=colours,
        nozzles=nozzles,
    )


def _write_presets(work_dir: Path, job: SliceJob, *, several: bool) -> None:
    process = changed_process(job.process, job.settings)
    if job.bed_type:
        process["curr_bed_type"] = job.bed_type
    if several:
        process.update(tower_position(job.machine))
        if job.materials and job.materials.tower:
            x, y = job.materials.tower
            process.update(wipe_tower_x=[str(x)], wipe_tower_y=[str(y)])
    presets = (("machine", job.machine), ("process", process), ("filament", job.filament))
    for stem, profile in presets:
        (work_dir / f"{stem}.json").write_text(
            json.dumps(dict(profile), indent=2, ensure_ascii=False), encoding="utf-8"
        )


def _run(
    command: Sequence[str], work_dir: Path, timeout_s: float
) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(  # noqa: S603 (argv list, no shell; cli is Bambu Studio)
            command,
            cwd=work_dir,
            env=cli_environment(work_dir),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_s,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise SliceError(
            f"Bambu Studio did not finish within {timeout_s:g} s. "
            "Simplify the model or allow more time."
        ) from exc
    except OSError as exc:
        raise SliceError(f"could not run {command[0]}: {exc}") from exc


def _check_and_estimate(
    work_dir: Path, completed: subprocess.CompletedProcess[str]
) -> tuple[Estimate, str]:
    """The estimate and the slicer version, once the slice is known to have worked."""
    result = _read_result(work_dir / "result.json")
    code = result.get("return_code") if result is not None else None
    if completed.returncode != 0 or (isinstance(code, int) and code != 0):
        raise SliceError(_failure_message(result, completed))
    sliced = work_dir / _EXPORT_NAME
    version = _gcode_version(sliced) if sliced.is_file() else None
    if version is None:
        raise SliceError(
            "Bambu Studio exited without writing a sliced 3MF.\n" + _output_tail(completed)
        )
    if result is not None:
        # An unreadable result.json falls through to the G-code header, which carries
        # the same numbers.
        with contextlib.suppress(EstimateError):
            return parse_result_json(result), version
    try:
        return estimate_from_3mf(sliced), version
    except EstimateError as exc:
        raise SliceError(f"the sliced 3MF has no estimate: {exc}") from exc


def _read_result(path: Path) -> dict[str, object] | None:
    try:
        document: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return cast("dict[str, object]", document) if isinstance(document, dict) else None


def _gcode_version(path: Path) -> str | None:
    """The slicer version in the first plate's G-code header; ``None`` if there is no G-code."""
    try:
        with zipfile.ZipFile(path) as archive:
            plates = sorted(n for n in archive.namelist() if _PLATE_GCODE.fullmatch(n))
            if not plates:
                return None
            with archive.open(plates[0]) as gcode:
                head = gcode.read(_HEADER_BYTES).decode("utf-8", errors="replace")
    except (OSError, zipfile.BadZipFile):
        return None
    version = _VERSION.search(head)
    return version.group(1) if version else ""


def _failure_message(
    result: dict[str, object] | None, completed: subprocess.CompletedProcess[str]
) -> str:
    if result is not None and isinstance(result.get("error_string"), str):
        return f"Bambu Studio: {result['error_string']} (code {result.get('return_code')})"
    return (
        f"Bambu Studio exited with code {completed.returncode} and no result.json. "
        "Versions 02.05.00-02.05.01 crash in command-line mode; update if yours is one.\n"
        + _output_tail(completed)
    )


def _output_tail(completed: subprocess.CompletedProcess[str]) -> str:
    text = (completed.stderr or "").strip() or (completed.stdout or "").strip()
    return "\n".join(text.splitlines()[-_OUTPUT_TAIL_LINES:])


def _publish(work_dir: Path, job: SliceJob, colours: tuple[str, ...]) -> dict[int, str]:
    if job.materials and job.materials.sides:
        nozzles = {i: {"1": "left", "2": "right"}[n] for i, n in enumerate(job.materials.sides, 1)}
    else:
        nozzles = record_nozzles(work_dir / _EXPORT_NAME)
    project = work_dir / _EXPORT_NAME
    ready = work_dir / "ready.gcode.3mf"
    if job.print_ready:
        write_print_ready(project, ready)
    if job.materials:
        plan = job.materials

        def checked(path: Path) -> bytes:
            return materials.verify(path, plan, job.machine, colours, job.bed_type)

        code = checked(project)
        if job.print_ready and checked(ready) != code:
            raise SliceError("Print file differs from editable G-code")
    shutil.move(str(project), job.output)
    if job.print_ready:
        shutil.move(str(ready), job.print_ready)
    return nozzles
