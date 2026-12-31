"""Pack upright physical parts and audit the actual sliced plate in machine coordinates."""

from __future__ import annotations

import html
import json
import math
import shutil
import zipfile
from collections.abc import Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import numpy as np
import trimesh

from ..mesh import diagnose, load_mesh
from ..mesh.thickness import check_wall_thickness
from ..mesh.threemf import read_parts
from ..mesh.topology import body_labels
from ..slicing.materials import MODEL, parse_xml
from ..slicing.multicolor import points_mm, project_colours
from ..slicing.profiles import Profile, strings
from .trials import Trial

_CORNERS = 4
_AXIS_VALUES = 2
_SMALL_MM = 5.0
_EXPORT_TOLERANCE = 0.02
Rect = tuple[float, float, float, float]


def reach(machine: Profile) -> Rect:
    """Common rectangle of rectangular build and tool areas."""
    areas = [
        points_mm(machine["printable_area"]),
        *(points_mm(p.split(",")) for p in strings(machine, "extruder_printable_area") if p),
    ]
    for area in areas:
        if len(set(area)) != _CORNERS or any(
            len(set(axis)) != _AXIS_VALUES for axis in zip(*area, strict=True)
        ):
            raise ValueError("Requires rectangular tool reach")
    return (
        max(min(x for x, _ in a) for a in areas),
        max(min(y for _, y in a) for a in areas),
        min(max(x for x, _ in a) for a in areas),
        min(max(y for _, y in a) for a in areas),
    )


def clearance(a: Rect, b: Rect) -> float:
    """Signed separation on the best separating axis."""
    return max(a[0] - b[2], b[0] - a[2], a[1] - b[3], b[1] - a[3])


def inside(a: Rect, bed: Rect) -> bool:
    """Allow only rounding noise from Studio's 3MF export."""
    return (
        all(math.isfinite(x) for x in a)
        and bed[0] - 0.001 <= a[0] < a[2] <= bed[2] + 0.001
        and bed[1] - 0.001 <= a[1] < a[3] <= bed[3] + 0.001
    )


@dataclass(frozen=True)
class Piece:
    """Fixed dimensions, with XY at the lower left of its footprint."""

    name: str
    width: float
    depth: float
    height: float
    x: float = 0
    y: float = 0

    @property
    def box(self) -> Rect:
        """Bounds on the plate."""
        return self.x, self.y, self.x + self.width, self.y + self.depth


def pack(
    items: Sequence[Piece], bed: Rect, gap: float, reserve: Rect | None = None
) -> list[list[Piece]]:
    """First-fit columns. Centre the complete multipart object as Studio will."""
    if (
        not items
        or len({p.name for p in items}) != len(items)
        or not math.isfinite(gap)
        or gap <= 0
    ):
        raise ValueError("Expected unique pieces and a positive gap")
    if not inside(bed, bed):
        raise ValueError("Empty build area")
    plates = _columns(items, bed, gap, reserve)
    for plate in plates:
        dx = (bed[2] - max(p.box[2] for p in plate)) / 2
        dy = (bed[3] - max(p.box[3] for p in plate)) / 2
        plate[:] = [replace(p, x=p.x + dx, y=p.y + dy) for p in plate]
    result: list[list[Piece]] = []
    for plate in plates:
        if reserve and any(clearance(p.box, reserve) < gap for p in plate):
            if len(plate) == 1:
                raise ValueError(f"{plate[0].name} overlaps tower after centring")
            mid = len(plate) // 2
            for half in (plate[:mid], plate[mid:]):
                result.extend(pack(half, bed, gap, reserve))
        else:
            result.append(plate)
    return result


def pieces(mesh: trimesh.Trimesh) -> list[trimesh.Trimesh]:
    """Split the already united solid, not the text or filament meshes."""
    count, labels = body_labels(mesh)
    result: list[trimesh.Trimesh] = []
    for i in range(count):
        indices, faces = np.unique(
            np.asarray(mesh.faces, dtype=np.int64)[labels == i], return_inverse=True
        )
        result.append(
            trimesh.Trimesh(
                np.asarray(mesh.vertices, dtype=float)[indices], faces.reshape(-1, 3), process=False
            )
        )
    return result


