"""Compare sliced demands to a read-only MQTT report without inferring plumbing."""

from __future__ import annotations

import json
import math
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..slicing.materials import parse_xml
from .report import parse_trays

_DUAL = 2
_STANDARD = 4
_HT_START = 128
_HT_END = 154
_LOW = 10


@dataclass(frozen=True)
class Demand:
    """One project filament and its sliced consumption."""

    index: int
    product: str
    material: str
    color: str
    side: str
    grams: float


def demands(project: Path) -> list[Demand]:
    """Resolve group IDs through the slice's nozzle table, never through AMS IDs."""
    with zipfile.ZipFile(project) as archive:
        dual = (
            len(
                json.loads(archive.read("Metadata/project_settings.config")).get(
                    "nozzle_diameter", []
                )
            )
            == _DUAL
        )
        (plate,) = parse_xml(archive.read("Metadata/slice_info.config")).findall("plate")
    sides = {"1": "left", "2": "right"}
    nozzles = {
        n.attrib["id"]: sides.get(n.attrib["extruder_id"], "") for n in plate.findall("nozzle")
    }
    return [
        Demand(
            int(f.attrib["id"]),
            f.get("tray_info_idx", ""),
            f.get("type", ""),
            f.get("color", "").upper(),
            nozzles.get(f.get("group_id", ""), "") if dual else "",
            float(f.attrib["used_g"]),
        )
        for f in plate.findall("filament")
    ]


def compare(report: dict[str, Any], needs: list[Demand]) -> list[str]:
    """Return only safe tray labels and advice. Raw MQTT fields are untrusted JSON."""
    inventory: list[tuple[str, tuple[str, ...], int | None, float | None]] = []
    for unit in report.get("ams", {}).get("ams", []):
        for raw in unit.get("tray", []):
            trays = parse_trays({"ams": {"ams": [{"id": unit.get("id"), "tray": [raw]}]}})
            if not trays:
                continue
            tray = trays[0]
            if (
                tray.unit is None
                or not (0 <= tray.unit < _STANDARD or _HT_START <= tray.unit < _HT_END)
                or tray.slot >= _STANDARD
            ):
                continue
            label = (
                f"HT-{chr(65 + tray.unit - 128)}"
                if tray.unit >= _HT_START
                else f"{chr(65 + tray.unit)}{tray.slot + 1}"
            )
            side = unit.get("side", "")
            weight = raw.get("remaining_g")
            grams = (
                float(weight)
                if type(weight) in (int, float) and math.isfinite(weight) and weight >= 0
                else None
            )
            inventory.append(
                (
                    label,
                    (
                        raw.get("tray_info_idx") or "",
                        tray.material,
                        tray.color,
                        side if side in ("left", "right") else "",
                    ),
                    tray.remaining_pct,
                    grams,
                )
            )
    notes: list[str] = []
    claimed: set[str] = set()
    for need in needs:
        prefix = (
            f"Project {need.index} ({need.product}, {need.color}, {need.side or 'check path'}): "
        )
        wanted = (need.product, need.material, need.color, need.side)
        candidates = [
            item
            for item in inventory
            if all(not a or not b or a == b for a, b in zip(item[1], wanted, strict=True))
        ]
        if len(candidates) != 1:
            labels = ", ".join(c[0] for c in candidates)
            notes.append(
                prefix
                + ("ambiguous: " + labels if labels else "missing compatible spool")
                + "; check AMS"
            )
            continue
        label, actual, pct, grams = candidates[0]
        issues: list[str] = []
        if not all(wanted[:3]) or not all(actual[:3]) or (need.side and not actual[3]):
            issues.append("unknown product, color or path; verify manually")
        if label in claimed:
            issues.append("shared tray; verify combined demand")
        claimed.add(label)
        if grams is None:
            issues.append(f"weigh spool: need {need.grams:g} g")
        elif grams < need.grams:
            issues.append(f"insufficient: {grams:g} g left, need {need.grams:g} g")
        if pct is not None:
            issues.append(("low: " if pct <= _LOW else "") + f"{pct}% left")
        notes.append(prefix + label + "; " + "; ".join(issues or ["check before printing"]))
    return notes or ["No sliced material information; check AMS manually"]
