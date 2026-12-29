"""Stiffness of cubic cells of isotropic elastic material, solid or partly so.

An 8-node brick with incompatible bending modes (Taylor and Wilson), so a wall only one or
two cells thick still bends like a plate instead of locking up.
"""

from __future__ import annotations

import itertools

import numpy as np

from bambu_studio_ai.strength._sparse import BoolArray, FloatArray

#: Young's modulus in MPa. Stresses under a given force don't depend on it, only how far the
#: part moves does, so one value serves every filament.
YOUNG_MPA = 2500.0
POISSON = 0.35

#: The 8 corners of a cell, as 0/1 steps along x, y and z.
CORNERS = np.array(list(itertools.product((0, 1), repeat=3)), dtype=np.int64)
_GAUSS = 3**-0.5
_NODAL = 24
#: Keeps the bending modes solvable in a cell with a sliver of material.
_MODE_FLOOR = 1e-2


def elasticity() -> FloatArray:
    """The 6 x 6 matrix from strain to stress (xx, yy, zz, xy, yz, zx)."""
    matrix = np.zeros((6, 6))
    matrix[:3, :3] = POISSON
    diagonal = np.arange(6)
    matrix[diagonal[:3], diagonal[:3]] = 1 - POISSON
    matrix[diagonal[3:], diagonal[3:]] = (1 - 2 * POISSON) / 2
    return matrix * YOUNG_MPA / ((1 + POISSON) * (1 - 2 * POISSON))


def cell_stiffness(inside: BoolArray) -> FloatArray:
    """The 24 x 24 stiffness of 1 mm cells that are only partly solid.

    Integrating over the solid part of a cell, and not over all of it at a lower density,
    keeps a thin wall as thin as it is: how stiff it is in bending goes with the cube of that.

    Args:
        inside: ``(cells, k**3)``, which of the ``k`` x ``k`` x ``k`` blocks of each cell (x
            slowest, z fastest) are solid. Every cell needs at least one.

    Returns:
        ``(cells, 24, 24)``; a cell of ``h`` mm is ``h`` times as stiff.
    """
    products, strains = _block_integrals(round(inside.shape[1] ** (1 / 3)))
    share = inside.astype(np.float64)
    volume = share.mean(axis=1)[:, None, None]
    full = np.tensordot(share, products, axes=1)
    strain = np.tensordot(share, strains, axes=1)
    # The bending modes must not do any work under a constant stress (the patch test), so
    # their mean strain over the solid part is taken off.
    corner, mode = strain[:, :, :_NODAL], strain[:, :, _NODAL:]
    mean = elasticity() @ mode / volume
    coupling: FloatArray = full[:, :_NODAL, _NODAL:] - corner.transpose(0, 2, 1) @ mean
    inner: FloatArray = full[:, _NODAL:, _NODAL:] - mode.transpose(0, 2, 1) @ mean
    inner += _MODE_FLOOR * YOUNG_MPA * np.eye(inner.shape[1])
    return full[:, :_NODAL, :_NODAL] - coupling @ np.linalg.solve(
        inner, coupling.transpose(0, 2, 1)
    )


def _block_integrals(k: int) -> tuple[FloatArray, FloatArray]:
    """Per block of a cell: the integrals of strain x stress and of strain, over all 33 modes."""
    sides = 2.0 * CORNERS - 1
    material = elasticity()
    products, strains = np.zeros((k**3, 33, 33)), np.zeros((k**3, 6, 33))
    for number, block in enumerate(itertools.product(range(k), repeat=3)):
        for point in itertools.product((-_GAUSS, _GAUSS), repeat=3):
            at = (2 * np.array(block) + 1 + np.array(point)) / k - 1
            t = 1 + sides * at
            gradients = (
                np.stack(
                    [
                        sides[:, 0] * t[:, 1] * t[:, 2],
                        t[:, 0] * sides[:, 1] * t[:, 2],
                        t[:, 0] * t[:, 1] * sides[:, 2],
                    ],
                    axis=1,
                )
                / 4
            )
            strain = np.hstack([_strain(gradients), _strain(np.diag(-4 * at))])
            products[number] += strain.T @ material @ strain / (8 * k**3)
            strains[number] += strain / (8 * k**3)
    return products, strains


def _strain(gradients: FloatArray) -> FloatArray:
    """The 6 x 3n matrix from displacements to strain, given shape-function gradients."""
    matrix = np.zeros((6, 3 * len(gradients)))
    x, y, z = gradients[:, 0], gradients[:, 1], gradients[:, 2]
    matrix[0, 0::3], matrix[1, 1::3], matrix[2, 2::3] = x, y, z
    matrix[3, 0::3], matrix[3, 1::3] = y, x
    matrix[4, 1::3], matrix[4, 2::3] = z, y
    matrix[5, 0::3], matrix[5, 2::3] = z, x
    return matrix
