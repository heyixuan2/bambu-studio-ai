"""A portable plate viewer drawn from exported volumes and per-piece measurements."""

from __future__ import annotations

import base64
import json
import re
import zipfile
from pathlib import Path
from typing import Any

import numpy as np

from .._json import ASSETS_DIR
from ..filaments import filament_colors
from ..hardware import materials as known_materials
from ..mesh.threemf import read_parts
from ..slicing.estimate import estimate_from_3mf
from ..slicing.materials import INFO, MODEL, SETTINGS, parse_xml

# Studio and prepare JSON have mixed value types. Only these fields reach the page.
Record = dict[str, Any]
_TOLERANCE = 0.02


def summary(project: Path) -> Record:
    """Read the actual plate rather than copying user paths or start G-code into HTML."""
    with zipfile.ZipFile(project) as z:
        settings: Record = json.loads(z.read(SETTINGS))
        (plate,) = parse_xml(z.read(INFO)).findall("plate")
    groups = {n.get("id"): n.get("extruder_id") for n in plate.findall("nozzle")}
    diameters = settings["nozzle_diameter"]
    public = {"Bambu " + spool.line for spool in filament_colors()}
    public.update("Generic " + name for name in known_materials())
    materials: list[Record] = []
    for f in plate.findall("filament"):
        index = int(f.attrib["id"]) - 1
        profile = str(settings["filament_settings_id"][index]).split(" @")[0]
        side = {"1": "左", "2": "右"}.get(groups.get(f.get("group_id")) or "", "待确认")
        materials.append(
            {
                "index": index + 1,
                "id": f.get("tray_info_idx"),
                "name": profile if profile in public else "其他预设",
                "color": f.get("color"),
                "side": side if len(diameters) > 1 else "单",
                "grams": float(f.attrib["used_g"]),
            }
        )
    estimate = estimate_from_3mf(project)
    return {
        "materials": materials,
        "printer": settings["printer_model"],
        "diameters": diameters,
        "bed": settings.get("curr_bed_type"),
        "layer": settings["layer_height"],
        "seconds": round(estimate.print_time_s),
        "grams": round(estimate.filament_g, 2),
    }


def _volumes(project: Path, rows: list[Record]) -> list[Record]:
    volumes = read_parts(project) or []
    with zipfile.ZipFile(project) as z:
        nodes = parse_xml(z.read(MODEL)).findall(".//part")
    sections: list[Record] = []
    for mesh, node in zip(volumes, nodes, strict=True):
        field = node.find("metadata[@key='extruder']")
        index = int(field.attrib["value"]) if field is not None else 1
        triangles = np.asarray(mesh.triangles, dtype=float)
        centres = triangles.mean(axis=1)
        left = np.ones(len(triangles), dtype=bool)
        for i, row in enumerate(rows):
            x, y, r, b = row["box"]
            bound = (
                (centres[:, 0] >= x - _TOLERANCE)
                & (centres[:, 0] <= r + _TOLERANCE)
                & (centres[:, 1] >= y - _TOLERANCE)
                & (centres[:, 1] <= b + _TOLERANCE)
                & left
            )
            if not bound.any():
                continue
            left[bound] = False
            # Local 16-bit coordinates keep sub-layer detail and work offline without codecs.
            coords = triangles[bound].reshape(-1, 3)
            origin = coords.min(axis=0)
            step = float(np.ptp(coords, axis=0).max()) / 65535 or 1.0
            packed = np.rint((coords - origin) / step).astype("<u2")
            sections.append(
                {
                    "piece": i,
                    "material": index,
                    "origin": origin.tolist(),
                    "step": step,
                    "data": base64.b64encode(packed.tobytes()).decode("ascii"),
                }
            )
        if left.any():
            raise ValueError("Unassigned triangles in plate preview")
    if {s["piece"] for s in sections} != set(range(len(rows))):
        raise ValueError("Not every piece is present in the preview")
    return sections


def plate_data(project: Path, report: Record) -> Record:
    """Collect plate-wide facts and one set of actual triangles per volume."""
    rows: list[Record] = []
    for i, item in enumerate(report["parts"], 1):
        name = str(item["name"])
        label = name if re.fullmatch(r"\d{4}-\d\d(-\d\d)?", name) else f"零件 {i:02d}"
        rows.append(
            {
                "name": label,
                "box": item["box"],
                "size": item["size_mm"],
                "wall": item["wall"],
                "thin": item["thin_pct"],
                "ratio": item["size_mm"][2] / min(item["size_mm"][:2]),
                "alert": bool(item["risks"]),
                "limit": report.get("wall_mm"),
            }
        )
    return {
        **summary(project),
        "parts": rows,
        "expected": report["expected"],
        "warnings": report.get("slice_warnings", 0),
        "towers": report["towers"],
        "gap": report["tower_gap_mm"],
        "reach": report["reach"],
        "sections": _volumes(project, rows),
    }


def write_page(path: Path, plates: list[Record], current: int = 0) -> None:
    """Embed only numeric geometry and the reviewed fields, never filenames."""
    template = (ASSETS_DIR / "plate-preview.html").read_text(encoding="utf-8")
    payload = json.dumps(
        {"plates": plates, "current": current},
        ensure_ascii=False,
        allow_nan=False,
        separators=(",", ":"),
    ).replace("<", "\\u003c")
    path.write_text(template.replace("/*PLATES*/null", payload), encoding="utf-8")


def single_summary(project: Path, warnings: int) -> Record:
    """Older Studio exports may omit per-nozzle metadata."""
    try:
        return dict(summary(project), warnings=warnings)
    except (KeyError, TypeError, IndexError, ValueError, zipfile.BadZipFile):
        return {"warnings": warnings}
