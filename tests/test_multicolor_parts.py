"""One object in several colours: from modelling code to the file Bambu Studio gets."""

import json
import re
import zipfile

import pytest

import cad
from bambu_studio_ai.mesh import load_mesh
from bambu_studio_ai.mesh.threemf import read_parts
from bambu_studio_ai.slicing.multicolor import (
    MARKER,
    project_colours,
    tower_position,
    write_without_settings,
)
from bambu_studio_ai.slicing.nozzles import record_nozzles

SIGN = """
import manifold3d as m3d
cube = m3d.Manifold.cube
ink = m3d.Manifold.batch_boolean([cube([6, 10, 1]).translate([x, 5, 3]) for x in (5, 15, 25)], m3d.OpType.Add)
result = {"sign": cube([40, 20, 4]) - ink, "ink": ink}
"""
COLORS = 'colors = {"sign": "#1B2A41", "ink": "white"}'


def run(tmp_path, capsys, code, *extra):
    script = tmp_path / "sign.py"
    script.write_text(code, encoding="utf-8")
    exit_code = cad.main([str(script), "--json", *extra])
    captured = capsys.readouterr()
    return exit_code, json.loads(captured.out), captured.err


@pytest.fixture
def project(tmp_path, capsys):
    code, result, _ = run(tmp_path, capsys, SIGN + COLORS)
    assert code == 0
    return tmp_path / "sign.3mf", result


def test_coloured_pieces_become_one_object_with_a_filament_each(project):
    path, result = project
    (part,) = result["parts"]
    assert part["file"] == str(path) and part["size_mm"] == [40, 20, 4] and part["bodies"] == 1
    assert [(f["slot"], f["color"], f["parts"]) for f in part["filaments"]] == [
        (1, "#1B2A41", ["sign"]), (2, "#FFFFFF", ["ink"])]
    with zipfile.ZipFile(path) as archive:
        settings = archive.read("Metadata/model_settings.config").decode()
        assert MARKER in archive.namelist()
    assert len(re.findall("<object ", settings)) == 1
    assert re.findall(r'<part.*?key="name" value="(\w+)".*?key="extruder" value="(\d)"', settings, re.S) == [
        ("sign", "1"), ("ink", "2")]


def test_the_object_is_judged_as_a_whole(project):
    """Three loose inlays are neither three pieces nor thin: they are part of the sign."""
    path, _ = project
    parts = read_parts(path)
    assert [part.body_count for part in parts] == [1, 3]
    whole = load_mesh(path).mesh
    assert whole.is_watertight and whole.body_count == 1
    assert whole.volume == pytest.approx(sum(part.volume for part in parts)) == pytest.approx(40 * 20 * 4)


def test_the_same_colour_twice_is_one_filament(tmp_path, capsys):
    _, result, _ = run(tmp_path, capsys, SIGN + 'colors = {"sign": "white", "ink": "#ffffff"}')
    assert [f["parts"] for f in result["parts"][0]["filaments"]] == [["sign", "ink"]]


def test_pieces_that_fill_the_same_space_are_reported(tmp_path, capsys):
    code, result, err = run(tmp_path, capsys, SIGN.replace(" - ink", "") + COLORS)
    assert code == 0 and result["parts"][0]["overlap_mm3"] == pytest.approx(180, abs=1)
    assert "overlap" in err or "same space" in err


@pytest.mark.parametrize(("colors", "expected"), [
    ('colors = {"sign": "white"}', "'ink': '#RRGGBB'"),
    ('colors = {"sign": "white", "ink": "whitish"}', "whitish"),
    ('colors = "white"', "one color for every piece")])
def test_unusable_colours_say_why(tmp_path, capsys, colors, expected):
    code, result, _ = run(tmp_path, capsys, SIGN + colors)
    assert code == 1 and expected in result["error"]["message"]


def test_a_coloured_part_can_only_be_a_project(tmp_path, capsys):
    code, result, _ = run(tmp_path, capsys, SIGN + COLORS, "-o", str(tmp_path / "sign.stl"))
    assert code == 2 and ".3mf" in result["error"]["message"]