def inspect_part(part: trimesh.Trimesh, wall: float) -> dict[str, Any]:
    """Report sampled walls and handling risks. No implied strength rating."""
    thickness = check_wall_thickness(part, diagnose(part), wall)
    x, y, z = map(float, part.extents)
    risks: list[str] = []
    if thickness.status != "pass":
        risks.append(thickness.summary)
    if min(x, y) < _SMALL_MM:
        risks.append("small footprint")
    if z > 5 * min(x, y):
        risks.append("tall and slender; check adhesion")
    return {
        "size_mm": [x, y, z],
        "wall": thickness.status,
        "thin_pct": thickness.thin_area_pct,
        "risks": risks,
    }


@dataclass(frozen=True)
class Inspection:
    """The source geometry and optional planned positions of a plate."""

    source: Path
    layout: Path | None


def _assignments(path: Path) -> list[tuple[str, str]]:
    with zipfile.ZipFile(path) as archive:
        nodes = parse_xml(archive.read(MODEL)).findall(".//part")
    result: list[tuple[str, str]] = []
    for node in nodes:
        fields = {
            m.attrib["key"]: m.attrib["value"]
            for m in node.findall("metadata")
            if "key" in m.attrib
        }
        result.append((fields["name"], fields["extruder"]))
    return result


def registered(source: Path, project: Path) -> trimesh.Trimesh:
    """Check all triangles before reusing the original colour interfaces for analysis.

    Studio recentres each volume independently. Unioning those rounded positions can
    create microscopic solids at letter edges or gaps between touching colours.
    Require the same triangles and assignments under one common XY translation.
    """
    before = read_parts(source) or []
    after = read_parts(project) or []
    assignments = _assignments(source)
    if (
        not before
        or not after
        or len(assignments) != len(before)
        or assignments != _assignments(project)
    ):
        raise ValueError("Missing or reassigned volumes")
    offset = np.asarray(after[0].bounds[0], dtype=float) - np.asarray(
        before[0].bounds[0], dtype=float
    )
    offset[2] = 0.0
    for i, (a, b) in enumerate(zip(before, after, strict=True), 1):
        if a.triangles.shape != b.triangles.shape or not np.allclose(
            np.asarray(a.triangles) + offset, b.triangles, rtol=0, atol=0.0001
        ):
            raise ValueError(f"Export changed geometry of volume {i}")
    mesh = load_mesh(source).mesh
    mesh.apply_translation(offset)
    return mesh


def audit(
    project: Path, count: int, machine: Profile, wall: float, inspection: Inspection | None
) -> dict[str, Any]:
    """Match every actual solid once. Never trust planned extents or tower position alone."""
    layout = inspection.layout if inspection else None
    mesh = (
        registered(inspection.source, project)
        if inspection and project_colours(inspection.source)
        else load_mesh(project).mesh
    )
    parts = pieces(mesh)
    if len(parts) != count:
        raise ValueError(f"Expected {count} pieces; sliced project has {len(parts)}")
    bed = reach(machine)
    with zipfile.ZipFile(project) as z:
        data = json.loads(z.read("Metadata/plate_1.json"))
    towers = [rectangle(o["bbox"]) for o in data["bbox_objects"] if o["name"] == "wipe_tower"]
    if not inside(rectangle(data["bbox_all"]), bed) or any(not inside(t, bed) for t in towers):
        raise ValueError("Sliced plate outside common reach")
    expected: dict[str, Piece] = {}
    gap = 0.0
    if layout:
        spec = json.loads(layout.read_text(encoding="utf-8"))
        gap = float(spec["gap"])
        expected = {p.name: p for p in (Piece(**row) for row in spec["parts"])}
        if (
            not math.isfinite(gap)
            or gap <= 0
            or len(expected) != count
            or len(spec["parts"]) != count
            or len(towers) != int(spec["tower"])
        ):
            raise ValueError("Invalid layout count, spacing or prime tower")
    max_z = min(
        float(str(machine["printable_height"])),
        *(float(h) for h in strings(machine, "extruder_printable_height") if h),
        math.inf,
    )
    rows: list[dict[str, Any]] = []
    boxes: list[Rect] = []
    for i, part in enumerate(parts, 1):
        (x, y, z), (r, b, h) = np.asarray(part.bounds, dtype=float).tolist()
        box: Rect = (x, y, r, b)
        name = str(i)
        if layout:
            matches = [
                k
                for k, p in expected.items()
                if max(abs(a - c) for a, c in zip((*box, h), (*p.box, p.height), strict=True))
                < _EXPORT_TOLERANCE
            ]
            if len(matches) != 1:
                raise ValueError(f"Expected one planned part at {box}, found {len(matches)}")
            name = matches[0]
            del expected[name]
        if not inside(box, bed) or abs(z) > _EXPORT_TOLERANCE or h > max_z + 0.01:
            raise ValueError(f"{name}: outside bed or floating")
        if any(
            clearance(box, other) < gap - 0.001 for other in [*towers, *(boxes if layout else [])]
        ):
            raise ValueError(f"{name}: insufficient part or prime tower clearance")
        boxes.append(box)
        row = inspect_part(part, wall)
        if row["wall"] in ("fail", "skipped"):
            raise ValueError(f"{name} at {box}: {row['risks']}")
        rows.append(dict(name=name, box=box, **row))
    return {
        "parts": rows,
        "checked": len(rows),
        "expected": count,
        "reach": bed,
        "towers": towers,
        "tower_gap_mm": min((clearance(box, t) for box in boxes for t in towers), default=None),
        "strength_verified": False,
        "reason": "Individual load and joint strength unverified: single-body solver.",
    }


