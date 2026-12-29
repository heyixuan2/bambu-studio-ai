"""Letters as solids (bambu_studio_ai.cad.lettering)."""

import numpy as np
import pytest
import trimesh

from bambu_studio_ai.cad.lettering import LetteringError, text

pytest.importorskip("fontTools")


def mesh_of(solid):
    mesh = solid.to_mesh()
    return trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts))


@pytest.mark.parametrize(("letter", "holes"), [("0", 1), ("A", 1), ("8", 2), ("B", 2), ("1", 0), ("i", 0)])
def test_letters_have_their_holes(letter, holes):
    mesh = mesh_of(text(letter, 8, 0.6))
    assert mesh.is_watertight
    # A flat ring has Euler number 0, a disc 2: one less pair for each hole.
    assert sum(1 - piece.euler_number // 2 for piece in mesh.split()) == holes


def test_size_is_the_height_of_a_capital_and_depth_the_thickness():
    low_x, low_y, low_z, high_x, high_y, high_z = text("H", 10, 0.8).bounding_box()
    assert (low_y, high_y, low_z, high_z) == pytest.approx((-5, 5, 0, 0.8), abs=1e-3)
    assert low_x == pytest.approx(-high_x, abs=0.2)


def test_alignment_moves_the_line_and_not_its_shape():
    left, middle, right = (text("JAN 27", 8, 1, align=align) for align in ("left", "center", "right"))
    assert left.bounding_box()[0] >= 0 and right.bounding_box()[3] <= 0
    assert left.volume() == pytest.approx(middle.volume()) == pytest.approx(right.volume())


def test_spaces_take_room():
    assert text("A A", 8, 1).bounding_box()[3] > text("AA", 8, 1).bounding_box()[3] + 0.5


@pytest.mark.parametrize(("words", "options", "expected"), [
    ("中", {}, "no 中"), ("  ", {}, "nothing to draw"), ("A", {"font": "No Such Font 123"}, "no font called")])
def test_what_can_not_be_drawn_is_explained(words, options, expected):
    with pytest.raises(LetteringError, match=expected):
        text(words, 8, 1, **options)


def test_a_file_that_is_no_font(tmp_path):
    (tmp_path / "x.ttf").write_text("nonsense")
    with pytest.raises(LetteringError, match="can't be read as a font"):
        text("A", 8, 1, font=tmp_path / "x.ttf")
