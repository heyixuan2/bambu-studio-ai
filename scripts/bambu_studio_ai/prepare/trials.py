"""Slice every combination of orientation and support type with Bambu Studio."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import cast

from bambu_studio_ai.mesh import save_mesh
from bambu_studio_ai.prepare.brim import brim_settings
from bambu_studio_ai.prepare.poses import Pose
from bambu_studio_ai.slicing import Estimate, PrintReadyError, SliceError, SliceJob, run_slice
from bambu_studio_ai.strength.toolpaths import ToolpathError, read_supports

#: Bambu Studio decides where supports go; these are the two ways it can build them.
SUPPORT_TYPES = {"tree": "tree(auto)", "normal": "normal(auto)"}
_AT_ONCE = 4
_DENSITY_G_CM3 = 1.24


@dataclass(frozen=True)
class Trial:
    """One orientation sliced with one support type."""

    pose: Pose
    supports: str
    """A key of :data:`SUPPORT_TYPES`, or ``"none"`` if Bambu Studio added none."""
    sliced: Path
    print_ready: Path
    estimate: Estimate
    support_g: float
    colours: tuple[str, ...] = ()
    """``#RRGGBB`` of each filament, when the model has colours."""
    nozzles: Mapping[int, str] = field(default_factory=dict[int, str])
    """``"left"`` or ``"right"`` for each filament slot, on a printer with two nozzles."""

    @property
    def name(self) -> str:
        """For people: the orientation and the supports."""
        kind = "no supports needed" if self.supports == "none" else f"{self.supports} supports"
        return f"{self.pose.name}, {kind}"


def slice_trials(
    cli: Sequence[str], template: SliceJob, poses: Sequence[Pose], folder: Path
) -> tuple[list[Trial], list[str]]:
    """Slice all combinations; return those that worked and why the others didn't.

    Args:
        cli: the command that starts Bambu Studio.
        template: printer, filament and settings; its ``settings`` win over the trial's own.
        poses: orientations to try.
        folder: where the files are written.

    Raises:
        SettingsError: a changed setting is unknown or was not accepted.
        OSError: a file can't be written.
    """
    jobs: list[tuple[Pose, str, SliceJob]] = []
    for number, pose in enumerate(poses):
        model = template.model
        if not (len(poses) == 1 and pose.as_modelled):
            model = folder / f"pose{number}.stl"
            save_mesh(pose.mesh, model)
        brim = {} if "brim_type" in template.settings else brim_settings(pose.mesh)
        for kind in _kinds(template.settings):
            settings = {"enable_support": "1", "support_type": SUPPORT_TYPES[kind]}
            name = f"pose{number}_{kind}"
            job = replace(
                template,
                model=model,
                output=folder / f"{name}_sliced.3mf",
                print_ready=folder / f"{name}_sliced.gcode.3mf",
                settings=settings | brim | dict(template.settings),
            )
            jobs.append((pose, kind, job))
    with ThreadPoolExecutor(_AT_ONCE) as pool:
        running = [pool.submit(_slice, cli, pose, kind, job) for pose, kind, job in jobs]
        results = [future.result() for future in running]
    trials: list[Trial] = []
    bare: set[int] = set()  # poses by identity: tilted ones share their name
    for result in results:
        if isinstance(result, str) or (result.supports == "none" and id(result.pose) in bare):
            continue  # without supports both support types give the same print
        if result.supports == "none":
            bare.add(id(result.pose))
        trials.append(result)
    return trials, [result for result in results if isinstance(result, str)]


def _kinds(settings: Mapping[str, str]) -> list[str]:
    """Both support types, unless the user's own settings already decide."""
    if "support_type" in settings or settings.get("enable_support") == "0":
        return [next(iter(SUPPORT_TYPES))]
    return list(SUPPORT_TYPES)


def _slice(cli: Sequence[str], pose: Pose, kind: str, job: SliceJob) -> Trial | str:
    try:
        result = run_slice(cli, job)
        supports = read_supports(result.output_file)
    except (SliceError, PrintReadyError, ToolpathError) as error:
        return f"{pose.name}, {kind} supports: {error}"
    volume = supports.extruded_mm3
    return Trial(
        pose=pose,
        supports=kind if volume else "none",
        sliced=result.output_file,
        print_ready=result.print_ready_file or job.output,
        estimate=result.estimate,
        support_g=volume / 1000 * _density(job),
        colours=result.colours,
        nozzles=result.nozzles,
    )


def _density(job: SliceJob) -> float:
    value = job.filament.get("filament_density")
    if isinstance(value, list):
        value = next(iter(cast("list[object]", value)), None)
    try:
        return float(str(cast("object", value)))
    except ValueError:
        return _DENSITY_G_CM3
