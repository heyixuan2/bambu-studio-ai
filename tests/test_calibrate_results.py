"""Measuring how hard supports stick, and keeping track of real prints."""

import json
from types import SimpleNamespace

import numpy as np
import pytest

import calibrate
import results
import risk
from bambu_studio_ai.strength import calibration
from bambu_studio_ai.strength.analysis import ASSUMED_BOND
from sliced_file import bracket, support_gcode, write_sliced

LIMITS = [0.13, 0.43, 0.82, 1.3]


def test_the_test_piece_is_one_closed_part():
    piece = calibration.make_test_piece()
    assert piece.is_volume and piece.body_count == 1
    assert piece.extents == pytest.approx([28, 76, 22])


def removal(x, y, limit):
    return SimpleNamespace(pulled_mpa=limit, contact=SimpleNamespace(centre=np.array([x, y, 12.0])))


def test_supports_are_matched_to_their_blades():
    y = [100 + calibration._blade_y(n) for n in (3, 1, 4, 2)]
    found = [removal(71, y[0], 0.8), removal(70, y[1], 0.1), removal(72, y[2], 1.3),
             removal(70, y[3], 0.4), removal(55, y[1], 0.01)]
    assert calibration.blade_limits(found, front=50.0, left=100.0) == [0.1, 0.4, 0.8, 1.3]
    with pytest.raises(ValueError, match="blade 1"):
        calibration.blade_limits(found[:1], front=50.0, left=100.0)


@pytest.mark.parametrize(("broken", "low", "high"), [
    ({1, 2}, 0.43, 0.82),       # between the last that broke and the first that held
    (set(), 0.065, 0.13),       # weaker than the thinnest blade
    ({1, 2, 3, 4}, 1.3, 2.6),   # stronger than the thickest
    ({2}, 0.13, 0.43),          # contradictory: the range covers both
])
def test_what_broke_brackets_the_bond(broken, low, high):
    bond = calibration.bond_from(LIMITS, broken)
    assert bond.calibrated
    assert bond.low_mpa == pytest.approx(low / 1.25)
    assert bond.high_mpa == pytest.approx(high * 1.25)


def test_a_measurement_replaces_the_assumption_for_that_filament(tmp_path, capsys):
    sliced = write_sliced(tmp_path / "a.3mf", bracket(4.0), support_gcode()) or tmp_path / "a.3mf"
    assert risk.saved_bond(sliced) == ASSUMED_BOND
    assert calibrate.main(["record", "--broke", "1", "--json"]) == 1  # no test piece yet
    name = calibrate.filament_key(json.loads(json.dumps(filament_name(sliced))))
    calibrate.write_private_json(str(calibrate.state_file("support-test.json")), {
        "filament": name, "printer": "A1", "nozzle_mm": 0.4, "breaks_above_mpa": LIMITS})
    capsys.readouterr()
    assert calibrate.main(["record", "--broke", "1", "--json"]) == 0
    saved = json.loads(capsys.readouterr().out)
    assert saved["filament"] == name and saved["bond_mpa"] == [0.104, 0.5375]
    bond = risk.saved_bond(sliced)
    assert bond.calibrated and bond.low_mpa == 0.104
    assert calibrate.main(["show"]) == 0 and "0.1 to 0.54 MPa" in capsys.readouterr().out


def filament_name(sliced):
    from bambu_studio_ai.strength.analysis import filament_of
    return filament_of(sliced)[0]


def test_the_same_filament_on_another_printer_shares_its_name():
    assert calibrate.filament_key("Bambu PLA Basic @BBL A1") == "Bambu PLA Basic"
    assert calibrate.blades("none") == set() and calibrate.blades("1, 3") == {1, 3}


@pytest.mark.parametrize("text", ["5", "0", "x", "1;2"])
def test_wrong_blade_numbers(text):
    with pytest.raises(SystemExit):
        calibrate.main(["record", "--broke", text])


@pytest.mark.slicer
def test_the_test_piece_can_be_sliced_and_analysed(tmp_path, capsys):
    from bambu_studio_ai.slicing import find_cli
    if find_cli() is None:
        pytest.skip("Bambu Studio is not installed")
    assert calibrate.main(["make", "--printer", "A1", "-o", str(tmp_path), "--json"]) == 0
    limits = json.loads(capsys.readouterr().out)["breaks_above_mpa"]
    assert limits == sorted(limits) and limits[0] < 0.25 and limits[3] > 0.8


# ─── results.py ─────────────────────────────────────────────────────

def test_results_are_kept_and_compared_with_the_prediction(tmp_path, capsys):
    ready = tmp_path / "cat_sliced.gcode.3mf"
    results.remember_prediction(ready, {"printer": "A1", "material": "Bambu PLA Basic",
                                        "verdict": "ok", "supports": "tree"})
    assert results.main(["add", str(ready), "--printed", "yes", "--supports", "easy", "--json"]) == 0
    entry = json.loads(capsys.readouterr().out)
    assert entry["printer"] == "A1" and entry["predicted"] == "ok" and entry["printed"] is True
    results.main(["add", str(ready), "--printed", "yes", "--supports", "broke", "--broke", "the tail"])
    results.main(["add", "other.3mf", "--printed", "no", "--supports", "none", "--printer", "P1S"])
    capsys.readouterr()
    assert results.main(["show", "--json"]) == 0
    shown = json.loads(capsys.readouterr().out)
    assert (shown["total"], shown["worked"], shown["wrong_predictions"]) == (3, 1, 1)
    results.main(["show"])
    text = capsys.readouterr().out
    assert "1 of 3 prints" in text and "the tail" in text and "calibrate.py" in text


def test_a_damaged_results_file_is_not_overwritten(capsys):
    path = results._file("prints.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("[{", encoding="utf-8")
    assert results.main(["add", "a.3mf", "--printed", "yes", "--supports", "none"]) == 1
    assert path.read_text(encoding="utf-8") == "[{" and "damaged" in capsys.readouterr().err
    assert results._read("missing.json", []) == []


def test_old_predictions_are_forgotten(monkeypatch):
    monkeypatch.setattr(results, "KEPT_PREDICTIONS", 2)
    for name in "abc":
        results.remember_prediction(name, {"verdict": "ok"})
    assert [path[-1] for path in results._read("predictions.json", {})] == ["b", "c"]
