"""Find round holes in a triangle mesh and measure them.

A hole is a ring of faces that all stand on edge around one axis, lie on a common circle and
look towards it. Axes are looked for along x, y and z and at right angles to every large
flat face, which covers how holes are designed into parts; a hole drilled at an odd angle
through a curved surface is not found.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import trimesh

from bambu_studio_ai.mesh import _backend
from bambu_studio_ai.mesh._backend import BoolArray, FloatArray, IntArray

#: Faces whose normal is this close to a right angle with the axis stand on edge.
_ON_EDGE = 0.02
#: Neighbouring faces of one hole turn by less than this, even with only 8 sides.
_MAX_TURN_RAD = np.radians(50)
_FULL_TURN_SHARE = 0.92
_MIN_SIDES = 6
_ROUND_MM = 0.05
_ROUND_SHARE = 0.02
_MAX_AXES = 24
_SAME_AXIS = 0.999
_MIN_FLAT_SHARE = 0.002
_END_GAP_MM = 0.02


@dataclass(frozen=True)
class Hole:
    """A round hole."""

    diameter_mm: float
    depth_mm: float
    centre: tuple[float, float, float]
    axis: tuple[float, float, float]
    through: bool


def find_holes(mesh: trimesh.Trimesh) -> list[Hole]:
    """Round holes in ``mesh``, widest first."""
    normals = np.asarray(mesh.face_normals, dtype=np.float64)
    pairs = np.asarray(mesh.face_adjacency, dtype=np.int64).reshape(-1, 2)
    turns = np.asarray(mesh.face_adjacency_angles, dtype=np.float64)
    smooth = pairs[turns < _MAX_TURN_RAD]
    triangles = np.asarray(mesh.triangles, dtype=np.float64)
    used = np.zeros(len(normals), dtype=np.bool_)
    holes: list[Hole] = []
    for axis in _axes(mesh, normals):
        standing: BoolArray = (np.abs(normals @ axis) < _ON_EDGE) & ~used
        links = smooth[standing[smooth].all(axis=1)]
        labels = _backend.connected_labels(len(normals), links)
        labels[~standing] = -1
        counts = np.bincount(labels[standing], minlength=1)
        for label in np.flatnonzero(counts >= _MIN_SIDES):
            faces = np.flatnonzero(labels == label)
            hole = _as_hole(triangles, normals, faces, axis)
            if hole:
                holes.append(hole)
                used[faces] = True
    return sorted(holes, key=lambda hole: -hole.diameter_mm)


def _axes(mesh: trimesh.Trimesh, normals: FloatArray) -> list[FloatArray]:
    """Directions a hole may run in: x, y, z and the normals of the largest flat areas."""
    areas = np.asarray(mesh.area_faces, dtype=np.float64)
    rounded, index = np.unique(np.round(normals, 3), axis=0, return_inverse=True)
    totals = np.bincount(index.ravel(), areas)
    axes = list(np.eye(3))
    for i in np.argsort(-totals):
        if len(axes) >= _MAX_AXES or totals[i] < _MIN_FLAT_SHARE * areas.sum():
            break
        length = float(np.sqrt((rounded[i] ** 2).sum()))
        direction = rounded[i] / (length or 1.0)
        if length and all(abs(float(direction @ axis)) < _SAME_AXIS for axis in axes):
            axes.append(direction)
    return axes


def _as_hole(
    triangles: FloatArray, normals: FloatArray, faces: IntArray, axis: FloatArray
) -> Hole | None:
    """The hole these faces form, or ``None`` if they are a pin, a slot or something else."""
    across = np.eye(3)[int(np.argmin(np.abs(axis)))]
    u = np.cross(axis, across)
    u /= np.sqrt((u**2).sum())
    frame: FloatArray = np.stack([u, np.cross(axis, u), axis]).astype(np.float64)
    corners = triangles[faces] @ frame.T
    flat = corners[:, :, :2].reshape(-1, 2)
    fit = _circle(flat)
    if fit is None:
        return None
    centre, radius = fit
    spokes = flat - centre
    off = np.abs(np.hypot(spokes[:, 0], spokes[:, 1]) - radius).max()
    if off > max(_ROUND_MM, _ROUND_SHARE * radius):
        return None
    facing = normals[faces] @ frame.T
    inwards = ((corners.mean(axis=1)[:, :2] - centre) * facing[:, :2]).sum(axis=1)
    if (inwards >= 0).any():
        return None
    angles = np.unique(np.round(np.arctan2(spokes[:, 1], spokes[:, 0]), 3))
    widest = float(np.diff(np.append(angles, angles[0] + 2 * np.pi)).max())
    sides = max(_MIN_SIDES, len(angles) - 1)
    if widest > 2 * np.pi * max(1 - _FULL_TURN_SHARE, 2 / sides):
        return None
    low, high = float(corners[:, :, 2].min()), float(corners[:, :, 2].max())
    middle = np.array([centre[0], centre[1], (low + high) / 2]) @ frame
    return Hole(
        diameter_mm=2 * radius,
        depth_mm=high - low,
        centre=(float(middle[0]), float(middle[1]), float(middle[2])),
        axis=(float(axis[0]), float(axis[1]), float(axis[2])),
        through=not _blocked(triangles @ frame.T, centre, low, high),
    )


def _circle(points: FloatArray) -> tuple[FloatArray, float] | None:
    """Least-squares circle through 2D points."""
    middle = points.mean(axis=0)
    local = points - middle
    table = np.column_stack([2 * local, np.ones(len(local))])
    solution, _, rank, _ = np.linalg.lstsq(table, (local**2).sum(axis=1), rcond=None)
    square = float(solution[2] + solution[0] ** 2 + solution[1] ** 2)
    if int(rank) < 3 or square <= 0:  # noqa: PLR2004 (three unknowns)
        return None
    return middle + solution[:2], float(np.sqrt(square))


def _blocked(triangles: FloatArray, centre: FloatArray, low: float, high: float) -> bool:
    """Whether some face crosses the hole's axis within the hole or right at its ends."""
    a, b, c = np.moveaxis(triangles, 1, 0)
    area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
    flat = np.abs(area) > 1e-12  # noqa: PLR2004 (a face seen edge-on has no area)
    a, b, c, area = a[flat], b[flat], c[flat], area[flat]
    x, y = centre
    u = ((x - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (y - a[:, 1])) / area
    v = ((b[:, 0] - a[:, 0]) * (y - a[:, 1]) - (x - a[:, 0]) * (b[:, 1] - a[:, 1])) / area
    z = a[:, 2] + u * (b[:, 2] - a[:, 2]) + v * (c[:, 2] - a[:, 2])
    hit = (u >= 0) & (v >= 0) & (u + v <= 1)
    return bool((hit & (z > low - _END_GAP_MM) & (z < high + _END_GAP_MM)).any())
