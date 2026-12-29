"""Typed wrappers for the scipy calls the strength analysis uses.

scipy ships without type information, so under pyright's strict mode its results are
``Unknown``. As in ``mesh/_backend.py``, every such call goes through this module. ``Any``
means a scipy object that only this package's code ever touches.
"""

from __future__ import annotations

import functools
import itertools
import os
from concurrent.futures import ThreadPoolExecutor
from typing import Any, cast

import numpy as np
import scipy.ndimage  # pyright: ignore[reportMissingTypeStubs]
import scipy.sparse  # pyright: ignore[reportMissingTypeStubs]
import scipy.sparse.csgraph  # pyright: ignore[reportMissingTypeStubs]
import scipy.sparse.linalg  # pyright: ignore[reportMissingTypeStubs]
import scipy.spatial  # pyright: ignore[reportMissingTypeStubs]
from numpy.typing import NDArray

FloatArray = NDArray[np.float64]
IntArray = NDArray[np.int64]
BoolArray = NDArray[np.bool_]
SparseMatrix = Any
"""A scipy CSR/CSC matrix."""

_sparse = cast("Any", scipy.sparse)
_graph = cast("Any", scipy.sparse.csgraph)
_linalg = cast("Any", scipy.sparse.linalg)
_spatial = cast("Any", scipy.spatial)
_ndimage = cast("Any", scipy.ndimage)


_THREADS = max(1, min(8, (os.cpu_count() or 2) - 2))


@functools.cache
def _pool() -> ThreadPoolExecutor:
    return ThreadPoolExecutor(_THREADS, thread_name_prefix="strength")


def matrix(
    values: FloatArray, rows: IntArray, columns: IntArray, shape: tuple[int, int]
) -> SparseMatrix:
    """A CSR matrix; repeated entries are added up."""
    return _sparse.coo_matrix((values, (rows, columns)), shape=shape).tocsr()


def scale_rows(factors: FloatArray, sparse: SparseMatrix) -> SparseMatrix:
    """Multiply every row of ``sparse`` by its factor."""
    return (_sparse.diags(factors) @ sparse).tocsr()


class Multiplier:
    """A sparse matrix that multiplies dense arrays on several cores.

    scipy multiplies on one core but lets others run meanwhile, so each core gets a share of
    the rows. The result doesn't depend on the number of cores.
    """

    def __init__(self, sparse: SparseMatrix) -> None:
        """Split ``sparse`` (CSR) into shares of about equal work."""
        entries = np.asarray(sparse.indptr, dtype=np.int64)
        goals: FloatArray = np.linspace(0, float(entries[-1]), _THREADS + 1)
        cuts: IntArray = np.unique(np.searchsorted(entries, goals)).astype(np.int64)
        cuts[-1] = sparse.shape[0]
        self._shares: list[SparseMatrix] = [
            sparse[first:last] for first, last in itertools.pairwise(cuts.tolist())
        ]

    def __matmul__(self, dense: FloatArray) -> FloatArray:
        """Matrix times dense array."""

        def multiply(share: SparseMatrix) -> FloatArray:
            return np.asarray(share @ dense, dtype=np.float64)

        return np.concatenate(list(_pool().map(multiply, self._shares)))


class Factorized:
    """A sparse symmetric matrix, factorized once and solved many times."""

    def __init__(self, sparse: SparseMatrix) -> None:
        """Factorize ``sparse``, nudged off singular by a hair."""
        size = int(sparse.shape[0])
        nudge = float(sparse.diagonal().max()) * 1e-10
        self._factors: Any = _linalg.splu(
            (sparse + _sparse.eye(size) * nudge).tocsc(),
            permc_spec="MMD_AT_PLUS_A",
            options={"SymmetricMode": True},
            diag_pivot_thresh=0.0,
        )

    def solve(self, right: FloatArray) -> FloatArray:
        """The solution for each column of ``right``."""

        def solve(columns: FloatArray) -> FloatArray:
            return np.asarray(self._factors.solve(columns), dtype=np.float64)

        shares = np.array_split(right, min(_THREADS, right.shape[1]), axis=1)
        return np.concatenate(list(_pool().map(solve, shares)), axis=1)


def component_labels(count: int, pairs: IntArray) -> IntArray:
    """Label each of ``count`` nodes with its connected component."""
    links = _sparse.coo_matrix(
        (np.ones(len(pairs), dtype=np.int8), (pairs[:, 0], pairs[:, 1])), shape=(count, count)
    )
    return np.asarray(_graph.connected_components(links, directed=False)[1], dtype=np.int64)


def nearest_source(count: int, pairs: IntArray, lengths: FloatArray, sources: IntArray) -> IntArray:
    """For every node, the source it is linked to by the shortest path; -1 if none."""
    graph = _sparse.coo_matrix((lengths, (pairs[:, 0], pairs[:, 1])), shape=(count, count))
    _, _, found = _graph.dijkstra(
        graph.tocsr(), directed=False, indices=sources, min_only=True, return_predecessors=True
    )
    found = np.asarray(found, dtype=np.int64)
    return np.where(found < 0, -1, found)


def solid_labels(solid: BoolArray) -> IntArray:
    """Label face-connected blocks of ``True`` cells from 1; empty cells are 0."""
    return np.asarray(_ndimage.label(solid)[0], dtype=np.int64)


def box_mean(values: FloatArray, width: int) -> FloatArray:
    """Mean over a cube of ``width`` cells around each cell; outside the grid counts as 0."""
    return np.asarray(_ndimage.uniform_filter(values, width, mode="constant"), dtype=np.float64)


class Neighbours:
    """Nearest-point queries on a fixed set of points."""

    def __init__(self, points: FloatArray) -> None:
        """Index ``points``."""
        self._tree: Any = _spatial.cKDTree(points)

    def nearest(
        self, queries: FloatArray, count: int = 1, limit: float = np.inf
    ) -> tuple[FloatArray, IntArray]:
        """Distances to, and indices of, the ``count`` nearest points (``inf`` beyond limit)."""
        distances, indices = self._tree.query(queries, k=count, distance_upper_bound=limit)
        return np.asarray(distances, dtype=np.float64), np.asarray(indices, dtype=np.int64)

    def pairs(self, radius: float) -> IntArray:
        """All pairs of indexed points closer than ``radius``."""
        found = self._tree.query_pairs(radius, output_type="ndarray")
        return np.asarray(found, dtype=np.int64).reshape(-1, 2)

    def within(self, centre: FloatArray, radius: float) -> IntArray:
        """Indices of the points closer than ``radius`` to ``centre``."""
        return np.asarray(self._tree.query_ball_point(centre, radius), dtype=np.int64)


def row_lengths(vectors: FloatArray) -> FloatArray:
    """Length of each row of an ``(n, k)`` array."""
    return np.sqrt((vectors * vectors).sum(axis=1))


def smallest_eigenpairs(symmetric: FloatArray) -> tuple[FloatArray, FloatArray]:
    """Eigenvalues (ascending) and eigenvectors of a stack of symmetric matrices."""
    values, vectors = np.linalg.eigh(symmetric)
    return np.asarray(values, dtype=np.float64), np.asarray(vectors, dtype=np.float64)
