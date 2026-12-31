"""Choosing orientation and supports, and the command that does it all."""

import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import trimesh

import prepare
from bambu_studio_ai.prepare import trials as trials_module
from bambu_studio_ai.prepare.choose import MAX_ANALYSED, choose
from bambu_studio_ai.prepare.poses import propose_poses
from bambu_studio_ai.prepare.trials import Trial, slice_trials
from bambu_studio_ai.strength.analysis import add_pushes, analyse
from bambu_studio_ai.slicing import Estimate, FilamentUse, SliceError, SliceJob, SliceResult
from sliced_file import bracket, support_gcode, write_sliced

ROOM = (256.0, 256.0, 256.0)


def upright_plate():
    plate = trimesh.creation.box((60, 4, 40))
    shelf = trimesh.creation.box((60, 30, 4))
    shelf.apply_translation((0, 17, 18))
    return trimesh.boolean.union([plate, shelf], engine="manifold")


def test_the_modelled_orientation_comes_first_and_all_stand_on_the_plate():
    poses = propose_poses(upright_plate(), ROOM, 3)
    assert poses[0].as_modelled and poses[0].name == "as modelled"
    assert len(poses) == 3 and len({pose.name for pose in poses}) == 3
    for pose in poses:
        assert pose.mesh.bounds[0][2] == pytest.approx(0)
        assert pose.mesh.volume == pytest.approx(poses[0].mesh.volume)


def test_an_orientation_without_overhangs_is_proposed():
    poses = propose_poses(upright_plate(), ROOM, 2)
    assert poses[0].overhang_mm3 > 10_000
    assert poses[1].overhang_mm3 == pytest.approx(0, abs=1)


def test_a_part_that_only_fits_turned_is_turned():
    (pose,) = propose_poses(trimesh.creation.box((50, 200, 10)), (210.0, 60.0, 60.0), 1)
    assert pose.mesh.extents == pytest.approx([200, 50, 10])
    assert propose_poses(trimesh.creation.box((50, 300, 10)), (210.0, 60.0, 60.0), 6) == []


def trial(support_g=1.0, time=600.0, modelled=True, supports="tree"):
    return Trial(pose=SimpleNamespace(name="x", as_modelled=modelled), supports=supports,
                 sliced=Path("a"), print_ready=Path("b"), support_g=support_g,
                 estimate=Estimate(time, (FilamentUse(1, "", 9.0),), 1, "gcode"))


def report(verdict, weakest):
    return SimpleNamespace(verdict=verdict, removals=[SimpleNamespace(pulled_mpa=weakest)])


def test_the_first_safe_option_wins_and_the_rest_is_not_calculated():
    light, medium, heavy = trial(1), trial(3), trial(9)
    results = {1: report("breaks", 0.01), 3: report("ok", 5), 9: report("ok", 9)}
    best, judged = choose([heavy, light, medium], lambda t: results[t.support_g])
    assert best.trial is medium
    assert [option.verdict for option in judged] == ["breaks", "ok", None]


def test_the_modelled_orientation_wins_unless_another_saves_support():
    ours, other = trial(1.1), trial(1.0, time=300, modelled=False)
    assert choose([other, ours], lambda t: report("ok", 5))[0].trial is ours
    better = trial(0.2, modelled=False)
    assert choose([ours, better], lambda t: report("ok", 5))[0].trial is better


def test_without_a_safe_option_the_least_dangerous_one_is_reported():
    results = {1: report("breaks", 0.01), 2: report("risky", 0.3), 3: report("risky", 0.6)}
    best, _ = choose([trial(1), trial(2), trial(3)], lambda t: results[t.support_g])
    assert best.trial.support_g == 3 and best.weakest_mpa == 0.6


def test_no_supports_needs_no_calculation_and_calculations_are_limited():
    best, _ = choose([trial(0, supports="none")], lambda t: pytest.fail("calculated"))
    assert best.verdict == "no supports"
    calls = []
    choose([trial(n) for n in range(1, 12)], lambda t: calls.append(t) or report("breaks", 0.01))
    assert len(calls) == MAX_ANALYSED


