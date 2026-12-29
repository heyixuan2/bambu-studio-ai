"""Run a modelling script in a process of its own and collect closed solids from it."""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import cast

import numpy as np
import trimesh
from PIL import ImageColor

from bambu_studio_ai import _json
from bambu_studio_ai.cad import _backend
from bambu_studio_ai.cad._backend import FloatArray

PYTHON_HARNESS = Path(__file__).with_name("python_harness.py")
BLENDER_HARNESS = Path(__file__).with_name("blender_harness.py")
_USES_BLENDER = re.compile(r"^\s*(import|from)\s+bpy\b", re.MULTILINE)
_MISSING = re.compile(r"ModuleNotFoundError: No module named '([\w.]+)'")
_ERROR_LINES = 12
_NOISE = ("Blender ", "Blender quit", "Read prefs", "Error: Python: ")


class BuildError(Exception):
    """The script failed or didn't produce a printable solid; the message says why."""


class MissingPackageError(BuildError):
    """The script needs a Python package that isn't installed."""

    def __init__(self, package: str) -> None:
        """Remember which package is missing."""
        super().__init__(f"the script needs the package {package!r}, which is not installed")
        self.package = package


@dataclass(frozen=True)
class ColouredPart:
    """One part of an object in several filaments, in the object's coordinates."""

    name: str
    colour: str
    """``#RRGGBB``"""
    vertices: FloatArray
    faces: _backend.IntArray


@dataclass(frozen=True)
class Piece:
    """One part to print, standing on the plate, in millimetres."""

    name: str
    """Empty when the script makes a single part."""
    solid: trimesh.Trimesh
    step: bytes | None
    """The exact CAD shape, when the script used build123d."""
    coloured: trimesh.Scene | None
    """The same part with its colours, for ``colorize``; ``None`` if it has none."""
    bodies: int
    parts: tuple[ColouredPart, ...] = ()
    """What the piece consists of, when the script gave its parts colours."""
    overlap_mm3: float = 0.0
    """Volume that more than one part claims."""


@dataclass
class _Body:
    """One mesh as the harness saved it."""

    piece: str
    name: str
    vertices: FloatArray
    faces: _backend.IntArray
    colours: FloatArray | None
    step: bytes | None = field(repr=False)
    filament: str | None = None
    """Colour the script gave this piece in ``colors``."""


def uses_blender(script: Path) -> bool:
    """Whether the script imports ``bpy`` and so has to run inside Blender."""
    return bool(_USES_BLENDER.search(script.read_text(encoding="utf-8", errors="replace")))


def build(script: Path, blender: Sequence[str], timeout_s: float) -> list[Piece]:
    """Run ``script`` and return the parts it makes.

    Args:
        script: Python code that leaves its shape in ``result``, or Blender code that leaves
            its objects in the scene.
        blender: the command that starts Blender; only used for Blender scripts.
        timeout_s: the script is stopped after this long.

    Raises:
        MissingPackageError: the script imports a package that isn't installed.
        BuildError: it failed, took too long, or made something that isn't a closed solid.
        OSError: a file couldn't be read or the program couldn't be started.
    """
    with tempfile.TemporaryDirectory(prefix="bsa_cad_") as scratch:
        folder = Path(scratch)
        if uses_blender(script):
            command = [*blender, "--background", "--factory-startup", "--python-exit-code", "1",
                       "--python", str(BLENDER_HARNESS), "--"]  # fmt: skip
        else:
            command = [sys.executable, str(PYTHON_HARNESS)]
        _run([*command, str(script.resolve()), str(folder)], script.resolve().parent, timeout_s)
        bodies = _read_bodies(folder)
    if any(body.filament for body in bodies):
        return [_assembly(bodies)]
    names = list(dict.fromkeys(body.piece for body in bodies))
    return [_piece(name, [body for body in bodies if body.piece == name]) for name in names]


