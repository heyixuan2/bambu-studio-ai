"""Turn the raw mesh of an object capture into a closed solid of the right size.

A capture shows the object standing on whatever it stood on, open underneath, at an unknown
scale. The ground is found as the largest flat area with everything else on one side of it.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import trimesh

from bambu_studio_ai.cad import _backend
from bambu_studio_ai.cad._backend import BoolArray, FloatArray, IntArray
from bambu_studio_ai.mesh._backend import connected_labels, sample_surface

_SAMPLES = 40_000
_TRIES = 400
#: Within this share of the capture's size a point counts as lying in a plane.
_FLAT = 0.003
#: A plane with at least this share of the surface, seen from one side, is the ground.
_GROUND_SHARE = 0.15
_ONE_SIDED = 0.97
#: What is cut off above the ground, as a share of the object's height: the rounded seam
#: where a capture melts the object into the ground.
_SEAM = 0.02
#: Loops within this share of the height above the cut belong to the underside.
_UNDERSIDE = 0.05
#: Pieces smaller than this share of the largest one are specks.
_SPECK = 0.02
#: The object reaches at least this share of the greatest height in the capture.
_TALL = 0.3
_ALONG_X = 0.9


class ScanError(RuntimeError):
    """The capture can't be turned into a closed solid."""


@dataclass(frozen=True)
class CleanScan:
    """A closed, upright solid standing on z = 0, in mm."""

    mesh: trimesh.Trimesh
    ground_removed: bool
    """Whether a ground surface was found and cut off."""
    patched_pct: float
    """Share of the surface that wasn't captured and was closed with a flat patch, without
    the underside."""


def clean(raw: trimesh.Trimesh, height_mm: float) -> CleanScan:
    """Isolate, close and scale the object in a capture.

    Args:
        raw: the capture, y up, in any unit.
        height_mm: how tall the object really is as it stood.

    Raises:
        ScanError: nothing solid was captured, or the mesh is too damaged to close.
    """
    mesh = trimesh.Trimesh(np.asarray(raw.vertices), np.asarray(raw.faces), process=True)
    if len(mesh.faces) == 0:
        raise ScanError("the capture is empty")
    z_up = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]])
    turned = np.asarray(mesh.vertices, dtype=np.float64) @ z_up
    faces = np.asarray(mesh.faces, dtype=np.int64)
    ground = _find_ground(trimesh.Trimesh(turned, faces, process=False))
    if ground is not None:
        turned = _stand_on(turned, *ground)
        cut = _SEAM * float(turned[:, 2].max())
        faces = faces[(turned[faces, 2] > cut).any(axis=1)]
        turned[:, 2] = np.maximum(turned[:, 2], cut)
    else:
        turned[:, 2] -= turned[:, 2].min()
    if np.ptp(turned[:, 2]) < _FLAT * np.ptp(turned, axis=0).max():
        raise ScanError("only a flat surface was captured, no object on it")
    faces = _main_piece(turned, faces)
    used, faces = np.unique(faces, return_inverse=True)
    points, faces = turned[used], faces.reshape(-1, 3)
    points *= height_mm / float(points[:, 2].max())
    closed_points, closed_faces, patched = _close(points, faces, height_mm)
    solid = _backend.to_solid(closed_points, closed_faces)
    if solid is None:
        raise ScanError("the captured surface has tears that can't be closed")
    solid = solid.trim_by_plane((0.0, 0.0, 1.0), 0.0)
    pieces = sorted(solid.decompose(), key=lambda piece: -piece.volume())
    if not pieces or pieces[0].volume() <= 0:
        raise ScanError("nothing solid is left after removing the ground")
    vertices, triangles = _backend.from_solid(pieces[0])
    middle = (vertices.min(axis=0) + vertices.max(axis=0)) / 2
    vertices -= [middle[0], middle[1], vertices[:, 2].min()]
    result = trimesh.Trimesh(vertices, triangles, process=False)
    return CleanScan(result, ground is not None, 100 * patched / float(result.area))


