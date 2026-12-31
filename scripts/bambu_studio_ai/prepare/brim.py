"""Hold tall, narrow pieces on the plate with a brim, and check that it was really sliced.

Bambu Studio's ``auto_brim`` decides once per object. Many towers in one object got no brim at
all that way, and came loose during a print. So the brim is asked for by name here, and then
looked for in the G-code.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

import numpy as np
import trimesh

from ..mesh.topology import body_labels
from ..strength.toolpaths import read_brim

#: A piece higher than this many times its narrower side gets a brim.
SLENDER = 3.0
BRIM = {"brim_type": "outer_only", "brim_width": "5"}
_CONTACT_MM = 0.05
_REACH_MM = 2.0
Rect = tuple[float, float, float, float]


def is_slender(x: float, y: float, z: float) -> bool:
    """Whether a piece of this size needs a brim to stay on the plate."""
    return z > SLENDER * min(x, y)


def brim_settings(mesh: trimesh.Trimesh) -> dict[str, str]:
    """Print settings that add a brim if any body of ``mesh`` is slender, otherwise none."""
    count, labels = body_labels(mesh)
    triangles = np.asarray(mesh.triangles, dtype=float)
    for body in range(count):
        corners = triangles[labels == body].reshape(-1, 3)
        x, y, z = (corners.max(axis=0) - corners.min(axis=0)).tolist()
        if is_slender(x, y, z):
            return dict(BRIM)
    return {}


def footprint(part: trimesh.Trimesh) -> Rect:
    """Bounds of what touches the plate, which a chamfer makes smaller than the piece."""
    corners = np.asarray(part.vertices, dtype=float)
    touching = corners[corners[:, 2] <= corners[:, 2].min() + _CONTACT_MM, :2]
    left, front = touching.min(axis=0).tolist()
    right, back = touching.max(axis=0).tolist()
    return left, front, right, back


def without_brim(project: Path, footprints: Mapping[str, Rect]) -> list[str]:
    """Names of the pieces that don't have a brim on all four sides in the sliced file."""
    brim = read_brim(project)
    x, y = brim[:, 0], brim[:, 1]
    missing: list[str] = []
    for name, (left, front, right, back) in footprints.items():
        beside = (y >= front) & (y <= back)
        along = (x >= left) & (x <= right)
        sides = (
            beside & (x < left) & (x > left - _REACH_MM),
            beside & (x > right) & (x < right + _REACH_MM),
            along & (y < front) & (y > front - _REACH_MM),
            along & (y > back) & (y < back + _REACH_MM),
        )
        if not all(bool(side.any()) for side in sides):
            missing.append(name)
    return missing
