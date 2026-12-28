"""Stiffness of one cubic cell of isotropic elastic material.

An 8-node brick with incompatible bending modes (Taylor and Wilson), so a wall only one or
two cells thick still bends like a plate instead of locking up.
"""

from __future__ import annotations

import itertools

import numpy as np

from bambu_studio_ai.strength._sparse import FloatArray

#: Young's modulus in MPa. Stresses under a given force don't depend on it, only how far the
#: part moves does, so one value serves every filament.
YOUNG_MPA = 2500.0
POISSON = 0.35

#: The 8 corners of a cell, as 0/1 steps along x, y and z.
CORNERS = np.array(list(itertools.product((0, 1), repeat=3)), dtype=np.int64)
_GAUSS = 3**-0.5
_NODAL = 24


def elasticity() -> FloatArray:
    """The 6 x 6 matrix from strain to stress (xx, yy, zz, xy, yz, zx)."""
    matrix = np.zeros((6, 6))
    matrix[:3, :3] = POISSON
    diagonal = np.arange(6)
    matrix[diagonal[:3], diagonal[:3]] = 1 - POISSON
    matrix[diagonal[3:], diagonal[3:]] = (1 - 2 * POISSON) / 2
    return matrix * YOUNG_MPA / ((1 + POISSON) * (1 - 2 * POISSON))


def brick_stiffness() -> FloatArray:
    """The 24 x 24 stiffness of a 1 mm cell; a cell of ``h`` mm is ``h`` times as stiff."""
    sides = 2.0 * CORNERS - 1
    material = elasticity()
    full = np.zeros((33, 33))
    for point in itertools.product((-_GAUSS, _GAUSS), repeat=3):
        at = np.array(point)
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
        full += strain.T @ material @ strain / 8
    coupling = full[:_NODAL, _NODAL:]
    inner = np.linalg.solve(full[_NODAL:, _NODAL:], coupling.T)
    return full[:_NODAL, :_NODAL] - coupling @ inner


def _strain(gradients: FloatArray) -> FloatArray:
    """The 6 x 3n matrix from displacements to strain, given shape-function gradients."""
    matrix = np.zeros((6, 3 * len(gradients)))
    x, y, z = gradients[:, 0], gradients[:, 1], gradients[:, 2]
    matrix[0, 0::3], matrix[1, 1::3], matrix[2, 2::3] = x, y, z
    matrix[3, 0::3], matrix[3, 1::3] = y, x
    matrix[4, 1::3], matrix[4, 2::3] = z, y
    matrix[5, 0::3], matrix[5, 2::3] = z, x
    return matrix
