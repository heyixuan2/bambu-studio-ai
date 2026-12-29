"""A test piece that measures how hard supports stick, and what its result means.

Four blades of different thickness stand out from a block, each on its own support. Pulling a
support off breaks a blade if the support sticks harder than the blade can take. The thickest
blade that broke and the thinnest one that held therefore bracket the bond.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence

import numpy as np
import trimesh

from bambu_studio_ai.cad import _backend
from bambu_studio_ai.strength.analysis import ASSUMED_BOND, BondRange
from bambu_studio_ai.strength.removal import Removal

#: Thickness of blade 1 to 4 (mm); they break at about 0.13, 0.4, 0.8 and 1.3 MPa.
BLADES_MM = (1.2, 2.0, 3.0, 4.0)
_LENGTH, _WIDTH, _PITCH = 14.0, 10.0, 19.0
_BLOCK_DEPTH, _BLOCK_HEIGHT, _UNDERSIDE = 14.0, 22.0, 12.0
_DOT_RADIUS, _DOT_DEPTH, _DOT_STEP = 0.9, 0.8, 2.6
#: The calculation is about this much off on thin blades, so the range is widened by it.
_MARGIN = 1.25


def make_test_piece() -> trimesh.Trimesh:
    """The test piece, standing on the plate; blade n has n dots above it."""
    width = _PITCH * len(BLADES_MM)
    block = _box((0.0, _BLOCK_DEPTH), (0.0, width), (0.0, _BLOCK_HEIGHT))
    solids = [block]
    dots: list[_backend.Solid] = []
    for number, thickness in enumerate(BLADES_MM, start=1):
        middle = _blade_y(number)
        side = (middle - _WIDTH / 2, middle + _WIDTH / 2)
        reach = (_BLOCK_DEPTH - 1, _BLOCK_DEPTH + _LENGTH)
        solids.append(_box(reach, side, (_UNDERSIDE, _UNDERSIDE + thickness)))
        for dot in range(number):
            y = middle + (dot - (number - 1) / 2) * _DOT_STEP
            dots.append(_dot(_BLOCK_DEPTH / 2, y))
    solid = _backend.union(solids) - _backend.union(dots)
    vertices, faces = _backend.from_solid(solid)
    return trimesh.Trimesh(vertices, faces, process=False)


def blade_limits(removals: Sequence[Removal], front: float, left: float) -> list[float]:
    """Bond (MPa) at which each blade breaks, from the analysis of the sliced test piece.

    Args:
        removals: one per support, from :func:`~bambu_studio_ai.strength.analysis.analyse`.
        front: smallest x of the test piece on the plate.
        left: smallest y.

    Raises:
        ValueError: a blade has no support under it, so the piece can't be used.
    """
    limits: list[float] = []
    for number in range(1, len(BLADES_MM) + 1):
        under = [
            removal.pulled_mpa
            for removal in removals
            if removal.contact.centre[0] > front + _BLOCK_DEPTH
            and abs(float(removal.contact.centre[1]) - left - _blade_y(number)) < _WIDTH / 2
        ]
        if not under:
            raise ValueError(f"Bambu Studio put no support under blade {number}")
        limits.append(min(under))
    return limits


def bond_from(limits: Sequence[float], broken: Collection[int]) -> BondRange:
    """How hard supports stick, given which blades (1 to 4) broke off with their support."""
    held = [limit for number, limit in enumerate(limits, start=1) if number not in broken]
    lost = [limit for number, limit in enumerate(limits, start=1) if number in broken]
    # A thinner blade can hold while a thicker one breaks; the range then covers both.
    low = max(lost) if lost else min(ASSUMED_BOND.low_mpa, min(held) / 2)
    high = min(held) if held else max(ASSUMED_BOND.high_mpa, 2 * low)
    low, high = min(low, high), max(low, high)
    return BondRange(low / _MARGIN, high * _MARGIN, calibrated=True)


def _blade_y(number: int) -> float:
    return _PITCH * (number - 0.5)


def _box(x: tuple[float, float], y: tuple[float, float], z: tuple[float, float]) -> _backend.Solid:
    corners = np.array([[a, b, c] for a in x for b in y for c in z])
    return _backend.hull(corners)


def _dot(x: float, y: float) -> _backend.Solid:
    angles = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    ring = np.stack([x + _DOT_RADIUS * np.cos(angles), y + _DOT_RADIUS * np.sin(angles)], axis=1)
    heights = (_BLOCK_HEIGHT - _DOT_DEPTH, _BLOCK_HEIGHT + 1)
    return _backend.hull(np.concatenate([np.insert(ring, 2, z, axis=1) for z in heights]))
