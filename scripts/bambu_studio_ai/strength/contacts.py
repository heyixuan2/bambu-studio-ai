"""Find where the printed supports touch the part, one patch per place to pull at."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from bambu_studio_ai.strength._sparse import (
    BoolArray,
    FloatArray,
    IntArray,
    Neighbours,
    component_labels,
)
from bambu_studio_ai.strength.toolpaths import SupportPaths

#: A support line belongs to a surface this close to it (mm, after allowing for the gap).
_REACH_MM = 0.3
#: Heights are weighted more than sideways distance, so a line next to a wall isn't a contact.
_HEIGHT_WEIGHT = 1.5
#: Where the surface is expected, seen from the middle of a support line: above the line it
#: holds up (its top interface), or below the line that stands on the part.
_ABOVE_MM = 0.2
_BELOW_MM = -0.4
_FACING = 0.1
#: Lines this close together come off as one piece. On a gentle slope the support touches in
#: strips one layer apart, which this has to bridge.
_PATCH_GAP_MM = 1.5
#: Smaller patches are single dots of plastic that don't load the part.
MIN_PATCH_MM2 = 3.0
_NEAR_PLATE_MM = 0.6


@dataclass(frozen=True)
class Surface:
    """Points spread evenly over the part's surface, with outward normals."""

    points: FloatArray
    normals: FloatArray


@dataclass(frozen=True)
class Contact:
    """One patch of support stuck to the part."""

    points: FloatArray
    """``(n, 3)`` positions on the surface."""
    normals: FloatArray
    """Outward normals there: the direction the support pulls when it comes off."""
    areas: FloatArray
    """Line area (mm2) stuck at each point."""
    holds_up: bool
    """True where the part rests on the support, False where the support stands on the part."""

    @property
    def area(self) -> float:
        """Stuck area in mm2."""
        return float(self.areas.sum())

    @property
    def centre(self) -> FloatArray:
        """Middle of the patch."""
        return np.asarray(np.average(self.points, axis=0, weights=self.areas), dtype=np.float64)

    def part_of(self, chosen: BoolArray) -> Contact:
        """The same patch, reduced to the chosen points."""
        return Contact(self.points[chosen], self.normals[chosen], self.areas[chosen], self.holds_up)


def find_contacts(supports: SupportPaths, surface: Surface, base: float) -> list[Contact]:
    """Patches where ``supports`` touch ``surface``, largest first.

    Contacts within a layer or two of the build plate (``base``, in mm) are left out: there
    the part is held by the plate, and the support comes off with it.
    """
    lengths = supports.lengths
    areas = lengths * supports.widths
    middles = supports.middles
    found: list[Contact] = []
    for holds_up, facing, step in (
        (True, surface.normals[:, 2] < -_FACING, _ABOVE_MM),
        (False, surface.normals[:, 2] > _FACING, _BELOW_MM),
    ):
        candidates = np.flatnonzero(facing & (surface.points[:, 2] > base + _NEAR_PLATE_MM))
        if len(candidates) == 0 or len(middles) == 0:
            continue
        stretch = np.array([1.0, 1.0, _HEIGHT_WEIGHT])
        tree = Neighbours(surface.points[candidates] * stretch)
        distance, nearest = tree.nearest(
            (middles + np.array([0.0, 0.0, step])) * stretch, limit=_REACH_MM
        )
        touching = np.isfinite(distance) & (lengths > 0)
        on_surface = candidates[nearest[touching]]
        found += _patches(surface, on_surface, areas[touching], holds_up=holds_up)
    return sorted(found, key=lambda contact: -contact.area)


def _patches(
    surface: Surface, on_surface: IntArray, areas: FloatArray, *, holds_up: bool
) -> list[Contact]:
    if len(on_surface) == 0:
        return []
    points = surface.points[on_surface]
    labels = component_labels(len(points), Neighbours(points).pairs(_PATCH_GAP_MM))
    sizes = np.bincount(labels, areas)
    patches: list[Contact] = []
    for label in np.flatnonzero(sizes >= MIN_PATCH_MM2):
        mine = labels == label
        patches.append(
            Contact(points[mine], surface.normals[on_surface[mine]], areas[mine], holds_up)
        )
    return patches
