"""Press the part with a fingertip all over: how little force breaks it, and where."""

from __future__ import annotations

import numpy as np

from bambu_studio_ai.strength._sparse import (
    BoolArray,
    FloatArray,
    IntArray,
    Neighbours,
    row_lengths,
)
from bambu_studio_ai.strength.contacts import Surface
from bambu_studio_ai.strength.material import Strength
from bambu_studio_ai.strength.solver import ElasticPart

FINGERTIP_RADIUS_MM = 1.6
_BATCH = 32
_SAME_SIDE = 0.5
#: Around a point on a thick, flat surface half of the space is solid.
_BULK_SHARE = 0.5
#: Presses lie at most this many times closer together on thin features than on thick ones.
_DENSER = 10.0
_TINY = 1e-9


def press_spots(surface: Surface, solid_share: FloatArray, count: int) -> IntArray:
    """Where to press: ``count`` surface points, far apart, but dense on thin features.

    ``solid_share`` says how solid the surroundings of each point are. Thin features are
    small there and get more spots, so every spoke of a wheel is pressed, not just the hub.
    """
    scale = np.clip((solid_share / _BULK_SHARE) ** 2, 1 / _DENSER, 1)
    chosen = [int(np.argmin(scale))]
    distance = np.full(len(surface.points), np.inf)
    while len(chosen) < min(count, len(distance)):
        away = row_lengths(surface.points - surface.points[chosen[-1]])
        distance = np.minimum(distance, away / scale)
        chosen.append(int(np.argmax(distance)))
    return np.array(chosen, dtype=np.int64)


def breaking_push(
    part: ElasticPart, surface: Surface, spots: IntArray, points: FloatArray, strength: Strength
) -> FloatArray:
    """The smallest fingertip push (N) that breaks the part at each of ``points``.

    The ``spots`` are pressed one at a time. A push from the other side of a thin wall bends
    it the other way, so every solution is read with both signs.
    """
    near = Neighbours(surface.points)
    worst = np.zeros(len(points))
    for start in range(0, len(spots), _BATCH):
        loads = [_press(part, surface, near, spot) for spot in spots[start : start + _BATCH]]
        stress = part.stress(part.solve(np.stack(loads, axis=-1)), points)
        for sign in (1.0, -1.0):
            used = strength.utilisation(sign * stress).max(axis=1)
            np.maximum(worst, used, out=worst)
    return 1 / np.maximum(worst, _TINY)


def _press(part: ElasticPart, surface: Surface, near: Neighbours, spot: int) -> FloatArray:
    """1 N pushed straight in, shared by the points under the fingertip."""
    inwards = -surface.normals[spot]
    under = near.within(surface.points[spot], FINGERTIP_RADIUS_MM)
    same_side: BoolArray = surface.normals[under] @ inwards < -_SAME_SIDE
    under = under[same_side]
    return part.spread(surface.points[under], np.tile(inwards / len(under), (len(under), 1)))
