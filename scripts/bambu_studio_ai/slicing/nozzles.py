"""Record in a sliced project which nozzle prints each filament.

Bambu Studio's command line decides that while slicing and writes it into the G-code. The
project's own lists keep the default: everything on the left nozzle in the list the app shows
("Filament Grouping"), and settings with one entry however many filaments there are. Whoever
loads a printer with two nozzles by that list puts a filament on the wrong side.
"""

from __future__ import annotations

import json
import re
import tempfile
import zipfile
from pathlib import Path
from typing import Any, Final

_SLICE_INFO: Final = "Metadata/slice_info.config"
_MODEL_SETTINGS: Final = "Metadata/model_settings.config"
_PROJECT_SETTINGS: Final = "Metadata/project_settings.config"
_PLATE = re.compile(r"<plate>.*?</plate>", re.DOTALL)
_NUMBER = re.compile(r'key="(?:index|plater_id)" value="(\d+)"')
_FILAMENT = re.compile(r'<filament id="(\d+)"[^>]*? group_id="(\d+)"')
_NOZZLE = re.compile(r'<nozzle id="(\d+)" extruder_id="(\d+)"')
_MAPS = re.compile(r'(<metadata key="filament_maps" value=")([^"]*)(")')
_MODE = re.compile(r'([ \t]*)<metadata key="filament_map_mode" value="[^"]*"/>\n')
#: Settings with one entry per filament, and whether they count nozzles from 0 or from 1.
_PER_FILAMENT: Final = {
    "filament_map": 0,
    "filament_nozzle_map": -1,
    "filament_map_2": -1,
    "filament_volume_map": None,
}
_SIDES: Final = {1: "left", 2: "right"}


def record_nozzles(project: Path) -> dict[int, str]:
    """Write the nozzles the G-code uses into the sliced ``project``'s own lists.

    Returns:
        ``"left"`` or ``"right"`` for each filament slot; empty for a printer with one nozzle.
        A slot that changes sides between plates is left out.
    """
    with zipfile.ZipFile(project) as archive:
        if not {_SLICE_INFO, _MODEL_SETTINGS} <= set(archive.namelist()):
            return {}
        info = archive.read(_SLICE_INFO).decode("utf-8")
        settings = archive.read(_MODEL_SETTINGS).decode("utf-8")
        project_settings: Any = {}
        if _PROJECT_SETTINGS in archive.namelist():
            project_settings = json.loads(archive.read(_PROJECT_SETTINGS))
    plates = {_number(plate): _extruders(plate) for plate in _PLATE.findall(info)}
    slots = {slot for used in plates.values() for slot in used}
    seen = {slot: {used[slot] for used in plates.values() if slot in used} for slot in slots}
    extruders = {slot: min(used) for slot, used in sorted(seen.items()) if len(used) == 1}
    changed: dict[str, str] = {}
    if _complete(project_settings, extruders):
        changed[_PROJECT_SETTINGS] = json.dumps(project_settings, indent=4, ensure_ascii=False)
    if extruders:
        changed[_SLICE_INFO] = _PLATE.sub(lambda m: _with_maps(m[0], plates), info)
        changed[_MODEL_SETTINGS] = _PLATE.sub(lambda m: _with_maps(m[0], plates), settings)
    if changed:
        _replace(project, changed)
    return {slot: _SIDES[extruder] for slot, extruder in extruders.items()}


def _complete(settings: Any, extruders: dict[int, int]) -> bool:  # noqa: ANN401 (JSON)
    """Give the per-filament ``settings`` an entry per filament; whether any changed."""
    count = len(settings.get("filament_colour", []))
    changed = False
    for name, offset in _PER_FILAMENT.items():
        before: list[Any] = settings.get(name) or []
        if not before or not count:
            continue
        values: list[Any] = [*before, *[before[0]] * (count - len(before))]
        if offset is not None:
            for slot, extruder in extruders.items():
                if slot <= len(values):
                    values[slot - 1] = str(extruder + offset)
        changed = changed or values != before
        settings[name] = values
    return changed


def _number(plate: str) -> int:
    found = _NUMBER.search(plate)
    return int(found[1]) if found else 0


def _extruders(plate: str) -> dict[int, int]:
    """Slot to extruder (1 left, 2 right); empty unless the printer has exactly two nozzles."""
    nozzles = {int(nozzle): int(extruder) for nozzle, extruder in _NOZZLE.findall(plate)}
    if sorted(nozzles.values()) != sorted(_SIDES):
        return {}
    used = [(int(slot), int(group)) for slot, group in _FILAMENT.findall(plate)]
    return {slot: nozzles[group] for slot, group in used if group in nozzles}


def _with_maps(plate: str, plates: dict[int, dict[int, int]]) -> str:
    used = plates.get(_number(plate))
    if not used:
        return plate
    found = _MAPS.search(plate)
    values = [int(value) for value in found[2].split()] if found else []
    values += [1] * (max(used) - len(values))
    text = " ".join(str(used.get(slot, value)) for slot, value in enumerate(values, 1))
    if found:
        return _MAPS.sub(rf"\g<1>{text}\g<3>", plate, count=1)
    line = rf'\g<0>\g<1><metadata key="filament_maps" value="{text}"/>\n'
    return _MODE.sub(line, plate, count=1)


def _replace(project: Path, changed: dict[str, str]) -> None:
    with tempfile.TemporaryDirectory(prefix=".bambu-nozzles-", dir=project.parent) as folder:
        draft = Path(folder) / "project.3mf"
        with zipfile.ZipFile(project) as source, zipfile.ZipFile(draft, "w") as copy:
            for entry in source.infolist():
                text = changed.get(entry.filename)
                copy.writestr(entry, source.read(entry) if text is None else text.encode("utf-8"))
        draft.replace(project)
