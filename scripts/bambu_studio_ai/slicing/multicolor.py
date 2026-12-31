"""Slice a project in several filaments for the printer that was asked for.

The projects this skill writes (``color/bambu_3mf.py``) carry the settings of one printer, so
that the app can open them. The command line must not see those: it would keep that printer's
plate and refuse other printers. So it gets a copy without settings, which it reads as plain
geometry whose parts and paint still name their filament. Everything else comes from the
presets.

Two things are then passed along. The colours, one per filament: with equal presets and no
colours the command line takes all filaments for the same one and turns the prime tower off,
which leaves traces of the last colour in the next. And a place for that tower on this plate.
"""

from __future__ import annotations

import json
import re
import zipfile
from collections.abc import Mapping
from pathlib import Path
from typing import Final, cast

MARKER: Final = "Metadata/bambu_studio_ai.json"
"""Only in projects this skill wrote. The app drops it when the user saves the project, and
then their settings must be respected, not removed."""
_SETTINGS: Final = "Metadata/project_settings.config"
_ROOT: Final = "3D/3dmodel.model"
_APP_METADATA = re.compile(
    rb'\s*<metadata name="(?:Application|BambuStudio:3mfVersion)">[^<]*</metadata>'
)

_TOWER_EDGE_MM: Final = 15.0
PRIME_TOWER_ALLOWANCE_MM: Final = 66.0
"""Room to leave behind the prime tower's position. In G-code sliced by Bambu Studio 2.7
the tower reached 23 mm (2 filaments) to 60 mm (8 filaments) past it; at the A1 template's
y = 220 a tower for four or more filaments ran off the 256 mm bed and the slice was
refused as "G-code outside of the printable area"."""


def project_colours(model: Path) -> tuple[str, ...]:
    """``#RRGGBB`` of each filament if ``model`` is a project this skill wrote, else empty."""
    if model.suffix.lower() != ".3mf":
        return ()
    try:
        with zipfile.ZipFile(model) as archive:
            if MARKER not in archive.namelist():
                return ()
            settings: object = json.loads(archive.read(_SETTINGS))
    except (OSError, KeyError, ValueError, zipfile.BadZipFile):
        return ()  # the slicer says what is wrong with the file
    if not isinstance(settings, dict):
        return ()
    colours = cast("dict[str, object]", settings).get("filament_colour")
    return tuple(map(str, cast("list[object]", colours))) if isinstance(colours, list) else ()


def write_without_settings(project: Path, target: Path) -> None:
    """Copy ``project`` without its printer and print settings."""
    with zipfile.ZipFile(project) as source, zipfile.ZipFile(target, "w") as copy:
        for entry in source.infolist():
            if entry.filename in (_SETTINGS, MARKER):
                continue
            data = source.read(entry)
            if entry.filename == _ROOT:
                data = _APP_METADATA.sub(b"", data)
            copy.writestr(entry, data)


def tower_position(machine: Mapping[str, object]) -> dict[str, list[str]]:
    """Where the prime tower goes: the back left, where every nozzle of the printer reaches."""
    plate = points_mm(machine.get("printable_area"))
    if not plate:
        return {}
    reach = [
        points_mm(area.split(",")) for area in _strings(machine.get("extruder_printable_area"))
    ]
    left = max(min(x for x, _ in area) for area in [plate, *filter(None, reach)])
    back = min(max(y for _, y in area) for area in [plate, *filter(None, reach)])
    return {
        "wipe_tower_x": [f"{left + _TOWER_EDGE_MM:g}"],
        "wipe_tower_y": [f"{back - PRIME_TOWER_ALLOWANCE_MM:g}"],
    }


def _strings(value: object) -> list[str]:
    return [str(item) for item in cast("list[object]", value)] if isinstance(value, list) else []


def points_mm(value: object) -> list[tuple[float, float]]:
    """``["0x0", "256x0", …]`` as numbers."""
    pairs = [point.split("x") for point in _strings(value) if "x" in point]
    return [(float(pair[0]), float(pair[1])) for pair in pairs]
