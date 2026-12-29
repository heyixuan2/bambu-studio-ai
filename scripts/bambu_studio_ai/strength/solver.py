"""How a printed part bends and where it is stressed when forces pull or push on it.

Linear elasticity on a grid of cells. The part is held at its base. Stresses are read from a
smooth fit of the displacements around each point, so the stair-stepped surface of the grid
doesn't show up as false peaks and a thin plate is judged at its real surface.
"""

from __future__ import annotations

import numpy as np

from bambu_studio_ai.strength._sparse import (
    BoolArray,
    FloatArray,
    IntArray,
    Multiplier,
    Neighbours,
    matrix,
)
from bambu_studio_ai.strength.element import CORNERS, cell_stiffness, elasticity
from bambu_studio_ai.strength.grid import SolidGrid
from bambu_studio_ai.strength.preconditioner import TwoLevel

MAX_STEPS = 400
#: Stresses are fitted over at least this radius (mm): about two wall lines, the scale at
#: which a printed part can be called a solid.
FIT_RADIUS_MM = 0.9
_FIT_NODES = 70
_FIT_MIN_NODES = 14
_FIT_MIN_WEIGHT = 0.02
#: Nodes with less material around them than this count for less in the fit.
_FULL_NODE = 0.5
_FIT_CHUNK = 4000
_CELL_CHUNK = 5000
_SPREAD_NODES = 12
_ON_PART_CELLS = 1.8
#: Edges of a cell, as pairs of corner numbers.
_EDGES = np.array([[0, 1], [0, 2], [0, 4], [1, 3], [1, 5], [2, 3], [2, 6], [3, 7], [4, 5], [4, 6],
                   [5, 7], [6, 7]])  # fmt: skip


class SolverError(RuntimeError):
    """The part can't be analysed (nothing left to solve, or no convergence)."""


def _stiffness_of(inside: BoolArray) -> FloatArray:
    """Stiffness of each cell; the many that are solid throughout share one calculation."""
    partly = np.flatnonzero(~inside.all(axis=1))
    values = np.empty((len(inside), 24, 24))
    values[:] = cell_stiffness(np.ones((1, inside.shape[1]), dtype=bool))
    for start in range(0, len(partly), _CELL_CHUNK):
        chunk = partly[start : start + _CELL_CHUNK]
        values[chunk] = cell_stiffness(inside[chunk])
    return values


