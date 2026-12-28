"""The environment Bambu Studio's command line runs in (bambu_studio_ai._bambu_cli)."""

import platform
from pathlib import Path

from bambu_studio_ai._bambu_cli import cli_environment


def test_macos_runs_get_their_own_home(monkeypatch, tmp_path):
    # Regression: after Bambu Studio had been force quit, macOS asked whether to reopen its
    # windows, and every slice waited for an answer nobody could see.
    monkeypatch.setattr(platform, "system", lambda: "Darwin")
    monkeypatch.setenv("KEPT", "yes")
    environment = cli_environment(tmp_path)

    home = Path(environment["CFFIXED_USER_HOME"])
    assert home.is_dir()
    assert tmp_path in home.parents
    assert environment["KEPT"] == "yes"


def test_other_systems_keep_the_environment(monkeypatch, tmp_path):
    monkeypatch.setattr(platform, "system", lambda: "Linux")
    monkeypatch.delenv("CFFIXED_USER_HOME", raising=False)
    assert "CFFIXED_USER_HOME" not in cli_environment(tmp_path)
    assert list(tmp_path.iterdir()) == []
