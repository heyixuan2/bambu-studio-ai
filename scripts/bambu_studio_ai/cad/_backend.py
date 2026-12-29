"""Typed wrappers for the manifold3d and trimesh calls that carry no type information."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, cast

import manifold3d
import numpy as np
import trimesh
from numpy.typing import NDArray

FloatArray = NDArray[np.float64]
IntArray = NDArray[np.int64]
BoolArray = NDArray[np.bool_]
Solid = Any
"""A ``manifold3d.Manifold``."""

_m3d = cast("Any", manifold3d)
_trimesh = cast("Any", trimesh)
_GREY = (0.8, 0.8, 0.8)


def to_solid(vertices: FloatArray, faces: IntArray) -> Solid | None:
    """The closed solid a triangle mesh bounds, or ``None`` if it isn't closed."""
    # Exporters repeat a vertex for every face it belongs to; joining them closes the mesh.
    mesh = trimesh.Trimesh(vertices, faces, process=True)
    if not mesh.is_watertight or not mesh.is_winding_consistent:
        return None
    if mesh.volume < 0:
        cast("Any", mesh).invert()
    solid = _m3d.Manifold(
        _m3d.Mesh(
            np.asarray(mesh.vertices, dtype=np.float32), np.asarray(mesh.faces, dtype=np.uint32)
        )
    )
    return solid if solid.status() == _m3d.Error.NoError and not solid.is_empty() else None


def hull(points: FloatArray) -> Solid:
    """The convex solid around some points."""
    return _m3d.Manifold.hull_points(np.asarray(points, dtype=np.float64))


def union(solids: Sequence[Solid]) -> Solid:
    """One solid from several, overlaps merged."""
    if len(solids) == 1:
        return solids[0]
    return _m3d.Manifold.batch_boolean(list(solids), _m3d.OpType.Add)


def count_bodies(solid: Solid) -> int:
    """How many pieces that don't touch each other the solid consists of."""
    return len(solid.decompose())


def from_solid(solid: Solid) -> tuple[FloatArray, IntArray]:
    """Vertices and triangles of a solid."""
    mesh = solid.to_mesh()
    vertices = np.asarray(mesh.vert_properties, dtype=np.float64)[:, :3]
    return vertices, np.asarray(mesh.tri_verts, dtype=np.int64)


def coloured_scene(
    bodies: Sequence[tuple[str, FloatArray, IntArray, FloatArray | None]],
) -> trimesh.Scene:
    """One plain-coloured mesh per body and colour, as glTF wants it.

    That is metres with Y up, and colours in linear RGB; the input is millimetres with Z up.
    """
    scene = trimesh.Scene()
    for name, vertices, faces, colours in bodies:
        upright = np.stack([vertices[:, 0], vertices[:, 2], -vertices[:, 1]], axis=1) / 1000
        of_face = np.tile(np.array(_GREY), (len(faces), 1)) if colours is None else colours
        palette, which = np.unique(of_face, axis=0, return_inverse=True)
        for number, colour in enumerate(palette):
            mesh = trimesh.Trimesh(upright, faces[which.ravel() == number], process=False)
            material = _trimesh.visual.material.PBRMaterial(
                baseColorFactor=[*(round(255 * float(part)) for part in np.clip(colour, 0, 1)), 255]
            )
            cast("Any", mesh).visual = _trimesh.visual.TextureVisuals(material=material)
            cast("Any", scene).add_geometry(mesh, node_name=f"{name}_{number}")
    return scene
