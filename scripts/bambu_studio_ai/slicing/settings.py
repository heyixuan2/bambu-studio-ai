"""Print settings changed on top of a Bambu Studio process preset.

When the app opens a project, it resets every print setting to the preset's value unless
the project lists that setting in ``different_settings_to_system`` (PresetBundle.cpp,
load_config_file_config; Preset.cpp, load_external_preset). The G-code in the file would
still use the changed value, but the app would show, and slice again with, the preset's.
So each changed setting is declared here, and the written project is read back to prove
that Bambu Studio kept both the value and the declaration.
"""

from __future__ import annotations

import difflib
import json
import re
import zipfile
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Final, cast

from bambu_studio_ai.slicing.profiles import LEAF_ONLY_KEYS, LINK_KEYS, Profile, ProfileLibrary
from bambu_studio_ai.slicing.setting_names import NOT_IN_PRESETS

#: The project's list of changed settings: one ``;``-joined entry for the process, one per
#: filament and one for the machine. Given in a process preset, the command line copies
#: the first entry into the project it exports.
DECLARED_KEY: Final = "different_settings_to_system"
PROJECT_CONFIG: Final = "Metadata/project_settings.config"

_NAME = re.compile(r"[a-z][a-z0-9_]*")
_REFUSED: Final = {
    "curr_bed_type": "choose the build plate with --plate",
    "post_process": "it makes Bambu Studio run a program",
    DECLARED_KEY: "it is filled in for you",
}
_PRESET_KEYS: Final = LEAF_ONLY_KEYS | LINK_KEYS | {"compatible_printers", "print_settings_id"}


class SettingsError(ValueError):
    """A requested print setting is unknown, belongs elsewhere, or was not applied."""


def parse_settings(assignments: Sequence[str]) -> dict[str, str]:
    """Turn ``["wall_loops=4", …]`` into a mapping; a later value replaces an earlier one.

    Raises:
        SettingsError: an item isn't ``name=value``.
    """
    settings: dict[str, str] = {}
    for item in assignments:
        name, separator, value = item.partition("=")
        name, value = name.strip(), value.strip()
        if not separator or not value or not _NAME.fullmatch(name):
            raise SettingsError(f"Not a setting: {item!r}. Write it as name=value: wall_loops=4")
        settings[name] = value
    return settings


def check_names(library: ProfileLibrary, settings: Mapping[str, str]) -> None:
    """Refuse everything that isn't a print (process) setting.

    The app drops a machine, filament or project setting that a process declares, though
    this one slice would have used it. A print setting is one that a process preset holds,
    or one of the few Bambu Studio has but no preset changes (``setting_names.py``).

    Raises:
        SettingsError: naming the setting, and where it belongs or what was meant.
    """
    if not settings:
        return
    elsewhere = {kind: _keys(library, kind) for kind in ("filament", "machine")}
    known = (_keys(library, "process") | NOT_IN_PRESETS) - set().union(*elsewhere.values())
    for name in settings:
        if name in _REFUSED:
            raise SettingsError(f"{name} can't be set here: {_REFUSED[name]}.")
        if name in _PRESET_KEYS:
            raise SettingsError(f"{name} can't be set here: it identifies a preset.")
        if name in known:
            continue
        for kind, names in elsewhere.items():
            if name in names:
                raise SettingsError(
                    f"{name} is a {kind} setting; only print (process) settings can be changed."
                )
        raise SettingsError(f"{name} is not a print setting.{_suggest(name, known)}")


def changed_process(process: Profile, settings: Mapping[str, str]) -> dict[str, object]:
    """``process`` with ``settings`` applied and declared; an equal copy if none differ.

    A setting that holds one value per extruder variant (speeds on the H2D) gets the new
    value for each.
    """
    changed = {
        name: _shaped(process.get(name), value)
        for name, value in settings.items()
        if name not in process or not _same_value(process[name], value)
    }
    if not changed:
        return dict(process)
    return {**process, **changed, DECLARED_KEY: [";".join(sorted(changed))]}


def check_project(project: Path, process: Profile, settings: Mapping[str, str]) -> None:
    """Read a sliced project back and prove that it holds every requested setting.

    Raises:
        SettingsError: a setting is unknown to this Bambu Studio, has another value in the
            file, or isn't declared, so the app would reset it.
    """
    if not settings:
        return
    config = _project_config(project)
    declared = config.get(DECLARED_KEY)
    first = cast("list[object]", declared)[0] if isinstance(declared, list) and declared else ""
    names = set(str(first).split(";"))
    for name, value in settings.items():
        if name not in config:
            raise SettingsError(f"This version of Bambu Studio has no setting called {name}.")
        # Bambu Studio writes the unit itself where only a percentage makes sense (25 -> 25%).
        if not (_same_value(config[name], value) or _same_value(config[name], f"{value}%")):
            raise SettingsError(
                f"Bambu Studio did not accept {name}={value}; it used {_shown(config[name])}."
            )
        unchanged = name in process and _same_value(process[name], value)
        if name not in names and not unchanged:
            raise SettingsError(
                f"Bambu Studio did not record {name} as changed; opening the file would reset it."
            )


def _suggest(name: str, known: set[str]) -> str:
    close = difflib.get_close_matches(name, sorted(known), n=3)
    return f" Did you mean {', '.join(close)}?" if close else ""


def _keys(library: ProfileLibrary, kind: str) -> set[str]:
    return {key for _, profile in library.instances(kind) for key in profile}


def _shaped(current: object, value: str) -> object:
    if isinstance(current, list):
        return [value] * max(1, len(cast("list[object]", current)))
    return value


def _same_value(stored: object, wanted: str) -> bool:
    values = cast("list[object]", stored) if isinstance(stored, list) else [stored]
    return bool(values) and all(_normal(str(value)) == _normal(wanted) for value in values)


def _normal(value: str) -> tuple[str | float, bool]:
    """A value that compares equal however it is written (``0.20``), and whether it is a %."""
    plain = value.strip()
    number = plain.removesuffix("%")
    try:
        return float(number), plain != number
    except ValueError:
        return plain, False


def _shown(value: object) -> str:
    values = cast("list[object]", value) if isinstance(value, list) else [value]
    return ", ".join(map(str, values))


def _project_config(project: Path) -> dict[str, object]:
    try:
        with zipfile.ZipFile(project) as archive:
            document: object = json.loads(archive.read(PROJECT_CONFIG))
    except (OSError, KeyError, ValueError, zipfile.BadZipFile) as exc:
        raise SettingsError(f"can't read the settings back from {project.name}: {exc}") from exc
    if not isinstance(document, dict):
        raise SettingsError(f"the settings in {project.name} are not a JSON object")
    return cast("dict[str, object]", document)