def page_for(path: Path, report: dict[str, Any]) -> None:
    """A local inspection table, including the limits of the calculation."""
    rows = "".join(
        f"<tr><td>{html.escape(p['name'])}<td>{p['box']}"
        f"<td>{p['wall']}<td>{html.escape(', '.join(p['risks']))}"
        for p in report["parts"]
    )
    path.write_text(
        f"<!doctype html><meta charset=utf-8><title>Plate inspection</title>"
        f"<h1>Geometry {report['checked']}/{report['expected']}</h1><p>{report['reason']}</p>"
        f"<table><tr><th>Piece<th>XY mm<th>Wall<th>Risks{rows}</table>",
        encoding="utf-8",
    )


def finish_plate(  # noqa: PLR0913 (output path and optional layout)
    trial: Trial,
    count: int,
    machine: Profile,
    wall: float,
    destination: Path,
    *,
    inspection: Inspection | None = None,
) -> dict[str, Any]:
    """Publish only support-free plates whose actual geometry passed inspection."""
    report = audit(trial.sliced, count, machine, wall, inspection)
    folder, name = destination.parent, destination.name
    folder.mkdir(parents=True, exist_ok=True)
    page = folder / f"{name}_risk.html"
    page_for(page, report)
    project = folder / f"{name}_sliced.3mf"
    ready = folder / f"{name}_sliced.gcode.3mf"
    shutil.copyfile(trial.sliced, project)
    shutil.copyfile(trial.print_ready, ready)
    notes = [*trial.estimate.warnings, report["reason"]]
    notes.extend(f"{p['name']}: {', '.join(p['risks'])}" for p in report["parts"] if p["risks"])
    return {
        "ready": True,
        "print_ready_file": str(ready),
        "project_file": str(project),
        "risk": dict(report, page=str(page)),
        "warnings": notes,
    }


def rectangle(values: Sequence[float]) -> Rect:
    """Validate a Studio XY rectangle."""
    x, y, r, b = map(float, values)
    return x, y, r, b


def _columns(
    items: Sequence[Piece], bed: Rect, gap: float, reserve: Rect | None
) -> list[list[Piece]]:
    plates: list[list[Piece]] = []
    for item in sorted(items, key=lambda p: (-p.width, -p.depth)):
        if not all(math.isfinite(v) and v > 0 for v in (item.width, item.depth, item.height)):
            raise ValueError("Invalid piece size")
        for plate in [*plates, []]:
            # A new column starts at the right edge. Existing columns grow upward.
            columns = {p.x: max(q.box[3] for q in plate if q.x == p.x) + gap for p in plate}
            columns[max((p.box[2] + gap for p in plate), default=bed[0])] = bed[1]
            for x, y in columns.items():
                candidate = replace(item, x=x, y=y)
                if not inside(candidate.box, bed):
                    continue
                if reserve and clearance(candidate.box, reserve) < gap:
                    continue
                if not plate:
                    plates.append(plate)
                plate.append(candidate)
                break
            else:
                continue
            break
        else:
            raise ValueError(f"{item.name} cannot fit without scaling")
    return plates
