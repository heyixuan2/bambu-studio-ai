"""Propose the few orientations that are worth slicing."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import trimesh

from bambu_studio_ai.mesh import _backend
from bambu_studio_ai.mesh._backend import FloatArray

#: Undersides flatter than this get supports from Bambu Studio's default settings.
_SUPPORTED_BELOW_DEG = 30.0
#: Ignore poses that stand on much less flat area than the best one.
_MIN_CONTACT_SHARE = 0.25
_MAX_RESTING = 40
_ON_PLATE_MM = 0.2
_FLAT = 0.999
#: Two poses this close in height, base and overhang are the same one mirrored.
_SAME_SHARE = 0.01
_SIDES = {
    (0, 0, -1): "bottom",
    (0, 0, 1): "top",
    (-1, 0, 0): "left side",
    (1, 0, 0): "right side",
    (0, -1, 0): "front",
    (0, 1, 0): "back",
}


@dataclass(frozen=True)
class Pose:
    """The part standing on the plate in one orientation."""

    name: str
    mesh: trimesh.Trimesh
    as_modelled: bool
    contact_mm2: float
    overhang_mm3: float
    """Space under flat undersides: a rough guess of how much support is needed."""


def propose_poses(
    mesh: trimesh.Trimesh, usable_mm: tuple[float, float, float], limit: int
) -> list[Pose]:
    """At most ``limit`` orientations that fit the printer; the modelled one comes first.

    Returns an empty list if no orientation fits.
    """
    modelled = _pose(mesh, np.array([0.0, 0.0, -1.0]), usable_mm)
    found = [modelled] if modelled else []
    if limit > 1:
        others = [_pose(mesh, down, usable_mm) for down in _resting(mesh)]
        poses = [pose for pose in others if pose]
        largest = max((pose.contact_mm2 for pose in [*found, *poses]), default=0.0)
        poses = [p for p in poses if p.contact_mm2 >= _MIN_CONTACT_SHARE * largest]
        for pose in sorted(poses, key=lambda pose: (pose.overhang_mm3, -pose.contact_mm2)):
            if len(found) < limit and not any(_same(pose, other) for other in found):
                found.append(pose)
    return found


def _resting(mesh: trimesh.Trimesh) -> list[FloatArray]:
    """Directions of the part that can point down, so that it rests on the plate."""
    try:
        transforms, _ = _backend.stable_poses(mesh, np.asarray(mesh.center_mass, dtype=np.float64))
    except (ValueError, RuntimeError):  # qhull can't wrap a flat or degenerate mesh
        return []
    return [np.asarray(-pose[2, :3], dtype=np.float64) for pose in transforms[:_MAX_RESTING]]


def _pose(
    mesh: trimesh.Trimesh, down: FloatArray, usable_mm: tuple[float, float, float]
) -> Pose | None:
    placed = mesh.copy()
    turn = _turn(down)
    size = np.ptp(np.asarray(mesh.vertices, dtype=np.float64) @ turn.T, axis=0)
    quarter = np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])
    if (size > usable_mm).any():
        turn, size = quarter @ turn, size[[1, 0, 2]]
        if (size > usable_mm).any():
            return None
    transform = np.eye(4)
    transform[:3, :3] = turn
    _backend.apply_transform(placed, transform)
    placed.apply_translation([0.0, 0.0, -float(placed.bounds[0][2])])
    normals = np.asarray(placed.face_normals, dtype=np.float64)[:, 2]
    triangles = np.asarray(placed.triangles, dtype=np.float64)
    areas = np.asarray(placed.area_faces, dtype=np.float64)
    top, middle = triangles[:, :, 2].max(axis=1), triangles[:, :, 2].mean(axis=1)
    under = normals < -np.cos(np.radians(_SUPPORTED_BELOW_DEG))
    on_plate = top < _ON_PLATE_MM
    hanging = under & ~on_plate
    return Pose(
        name=_name(down),
        mesh=placed,
        as_modelled=bool(down[2] < -_FLAT),
        contact_mm2=float(areas[(normals < -_FLAT) & on_plate].sum()),
        overhang_mm3=float((areas * -normals * middle)[hanging].sum()),
    )


def _turn(down: FloatArray) -> FloatArray:
    """The smallest rotation that makes ``down`` point at the plate."""
    target = np.array([0.0, 0.0, -1.0])
    cosine = float(down @ target)
    if cosine > _FLAT:
        return np.eye(3)
    if cosine < -_FLAT:
        return np.diag([1.0, -1.0, -1.0])
    axis = np.cross(down, target)
    skew = np.array([[0.0, -axis[2], axis[1]], [axis[2], 0.0, -axis[0]], [-axis[1], axis[0], 0.0]])
    return np.asarray(np.eye(3) + skew + skew @ skew / (1 + cosine), dtype=np.float64)


def _name(down: FloatArray) -> str:
    for side, label in _SIDES.items():
        if float(down @ np.array(side)) > _FLAT:
            return "as modelled" if label == "bottom" else f"on its {label}"
    return "tilted onto another side"


def _same(first: Pose, second: Pose) -> bool:
    pairs = (
        (first.contact_mm2, second.contact_mm2),
        (first.overhang_mm3, second.overhang_mm3),
        (float(first.mesh.extents[2]), float(second.mesh.extents[2])),
    )
    return all(abs(a - b) <= _SAME_SHARE * max(a, b, 1.0) for a, b in pairs)
