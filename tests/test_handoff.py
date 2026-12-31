"""Offline handoff, fit feedback and simulated AMS reports."""

from __future__ import annotations

import json
from unittest.mock import Mock

import pytest

import bambu
import prepare
import results
from bambu_studio_ai.printer.inventory import Demand, compare


def test_inventory_checks_product_path_and_weight():
    spool = dict(id="3", tray_type="PLA", tray_color="FFFFFFFF", tray_info_idx="GFA10", remain=7)
    unit = dict(id="0", side="right", tray=[spool, dict(spool, id="2", tray_info_idx="WOOD")])
    report = {"ams": {"ams": [unit]}}

    def message():
        return compare(report, [Demand(2, "GFA10", "PLA", "#FFFFFF", "right", 220)])[0]

    assert "A4" in message() and "low: 7%" in message() and "weigh" in message()
    spool["remaining_g"] = 10
    assert "insufficient" in message()
    unit["side"] = "left"
    assert "missing" in message()
    del unit["side"], spool["tray_info_idx"]
    assert "unknown" in message()
    unit["tray"].append(dict(spool, id="0"))
    assert "ambiguous" in message()


@pytest.mark.parametrize("choice,ok", [("print", True), ("project", False)])
def test_open_only_selected_output(monkeypatch, choice, ok):
    launch = Mock(return_value=(ok, "launch"))
    monkeypatch.setattr(bambu, "open_in_bambu_studio", launch)
    args = prepare.build_parser().parse_args(["a.stl", "--open", choice])
    result = {"project_file": "editable", "print_ready_file": "ready"}
    assert prepare.handoff(args, result, lambda _: None) == int(not ok)
    launch.assert_called_once_with("editable" if choice == "project" else "ready")
    assert bool(result["opened"]) == ok


def test_explicit_feedback_only(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("BAMBU_STUDIO_AI_HOME", str(tmp_path))
    args = ["add", "part", "--printer", "H2D", "--printed", "yes", "--supports", "none", "--json"]
    assert results.main(args) == 0
    assert "measured_gap_mm" not in json.loads(capsys.readouterr().out)
    with pytest.raises(ValueError):
        results.calibrated_gap(1, "H2D")
    assert results.main([*args, "--fit", "good", "--measured-gap", "0.23", "--tested-gap", "0.3"]) == 0
    assert results.calibrated_gap(2, "H2D") == 0.3
