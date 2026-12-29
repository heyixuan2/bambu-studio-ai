"""Slice a real model with the installed Bambu Studio (opt-in: ``pytest -m slicer``).

Needs Bambu Studio 02.05.02 or newer. Skipped when it isn't found.
"""

import json
import subprocess
import zipfile

import pytest

import slice as slice_cli
from bambu_studio_ai.slicing import ProfileLibrary, find_cli, find_profiles_dir
from bambu_studio_ai.slicing.print_ready import write_print_ready

pytestmark = pytest.mark.slicer

_CUBE_FACES = (  # two triangles per face of a unit cube, outward normals
    ((0, 0, -1), [(0, 0, 0), (0, 1, 0), (1, 1, 0)]), ((0, 0, -1), [(0, 0, 0), (1, 1, 0), (1, 0, 0)]),
    ((0, 0, 1), [(0, 0, 1), (1, 0, 1), (1, 1, 1)]), ((0, 0, 1), [(0, 0, 1), (1, 1, 1), (0, 1, 1)]),
    ((0, -1, 0), [(0, 0, 0), (1, 0, 0), (1, 0, 1)]), ((0, -1, 0), [(0, 0, 0), (1, 0, 1), (0, 0, 1)]),
    ((0, 1, 0), [(0, 1, 0), (0, 1, 1), (1, 1, 1)]), ((0, 1, 0), [(0, 1, 0), (1, 1, 1), (1, 1, 0)]),
    ((-1, 0, 0), [(0, 0, 0), (0, 0, 1), (0, 1, 1)]), ((-1, 0, 0), [(0, 0, 0), (0, 1, 1), (0, 1, 0)]),
    ((1, 0, 0), [(1, 0, 0), (1, 1, 0), (1, 1, 1)]), ((1, 0, 0), [(1, 0, 0), (1, 1, 1), (1, 0, 1)]),
)


def write_cube(path, size_mm=20.0):
    lines = ["solid cube"]
    for normal, triangle in _CUBE_FACES:
        lines.append("facet normal {} {} {}".format(*normal))
        lines.append("outer loop")
        lines += ["vertex {} {} {}".format(*(c * size_mm for c in v)) for v in triangle]
        lines += ["endloop", "endfacet"]
    path.write_text("\n".join([*lines, "endsolid cube", ""]), encoding="utf-8")
    return path


@pytest.fixture(scope="module")
def bambu_studio():
    cli = find_cli()
    root = find_profiles_dir(cli=cli)
    if cli is None or root is None:
        pytest.skip("Bambu Studio is not installed")
    return ProfileLibrary(root)


@pytest.mark.parametrize(("printer", "machine"), [
    ("P1S", "Bambu Lab P1S 0.4 nozzle"),
    ("A1", "Bambu Lab A1 0.4 nozzle"),
])
def test_slices_a_20mm_cube(bambu_studio, printer, machine, tmp_path, capsys):
    cube = write_cube(tmp_path / "cube.stl")

    assert slice_cli.main([str(cube), "--printer", printer, "--json"]) == 0
    data = json.loads(capsys.readouterr().out)

    assert data["machine_profile"] == machine
    assert data["print_time_s"] > 0
    assert data["filament_g"] > 0
    with zipfile.ZipFile(data["output_file"]) as project:
        gcode = project.read("Metadata/plate_1.gcode").decode("utf-8")
    # Bambu's own start sequence is in the print, not a generic replacement.
    start = bambu_studio.flatten("machine", machine)["machine_start_gcode"]
    first_line = start.splitlines()[0]
    body = gcode.split("; EXECUTABLE_BLOCK_START", 1)[1]
    assert first_line in body
    assert "G29" in body  # bed levelling


@pytest.mark.parametrize("printer", ["A1", "H2D"])  # one value per setting, one per variant
def test_changed_settings_and_print_ready_file(bambu_studio, printer, tmp_path, capsys):
    cube = write_cube(tmp_path / "cube.stl")
    wanted = {"wall_loops": "4", "sparse_infill_density": "25%", "brim_type": "outer_only",
              "enable_support": "1", "outer_wall_speed": "150"}
    args = [part for name, value in wanted.items() for part in ("--set", f"{name}={value}")]

    assert slice_cli.main([str(cube), "--printer", printer, "--plate", "High Temp Plate",
                           "--print-ready", "--json", *args]) == 0
    data = json.loads(capsys.readouterr().out)

    with zipfile.ZipFile(data["output_file"]) as project, zipfile.ZipFile(data["print_ready_file"]) as ready:
        for archive in (project, ready):
            config = json.loads(archive.read("Metadata/project_settings.config"))
            assert set(config["different_settings_to_system"][0].split(";")) == set(wanted)
            assert config["wall_loops"] == "4"
            assert set(config["outer_wall_speed"]) == {"150"}
            assert config["curr_bed_type"] == "High Temp Plate"
        assert project.read("Metadata/plate_1.gcode") == ready.read("Metadata/plate_1.gcode")
        assert any(name.startswith("3D/Objects/") for name in project.namelist())
        assert not any(name.startswith("3D/Objects/") for name in ready.namelist())


def test_print_ready_file_matches_bambu_studios_own(bambu_studio, tmp_path, capsys):
    """Taking the model out gives what Bambu Studio writes when it leaves the model out.

    Both files here are exports of the same project: one sliced from an STL lacks two
    thumbnail entries that Bambu Studio adds when it slices a project.
    """
    cube = write_cube(tmp_path / "cube.stl")
    assert slice_cli.main([str(cube), "--printer", "A1", "--json"]) == 0
    project = json.loads(capsys.readouterr().out)["output_file"]
    # One word: written as two, Bambu Studio takes the "1" for a model file.
    for folder, extra in (("full", []), ("own", ["--min-save=1"])):
        (tmp_path / folder).mkdir()
        subprocess.run([*find_cli(), "--slice", "0", *extra, "--outputdir", str(tmp_path / folder),
                        "--export-3mf", "out.3mf", project],
                       cwd=tmp_path / folder, capture_output=True, timeout=60, check=True)
    write_print_ready(tmp_path / "full" / "out.3mf", tmp_path / "ready.gcode.3mf")

    with zipfile.ZipFile(tmp_path / "ready.gcode.3mf") as ready, zipfile.ZipFile(tmp_path / "own" / "out.3mf") as own:
        assert set(ready.namelist()) == set(own.namelist())
        for name in ("3D/3dmodel.model", "Metadata/model_settings.config", "Metadata/project_settings.config",
                     "[Content_Types].xml", "_rels/.rels"):
            assert ready.read(name) == own.read(name), name


def test_a_misspelt_setting_is_exit_2(bambu_studio, tmp_path, capsys):
    cube = write_cube(tmp_path / "cube.stl")
    assert slice_cli.main([str(cube), "--printer", "A1", "--set", "wall_loop=4"]) == 2
    assert "Did you mean wall_loops" in capsys.readouterr().err
