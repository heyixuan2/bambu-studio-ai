"""Running agent-written modelling code and saving closed meshes from it."""

import json

import numpy as np
import pytest
import trimesh

import cad
from bambu_studio_ai.cad import _backend
from bambu_studio_ai.color.pipeline import colorize
from common import find_blender

PLATE = """
import manifold3d as m3d
result = m3d.Manifold.cube([40, 20, 5]) - m3d.Manifold.cylinder(5, 2.25, 2.25, 48).translate([10, 10, 0])
"""


def run(tmp_path, capsys, code, *extra, name="part.py"):
    script = tmp_path / name
    script.write_text(code, encoding="utf-8")
    exit_code = cad.main([str(script), "--json", *extra])
    return exit_code, json.loads(capsys.readouterr().out)


def test_a_manifold_part_is_saved_standing_on_the_plate(tmp_path, capsys):
    code, result = run(tmp_path, capsys, PLATE)
    (part,) = result["parts"]
    assert code == 0 and part["size_mm"] == [40, 20, 5] and part["bodies"] == 1
    mesh = trimesh.load(part["file"])
    assert mesh.is_watertight
    assert mesh.bounds.tolist() == [[-20, -10, 0], [20, 10, 5]]


def test_a_trimesh_part_and_a_chosen_name(tmp_path, capsys):
    out = tmp_path / "new" / "ball.3mf"
    code, result = run(tmp_path, capsys, "import trimesh\nresult = trimesh.creation.icosphere(radius=8)",
                       "-o", str(out))
    assert code == 0 and result["parts"][0]["file"] == str(out) and out.is_file()


def test_named_pieces_become_separate_files(tmp_path, capsys):
    code, result = run(tmp_path, capsys, """
import manifold3d as m3d
cube = m3d.Manifold.cube
result = {"box": cube([30, 30, 20]), "the lid/top": cube([30, 30, 2])}
""")
    assert code == 0
    assert [part["file"].rsplit("/")[-1].rsplit("\\")[-1] for part in result["parts"]] == [
        "part_box.stl", "part_the_lid_top.stl"]


def test_the_script_can_import_its_neighbours(tmp_path, capsys):
    (tmp_path / "sizes.py").write_text("WIDTH = 12", encoding="utf-8")
    code, result = run(tmp_path, capsys, """
import sizes, manifold3d as m3d
result = m3d.Manifold.cube([sizes.WIDTH, 5, 5])
""")
    assert code == 0 and result["parts"][0]["size_mm"][0] == 12


def test_loose_pieces_are_counted(tmp_path, capsys):
    code, result = run(tmp_path, capsys, """
import manifold3d as m3d
cube = m3d.Manifold.cube([5, 5, 5])
result = cube + cube.translate([10, 0, 0])
""")
    assert code == 0 and result["parts"][0]["bodies"] == 2


@pytest.mark.parametrize(("script", "expected"), [
    ("x = 1", "variable called `result`"),
    ("result = 'a cube'", "is a str"),
    ("result = 1 / 0", "ZeroDivisionError"),
    ("import sys; sys.exit(0)", "ended before"),
    ("import manifold3d as m\nresult = m.Manifold.cube([1,1,1]) - m.Manifold.cube([2,2,2])", "empty"),
    ("import trimesh\nresult = trimesh.creation.box((9, 9, 9))\nresult.update_faces(range(10))",
     "not a closed solid")])
def test_unusable_scripts_say_why(tmp_path, capsys, script, expected):
    code, result = run(tmp_path, capsys, script)
    assert code == 1 and expected in result["error"]["message"]
    assert not (tmp_path / "part.stl").exists()


def test_a_script_that_hangs_is_stopped(tmp_path, capsys):
    code, result = run(tmp_path, capsys, "import time; time.sleep(60)", "--timeout", "1")
    assert code == 1 and "stopped after 1 s" in result["error"]["message"]


def test_a_missing_package_is_named(tmp_path, capsys):
    code, result = run(tmp_path, capsys, "import not_a_real_package")
    assert code == 3 and "pip install not_a_real_package" in result["error"]["message"]


def test_a_blender_script_without_blender(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(cad, "find_blender", lambda: None)
    code, result = run(tmp_path, capsys, "import bpy")
    assert code == 3 and "Blender" in result["error"]["message"]


@pytest.mark.parametrize("arguments", [["missing.py"], [__file__, "-o", "part.step"]])
def test_arguments_are_checked(arguments, capsys):
    assert cad.main([*arguments, "--json"]) == 2
    assert "error" in json.loads(capsys.readouterr().out)


def test_a_build123d_part_also_gives_a_step_file(tmp_path, capsys):
    pytest.importorskip("build123d")
    code, result = run(tmp_path, capsys, """
from build123d import *
with BuildPart() as made:
    Box(40, 20, 5)
    with Locations((10, 0)):
        Hole(2.25)
result = made
""")
    (part,) = result["parts"]
    assert code == 0 and part["size_mm"] == [40, 20, 5]
    assert "ISO-10303" in open(part["step"], encoding="utf-8").read(100)


@pytest.mark.blender
def test_blender_objects_are_joined_with_modifiers_and_colours(tmp_path, capsys):
    if not find_blender():
        pytest.skip("Blender is not installed")
    code, result = run(tmp_path, capsys, """
import bpy
def paint(name, colour):
    made = bpy.data.materials.new(name)
    made.use_nodes = True
    made.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*colour, 1)
    bpy.context.object.data.materials.append(made)
bpy.ops.mesh.primitive_cube_add(size=20, location=(5, 0, 30))
bpy.context.object.modifiers.new("round", "BEVEL").width = 2
paint("red", (1, 0, 0))
bpy.ops.mesh.primitive_uv_sphere_add(radius=8, location=(5, 0, 43))
paint("blue", (0, 0, 1))
bpy.ops.mesh.primitive_cube_add(size=99)
bpy.context.object.hide_render = True
""")
    (part,) = result["parts"]
    assert code == 0 and part["bodies"] == 1
    assert part["size_mm"] == pytest.approx([20, 20, 31], abs=0.05)
    scene = trimesh.load(part["coloured"])
    colours = {tuple(mesh.visual.material.baseColorFactor[:3]) for mesh in scene.geometry.values()}
    assert colours == {(255, 0, 0), (0, 0, 255)}


def test_coloured_glb_reaches_colorize_upright_in_millimetres_and_in_its_colour(tmp_path):
    # Regression: it was written in millimetres with Z up and with sRGB colours, so colorize
    # saw a part a thousand times too large, lying on its side, and pink instead of red.
    box = trimesh.creation.box((10, 20, 40))
    linear = np.tile(np.array([178, 8, 8]) / 255, (len(box.faces), 1))
    path = tmp_path / "box.glb"
    _backend.coloured_scene([("box", box.vertices, box.faces, linear)]).export(path)
    result = colorize(path)
    assert np.ptp(result.vertices, axis=0) == pytest.approx([10, 20, 40], abs=0.01)
    assert list(result.palette.hex) == ["#DA3232"]