class ElasticPart:
    """A part, held at its base, ready to be loaded."""

    def __init__(self, grid: SolidGrid, held_below: float, tolerance: float = 1e-3) -> None:
        """Assemble the stiffness of ``grid``; nodes at or below ``held_below`` mm are fixed.

        Cells that lie entirely below that height are left out: they can't move.

        Raises:
            SolverError: the grid is empty, or nothing of it is held or free to move.
        """
        below = int(np.floor((held_below - float(grid.origin[2])) / grid.size))
        cells = np.argwhere(grid.fill > 0)
        kept = cells[:, 2] >= below
        cells, inside = cells[kept], grid.inside[kept]
        if len(cells) == 0:
            raise SolverError("the part has no solid volume at this resolution")
        self.cell = grid.size
        self.cells = len(cells)
        self._tolerance = tolerance
        fill = grid.fill[cells[:, 0], cells[:, 1], cells[:, 2]]
        shape = np.array(grid.fill.shape) + 1
        corners = cells[:, None] + CORNERS
        key = (corners[..., 0] * shape[1] + corners[..., 1]) * shape[2] + corners[..., 2]
        used, inverse = np.unique(key, return_inverse=True)
        cell_nodes = inverse.reshape(-1, 8)
        steps = np.stack(
            [used // (shape[1] * shape[2]), used // shape[2] % shape[1], used % shape[2]], axis=1
        )
        self.nodes: FloatArray = grid.origin + steps * grid.size
        self._node_fill = np.bincount(cell_nodes.ravel(), np.repeat(fill, 8), len(used)) / 8
        self._near = Neighbours(self.nodes)
        self._free = np.flatnonzero(self.nodes[:, 2] > held_below)
        if len(self._free) in (0, len(used)):
            raise SolverError("the part is not held anywhere, or is held everywhere")
        self._free_rows = (self._free[:, None] * 3 + np.arange(3)).ravel()
        rows = (cell_nodes[:, :, None] * 3 + np.arange(3)).reshape(-1, 24)
        values = _stiffness_of(inside) * grid.size
        whole = matrix(
            values.ravel(),
            np.repeat(rows, 24, axis=1).ravel(),
            np.tile(rows, 24).ravel(),
            (3 * len(used), 3 * len(used)),
        )
        stiffness = whole[self._free_rows][:, self._free_rows]
        self._multiply = Multiplier(stiffness)
        self._coarse = TwoLevel(
            stiffness,
            self._multiply,
            self.nodes[self._free],
            self._free_links(cell_nodes),
            grid.size,
        )

    def _free_links(self, cell_nodes: IntArray) -> IntArray:
        """Cell edges between two free nodes, in free-node numbers."""
        number = np.full(len(self.nodes), -1)
        number[self._free] = np.arange(len(self._free))
        links = number[cell_nodes[:, _EDGES].reshape(-1, 2)]
        return links[(links >= 0).all(axis=1)]

    def touches(self, points: FloatArray) -> BoolArray:
        """Which points lie on this part, not on a loose piece that was left out."""
        return self._near.nearest(points)[0] < _ON_PART_CELLS * self.cell

    def spread(self, points: FloatArray, forces: FloatArray) -> FloatArray:
        """Nodal forces for ``forces`` (N) acting at ``points`` on the surface."""
        distance, node = self._near.nearest(points, _SPREAD_NODES)
        weight = self._node_fill[node] ** 2 / (distance + 0.3 * self.cell)
        weight /= weight.sum(axis=1, keepdims=True)
        nodal = np.zeros((len(self.nodes), 3))
        np.add.at(nodal, node.ravel(), (weight[:, :, None] * forces[:, None]).reshape(-1, 3))
        return nodal

    def solve(self, loads: FloatArray) -> FloatArray:
        """Displacements (mm) for ``(nodes, 3, cases)`` nodal forces, all cases at once.

        Raises:
            SolverError: the solution didn't settle; the part is likely in loose pieces.
        """
        cases = loads.shape[2]
        right = loads.reshape(-1, cases)[self._free_rows]
        size = np.linalg.norm(right, axis=0) + 1e-30
        answer = np.zeros_like(right)
        residual = right.copy()
        direction = np.zeros_like(right)
        previous = np.ones(cases)
        for step in range(MAX_STEPS):
            if float((np.linalg.norm(residual, axis=0) / size).max()) <= self._tolerance:
                break
            better = self._coarse.apply(residual)
            product = (residual * better).sum(axis=0)
            gain = product / np.maximum(previous, 1e-300) if step else np.zeros(cases)
            direction = better + direction * gain
            previous = product
            pushed = self._multiply @ direction
            length = product / np.maximum((direction * pushed).sum(axis=0), 1e-300)
            answer += length * direction
            residual -= length * pushed
        else:
            raise SolverError("the elastic solution did not settle; is the part in one piece?")
        moved = np.zeros((3 * len(self.nodes), cases))
        moved[self._free_rows] = answer
        return moved.reshape(-1, 3, cases)

    def displacement_at(self, moved: FloatArray, points: FloatArray) -> FloatArray:
        """Displacement of the node nearest to each point."""
        return moved[self._near.nearest(points)[1]]

    def stress(self, moved: FloatArray, points: FloatArray) -> FloatArray:
        """Stress (xx, yy, zz, xy, yz, zx; MPa) at each point, as ``(points, 6, cases)``."""
        chunks = [
            self._fit(moved, points[start : start + _FIT_CHUNK])
            for start in range(0, len(points), _FIT_CHUNK)
        ]
        return np.concatenate(chunks) if chunks else np.zeros((0, 6, moved.shape[2]))

    def _fit(self, moved: FloatArray, points: FloatArray) -> FloatArray:
        """Least-squares quadratic fit of the displacements around each point."""
        radius = max(FIT_RADIUS_MM, 2.1 * self.cell)
        count = min(_FIT_NODES, len(self.nodes))
        distance, node = self._near.nearest(points, count, radius)
        found = np.isfinite(distance)
        node = np.where(found, node, 0)
        closeness = (1 - (np.where(found, distance, radius) / radius) ** 2) ** 2
        weight = closeness * np.minimum(self._node_fill[node] / _FULL_NODE, 1) ** 2
        offset = (self.nodes[node] - points[:, None]) / self.cell
        terms = np.concatenate(
            [np.ones((*node.shape, 1)), offset, offset**2, offset * np.roll(offset, -1, axis=2)],
            axis=2,
        )
        normal = np.einsum("pk,pki,pkj->pij", weight, terms, terms)
        total = np.maximum(normal[:, 0, 0], 1e-9)[:, None]
        linear, curved = np.arange(4), np.arange(4, 10)
        normal[:, linear, linear] += 1e-6 * total
        normal[:, curved, curved] += 3e-3 * total
        slopes = np.einsum("pij,pkj,pk->pik", np.linalg.inv(normal)[:, 1:4], terms, weight)
        h = np.einsum("pik,pkcl->picl", slopes / self.cell, moved[node])
        strain = np.stack(
            [
                h[:, 0, 0],
                h[:, 1, 1],
                h[:, 2, 2],
                h[:, 0, 1] + h[:, 1, 0],
                h[:, 1, 2] + h[:, 2, 1],
                h[:, 2, 0] + h[:, 0, 2],
            ],
            axis=1,
        )
        strain[(weight > _FIT_MIN_WEIGHT).sum(axis=1) < _FIT_MIN_NODES] = (
            0  # too little material to read
        )
        return np.einsum("ij,pjl->pil", elasticity(), strain)
