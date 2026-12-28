"""Changing print settings and proving they stay changed (bambu_studio_ai.slicing.settings)."""

import json
import zipfile
from pathlib import Path

import pytest

from bambu_studio_ai.slicing import PrintReadyError, ProfileLibrary, SettingsError, check_names, parse_settings
from bambu_studio_ai.slicing.print_ready import write_print_ready
from bambu_studio_ai.slicing.settings import DECLARED_KEY, changed_process, check_project

PROFILES = Path(__file__).parent / "fixtures" / "slicing" / "profiles"
PROCESS = {"name": "0.20mm Standard", "wall_loops": "2", "sparse_infill_density": "15%",
           "outer_wall_speed": ["200", "500"], "sparse_infill_anchor": "400%"}


def project(path, config):
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("Metadata/project_settings.config", json.dumps(config))
    return path


def test_parse_settings():
    assert parse_settings(["wall_loops = 4", "support_type=tree(auto)", "wall_loops=5"]) == {
        "wall_loops": "5", "support_type": "tree(auto)"}
    for wrong in ("wall_loops", "wall_loops=", "=4", "Wall Loops=4"):
        with pytest.raises(SettingsError, match="name=value"):
            parse_settings([wrong])


def test_only_real_changes_are_declared():
    changed = changed_process(PROCESS, {"wall_loops": "2.0", "brim_type": "outer_only", "sparse_infill_density": "25%"})
    assert changed[DECLARED_KEY] == ["brim_type;sparse_infill_density"]
    assert changed["wall_loops"] == "2"
    assert changed_process(PROCESS, {"wall_loops": "2"}) == PROCESS


def test_one_value_is_given_to_every_extruder_variant():
    assert changed_process(PROCESS, {"outer_wall_speed": "150"})["outer_wall_speed"] == ["150", "150"]


def test_a_length_and_a_percentage_are_different_values():
    # 400 mm and 400% are both valid here, so "400" is a change.
    assert changed_process(PROCESS, {"sparse_infill_anchor": "400"})[DECLARED_KEY] == ["sparse_infill_anchor"]


def test_check_project_accepts_what_bambu_studio_writes(tmp_path):
    config = {**PROCESS, "sparse_infill_density": "25%", "outer_wall_speed": ["150", "150"],
              DECLARED_KEY: ["outer_wall_speed;sparse_infill_density;enable_prime_tower"]}
    settings = {"sparse_infill_density": "25", "outer_wall_speed": "150", "wall_loops": "2"}
    check_project(project(tmp_path / "ok.3mf", config), PROCESS, settings)


@pytest.mark.parametrize(("config", "message"), [
    ({DECLARED_KEY: ["wall_loops"]}, "did not accept wall_loops=4; it used 2"),
    ({"wall_loops": "4", DECLARED_KEY: ["", "wall_loops", ""]}, "did not record wall_loops"),
    ({"wall_loops": "4"}, "did not record wall_loops"),
])
def test_check_project_reports_a_lost_setting(tmp_path, config, message):
    with pytest.raises(SettingsError, match=message):
        check_project(project(tmp_path / "bad.3mf", {**PROCESS, **config}), PROCESS, {"wall_loops": "4"})


def test_check_project_reports_a_setting_this_version_lacks(tmp_path):
    with pytest.raises(SettingsError, match="has no setting called brim_type"):
        check_project(project(tmp_path / "old.3mf", PROCESS), PROCESS, {"brim_type": "outer_only"})


def test_only_print_settings_pass():
    library = ProfileLibrary(PROFILES)
    check_names(library, {"wall_loops": "4", "brim_type": "outer_only", "enable_support": "1"})
    with pytest.raises(SettingsError, match=r"wall_loop is not a print setting\. Did you mean wall_loops"):
        check_names(library, {"wall_loop": "4"})


@pytest.mark.parametrize("name", [
    "pressure_advance", "use_firmware_retraction", "filament_colour", "flush_multiplier",
    "pre_start_fan_time",
])
def test_settings_the_app_would_drop_are_refused(name):
    # Regression: these are in no process preset, or are there by mistake. Bambu Studio's
    # command line applied and declared them, but the app reset them on opening the file.
    with pytest.raises(SettingsError, match=name):
        check_names(ProfileLibrary(PROFILES), {name: "1"})


@pytest.mark.parametrize("files", [
    {"Metadata/plate_1.gcode": "G28"},
    {"3D/3dmodel.model": "<model/>", "Metadata/model_settings.config": "<config/>"},
    {"3D/3dmodel.model": "<model/>", "Metadata/model_settings.config": "<config/>", "Metadata/plate_1.gcode": "G28"},
])
def test_print_ready_refuses_a_file_it_does_not_understand(tmp_path, files):
    with zipfile.ZipFile(tmp_path / "in.3mf", "w") as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    with pytest.raises(PrintReadyError):
        write_print_ready(tmp_path / "in.3mf", tmp_path / "out.gcode.3mf")
    assert [p.name for p in tmp_path.iterdir()] == ["in.3mf"]


def test_check_project_needs_a_readable_project(tmp_path):
    (tmp_path / "broken.3mf").write_text("not a zip", encoding="utf-8")
    with pytest.raises(SettingsError, match="can't read the settings back"):
        check_project(tmp_path / "broken.3mf", PROCESS, {"wall_loops": "4"})
