"""Smoke tests for doctor.py."""

import os
import subprocess
import sys

import pytest

SCRIPT = os.path.join(os.path.dirname(os.path.dirname(__file__)), "scripts", "doctor.py")


class TestDoctor:
    def test_runs_without_crash(self):
        """doctor.py should run and return 0 or 1 (never crash)."""
        r = subprocess.run(
            [sys.executable, SCRIPT],
            capture_output=True,
            encoding="utf-8",
            timeout=30,
        )
        assert r.returncode in (0, 1), f"Unexpected exit code {r.returncode}\nstderr: {r.stderr}"
        assert "Dependency Doctor" in r.stdout

    def test_checks_required_packages(self):
        r = subprocess.run(
            [sys.executable, SCRIPT],
            capture_output=True,
            encoding="utf-8",
            timeout=30,
        )
        assert "Required packages:" in r.stdout
        assert "trimesh" in r.stdout
        assert "numpy" in r.stdout

    def test_checks_optional_packages(self):
        r = subprocess.run(
            [sys.executable, SCRIPT],
            capture_output=True,
            encoding="utf-8",
            timeout=30,
        )
        assert "Optional packages:" in r.stdout
        assert "manifold3d" in r.stdout

    def test_checks_tools_and_packages(self):
        r = subprocess.run(
            [sys.executable, SCRIPT],
            capture_output=True,
            encoding="utf-8",
            timeout=30,
        )
        assert "Bambu Studio" in r.stdout
        assert "networkx" in r.stdout

    def test_main_returns_int(self):
        """Test main() directly returns 0 or 1."""
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "scripts"))
        from doctor import main

        result = main()
        assert result in (0, 1)

    def test_an_unused_venv_is_pointed_out(self, tmp_path, monkeypatch, capsys):
        import doctor

        python = tmp_path / ".venv" / "bin" / "python"
        python.parent.mkdir(parents=True)
        python.write_text("")
        monkeypatch.setattr(doctor, "SKILL_DIR", str(tmp_path))
        doctor.main()
        assert f"{python} scripts/doctor.py" in capsys.readouterr().out
        monkeypatch.setattr(sys, "prefix", str(tmp_path / ".venv"))
        assert doctor.unused_venv() is None


def test_offline_discovery_from_foreign_cwd(tmp_path, monkeypatch):
    import json

    home = tmp_path / "state"
    home.mkdir()
    for name in ("config.json", ".secrets.json"):
        (home / name).write_text('{"serial":"PRIVATE_SENTINEL"}', encoding="utf-8")
    monkeypatch.setenv("BAMBU_STUDIO_AI_HOME", str(home))
    monkeypatch.setenv("BAMBU_STUDIO_CLI", str(tmp_path / "absent"))
    monkeypatch.setenv("BAMBU_STUDIO_PROFILES", str(tmp_path / "absent"))
    r = subprocess.run(
        [sys.executable, SCRIPT, "--json"], cwd=tmp_path, capture_output=True, encoding="utf-8", timeout=30
    )
    assert r.returncode == 1
    assert "PRIVATE_SENTINEL" not in r.stdout + r.stderr
    data = json.loads(r.stdout)
    assert not data["capabilities"]["prepare"] and data["fixes"]
    assert data["ams"] == dict(configuration="sources_present_unverified", verified=False, connected=False)
    assert "bambu.py" in data["commands"]["open_print_after_review"]
    assert os.path.dirname(SCRIPT) in data["commands"]["profiles"]
    assert set(tmp_path.iterdir()) == {home}


def test_macos_version_never_launches_studio(tmp_path, monkeypatch):
    import doctor
    import plistlib

    monkeypatch.setattr(doctor.platform, "system", lambda: "Darwin")
    (tmp_path / "Info.plist").write_bytes(plistlib.dumps({"CFBundleShortVersionString": "02.09.02.65"}))
    assert doctor.studio_version([str(tmp_path / "MacOS" / "BambuStudio")]) == "02.09.02.65"
