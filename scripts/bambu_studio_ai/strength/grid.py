"""Turn a closed mesh into a grid of cells, each knowing how much of it is solid.

Works for any mesh whose volume is well defined, overlapping shells included: a cell counts
as solid where a line coming up from below has entered the mesh more often than it left it.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from bambu_studio_ai.strength._sparse import BoolArray, FloatArray, box_mean, solid_labels

#: Cells less solid than this are dropped: they carry nothing and slow the solver down.
_MIN_FILL = 0.05
#: Shifts the grid off round coordinates, so no sample line runs along a mesh edge.
_SHIFT = np.array([0.137, 0.271, 0.0719])
_MARGIN_CELLS = 1.5
_VERTICAL_EPS = 1e-12
#: A foot counts as a rigid slab if its layers keep their area, fill most of their bounding
#: box and are together much thinner than they are wide. Its top few mm still take part.
_SLAB_AREA = 0.95
_SLAB_FILLS = 0.6
_SLAB_THICKNESS = 0.35
_SLAB_KEPT_MM = 3.0


@dataclass(frozen=True)
class SolidGrid:
    """A block of cubic cells around a part."""

    fill: FloatArray
    """``(nx, ny, nz)`` solid share of each cell, 0 to 1."""
    origin: FloatArray
    """Corner of cell ``(0, 0, 0)``, in mm."""
    size: float
    """Edge length of a cell, in mm."""
    dropped: float
    """Share of the volume in loose pieces that were left out."""
    inside: BoolArray
    """``(n, k**3)``: which blocks of each cell with ``fill > 0`` are solid, cells in array
    order, blocks with z fastest."""

    def solid_share(self, points: FloatArray, width: float) -> FloatArray:
        """How solid a cube of ``width`` mm around each point is: small on thin features."""
        cells = max(3, round(width / self.size) | 1)
        around = box_mean(self.fill, cells)
        limit = np.array(self.fill.shape) - 1
        index = np.clip(np.floor((points - self.origin) / self.size).astype(int), 0, limit)
        return around[index[:, 0], index[:, 1], index[:, 2]]

    def rigid_base(self) -> float:
        """Height up to which the part can be taken as rigid, being a flat, solid slab.

        A figure on a thick round foot bends in the figure, not in the foot, and leaving the
        foot out of the calculation saves most of the work. Without such a foot this is the
        middle of the lowest layer of cells.
        """
        area = self.fill.sum(axis=(0, 1))
        solid = np.flatnonzero(area > 0)
        lowest = int(solid[0])
        bottom = float(self.origin[2]) + lowest * self.size
        footprint = self.fill[:, :, lowest + 1] > 0
        sides = [np.flatnonzero(footprint.any(axis=axis)) for axis in (0, 1)]
        widths = [int(np.ptp(side)) + 1 if len(side) else 1 for side in sides]
        same = area[lowest + 1 :] >= _SLAB_AREA * area[lowest + 1]
        layers = int(np.argmin(same)) if not same.all() else len(same)
        slab = footprint.sum() >= _SLAB_FILLS * widths[0] * widths[1]
        kept = _SLAB_KEPT_MM / self.size
        if slab and kept < layers <= _SLAB_THICKNESS * min(widths):
            return bottom + (layers + 1 - kept) * self.size
        return bottom + self.size / 2


def solid_grid(triangles: FloatArray, size: float, subdivide: int = 4) -> SolidGrid:
    """Sample ``(n, 3, 3)`` triangles of a closed mesh into cells of ``size`` mm.

    Each cell is measured with ``subdivide`` samples per edge, so a wall that ends inside a
    cell still counts for the part of the cell it fills. Loose pieces are dropped: only the
    largest connected body can carry a load to the plate.
    """
    solid, origin = _occupied(triangles, size / subdivide)
    padding = [(0, -length % subdivide) for length in solid.shape]
    padded = np.pad(solid, padding).astype(np.float64)
    nx, ny, nz = (length // subdivide for length in padded.shape)
    blocks = padded.reshape(nx, subdivide, ny, subdivide, nz, subdivide)
    fill: FloatArray = np.asarray(blocks.mean(axis=(1, 3, 5)), dtype=np.float64)
    fill[fill < _MIN_FILL] = 0
    labels, dropped = solid_labels(fill > 0), 0.0
    if labels.max() > 1:
        sizes = np.bincount(labels.ravel(), fill.ravel())
        dropped = float(1 - sizes.max() / sizes.sum())
        fill[labels != int(np.argmax(sizes))] = 0
    inside = blocks.transpose(0, 2, 4, 1, 3, 5)[fill > 0].reshape(-1, subdivide**3) > 0
    return SolidGrid(fill=fill, origin=origin, size=size, dropped=dropped, inside=inside)


def _occupied(triangles: FloatArray, step: float) -> tuple[BoolArray, FloatArray]:
    """Which cells of ``step`` mm have their centre inside the mesh, and the grid's corner."""
    corners = triangles.reshape(-1, 3)
    origin = corners.min(axis=0) - step * (_MARGIN_CELLS + _SHIFT)
    shape = np.ceil((corners.max(axis=0) - origin) / step).astype(int) + 2

    a, b, c = triangles[:, 0], triangles[:, 1], triangles[:, 2]
    # Twice the signed area seen from above; its sign says whether the face looks up or down.
    area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
    facing = np.abs(area) > _VERTICAL_EPS
    a, b, c, area = a[facing], b[facing], c[facing], area[facing]

    flat = np.stack([a, b, c], axis=1)[:, :, :2]
    first = np.ceil((flat.min(axis=1) - origin[:2]) / step - 0.5).astype(int)
    last = np.floor((flat.max(axis=1) - origin[:2]) / step - 0.5).astype(int)
    spans = np.maximum(last - first + 1, 0)
    counts = spans[:, 0] * spans[:, 1]
    face = np.repeat(np.arange(len(counts)), counts)
    offset = np.arange(len(face)) - np.repeat(np.cumsum(counts) - counts, counts)
    columns = np.maximum(spans[face, 1], 1)
    ix = first[face, 0] + offset // columns
    iy = first[face, 1] + offset % columns
    x = origin[0] + (ix + 0.5) * step
    y = origin[1] + (iy + 0.5) * step

    a, b, c, area = a[face], b[face], c[face], area[face]
    u = ((x - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (y - a[:, 1])) / area
    v = ((b[:, 0] - a[:, 0]) * (y - a[:, 1]) - (x - a[:, 0]) * (b[:, 1] - a[:, 1])) / area
    hit: BoolArray = (u >= 0) & (v >= 0) & (u + v <= 1)
    z = (a[:, 2] + u * (b[:, 2] - a[:, 2]) + v * (c[:, 2] - a[:, 2]))[hit]
    layer = np.clip(np.ceil((z - origin[2]) / step - 0.5).astype(int), 0, shape[2] - 1)
    crossings = np.zeros(tuple(shape), dtype=np.int16)
    entering = np.where(area[hit] > 0, -1, 1).astype(np.int16)
    np.add.at(crossings, (ix[hit], iy[hit], layer), entering)
    return np.cumsum(crossings, axis=2) > 0, origin