@pytest.fixture
def fake_slicer(monkeypatch):
    """Stands in for Bambu Studio: a shelf of the given thickness with supports under it."""
    seen = []

    def install(shelf=4.0, gcode=None, error=None):
        def run_slice(cli, job):
            seen.append(job)
            if error:
                raise SliceError(error)
            write_sliced(job.output, bracket(shelf), support_gcode() if gcode is None else gcode)
            job.print_ready.write_bytes(b"ready")
            return SliceResult(job.output, Estimate(600, (FilamentUse(1, "GFA00", 9.0),), 1, "gcode"),
                               "", 1.0, job.print_ready)
        monkeypatch.setattr(trials_module, "run_slice", run_slice)
        # Coarse cells and few presses: these tests are about the decisions, not the numbers.
        monkeypatch.setattr("bambu_studio_ai.strength.analysis._cell_size", lambda volume: 1.0)
        monkeypatch.setattr("bambu_studio_ai.strength.analysis.add_pushes",
                            lambda report, path: add_pushes(report, path, presses=8))
        monkeypatch.setattr("bambu_studio_ai.strength.analysis.analyse",
                            lambda path, bond, presses=8: analyse(path, bond, presses))
        monkeypatch.setattr(prepare.slicing_cli, "load_library", lambda as_json: (["cli"], object(), 0))
        monkeypatch.setattr(prepare, "slice_template", lambda args, card, printer, library: SliceJob(
            model=args.model, output=args.model, machine={}, process={},
            filament={"filament_density": ["1.24"]}, settings=dict(
                pair.split("=") for pair in args.settings)))
        return seen
    return install


def run(tmp_path, capsys, *extra, mesh=None):
    model = tmp_path / "part.stl"
    (mesh or bracket_solid(4.0)).export(model)
    code = prepare.main([str(model), "--printer", "A1", "--json", "--orientations", "1", *extra])
    return code, json.loads(capsys.readouterr().out)


def bracket_solid(shelf):
    mesh = bracket(shelf)
    return trimesh.boolean.union(mesh.split(), engine="manifold")


def test_a_good_part_gives_both_files_and_the_page(tmp_path, capsys, fake_slicer, monkeypatch):
    seen = fake_slicer(shelf=8.0)
    monkeypatch.setattr("bambu_studio_ai.strength.analysis.ASSUMED_BOND",
                        replace(prepare_bond(), low_mpa=0.001, high_mpa=0.01))
    code, result = run(tmp_path, capsys, mesh=bracket_solid(8.0))
    assert code == 0 and result["ready"] is True
    assert (tmp_path / "part_sliced.gcode.3mf").read_bytes() == b"ready"
    assert (tmp_path / "part_sliced.3mf").is_file() and (tmp_path / "part_risk.html").is_file()
    assert result["preview_file"] == str((tmp_path / "part_risk.html").resolve())
    page = Path(result["preview_file"]).read_text(encoding="utf-8")
    assert "单件打印预览" in page and str(tmp_path) not in page
    assert result["chosen"]["verdict"] == "ok" and result["chosen"]["support_g"] > 0
    assert [job.settings["support_type"] for job in seen] == ["tree(auto)", "normal(auto)"]
    # One orientation, as modelled: Bambu Studio gets the user's own file, not a copy.
    assert {job.model.name for job in seen} == {"part.stl"}


def prepare_bond():
    from bambu_studio_ai.strength.analysis import BondRange
    return BondRange(0.1, 1.0, calibrated=False)


def test_without_supports_nothing_is_said_about_them(tmp_path, capsys, fake_slicer):
    seen = fake_slicer(gcode="; FEATURE: Outer wall\nG1 X1 E1")
    (bracket_solid(4.0)).export(tmp_path / "part.stl")
    assert prepare.main([str(tmp_path / "part.stl"), "--printer", "A1", "--orientations", "1"]) == 0
    said = capsys.readouterr().out
    assert len(seen) == 2 and said.count("as modelled, no supports needed: ") == 1
    assert "supports come off" not in said and "How hard supports stick" not in said
    assert "from the middle)" in said  # where it is weakest, in words


def test_a_part_that_breaks_gets_no_print_file(tmp_path, capsys, fake_slicer, monkeypatch):
    fake_slicer(shelf=2.0)
    monkeypatch.setattr("bambu_studio_ai.strength.analysis.ASSUMED_BOND",
                        replace(prepare_bond(), low_mpa=5.0, high_mpa=9.0))
    code, result = run(tmp_path, capsys)
    assert code == 1 and result["ready"] is False
    assert "breaks the part" in result["reasons"][0] and "Thicken" in result["advice"]
    assert not list(tmp_path.glob("*.3mf"))
    assert (tmp_path / "part_risk.html").is_file()


def test_the_users_support_choice_is_kept(tmp_path, capsys, fake_slicer):
    seen = fake_slicer(gcode="; FEATURE: Outer wall\nG1 X1 E1")
    code, result = run(tmp_path, capsys, "--set", "enable_support=0")
    assert code == 0 and result["chosen"]["supports"] == "none"
    assert [job.settings["enable_support"] for job in seen] == ["0"]


@pytest.mark.parametrize(("mesh", "card", "reason"), [
    (trimesh.creation.box((300, 300, 300)), None, "doesn't fit"),
    (trimesh.creation.box((30, 30, 0.5)), None, "thinner than two print lines"),
    (trimesh.creation.box((0.03, 0.03, 0.03)), None, "metres"),
    (trimesh.creation.box((30, 30, 30)), {"size_mm": [30, 30, 40]}, "Not as asked for"),
])
def test_models_that_can_not_be_printed(tmp_path, capsys, fake_slicer, mesh, card, reason):
    seen = fake_slicer()
    extra = []
    if card:
        (tmp_path / "card.json").write_text(json.dumps(card), encoding="utf-8")
        extra = ["--card", str(tmp_path / "card.json")]
    code, result = run(tmp_path, capsys, *extra, mesh=mesh)
    assert code == 1 and reason in result["reasons"][0] and not seen


