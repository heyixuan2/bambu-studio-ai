"""Read the parts of a 3MF that keeps its meshes in separate files, as Bambu Studio writes it.

trimesh gives every part of such an object all the meshes in the part's file, so an object
with two parts comes out doubled. Other 3MF files are left to trimesh.
"""

from __future__ import annotations

import zipfile
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Final, cast

import numpy as np
import trimesh
from lxml import etree  # pyright: ignore[reportMissingTypeStubs, reportAttributeAccessIssue, reportUnknownVariableType]
from numpy.typing import NDArray

_ROOT: Final = "3D/3dmodel.model"
_PART_SETTINGS: Final = "Metadata/model_settings.config"
_PATH: Final = "{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}path"
_MM_PER_UNIT: Final = {
    "micron": 0.001,
    "centimeter": 10.0,
    "inch": 25.4,
    "foot": 304.8,
    "meter": 1000.0,
}
_etree = cast("Any", etree)
_Matrix = NDArray[np.float64]


def read_parts(path: Path) -> list[trimesh.Trimesh] | None:
    """The placed parts of every object, in millimetres.

    Modifiers, support blockers and other volumes that aren't printed are left out. ``None``
    if no object refers to a separate mesh file.
    """
    with zipfile.ZipFile(path) as archive:
        if _ROOT not in archive.namelist():
            return None
        root = _xml(archive, _ROOT)
        objects = {item.get("id"): item for item in root.iter("{*}object")}
        if not any(part.get(_PATH) for part in root.iter("{*}component")):
            return None
        files: dict[str, dict[str, Any]] = {"": objects}
        unprinted = _unprinted(archive)
        scale = np.diag([*[_MM_PER_UNIT.get(root.get("unit", ""), 1.0)] * 3, 1.0])
        parts: list[trimesh.Trimesh] = []
        for item in root.iter("{*}item"):
            place = scale @ _matrix(item)
            for file, number, matrix in _leaves(archive, files, "", item.get("objectid"), place):
                if (item.get("objectid"), number) not in unprinted:
                    parts.append(_mesh(files[file][number], matrix))
    return parts


def _leaves(
    archive: zipfile.ZipFile,
    files: dict[str, dict[str, Any]],
    file: str,
    number: str,
    matrix: _Matrix,
) -> Iterator[tuple[str, str, _Matrix]]:
    """Every mesh below an object: its file, its id there and where it is placed."""
    if file not in files:
        found = _xml(archive, file).iter("{*}object")
        files[file] = {item.get("id"): item for item in found}
    element = files[file][number]
    if element.find("{*}mesh") is not None:
        yield file, number, matrix
    for part in element.iter("{*}component"):
        target = part.get(_PATH, file).lstrip("/")
        yield from _leaves(archive, files, target, part.get("objectid"), matrix @ _matrix(part))


def _unprinted(archive: zipfile.ZipFile) -> set[tuple[str, str]]:
    """``(object id, part id)`` of the volumes that only change how others are printed."""
    if _PART_SETTINGS not in archive.namelist():
        return set()
    return {
        (item.get("id"), part.get("id"))
        for item in _xml(archive, _PART_SETTINGS).iter("object")
        for part in item.iter("part")
        if part.get("subtype", "normal_part") != "normal_part"
    }


def _xml(archive: zipfile.ZipFile, name: str) -> Any:  # noqa: ANN401 (lxml has no types)
    parser = _etree.XMLParser(resolve_entities=False, no_network=True, huge_tree=True)
    return _etree.fromstring(archive.read(name), parser)


def _matrix(element: Any) -> _Matrix:  # noqa: ANN401
    """3MF writes the first three columns of a row-vector matrix; this is its transpose."""
    matrix = np.eye(4)
    text = element.get("transform")
    if text:
        matrix[:3, :] = np.array([float(v) for v in text.split()]).reshape(4, 3).T
    return matrix


def _mesh(element: Any, matrix: _Matrix) -> trimesh.Trimesh:  # noqa: ANN401
    vertices = [(v.get("x"), v.get("y"), v.get("z")) for v in element.iter("{*}vertex")]
    faces = [(t.get("v1"), t.get("v2"), t.get("v3")) for t in element.iter("{*}triangle")]
    placed = np.array(vertices, dtype=np.float64).reshape(-1, 3) @ matrix[:3, :3].T
    triangles = np.array(faces, dtype=np.int64).reshape(-1, 3)
    if np.linalg.det(matrix[:3, :3]) < 0:  # a mirrored part would be inside out
        triangles = triangles[:, ::-1]
    return trimesh.Trimesh(placed + matrix[:3, 3], triangles, process=True)