def _run(command: list[str], cwd: Path, timeout_s: float) -> None:
    try:
        done = subprocess.run(  # noqa: S603  (fixed argv, no shell)
            command,
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_s,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise BuildError(f"the script was stopped after {timeout_s:.0f} s") from error
    if done.returncode == 0:
        return
    missing = _MISSING.search(done.stdout)
    if missing:
        raise MissingPackageError(missing.group(1))
    lines = [line for line in done.stdout.splitlines() if line.strip()]
    lines = [line for line in lines if not line.startswith(_NOISE)]
    raise BuildError("the script failed:\n" + "\n".join(lines[-_ERROR_LINES:]))


def _read_bodies(folder: Path) -> list[_Body]:
    listing = folder / "parts.json"
    if not listing.is_file():
        raise BuildError("the script ended before its result could be read (sys.exit or quit?)")
    entries: object = json.loads(listing.read_text(encoding="utf-8"))
    bodies: list[_Body] = []
    for entry in _json.items(entries, "parts.json"):
        data = _json.obj(entry, "parts.json")
        step = data.get("step")
        with np.load(folder / _json.text(data, "mesh", "parts.json")) as arrays:
            colours = arrays["colours"] if "colours" in arrays.files else None
            bodies.append(
                _Body(
                    piece=_json.text(data, "piece", "parts.json"),
                    name=_json.text(data, "name", "parts.json"),
                    vertices=np.asarray(arrays["vertices"], dtype=np.float64),
                    faces=np.asarray(arrays["faces"], dtype=np.int64),
                    colours=None if colours is None else np.asarray(colours, dtype=np.float64),
                    step=(folder / cast("str", step)).read_bytes() if step else None,
                    filament=cast("str | None", data.get("colour")),
                )
            )
    return bodies


def _solid(body: _Body) -> _backend.Solid:
    solid = _backend.to_solid(body.vertices, body.faces)
    if solid is None:
        raise BuildError(
            f"{body.name!r} is not a closed solid (it has holes, loose faces or no volume); "
            "give it thickness, or close it with a boolean or a voxel remesh"
        )
    return solid


def _onto_plate(vertices: FloatArray) -> FloatArray:
    """The move that centres a shape on x and y and stands it on z = 0."""
    if len(vertices) == 0:
        raise BuildError("the shape is empty: check the subtractions")
    low, high = vertices.min(axis=0), vertices.max(axis=0)
    return np.array([-(low[0] + high[0]) / 2, -(low[1] + high[1]) / 2, -low[2]])


def _assembly(bodies: list[_Body]) -> Piece:
    """One object in several filaments: its parts keep their place relative to each other."""
    solids = [_solid(body) for body in bodies]
    joined = _backend.union(solids)
    vertices, faces = _backend.from_solid(joined)
    shift = _onto_plate(vertices)
    whole = trimesh.Trimesh(vertices + shift, faces, process=False)
    parts: list[ColouredPart] = []
    volume = 0.0
    for body, solid in zip(bodies, solids, strict=True):
        corners, triangles = _backend.from_solid(solid)
        parts.append(ColouredPart(body.piece, _hex(body), corners + shift, triangles))
        volume += float(solid.volume())
    return Piece(
        name="",
        solid=whole,
        step=None,
        coloured=None,
        bodies=_backend.count_bodies(joined),
        parts=tuple(parts),
        overlap_mm3=max(0.0, volume - float(joined.volume())),
    )


def _hex(body: _Body) -> str:
    try:
        rgb = ImageColor.getrgb(body.filament or "")[:3]
    except ValueError as error:
        raise BuildError(
            f"{body.filament!r} is not a color for {body.piece!r}; write it as '#RRGGBB'"
        ) from error
    return "#" + "".join(f"{channel:02X}" for channel in rgb)


def _piece(name: str, bodies: list[_Body]) -> Piece:
    """Join the bodies into one closed solid that stands on the plate, centred on it."""
    joined = _backend.union([_solid(body) for body in bodies])
    vertices, faces = _backend.from_solid(joined)
    shift = _onto_plate(vertices)
    coloured = None
    if any(body.colours is not None for body in bodies):
        coloured = _backend.coloured_scene(
            [(body.name, body.vertices + shift, body.faces, body.colours) for body in bodies]
        )
    return Piece(
        name=name,
        solid=trimesh.Trimesh(vertices + shift, faces, process=False),
        step=bodies[0].step,
        coloured=coloured,
        bodies=_backend.count_bodies(joined),
    )
