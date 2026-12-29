"""Reading printed supports from G-code and finding where they touch the part."""

import math

import numpy as np
import pytest

from bambu_studio_ai.strength.contacts import Surface, find_contacts
from bambu_studio_ai.strength.toolpaths import ToolpathError, parse_supports, read_supports
from sliced_file import bracket, support_gcode, write_sliced

HEADER = ["; FEATURE: Support", "; Z_HEIGHT: 1.2", "; LAYER_HEIGHT: 0.2", "; LINE_WIDTH: 0.4"]


def test_only_support_lines_are_read():
    supports = parse_supports(support_gcode().splitlines())
    assert supports.points[:, 0].min() == 110 and supports.points[:, 0].max() == 121
    assert sorted(set(supports.points[:, 2])) == pytest.approx([19.4, 19.6, 19.8])


def test_drawn_lines_hold_as_much_plastic_as_the_printer_pushes_out():
    supports = parse_supports(support_gcode().splitlines())
    assert supports.drawn_mm3 == pytest.approx(supports.extruded_mm3, rel=0.001)


@pytest.mark.parametrize(("code", "sweep"), [("G3", 90), ("G2", 270)])
def test_arcs_are_followed(code, sweep):
    # From (10, 0) to (0, 10) around the origin: a quarter one way, three quarters the other.
    supports = parse_supports([*HEADER, "G1 X10 Y0", f"{code} X0 Y10 I-10 J0 E1"])
    assert np.hypot(*supports.points[:, :2].T) == pytest.approx(10, abs=1e-6)
    assert supports.lengths.sum() == pytest.approx(math.radians(sweep) * 10, rel=0.002)
    assert supports.points[-1, :2].tolist() == [0, 10]


def test_a_full_circle_ends_where_it_starts():
    supports = parse_supports([*HEADER, "G1 X10 Y0", "G3 X10 Y0 I-10 J0 E1"])
    assert supports.lengths.sum() == pytest.approx(2 * math.pi * 10, rel=0.002)


def test_travel_and_retraction_break_a_line():
    supports = parse_supports([*HEADER, "G1 X0 Y0", "G1 X5 Y0 E.1", "G1 E-.8", "G1 X9 Y9",
                               "G1 E.8", "G1 X9 Y5 E.1"])
    assert supports.ends.tolist() == [False, True, False, True]
    assert supports.lengths.tolist() == pytest.approx([5, 0, 4, 0])


def test_no_supports_gives_an_empty_result():
    supports = parse_supports(["; FEATURE: Outer wall", "G1 X5 Y5 E1"])
    assert len(supports.points) == 0 and supports.drawn_mm3 == 0


def test_a_file_that_is_not_sliced_is_refused(tmp_path):
    path = write_sliced(tmp_path / "part.3mf", bracket(2), gcode=None)
    with pytest.raises(ToolpathError, match=r"slice\.py"):
        read_supports(path)


def surface_of(mesh, count=200_000):
    points, faces = mesh.sample(count, return_index=True)
    return Surface(points, mesh.face_normals[faces])


def test_the_support_touches_the_underside_of_the_shelf():
    supports = parse_supports(support_gcode().splitlines())
    contacts = find_contacts(supports, surface_of(bracket(2)), base=0)
    assert len(contacts) == 1
    contact = contacts[0]
    assert contact.holds_up
    assert contact.area == pytest.approx(11 * 16 * 0.42, rel=0.05)
    assert contact.centre == pytest.approx([115.5, 99.75, 20], abs=0.3)
    assert np.allclose(contact.normals, [0, 0, -1])


def test_support_away_from_the_part_is_not_a_contact():
    supports = parse_supports(support_gcode(top=18.5).splitlines())
    assert find_contacts(supports, surface_of(bracket(2)), base=0) == []
