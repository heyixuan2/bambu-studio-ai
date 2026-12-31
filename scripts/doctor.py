#!/usr/bin/env python3
"""
Bambu Studio AI — Dependency Doctor
Run before first use to verify all dependencies and API compatibility.

Usage: python3 scripts/doctor.py
"""

from __future__ import annotations

import argparse
import importlib.metadata
import importlib.util
import json
import os
import platform
import plistlib
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bambu_studio_ai.slicing import (
    PRINTER_FAMILIES,
    ProfileError,
    ProfileLibrary,
    find_cli,
    find_profiles_dir,
)

from common import (
    SKILL_DIR,
    __version__,
    find_bambu_studio,
    use_utf8_stdio,
    user_file,
)

REQUIRED = {
    "requests": {"min": "2.31", "import": "requests"},  # also model search (MakerWorld + Printables APIs)
    "trimesh": {"min": "4.10", "import": "trimesh"},
    "numpy": {"min": "1.24", "import": "numpy"},
    "Pillow": {"min": "9.0", "import": "PIL"},
    "scipy": {"min": "1.10", "import": "scipy"},
    "networkx": {"min": "3.2", "import": "networkx"},
    "lxml": {"min": "4.9", "import": "lxml"},
}

OPTIONAL = {
    "paho-mqtt": {"import": "paho.mqtt", "purpose": "Printer status (bambu.py status, monitor.py)"},
    "manifold3d": {"import": "manifold3d", "purpose": "Modelling parts in code"},
    "fonttools": {"import": "fontTools", "purpose": "Letters and numbers on parts"},
    "pymeshlab": {"import": "pymeshlab", "purpose": "Advanced mesh repair"},
}


def _version_tuple(text):
    parts = []
    for piece in str(text).split("."):
        digits = "".join(ch for ch in piece if ch.isdigit())
        if not digits:
            break
        parts.append(int(digits))
    return tuple(parts)


def check_version(pkg_name, min_ver, import_name):
    """Return (importable_and_new_enough, installed_version)."""
    try:
        if importlib.util.find_spec(import_name) is None:
            return False, None
    except (ImportError, ValueError):
        return False, None
    try:
        ver = importlib.metadata.version(pkg_name)
    except importlib.metadata.PackageNotFoundError:
        return True, "unknown"
    return _version_tuple(ver) >= _version_tuple(min_ver or "0"), ver


def unused_venv():
    """The Python of the skill's own .venv, if it exists and isn't the one running."""
    folder = os.path.join(SKILL_DIR, ".venv")
    if os.path.realpath(sys.prefix) == os.path.realpath(folder):
        return None
    for name in (os.path.join("bin", "python"), os.path.join("Scripts", "python.exe")):
        python = os.path.join(folder, name)
        if os.path.exists(python):
            return python
    return None


def studio_version(cli):
    """Use local distribution metadata only. Never execute a GUI binary to probe it."""
    if not cli:
        return None
    executable = Path(cli[0]).resolve()
    try:
        if platform.system() == "Darwin":
            with (executable.parent.parent / "Info.plist").open("rb") as source:
                return plistlib.load(source).get("CFBundleShortVersionString") or None
        if platform.system() == "Windows":
            import ctypes

            version = ctypes.windll.version
            size = version.GetFileVersionInfoSizeW(str(executable), None)
            if size:
                buf = ctypes.create_string_buffer(size)
                ptr = ctypes.POINTER(ctypes.c_uint32)()
                length = ctypes.c_uint()
                if (
                    version.GetFileVersionInfoW(str(executable), 0, size, buf)
                    and version.VerQueryValueW(buf, "\\", ctypes.byref(ptr), ctypes.byref(length))
                    and length.value >= 16
                ):
                    return ".".join(map(str, (ptr[2] >> 16, ptr[2] & 65535, ptr[3] >> 16, ptr[3] & 65535)))
        if platform.system() == "Linux":
            import re

            match = re.search(r"\d+\.\d+\.\d+(?:\.\d+)?", executable.name)
            if match:
                return match[0]
    except (OSError, ValueError, plistlib.InvalidFileException, AttributeError):
        return None
    return None


