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


def test_mqtt_requires_opt_in_and_redacts_missing_configuration(monkeypatch):
    from types import SimpleNamespace
    from bambu_studio_ai.printer import inventory

    args = prepare.build_parser().parse_args(["model.3mf"])
    read = Mock(
        return_value={
            "ams": {
                "ams": [
                    {
                        "id": 128,
                        "side": "left",
                        "tray": [{"id": 0, "tray_info_idx": "GFA01", "tray_type": "PLA", "tray_color": "F7D959FF"}],
                    }
                ]
            }
        }
    )
    monkeypatch.setattr(bambu, "read_report", read)
    monkeypatch.setattr(inventory, "demands", lambda _: [Demand(1, "GFA01", "PLA", "#F7D959", "left", 12)])
    assert "Offline" in prepare.inventory_check(args, args.model)[0]
    args.ams = True
    monkeypatch.setattr(bambu, "printer_settings", lambda _: SimpleNamespace(missing=lambda: ["serial"]))
    assert "configure" in prepare.inventory_check(args, args.model)[0]
    read.assert_not_called()
    monkeypatch.setattr(bambu, "printer_settings", lambda _: SimpleNamespace(missing=lambda: []))
    assert "HT-A" in prepare.inventory_check(args, args.model)[0]
    read.assert_called_once()


def test_failed_prepare_cannot_launch(monkeypatch, tmp_path, capsys):
    launch = Mock()
    monkeypatch.setattr(bambu, "open_in_bambu_studio", launch)
    assert prepare.main([str(tmp_path / "missing.stl"), "--open", "print", "--json"]) == 2
    assert "error" in json.loads(capsys.readouterr().out)
    launch.assert_not_called()
