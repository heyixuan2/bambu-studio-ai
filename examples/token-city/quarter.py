"""Prepare a complete quarter from explicit daily totals, without reading local tool histories."""

from __future__ import annotations

import argparse
import json
import math
import re
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import asdict
from pathlib import Path

import city
import numpy as np
from bambu_studio_ai.cad._backend import from_solid
from bambu_studio_ai.color.bambu_3mf import ProjectPart, write_project
from bambu_studio_ai.mesh.threemf import read_parts
from bambu_studio_ai.prepare.batch import Piece, pack, reach
from bambu_studio_ai.prepare.brim import BRIM, without_brim
from bambu_studio_ai.prepare.preview import plate_data, write_page

PALETTE = {
    "yellow": ("#F7D959", "Bambu PLA Matte", "1"),
    "white": ("#FFFFFF", "Bambu PLA Tough+", "2"),
    "grey": ("#898989", "Generic PLA", "2"),
}


def schedule(period: str, source: Path | None) -> dict:
    """Exclude estimated days from peak selection, breaking ties by earliest date."""
    if not re.fullmatch(r"[0-9]{4}-Q[1-4]", period):
        raise ValueError("Expected YYYY-Q1 through YYYY-Q4")
    year = int(period[:4])
    first = 3 * int(period[-1]) - 2
    days = {}
    for month in range(first, first + 3):
        places, _ = city.cells(year, month)
        for day, (row, col) in places.items():
            key = f"{year:04}-{month:02}-{day:02}"
            days[key] = dict(row=row + 1, column=col + 1, tokens=100 + (day * 37 + month * 11) % 900, estimated=False)
    if source:
        records = json.loads(source.read_text(encoding="utf-8"))
        if not isinstance(records, dict) or set(records) != set(days):
            raise ValueError("Provide exactly one record per day of the quarter")
        for key, record in records.items():
            if (
                not isinstance(record, dict)
                or type(record.get("tokens")) is not int
                or not 0 <= record["tokens"] <= 10**18
                or type(record.get("estimated")) is not bool
            ):
                raise ValueError(f"Invalid tokens or estimated flag for {key}")
            days[key].update(tokens=record["tokens"], estimated=record["estimated"])
    else:
        days[max(days)].update(estimated=True, tokens=1000)
    peaks = set()
    for month in range(first, first + 3):
        eligible = [key for key, d in days.items() if int(key[5:7]) == month and not d["estimated"]]
        if not eligible:
            raise ValueError("A month has no observed peak")
        peaks.add(max(eligible, key=lambda key: days[key]["tokens"]))
    maximum = max(1, max(d["tokens"] for d in days.values()))
    for key, d in days.items():
        d.update(peak=key in peaks, height_mm=max(5.4, round(400 * math.sqrt(d["tokens"] / maximum)) / 5))
    return days


def solids(piece: Piece, days: dict, gap: float):
    """Produce one or two coloured volumes belonging to one physical piece."""
    if piece.name in days:
        day = days[piece.name]
        block = city.tower(day["height_mm"])
        if day["peak"]:
            top, foot = block.split_by_plane([0, 0, 1], city.FOOT)
            return {"yellow": top, "white": foot}
        return {"white": block}
    body, letters = city.board(int(piece.name[:4]), int(piece.name[5:]), gap, "TOKEN CITY {year}")
    return {"grey": body, "white": letters}


def check_volumes(project: Path, parts: list[ProjectPart]) -> None:
    """Check colour, shape bounds and Z split of every exported volume."""
    actual = read_parts(project) or []
    with zipfile.ZipFile(project) as file:
        nodes = ET.fromstring(file.read("Metadata/model_settings.config")).findall(".//part")
    for part, mesh, node in zip(parts, actual, nodes, strict=True):
        attr = {m.get("key"): m.get("value") for m in node.findall("metadata")}
        if (
            attr.get("name") != part.name
            or attr.get("extruder") != str(part.filament)
            or not np.allclose(mesh.bounds, [part.vertices.min(0), part.vertices.max(0)], atol=0.01)
        ):
            raise ValueError(f"Sliced volume changed: {part.name}")