def test_the_slicer_gets_the_colours_but_not_the_settings(project, tmp_path):
    path, _ = project
    assert project_colours(path) == ("#1B2A41", "#FFFFFF")
    plain = tmp_path / "plain.3mf"
    write_without_settings(path, plain)
    with zipfile.ZipFile(plain) as archive:
        names = archive.namelist()
        root = archive.read("3D/3dmodel.model")
        assert b'value="2"' in archive.read("Metadata/model_settings.config")
    assert MARKER not in names and "Metadata/project_settings.config" not in names
    assert b"BambuStudio-" not in root
    assert project_colours(plain) == ()  # as after saving it in the app: its settings count


def test_files_without_our_marker_have_no_colours(tmp_path):
    (tmp_path / "x.3mf").write_text("not a zip")
    assert project_colours(tmp_path / "x.3mf") == project_colours(tmp_path / "x.stl") == ()


def test_the_prime_tower_stands_where_every_nozzle_reaches():
    bed = ["0x0", "350x0", "350x320", "0x320"]
    assert tower_position({"printable_area": bed}) == {"wipe_tower_x": ["15"], "wipe_tower_y": ["254"]}
    nozzles = ["0x0,325x0,325x320,0x320", "25x0,350x0,350x320,25x320"]
    assert tower_position({"printable_area": bed, "extruder_printable_area": nozzles})["wipe_tower_x"] == ["40"]
    assert tower_position({}) == {}


SLICE_INFO = """<config><plate>
    <metadata key="index" value="1"/>
    <metadata key="filament_maps" value="1"/>
    <filament id="1" type="PLA" group_id="1" nozzle_diameter="0.40"/>
    <filament id="2" type="PLA" group_id="0" nozzle_diameter="0.40"/>
    {nozzles}
  </plate></config>"""
SETTINGS = """<config><plate>
    <metadata key="plater_id" value="1"/>
    <metadata key="filament_map_mode" value="Auto For Flush"/>
  </plate></config>"""
ONE = '<nozzle id="0" extruder_id="1" nozzle_diameter="0.4"/>'
TWO = ONE + '<nozzle id="1" extruder_id="2" nozzle_diameter="0.4"/>'


def write_slice(path, nozzles):
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("Metadata/slice_info.config", SLICE_INFO.format(nozzles=nozzles))
        archive.writestr("Metadata/model_settings.config", SETTINGS)
        archive.writestr("Metadata/project_settings.config", json.dumps({
            "filament_colour": ["#000000", "#FFFFFF"], "filament_map": ["1"],
            "filament_nozzle_map": ["1"], "filament_volume_map": ["0"]}))
        archive.writestr("Metadata/plate_1.gcode", "T1\n")
    return path


def test_the_nozzles_the_app_shows_are_those_in_the_gcode(tmp_path):
    path = write_slice(tmp_path / "s.3mf", TWO)
    assert record_nozzles(path) == {1: "right", 2: "left"}
    with zipfile.ZipFile(path) as archive:
        for name in ("Metadata/slice_info.config", "Metadata/model_settings.config"):
            assert archive.read(name).decode().count('key="filament_maps" value="2 1"') == 1
        assert archive.read("Metadata/plate_1.gcode") == b"T1\n"
        settings = json.loads(archive.read("Metadata/project_settings.config"))
    assert settings["filament_map"] == ["2", "1"] and settings["filament_nozzle_map"] == ["1", "0"]
    assert settings["filament_volume_map"] == ["0", "0"]


def test_with_one_nozzle_only_the_length_of_the_lists_changes(tmp_path):
    path = write_slice(tmp_path / "s.3mf", ONE)
    assert record_nozzles(path) == {}
    with zipfile.ZipFile(path) as archive:
        assert 'key="filament_maps" value="1"' in archive.read("Metadata/slice_info.config").decode()
        assert json.loads(archive.read("Metadata/project_settings.config"))["filament_map"] == ["1", "1"]
    before = path.read_bytes()
    assert record_nozzles(path) == {} and path.read_bytes() == before
