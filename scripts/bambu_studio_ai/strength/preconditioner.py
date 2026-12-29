"""A two-level preconditioner that keeps the elastic solve fast on thin parts.

Plain conjugate gradients needs thousands of steps on slender shapes, because bending of the
whole part spreads one cell per step. This adds a coarse level: nodes are grouped into small
blocks, each block may move and turn as a rigid body, and that much smaller problem is
solved exactly (smoothed aggregation).
"""

from __future__ import annotations

import numpy as np

from bambu_studio_ai.strength._sparse import (
    Factorized,
    FloatArray,
    IntArray,
    Multiplier,
    SparseMatrix,
    component_labels,
    matrix,
    scale_rows,
)

_BLOCK_CELLS = 3
_POWER_STEPS = 12
_RIGID_MODES = 6
_MIN_MODE = 1e-6


class TwoLevel:
    """Approximate inverse of a stiffness matrix."""

    def __init__(
        self,
        stiffness: SparseMatrix,
        multiply: Multiplier,
        positions: FloatArray,
        links: IntArray,
        cell: float,
    ) -> None:
        """Prepare the coarse level.

        Args:
            stiffness: the matrix for the free nodes, three rows per node.
            multiply: the same matrix, ready for fast products.
            positions: ``(n, 3)`` positions of the free nodes, in mm.
            links: pairs of free nodes joined by a cell edge.
            cell: cell size in mm.
        """
        self._multiply = multiply
        self._inverse_diagonal: FloatArray = 1 / np.asarray(stiffness.diagonal(), dtype=np.float64)
        self._damping = 4 / 3 / self._largest_eigenvalue()
        blocks = _blocks(positions, links, cell)
        rigid = _rigid_bodies(positions, blocks, cell)
        smoothing = scale_rows(self._damping * self._inverse_diagonal, stiffness @ rigid)
        up = (rigid - smoothing).tocsr()
        down = up.T.tocsr()
        self._up, self._down = Multiplier(up), Multiplier(down)
        self._coarse = Factorized(down @ stiffness @ up)

    def apply(self, residual: FloatArray) -> FloatArray:
        """A correction for each column of ``residual``."""
        weight = self._damping * self._inverse_diagonal[:, None]
        step = weight * residual
        step += weight * (residual - self._multiply @ step)
        rest = self._down @ (residual - self._multiply @ step)
        step += self._up @ self._coarse.solve(rest)
        step += weight * (residual - self._multiply @ step)
        step += weight * (residual - self._multiply @ step)
        return step

    def _largest_eigenvalue(self) -> float:
        vector = np.random.default_rng(0).random(len(self._inverse_diagonal))
        size = 1.0
        for _ in range(_POWER_STEPS):
            vector = self._inverse_diagonal * (self._multiply @ vector)
            size = float(np.linalg.norm(vector))
            vector /= size
        return size * 1.05


def _blocks(positions: FloatArray, links: IntArray, cell: float) -> IntArray:
    """Group nodes into blocks of a few cells; a block never bridges a gap in the part."""
    place = np.floor(positions / (_BLOCK_CELLS * cell) + 0.01).astype(np.int64)
    place -= place.min(axis=0)
    size = place.max(axis=0) + 1
    key: IntArray = (place[:, 0] * size[1] + place[:, 1]) * size[2] + place[:, 2]
    return component_labels(len(positions), links[key[links[:, 0]] == key[links[:, 1]]])


def _rigid_bodies(positions: FloatArray, blocks: IntArray, cell: float) -> SparseMatrix:
    """Columns that move or turn one block as a rigid body, orthonormal within each block."""
    nodes, count = len(positions), int(blocks.max()) + 1
    members = np.bincount(blocks, minlength=count)
    sums = np.stack([np.bincount(blocks, positions[:, i], count) for i in range(3)], axis=1)
    x, y, z = ((positions - (sums / members[:, None])[blocks]) / cell).T
    modes = np.zeros((nodes, 3, _RIGID_MODES))
    modes[:, [0, 1, 2], [0, 1, 2]] = 1
    modes[:, 0, 4], modes[:, 0, 5] = z, -y
    modes[:, 1, 3], modes[:, 1, 5] = -z, x
    modes[:, 2, 3], modes[:, 2, 4] = y, -x
    gram = np.zeros((count, _RIGID_MODES, _RIGID_MODES))
    np.add.at(gram, blocks, np.einsum("nki,nkj->nij", modes, modes))
    values, vectors = np.linalg.eigh(gram)
    # A block of one node, or of nodes in a line, can't turn every way: drop those modes.
    useful = values > _MIN_MODE * values[:, -1:]
    shrink = np.where(useful, 1 / np.sqrt(np.where(useful, values, 1)), 0)
    columns = np.einsum("nki,nij->nkj", modes, (vectors * shrink[:, None])[blocks])
    row = np.repeat(np.arange(3 * nodes), _RIGID_MODES)
    column = (np.repeat(blocks, 3)[:, None] * _RIGID_MODES + np.arange(_RIGID_MODES)).ravel()
    rigid = matrix(columns.ravel(), row, column, (3 * nodes, _RIGID_MODES * count))
    return rigid[:, np.flatnonzero(useful.ravel())]