def generate(args, folder: Path, run, say) -> dict:
    """Run the real prepare pipeline separately on every packed plate."""
    import prepare
    import results
    import slice as cli

    days = schedule(args.period, args.daily)
    gap = results.calibrated_gap(args.use_fit, "H2D") if args.use_fit is not None else 0.3
    months = sorted({key[:7] for key in days})
    pieces = [Piece(k, *city.BOARD_SIZE) for k in months] + [
        Piece(k, city.TOWER, city.TOWER, city.FOOT + d["height_mm"]) for k, d in days.items()
    ]
    _, library, _ = cli.load_library(as_json=False)
    if library is None:
        raise ValueError("Need Studio with H2D profiles")
    left, front, right, back = reach(library.flatten("machine", "Bambu Lab H2D 0.4 nozzle"))
    spacing = getattr(args, "spacing", 6.0)
    plates = pack(pieces, (left + 20, front + 16, right - 20, back - 16), spacing, (185, 265, 250, 316))
    summary = dict(period=args.period, synthetic=not args.daily, gap_mm=gap, days=days, boards={}, plates=[])
    if sorted(p.name for plate in plates for p in plate) != sorted([*months, *days]):
        raise ValueError("Missing or duplicated assembly pieces")
    for number, plate in enumerate(plates, 1):
        stem = folder / f"{args.period}-{number}"
        volumes = []
        for p in plate:
            centre = [p.x + p.width / 2, p.y + p.depth / 2, 0.0]
            (days if p.name in days else summary["boards"]).setdefault(p.name, {}).update(
                plate=number, xy_mm=centre[:2]
            )
            for color, shape in solids(p, days, gap).items():
                volumes.append((p.name, color, shape.translate(centre)))
        palette = [key for key in PALETTE if any(c == key for _, c, _ in volumes)]
        parts = [
            ProjectPart(f"{name}-{color}", *from_solid(shape), palette.index(color) + 1)
            for name, color, shape in volumes
        ]
        model = stem.with_suffix(".3mf")
        model.write_bytes(write_project(parts, [PALETTE[c][0] for c in palette], stem.name))
        layout = stem.with_suffix(".layout.json")
        layout.write_text(
            json.dumps(dict(gap=spacing, tower=len(palette) > 1, parts=list(map(asdict, plate)))), encoding="utf-8"
        )
        card = stem.with_suffix(".json")
        size = [
            max(p.box[2] for p in plate) - min(p.x for p in plate),
            max(p.box[3] for p in plate) - min(p.y for p in plate),
            max(p.height for p in plate),
        ]
        card.write_text(
            json.dumps(dict(name=stem.name, printer="H2D", bodies=len(plate), size_mm=size, nozzle=0.4)),
            encoding="utf-8",
        )
        options = [
            str(model),
            "--card",
            str(card),
            "--layout",
            str(layout),
            "--plate",
            "Textured PEI Plate",
            "--set",
            "support_type=tree(auto)",
            *[word for name, value in BRIM.items() for word in ("--set", f"{name}={value}")],
            "--filaments",
            *[PALETTE[c][1] for c in palette],
            "--nozzle-map",
            ",".join(PALETTE[c][2] for c in palette),
            *(["--tower-xy", "191", "273"] if len(palette) > 1 else []),
        ]
        if args.ams_snapshot:
            options.extend(["--ams-snapshot", str(args.ams_snapshot)])
        if args.ams:
            options.append("--ams")
        result = run(prepare.main, options, argparse.Namespace(json=True))
        project = Path(result.get("project_file", folder / f"{stem.name}_sliced.3mf"))
        check_volumes(project, parts)
        coverage = check_paths(project, days, number, palette)
        check_brims(project, days, number)
        summary["plates"].append(
            dict(project=str(project), pieces=len(plate), volumes=len(parts), paths=coverage, result=result)
        )
        say(f"Plate {number}: {len(plate)} pieces, {coverage['layers']} layers. See {result['risk']['page']}")
    preview = assembly_preview(summary, folder)
    summary["preview_file"] = str(preview.resolve())
    say(f"Preview before opening Studio: {preview.resolve()}")
    manifest = folder / f"{args.period}-assembly.json"
    summary["output_file"] = str(manifest)
    manifest.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    say(f"{len(pieces)} pieces. Assembly (estimated days marked): {manifest}")
    return summary