def test_an_open_mesh_is_refused(tmp_path, capsys, fake_slicer):
    fake_slicer()
    mesh = trimesh.creation.box((30, 30, 30))
    mesh.update_faces(np.arange(12) > 1)
    code, result = run(tmp_path, capsys, mesh=mesh)
    assert code == 1 and "closed solid" in result["reasons"][0]


def test_a_failed_slice_is_reported(tmp_path, capsys, fake_slicer):
    fake_slicer(error="the wall is too thin")
    code, result = run(tmp_path, capsys)
    assert code == 1 and "the wall is too thin" in result["reasons"][0]


def test_bad_arguments(tmp_path, capsys):
    assert prepare.main(["missing.stl", "--json"]) == 2
    assert "error" in json.loads(capsys.readouterr().out)


@pytest.mark.slicer
def test_a_real_slice_from_card_to_print_file(tmp_path, capsys):
    from bambu_studio_ai.slicing import find_cli
    if find_cli() is None:
        pytest.skip("Bambu Studio is not installed")
    upright_plate().export(tmp_path / "part.stl")
    card = {"size_mm": [60, 34, 40], "bodies": 1, "printer": "A1"}
    (tmp_path / "card.json").write_text(json.dumps(card), encoding="utf-8")
    code = prepare.main([str(tmp_path / "part.stl"), "--card", str(tmp_path / "card.json"), "--json"])
    result = json.loads(capsys.readouterr().out)
    assert code == 0, result
    # Lying on the shelf or the plate it needs no supports, and that must win.
    assert result["chosen"]["supports"] == "none"
    assert Path(result["print_ready_file"]).stat().st_size > 10_000
    page = Path(result["preview_file"]).read_text(encoding="utf-8")
    plate = json.loads(page.split("const DATA = ")[1].split(";\n")[0])["plate"]
    assert plate["grams"] > 0 and plate["seconds"] > 0
    assert plate["materials"][0]["side"] == "单"


def test_slice_trials_reports_failures_by_name(tmp_path, fake_slicer):
    fake_slicer(error="boom")
    poses = propose_poses(trimesh.creation.box((20, 20, 20)), ROOM, 1)
    job = SliceJob(model=tmp_path / "a.stl", output=tmp_path / "a", machine={}, process={}, filament={})
    done, problems = slice_trials(["cli"], job, poses, tmp_path)
    assert done == [] and problems[0] == "as modelled, tree supports: boom"


def test_two_tilted_orientations_without_supports_are_both_kept(tmp_path, fake_slicer):
    fake_slicer(gcode="; FEATURE: Outer wall\nG1 X1 E1")
    pose = propose_poses(trimesh.creation.box((20, 20, 20)), ROOM, 1)[0]
    poses = [replace(pose, name="tilted onto another side", as_modelled=False) for _ in range(2)]
    job = SliceJob(model=tmp_path / "a.stl", output=tmp_path / "a", machine={}, process={}, filament={})
    done, problems = slice_trials(["cli"], job, poses, tmp_path)
    assert [trial.pose for trial in done] == poses and not problems
    assert done[0].pose is poses[0] and done[1].pose is poses[1]


@pytest.mark.slicer
@pytest.mark.parametrize(("printer", "sides"), [("A1 Mini", {None}), ("H2D", {"left", "right"})])
def test_a_real_part_in_two_colours(tmp_path, capsys, printer, sides):
    import cad
    from bambu_studio_ai.slicing import find_cli
    if find_cli() is None:
        pytest.skip("Bambu Studio is not installed")
    (tmp_path / "sign.py").write_text("""
import manifold3d as m3d
cube = m3d.Manifold.cube
ink = cube([10, 10, 0.6]).translate([5, 5, 3.4]) + cube([10, 10, 0.6]).translate([25, 5, 3.4])
result = {"sign": cube([40, 20, 4]) - ink, "ink": ink}
colors = {"sign": "navy", "ink": "white"}
""", encoding="utf-8")
    assert cad.main([str(tmp_path / "sign.py")]) == 0
    capsys.readouterr()
    code = prepare.main([str(tmp_path / "sign.3mf"), "--printer", printer, "--json"])
    result = json.loads(capsys.readouterr().out)
    assert code == 0, result
    filaments = result["chosen"]["filaments"]
    assert [f["color"] for f in filaments] == ["#000080", "#FFFFFF"]
    assert all(f["grams"] > 0 for f in filaments) and {f["nozzle"] for f in filaments} == sides