def probe():
    """Inspect paths and package metadata, never user configuration or printer reports."""
    cli = find_cli()
    root = find_profiles_dir(cli=cli)
    profiles = {"path": str(root) if root else None, "version": None, "counts": {}, "usable": False}
    machines = []
    if root:
        try:
            library = ProfileLibrary(root)
            profiles.update(
                version=library.version, counts={k: len(library.names(k)) for k in ("machine", "filament", "process")}
            )
            for key, family in PRINTER_FAMILIES.items():
                try:
                    machine = library.flatten("machine", f"{family} 0.4 nozzle")
                    library.flatten("process", machine["default_print_profile"])
                    library.flatten("filament", machine["default_filament_profile"][0])
                    machines.append(key)
                except (ProfileError, KeyError, IndexError, TypeError):
                    continue
            profiles["default_04_models"] = machines
            if "H2D" in machines:
                machines.insert(0, machines.pop(machines.index("H2D")))
            profiles["usable"] = bool(machines)
        except (OSError, ValueError, ProfileError):
            profiles["error"] = "Invalid Studio preset bundle"
    packages = {}
    for name, spec in {**REQUIRED, **OPTIONAL}.items():
        ok, ver = check_version(name, spec.get("min", "0"), spec["import"])
        packages[name] = dict(available=ok, version=ver, required=name in REQUIRED)
    python = unused_venv() or sys.executable
    join = subprocess.list2cmdline if os.name == "nt" else shlex.join

    def command(script, *args):
        return join([python, str(Path(SKILL_DIR) / "scripts" / script), *args])

    config = Path(user_file("config.json")).is_file()
    secret = Path(user_file(".secrets.json")).is_file()
    variables = sum(n in os.environ for n in ("BAMBU_IP", "BAMBU_SERIAL", "BAMBU_ACCESS_CODE"))
    ams = (
        "sources_present_unverified"
        if variables == 3 or (config and secret)
        else "partial"
        if config or secret or variables
        else "absent"
    )
    available = lambda name: packages[name]["available"]
    usable = bool(cli and (cli[0] == "flatpak" or os.access(cli[0], os.X_OK)))
    slicing = usable and profiles["usable"]
    prepare = slicing and all(available(n) for n in REQUIRED)
    gui = find_bambu_studio()
    steps = {
        "profiles": command("slice.py", "--list-profiles", "--json"),
        "prepare": command("prepare.py", "model.3mf", "--printer", machines[0] if machines else "H2D", "--json"),
        "open_print_after_review": command("bambu.py", "open", "model_sliced.gcode.3mf"),
        "open_project_after_review": command("bambu.py", "open", "model_sliced.3mf"),
    }
    fixes = []
    if not usable:
        fixes.append("安装 Bambu Studio 或设置 BAMBU_STUDIO_CLI 指向可执行文件。")
    if not profiles["usable"]:
        fixes.append("设置 BAMBU_STUDIO_PROFILES 指向含 BBL.json 和 BBL 目录的完整预设包。")
    if not gui:
        fixes.append("未发现图形应用。请手动在 Studio 中打开已核对文件。")
    if not all(available(n) for n in [*REQUIRED, "fonttools", "manifold3d", "paho-mqtt"]):
        fixes.append(
            "确认解释器并获同意后补依赖 "
            + join([python, "-m", "pip", "install", "-r", str(Path(SKILL_DIR) / "requirements.txt")])
        )
    if unused_venv():
        fixes.insert(0, "使用 Skill 环境重新探测 " + command("doctor.py", "--json"))
    return dict(
        schema=1,
        skill_version=__version__,
        os=platform.system(),
        python=sys.executable,
        studio=dict(cli=cli, version=studio_version(cli), open_command=gui, executed=False),
        profiles=profiles,
        dependencies=packages,
        blender=shutil.which("blender"),
        capabilities=dict(
            cli=usable,
            offline_slice=slicing,
            prepare=prepare,
            html_preview=prepare,
            quarter=prepare and "H2D" in machines and available("fonttools") and available("manifold3d"),
            open=bool(gui),
            mqtt_client=available("paho-mqtt"),
        ),
        ams=dict(configuration=ams, connected=False, verified=False),
        commands=steps,
        artifacts=dict(prepare="*_risk.html → *_sliced.3mf / *_sliced.gcode.3mf", quarter="*-assembly.json"),
        guidance="用实际模型和确认的机型替换示例。先展示 preview_file，之后按用户选择打开工程或打印文件。用户亲自启动。AMS 可选，离线可切片。配置见 references/setup.md。",
        fixes=fixes,
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description="离线探测本机 Bambu Studio CLI、预设和依赖，不连接设备或启动应用。")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args([] if argv is None else argv)
    data = probe()
    if args.json:
        print(json.dumps(data, ensure_ascii=False))
    else:
        studio = data["studio"]
        print(f"Bambu Studio AI · Dependency Doctor · {data['os']} · {studio['version'] or '版本未知'}")
        print("Bambu Studio CLI:", studio["cli"] or "未发现")
        print("Profiles:", data["profiles"])
        print("Python:", data["python"])
        if unused_venv():
            print(f"从 Skill 根目录运行 {unused_venv()} scripts/doctor.py")
        print("可用能力", data["capabilities"])
        print("AMS 配置来源", data["ams"]["configuration"], "未读内容，未连接设备。")
        for required, title in [(True, "Required packages:"), (False, "Optional packages:")]:
            print(title)
            for name, info in data["dependencies"].items():
                if info["required"] == required:
                    print(f"  {name}: {info['version'] or '未发现'}", "" if info["available"] else "需检查")
        for fix in data["fixes"]:
            print(fix)
        print(data["guidance"], data["artifacts"]["prepare"])
        for step, line in data["commands"].items():
            print(step, line)
    return 0 if data["capabilities"]["prepare"] else 1


if __name__ == "__main__":
    use_utf8_stdio()
    sys.exit(main(sys.argv[1:]))