def assembly_preview(summary: dict, folder: Path) -> Path:
    """Add verified assembly locations to the local preview without including totals."""
    views = []
    for plate in summary["plates"]:
        result = plate["result"]
        view = plate_data(Path(plate["project"]), result["risk"])
        view["synthetic"] = summary["synthetic"]
        for item in view["parts"]:
            day = summary["days"].get(item["name"])
            if day:
                item["assembly"] = {k: day[k] for k in ("row", "column", "peak", "estimated")}
                item["assembly"]["foot"] = city.FOOT
        if len(summary["plates"]) > 1:
            write_page(Path(result["preview_file"]), [view])
        views.append(view)
    if len(views) == 1:
        preview = Path(summary["plates"][0]["result"]["preview_file"])
    else:
        preview = folder / f"{summary['period']}_risk.html"
    write_page(preview, views)
    return preview


def check_brims(project: Path, days: dict, number: int) -> None:
    """Refuse a plate on which any tower, tall or short, has no brim around its foot."""
    half = city.TOWER / 2 - 0.6  # the foot's lower edge is chamfered
    feet = {}
    for key, d in days.items():
        if d.get("plate") == number:
            x, y = d["xy_mm"]
            feet[key] = (x - half, y - half, x + half, y + half)
    loose = without_brim(project, feet)
    if loose:
        raise ValueError(f"No brim around {len(loose)} towers, e.g. {loose[0]}")


def check_paths(project: Path, days: dict, number: int, palette: list[str]) -> dict:
    """Check outer-wall extrusion for every tower layer in Studio's 0.2 mm output."""
    selected = {key: d for key, d in days.items() if d.get("plate") == number}
    seen = {key: set() for key in selected}
    cells = {}
    for key, d in selected.items():
        x, y = d["xy_mm"]
        for i in range(int(x - 6) // 12, int(x + 6) // 12 + 1):
            for j in range(int(y - 6) // 12, int(y + 6) // 12 + 1):
                cells.setdefault((i, j), []).append(key)
    layer = 0
    tool = None
    outer = False
    movement = re.compile(rb"G1 X([0-9.]+) Y([0-9.]+) E([0-9.]+)")
    with zipfile.ZipFile(project) as archive, archive.open("Metadata/plate_1.gcode") as lines:
        for line in lines:
            if line.startswith(b"; Z_HEIGHT: "):
                z = float(line.split()[-1])
                layer = round(z * 5)
                if not math.isclose(z, layer / 5, abs_tol=0.001):
                    raise ValueError("Unexpected layer height")
            elif line.startswith(b"T"):
                change = re.match(rb"T([0-9]+)\b", line)
                if change:
                    # T indexes the project palette from zero, never a nozzle or AMS tray.
                    index = int(change[1])
                    tool = palette[index] if index < len(palette) else None
            elif line.startswith(b"; FEATURE:"):
                outer = line.strip() == b"; FEATURE: Outer wall"
            elif outer and (move := movement.match(line)) and float(move[3]) > 0:
                x, y = float(move[1]), float(move[2])
                for key in cells.get((int(x) // 12, int(y) // 12), []):
                    day = selected[key]
                    cx, cy = day["xy_mm"]
                    if max(abs(cx - x), abs(cy - y)) <= 6:
                        expected = "yellow" if day["peak"] and layer > round(city.FOOT * 5) else "white"
                        if tool != expected:
                            raise ValueError(f"{key}: expected {expected} at layer {layer}, saw {tool}")
                        seen[key].add(layer)
    for key, d in selected.items():
        required = set(range(1, 1 + round((d["height_mm"] + city.FOOT) * 5)))
        if seen[key] != required:
            raise ValueError(f"{key}: missing or extra tower layers {sorted(required ^ seen[key])[:8]}")
    return {"layers": layer, "white_feet": len(seen), "yellow_bodies": sum(d["peak"] for d in selected.values())}
