"""The elastic solver against beam formulas (bambu_studio_ai.strength)."""

import numpy as np
import pytest
import trimesh

from bambu_studio_ai.strength.element import YOUNG_MPA, cell_stiffness
from bambu_studio_ai.strength.grid import solid_grid
from bambu_studio_ai.strength.solver import ElasticPart, SolverError

LENGTH, WIDTH, THICKNESS = 20.0, 8.0, 2.0


def post(tilt_degrees=0.0, thickness=THICKNESS):
    """An upright plate, optionally leaning, whose foot is below z = 0."""
    box = trimesh.creation.box((thickness, WIDTH, LENGTH + 6))
    box.apply_translation((0, 0, LENGTH / 2 - 3))
    box.apply_transform(trimesh.transformations.rotation_matrix(np.radians(tilt_degrees), (0, 1, 0)))
    return box


def test_grid_keeps_the_volume():
    ball = trimesh.creation.icosphere(subdivisions=4, radius=10)
    grid = solid_grid(np.asarray(ball.triangles), 0.8)
    assert grid.fill.sum() * grid.size**3 == pytest.approx(ball.volume, rel=0.02)


def test_grid_drops_loose_pieces():
    big, small = trimesh.creation.box((10, 10, 10)), trimesh.creation.box((2, 2, 2))
    small.apply_translation((20, 0, 0))
    both = trimesh.util.concatenate([big, small])
    grid = solid_grid(np.asarray(both.triangles), 0.5)
    assert grid.fill.sum() * grid.size**3 == pytest.approx(1000, rel=0.03)


def test_a_cell_moved_as_a_rigid_body_costs_nothing():
    stiffness = cell_stiffness(np.ones((1, 64), dtype=bool))[0]
    assert np.allclose(stiffness, stiffness.T)
    for axis in range(3):
        moved = np.zeros(24)
        moved[axis::3] = 1
        assert np.allclose(stiffness @ moved, 0, atol=1e-9)


@pytest.mark.parametrize(("tilt", "thickness", "cell"), [
    (0.0, 2.0, 0.4), (25.0, 2.0, 0.4), (0.0, 1.2, 0.4), (0.0, 1.2, 0.5), (0.0, 1.2, 0.6)])
def test_a_bent_plate_matches_the_beam_formula(tilt, thickness, cell):
    # The formula: stress = force x lever / section modulus, bend = F L^3 / (3 E I). Tilted,
    # the plate's faces are stair steps on the grid, which must not change the answer.
    # A wall of two or three cells must not count as thicker than it is either.
    mesh = post(tilt, thickness)
    turn = trimesh.transformations.rotation_matrix(np.radians(tilt), (0, 1, 0))[:3, :3]
    part = ElasticPart(solid_grid(np.asarray(mesh.triangles), cell), held_below=0.0, tolerance=1e-5)
    across = np.linspace(-WIDTH / 2 + 0.3, WIDTH / 2 - 0.3, 15)
    tip = np.stack([np.zeros(15), across, np.full(15, LENGTH - 0.3)], axis=1) @ turn.T
    push = np.tile(turn @ [1.0 / 15, 0, 0], (15, 1))
    moved = part.solve(part.spread(tip, push)[..., None])

    heights, y = (axis.ravel() for axis in np.meshgrid(np.linspace(5, 13, 30), [-2.0, 0.0, 2.0]))
    # Read where analysis.py reads it: 0.05 mm below the surface.
    surface = np.stack([np.full(90, 0.05 - thickness / 2), y, heights], axis=1) @ turn.T
    stress = part.stress(moved, surface)[..., 0]
    along = turn @ [0, 0, 1]
    tensor = stress[:, [[0, 3, 5], [3, 1, 4], [5, 4, 2]]]
    pull = np.einsum("i,pij,j->p", along, tensor, along)
    inertia = WIDTH * thickness**3 / 12
    ratio = pull / ((LENGTH - 0.3 - heights) * (thickness / 2) / inertia)
    # The grid rounds a wall's thickness to a quarter cell, which shows on a thin one.
    assert ratio.mean() == pytest.approx(1, abs=0.12 if thickness == 2 else 0.2)
    assert ratio.std() < 0.08

    # The base plane cuts a tilted plate at an angle, so only the upright one has a clean length.
    if tilt == 0:
        bend = (part.displacement_at(moved, tip)[..., 0] @ (turn @ [1, 0, 0])).mean()
        assert bend == pytest.approx((LENGTH - 0.3) ** 3 / (3 * YOUNG_MPA * inertia),
                                     rel=0.12 if thickness == 2 else 0.25)


def test_cases_are_solved_independently():
    part = ElasticPart(solid_grid(np.asarray(post().triangles), 0.8), held_below=0.0)
    first = part.spread(np.array([[0, 0, 18.0]]), np.array([[1.0, 0, 0]]))
    second = part.spread(np.array([[0, 0, 10.0]]), np.array([[0, 1.0, 0]]))
    together = part.solve(np.stack([first, second], axis=-1))
    alone = part.solve(second[..., None])
    assert together[..., 1] == pytest.approx(alone[..., 0], abs=2e-4 * abs(alone).max() + 1e-9)


def test_a_part_that_is_not_held_is_refused():
    grid = solid_grid(np.asarray(post().triangles), 0.8)
    with pytest.raises(SolverError, match="not held"):
        ElasticPart(grid, held_below=-100.0)
