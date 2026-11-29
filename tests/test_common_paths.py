"""Tool discovery helpers in common.py."""

import sys
from contextlib import nullcontext
from types import SimpleNamespace

import pytest

import common


def test_versioned_blender_installs_are_tried_newest_first():
    root = "C:/Program Files/Blender Foundation"
    found = [f"{root}/Blender 4.2/blender.exe", f"{root}/Blender 4.10/blender.exe",
             f"{root}/Blender/blender.exe", f"{root}/Blender 3.6/blender.exe"]
    assert common.newest_first(found) == [
        f"{root}/Blender 4.10/blender.exe", f"{root}/Blender 4.2/blender.exe",
        f"{root}/Blender 3.6/blender.exe", f"{root}/Blender/blender.exe"]


@pytest.mark.parametrize(("registry_locations", "installed"), [
    ({0x100: "Blender"}, True),
    ({0x100: "Removed Blender", 0x200: "Blender"}, True),
    ({0x100: "Removed Blender"}, False),
    ({}, False),
])
def test_find_steam_blender_on_windows(tmp_path, monkeypatch, registry_locations, installed):
    library = tmp_path / "Custom Steam Library" / "steamapps" / "common"
    exe = library / "Blender" / "blender.exe"
    exe.parent.mkdir(parents=True)
    exe.touch()

    def open_key(root, key, reserved, access):
        steam_blender_key = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Steam App 365670"
        location = registry_locations.get(access & 0x300)
        if root != 0x80000002 or key != steam_blender_key or location is None:
            raise FileNotFoundError(key)
        return nullcontext(str(library / location))

    def query_value(key, name):
        if name != "InstallLocation":
            raise FileNotFoundError(name)
        return key, 1  # REG_SZ

    monkeypatch.setitem(sys.modules, "winreg", SimpleNamespace(
        HKEY_LOCAL_MACHINE=0x80000002,
        KEY_QUERY_VALUE=1,
        KEY_WOW64_64KEY=0x100,
        KEY_WOW64_32KEY=0x200,
        OpenKey=open_key,
        QueryValueEx=query_value,
    ))
    monkeypatch.setattr(common, "_SYSTEM", "Windows")
    monkeypatch.setattr(common, "BLENDER_PATHS", ["blender"])
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PATH", str(tmp_path))

    assert common.find_blender() == (str(exe) if installed else None)
