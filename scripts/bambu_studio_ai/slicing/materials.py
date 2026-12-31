"""Indexed project materials and explicit dual-nozzle routing."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .multicolor import MARKER, points_mm, project_colours
from .profiles import Profile, ProfileLibrary
from .resolve import ResolveError, find_filament

SETTINGS = "Metadata/project_settings.config"
MODEL = "Metadata/model_settings.config"
INFO = "Metadata/slice_info.config"
CODE = "Metadata/plate_1.gcode"


@dataclass(frozen=True)
class Materials:
    """Profiles in project order, with optional 1-based extruders and tower origin."""

    profiles: tuple[Profile, ...]
    sides: tuple[str, ...] = ()
    tower: tuple[float, ...] = ()

    @property
    def names(self) -> list[str]:
        """Full Studio profile names."""
        return [str(p["name"]) for p in self.profiles]


def options(parser: argparse.ArgumentParser) -> None:
    """Shared arguments for slice and prepare."""
    parser.add_argument("--filaments", nargs="+", help="one preset per project index in order")
    parser.add_argument("--nozzle-map", help="H2D extruders in project order, e.g. 1,2,2")
    parser.add_argument("--tower-xy", type=float, nargs=2, metavar=("X", "Y"))


def resolve(args: argparse.Namespace, library: ProfileLibrary, machine: str) -> Materials | None:
    """Reject partial plans before starting Studio."""
    if args.filaments is None and args.nozzle_map is None and args.tower_xy is None:
        return None
    colours = project_colours(Path(args.model))
    if not colours or not args.filaments or len(args.filaments) != len(colours) or args.material:
        raise ResolveError(
            "Supply one --filaments preset per skill project index, without --material"
        )
    profile = library.flatten("machine", machine)
    sides = tuple(args.nozzle_map.split(",")) if args.nozzle_map is not None else ()
    if sides and (
        len(sides) != len(colours)
        or set(sides) - {"1", "2"}
        or profile.get("printer_model") != "Bambu Lab H2D"
    ):
        raise ResolveError("Expected one H2D extruder (1 left, 2 right) per filament")
    coordinates: list[float] = args.tower_xy or []
    tower = tuple(coordinates)
    if tower and (not sides or any(not 0 <= v < 1000 for v in tower)):
        raise ResolveError("Tower placement requires a valid nozzle map and coordinates")
    return Materials(
        tuple(find_filament(library, (machine, profile), name)[1] for name in args.filaments),
        sides,
        tower,
    )


def grouped(
    source: Path,
    target: Path,
    native: Path,
    machine: Profile,
    plan: Materials,
    colours: tuple[str, ...],
) -> None:
    """Build a fresh target project, retaining the multipart geometry and its assignments."""
    points = points_mm(machine["printable_area"])
    centre = [(min(a) + max(a)) / 2 for a in zip(*points)]
    zero = [str(int(side) - 1) for side in plan.sides]
    with zipfile.ZipFile(native) as studio:
        config: dict[str, object] = json.loads(studio.read(SETTINGS))
    if config.get("printer_model") != machine["printer_model"] or config.get(
        "filament_colour"
    ) != list(colours):
        raise ValueError("Native project does not match requested machine and palette")
    config.update(
        filament_colour=colours,
        filament_map_mode="Manual",
        filament_map=plan.sides,
        filament_nozzle_map=zero,
        filament_map_2=zero,
    )
    if plan.tower:
        config.update(wipe_tower_x=[str(plan.tower[0])], wipe_tower_y=[str(plan.tower[1])])
    with zipfile.ZipFile(source) as old, zipfile.ZipFile(target, "w") as new:
        for entry in old.infolist():
            key = entry.filename
            if key == MARKER:
                continue
            data = old.read(entry)
            if key == SETTINGS:
                data = json.dumps(config).encode()
            if key == "3D/3dmodel.model":
                data, count = re.subn(
                    rb'(<item [^>]*transform="(?:[^ ]+ ){9})[^ ]+ [^ ]+ ',
                    lambda m: m[1] + f"{centre[0]} {centre[1]} ".encode(),
                    data,
                )
                if count != 1:
                    raise ValueError("Expected one multipart build item")
            if key == MODEL:
                root = ET.fromstring(data)
                (plate,) = root.findall("plate")
                for index, (name, value) in enumerate(
                    (
                        ("filament_map_mode", "Manual"),
                        ("filament_maps", " ".join(plan.sides)),
                        ("filament_volume_maps", " ".join(["0"] * len(zero))),
                    )
                ):
                    if plate.find(f"metadata[@key='{name}']") is not None:
                        raise ValueError("Conflicting plate routing")
                    plate.insert(index, ET.Element("metadata", key=name, value=value))
                data = ET.tostring(root, encoding="utf-8").replace(b" />", b"/>")
            new.writestr(entry, data)


def verify(
    path: Path, plan: Materials, machine: Profile, colours: tuple[str, ...], bed: str
) -> bytes:
    """Require independent agreement with Studio's actual slice before exporting either file."""
    with zipfile.ZipFile(path) as archive:
        cfg: dict[str, Any] = json.loads(archive.read(SETTINGS))  # Studio project JSON
        (plate,) = ET.fromstring(archive.read(INFO)).findall("plate")
        code = archive.read(CODE)
        if [n for n in archive.namelist() if n.endswith(".gcode")] != [CODE] or hashlib.md5(
            code, usedforsecurity=False
        ).hexdigest() != archive.read(CODE + ".md5").decode().strip().lower():
            raise ValueError("Unexpected plate count or G-code checksum")
        fields = dict(re.findall(r"^; (\w+) = (.*)$", code.decode(), re.M))
        ids = [str(p["filament_id"]) for p in plan.profiles]
        expected: dict[str, Any] = {
            "filament_ids": ids,
            "filament_settings_id": plan.names,
            "filament_colour": list(colours),
            "printer_model": machine["printer_model"],
            "nozzle_diameter": machine["nozzle_diameter"],
        }
        if bed:
            expected["curr_bed_type"] = bed
        if plan.sides:
            zero = [str(int(n) - 1) for n in plan.sides]
            expected.update(
                filament_map=list(plan.sides),
                filament_map_mode="Manual",
                filament_map_2=zero,
                filament_nozzle_map=zero,
            )
            for axis, position in zip("xy", plan.tower):
                key = f"wipe_tower_{axis}"
                if float(cfg[key][0]) != position or float(fields[key]) != position:
                    raise ValueError("Prime tower moved")

            for xml in (plate, ET.fromstring(archive.read(MODEL)).find("plate")):
                if xml is None or [
                    e.get("value") for e in xml.findall("metadata[@key='filament_maps']")
                ] != [" ".join(plan.sides)]:
                    raise ValueError("Missing or conflicting plate map")
        for key, value in expected.items():
            raw = fields.get(key, "")
            actual = (
                next(
                    csv.reader(
                        [raw],
                        delimiter=","
                        if key
                        in (
                            "nozzle_diameter",
                            "filament_map",
                            "filament_map_2",
                            "filament_nozzle_map",
                        )
                        else ";",
                    )
                )
                if isinstance(value, list)
                else raw
            )
            if cfg.get(key) != value or actual != value:
                raise ValueError(
                    f"{key}: expected {value}, project {cfg.get(key)}, G-code {actual}"
                )
        nozzles = {n.attrib["id"]: n.attrib["extruder_id"] for n in plate.findall("nozzle")}
        if plan.sides and (
            len(nozzles) != len(plate.findall("nozzle")) or sorted(nozzles.values()) != ["1", "2"]
        ):
            raise ValueError("Unverifiable dual nozzles")
        used = sorted(plate.findall("filament"), key=lambda f: int(f.attrib["id"]))
        if len(used) != len(ids):
            raise ValueError("Missing or extra filament in slice")
        for i, f in enumerate(used):
            if (f.get("id"), f.get("tray_info_idx"), f.get("color")) != (
                str(i + 1),
                ids[i],
                colours[i],
            ) or (plan.sides and nozzles[f.attrib["group_id"]] != plan.sides[i]):
                raise ValueError(f"Unexpected sliced material or nozzle at index {i + 1}")
        return code
