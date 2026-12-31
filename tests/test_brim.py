"""Slender pieces get a brim, and the sliced file is checked for it."""

import json
import zipfile
from types import SimpleNamespace

import pytest
import trimesh

from bambu_studio_ai.prepare import trials
from bambu_studio_ai.prepare.batch import audit
from bambu_studio_ai.prepare.brim import BRIM, brim_settings, footprint, without_brim
from bambu_studio_ai.slicing import SliceError, SliceJob

MACHINE = {"printable_area": ["0x0", "100x0", "100x100", "0x100"], "printable_height": "100"}


def tower(x, height=50.0):
    return trimesh.creation.box([12, 12, height]).apply_translation([x, 50, height / 2])


def ring(x, gap=0.3, sides=4):
    """G-code of one brim line around the 12 mm tower at ``x``."""
    half = 6 + gap
    corners = [(x - half, 50 - half), (x + half, 50 - half), (x + half, 50 + half), (x - half, 50 + half),
               (x - half, 50 - half)]
    return [f"G1 X{corners[0][0]} Y{corners[0][1]} F9000"] + [f"G1 X{a} Y{b} E1" for a, b in corners[1:sides + 1]]


def plate(path, meshes, first_layer, second_layer=()):
    trimesh.util.concatenate(meshes).export(path, file_type="3mf")
    lines = ["; Z_HEIGHT: 0.2", "; FEATURE: Brim", *first_layer, "; Z_HEIGHT: 0.4", "; FEATURE: Brim", *second_layer]
    with zipfile.ZipFile(path, "a") as archive:
        archive.writestr("Metadata/plate_1.gcode", "\n".join(lines))
        archive.writestr("Metadata/plate_1.json", json.dumps({"bbox_all": [10, 40, 90, 60], "bbox_objects": []}))
    return path


def test_one_slender_body_among_flat_ones_asks_for_a_brim():
    flat = trimesh.creation.box([40, 40, 8])
    assert brim_settings(flat) == {}
    assert brim_settings(tower(50, 36)) == {}
    # Together they are wide and low: the size of the whole object says nothing.
    assert brim_settings(flat + tower(50)) == BRIM


def test_only_the_first_layer_and_all_four_sides_count(tmp_path):
    boxes = {str(x): footprint(tower(x)) for x in (20, 40, 60, 80)}
    path = plate(tmp_path / "p.3mf", [tower(x) for x in (20, 40, 60, 80)],
                 [*ring(20), *ring(40, sides=2), *ring(60, gap=4)], ring(80))
    assert without_brim(path, boxes) == ["40", "60", "80"]


def test_a_round_brim_is_followed_along_its_arc(tmp_path):
    path = plate(tmp_path / "p.3mf", [tower(50)], ["G1 X59 Y50 F9000", "G2 X59 Y50 I-9 J0 E3"])
    assert without_brim(path, {"round": (41.5, 41.5, 58.5, 58.5)}) == []


def test_the_plate_report_names_the_tower_that_may_come_loose(tmp_path):
    report = audit(plate(tmp_path / "p.3mf", [tower(20), tower(60)], ring(20)), 2, MACHINE, 0.84, None)
    name, = report["without_brim"]
    loose, = [part for part in report["parts"] if part["name"] == name]
    assert loose["box"][0] == pytest.approx(54) and "no brim" in loose["risks"][-1]


@pytest.mark.parametrize(("own", "expected"), [({}, "outer_only"), ({"brim_type": "no_brim"}, "no_brim")])
def test_the_brim_is_sliced_unless_the_user_decided(tmp_path, monkeypatch, own, expected):
    seen = []

    def run_slice(cli, job):
        seen.append(job.settings)
        raise SliceError("stop here")
    monkeypatch.setattr(trials, "run_slice", run_slice)
    pose = SimpleNamespace(mesh=tower(50), name="as modelled", as_modelled=True)
    model = tmp_path / "tower.stl"
    trials.slice_trials(["cli"], SliceJob(model, model, {}, {}, {}, settings=own), [pose], tmp_path)
    assert {settings["brim_type"] for settings in seen} == {expected}
    assert all(("brim_width" in settings) == (not own) for settings in seen)


def test_a_quarter_without_brims_is_refused(tmp_path):
    import sys
    from pathlib import Path
    sys.path.append(str(Path(__file__).resolve().parent.parent / "examples" / "token-city"))
    quarter = pytest.importorskip("quarter")
    path = plate(tmp_path / "p.3mf", [tower(20), tower(60)], ring(20, gap=-0.3))
    days = {"a": {"plate": 1, "xy_mm": [20, 50]}, "b": {"plate": 1, "xy_mm": [60, 50]}}
    quarter.check_brims(path, {"a": days["a"]}, 1)
    with pytest.raises(ValueError, match="No brim around 1 towers, e.g. b"):
        quarter.check_brims(path, days, 1)
