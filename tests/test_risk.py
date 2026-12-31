"""The risk analysis end to end on a hand-made sliced file, and its command line."""

import json
import re

import numpy as np
import pytest

import risk
from bambu_studio_ai.strength.analysis import BondRange, analyse
from bambu_studio_ai.strength.material import strength_of
from sliced_file import bracket, support_gcode, write_sliced


def sliced(folder, shelf=2.0, **kwargs):
    return write_sliced(folder / "bracket_sliced.3mf", bracket(shelf), support_gcode(), **kwargs)


@pytest.fixture(scope="module")
def report(tmp_path_factory):
    return analyse(sliced(tmp_path_factory.mktemp("risk")), presses=12, cell_mm=0.5)


def test_pulling_a_support_off_a_shelf_matches_the_beam_formula(report):
    # Pulled down over x = 110..121 from a post whose face is at x = 103, PLA across layers
    # isn't stressed much; the shelf bends within its layers: sigma = force x lever / (b h2/6).
    (removal,) = report.removals
    lever = 115.5 - 103
    force = 39 * (10 * 2**2 / 6) / lever
    assert removal.pull_force_n == pytest.approx(force, rel=0.35)
    assert removal.breaks_at[0] == pytest.approx(103, abs=2)


def test_a_thicker_shelf_holds_more(report, tmp_path):
    thick = analyse(sliced(tmp_path, shelf=4.0), presses=0, cell_mm=0.5)
    assert thick.removals[0].pulled_mpa > 2.5 * report.removals[0].pulled_mpa
    assert thick.push_n is None and thick.weakest_push is None


@pytest.mark.parametrize(("low", "high", "verdict"), [
    (1.0, 2.0, "breaks"), (0.01, 1.0, "risky"), (0.001, 0.01, "ok")])
def test_the_verdict_follows_the_bond_range(report, low, high, verdict):
    from dataclasses import replace
    assert replace(report, bond=BondRange(low, high, calibrated=False)).verdict == verdict


def test_the_weakest_push_bends_the_shelf(report):
    newton, at = report.weakest_push
    assert at[0] == pytest.approx(103, abs=3)
    assert 39 * (10 * 4 / 6) / 20 * 0.6 < newton < 39 * (10 * 4 / 6) / 20 * 2


def test_strength_uses_the_data_sheet_and_says_when_it_can_not():
    assert strength_of("Bambu PLA Matte @BBL X1C", "PLA").between_layers_mpa == 25
    stand_in = strength_of("Generic PLA Silk", "PLA")
    assert (stand_in.filament, stand_in.measured) == ("Bambu PLA Matte", False)
    assert not strength_of("", "").measured


def test_squeezing_does_not_break_a_part():
    strength = strength_of("Bambu PLA Basic", "PLA")
    squeezed = np.zeros((1, 6, 1))
    squeezed[0, 2] = -100
    assert strength.utilisation(squeezed)[0, 0] == 0
    assert strength.utilisation(-squeezed)[0, 0] == pytest.approx(100 / 35)


def test_json_and_page(tmp_path, capsys):
    path = sliced(tmp_path)
    assert risk.main([str(path), "--json", "--supports-only", "--cell", "0.8"]) == 0
    out = capsys.readouterr()
    result = json.loads(out.out)
    assert result["verdict"] in ("breaks", "risky")
    assert result["bond_calibrated"] is False and "assumed" in " ".join(result["warnings"])
    page = (tmp_path / "bracket_risk.html").read_text(encoding="utf-8")
    assert result["page"].endswith("bracket_risk.html") and "/*DATA*/" not in page
    assert "➡️ Open this page" in out.err
    data = json.loads(re.search(r"^const DATA = (.*);$", page, re.M).group(1))
    assert data["push"] is None and len(data["parts"]) == result["supports"] == 1
    assert "requestAnimationFrame" not in page and "if (scene) paint();" in page
    # Nothing on the page may load from the network.
    assert not re.search(r"(src|href)=|https?://", page)


def test_a_name_can_not_inject_markup(report, tmp_path):
    from bambu_studio_ai.strength.risk_map import write_risk_map
    write_risk_map(report, "</script><img>", tmp_path / "x.html")
    assert "<img>" not in (tmp_path / "x.html").read_text(encoding="utf-8").replace("<\\/", "")\
        .split("const DATA")[0]
    assert "</script><img>" not in (tmp_path / "x.html").read_text(encoding="utf-8")


def test_a_print_without_supports(tmp_path, capsys):
    path = write_sliced(tmp_path / "a_sliced.3mf", bracket(2), "; FEATURE: Outer wall\nG1 X1 E1")
    assert risk.main([str(path), "--supports-only", "--no-page", "--cell", "1"]) == 0
    assert "no supports to remove" in capsys.readouterr().out


@pytest.mark.parametrize(("make", "code"), [
    (lambda folder: folder / "missing.3mf", 2),
    (lambda folder: write_sliced(folder / "plain.3mf", bracket(2), None), 1)])
def test_failures_are_one_json_result(tmp_path, capsys, make, code):
    assert risk.main([str(make(tmp_path)), "--json"]) == code
    assert json.loads(capsys.readouterr().out)["error"]["message"]


@pytest.mark.parametrize("bond", ["0", "2-1", "x"])
def test_a_bad_bond_range_is_refused(bond):
    with pytest.raises(SystemExit) as error:
        risk.main(["a.3mf", "--bond", bond])
    assert error.value.code == 2


def test_places_are_named_in_words():
    from bambu_studio_ai.strength.place import describe_place
    box = np.array([[[100, 100, 0], [200, 100, 0], [200, 180, 50.0]]])
    assert describe_place(np.array([195, 105, 12.0]), box) == (
        "at the right, near the front, 12 mm up (x +45, y -35 from the middle)")
    assert describe_place(np.array([150, 140, 0.0]), box) == "in the middle, 0 mm up (x 0, y 0 from the middle)"


def test_the_assumed_bond_matters_only_with_supports(report):
    from dataclasses import replace
    assert any("How hard supports stick" in note for note in risk.warnings(report))
    assert not any("How hard supports stick" in note for note in risk.warnings(replace(report, removals=[])))