def _find_ground(mesh: trimesh.Trimesh) -> tuple[FloatArray, FloatArray] | None:
    """A point on the ground and its upward normal, or ``None`` without a ground."""
    points, _ = sample_surface(mesh, _SAMPLES, seed=0)
    near = _FLAT * float(np.ptp(points, axis=0).max())
    rng = np.random.default_rng(0)
    corners = points[rng.integers(len(points), size=(_TRIES, 3))]
    normals = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    lengths = np.linalg.norm(normals, axis=1)
    keep = lengths > 0
    normals, starts = normals[keep] / lengths[keep, None], corners[keep, 0]
    coarse = points[::10]
    inside = np.abs(coarse @ normals.T - (starts * normals).sum(axis=1)) < near
    for candidate in map(int, np.argsort(-inside.sum(axis=0))[:20]):
        flat: BoolArray = np.abs((points - starts[candidate]) @ normals[candidate]) < near
        centre = points[flat].mean(axis=0)
        normal = np.linalg.svd(points[flat] - centre, full_matrices=False)[2][2]
        height = (points - centre) @ normal
        if height.max() < -height.min():
            normal, height = -normal, -height
        if (np.abs(height) < near).mean() < _GROUND_SHARE:
            return None
        if (height > -2 * near).mean() > _ONE_SIDED and height.max() > 5 * near:
            return centre, normal
    return None


def _stand_on(points: FloatArray, centre: FloatArray, normal: FloatArray) -> FloatArray:
    """Turn the ground into the plane z = 0."""
    helper = np.array([1.0, 0, 0]) if abs(normal[0]) < _ALONG_X else np.array([0, 1.0, 0])
    x = np.cross(helper, normal)
    x /= np.linalg.norm(x)
    return (points - centre) @ np.stack([x, np.cross(normal, x), normal], axis=1)


def _main_piece(points: FloatArray, faces: IntArray) -> IntArray:
    """The faces of the object: of the pieces with some size and height, the most central.

    Ground that curls up at its edge leaves a rim that is wide and can be tall, but it lies
    around the object; the camera circled what is in the middle.
    """
    edges = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]]])
    label = connected_labels(len(points), edges)[faces[:, 0]]
    corners = points[faces]
    sides = corners[:, 1:] - corners[:, :1]
    sizes = np.bincount(label, np.linalg.norm(np.cross(sides[:, 0], sides[:, 1]), axis=1))
    centres = corners.mean(axis=1)
    middle = (centres[:, :2].min(axis=0) + centres[:, :2].max(axis=0)) / 2
    away = np.linalg.norm(centres[:, :2] - middle, axis=1)
    best, nearest = faces, np.inf
    for piece in np.flatnonzero(sizes > _SPECK * sizes.max()):
        mine = label == piece
        distance = float(np.median(away[mine]))
        if centres[mine, 2].max() > _TALL * centres[:, 2].max() and distance < nearest:
            best, nearest = faces[mine], distance
    return best


def _close(
    points: FloatArray, faces: IntArray, height: float
) -> tuple[FloatArray, IntArray, float]:
    """Close every open edge loop; also returns the patched area away from the underside.

    Loops at the bottom get straight walls down to below z = 0, where the caller cuts.
    """
    new_points, new_faces = [points], [faces]
    count, patched = len(points), 0.0
    for loop in _open_loops(faces):
        rim = points[loop]
        after = np.roll(np.arange(len(loop)), -1)
        if rim[:, 2].max() < (_SEAM + _UNDERSIDE) * height:
            low = rim * [1, 1, 0] - [0, 0, 0.05 * height]
            ring = count + np.arange(len(loop))
            new_points.append(low)
            new_faces += [np.stack([loop[after], loop, ring], axis=1),
                          np.stack([loop[after], ring, ring[after]], axis=1)]  # fmt: skip
            count, rim, loop = count + len(low), low, ring  # noqa: PLW2901
        else:
            spokes = rim - rim.mean(axis=0)
            patched += float(np.linalg.norm(np.cross(spokes, spokes[after]), axis=1).sum() / 2)
        new_points.append(rim.mean(axis=0, keepdims=True))
        new_faces.append(np.stack([loop[after], loop, np.full(len(loop), count)], axis=1))
        count += 1
    return np.concatenate(new_points), np.concatenate(new_faces), patched


def _open_loops(faces: IntArray) -> list[IntArray]:
    """Closed rings of edges that only one face uses, in the direction that face runs."""
    edges = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    _, index, uses = np.unique(
        np.sort(edges, axis=1), axis=0, return_index=True, return_counts=True
    )
    if (uses > 2).any():  # noqa: PLR2004 - an edge joins two faces
        raise ScanError("the captured surface folds onto itself")
    following: dict[int, list[int]] = {}
    for start, end in edges[index[uses == 1]].tolist():
        following.setdefault(start, []).append(end)
    loops: list[IntArray] = []
    while following:
        path = [next(iter(following))]
        while path[-1] in following:
            nexts = following[path[-1]]
            path.append(nexts.pop())
            if not nexts:
                del following[path[-2]]
            if path[-1] in path[:-1]:
                first = path.index(path[-1])
                loops.append(np.array(path[first:-1], dtype=np.int64))
                path = path[: first + 1]
    return loops
