#!/usr/bin/env python3
"""
Run modelling code you wrote and save the part as a closed, print-ready mesh.

    python3 scripts/cad.py hook.py -o hook.stl
    python3 scripts/cad.py cat.py -o cat.stl        # imports bpy: runs inside Blender

The script leaves its shape in a variable called `result`:

    from build123d import *                          # exact CAD, also writes a STEP file
    result = Box(40, 20, 5) - Pos(10, 0, 0) * Cylinder(2.25, 5)

    import manifold3d as m3d                         # always installed with this skill
    result = m3d.Manifold.cube([40, 20, 5], True) - m3d.Manifold.cylinder(10, 2.25, center=True)

A trimesh mesh works too. For several parts to print separately, make `result` a dict of
named shapes. To print them as ONE object in several colours (AMS), name the colours too:

    result = {"sign": sign - letters, "letters": letters}
    colors = {"sign": "#1B2A41", "letters": "white"}

That writes one Bambu Studio project (.3mf) with a filament per colour, for prepare.py. Letters
and numbers come from bambu_studio_ai.cad.lettering. A script that imports `bpy` runs in
Blender (1 unit = 1 mm) and needs no `result`: every visible object is joined into one part. References: references/cad.md.

The code runs as you, with your files and network, like any script. Only run code that you
wrote for this task or have read.

Exit codes: 0 saved, 1 the script failed or its shape isn't a closed solid, 2 bad arguments,
3 Blender or a Python package is missing.
"""

import argparse
import json
import re
import sys
from pathlib import Path

from common import (
    EXIT_CONFIG,
    EXIT_DEPENDENCY,
    EXIT_FAILED,
    EXIT_OK,
    find_blender,
    positive_number,
    report_failure,
    use_utf8_stdio,
)

DEFAULT_TIMEOUT_S = 300
#: Parts that share less than this only touch; rounding makes it a little more than nothing.
OVERLAP_MM3 = 1.0
FORMATS = (".stl", ".3mf", ".obj", ".ply")


def build_parser():
    p = argparse.ArgumentParser(
        description="Run a modelling script and save its part as a closed mesh in millimetres.",
        epilog="Exit codes: 0 saved, 1 the script failed or its shape isn't a closed solid, "
               "2 bad arguments, 3 Blender or a Python package is missing.")
    p.add_argument("script", type=Path, help="Python file that leaves its shape in `result`, "
                                             "or a Blender script (imports bpy)")
    p.add_argument("-o", "--output", type=Path,
                   help="mesh to write: .stl, .3mf, .obj or .ply (default: <script>.stl; "
                        "with `colors` always a .3mf)")
    p.add_argument("--timeout", type=positive_number, default=DEFAULT_TIMEOUT_S, metavar="SECONDS",
                   help=f"stop the script after this long (default {DEFAULT_TIMEOUT_S})")
    p.add_argument("--json", action="store_true", help="one JSON result on stdout")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    output = args.output or args.script.with_suffix(".stl")

    def fail(message, code, kind="failed"):
        return report_failure(message, code, as_json=args.json, kind=kind)

    if not args.script.is_file():
        return fail(f"File not found: {args.script}", EXIT_CONFIG, "not_found")
    if output.suffix.lower() not in FORMATS:
        return fail(f"Can't write {output.suffix or 'a file without a suffix'}; use "
                    f"{', '.join(FORMATS)}", EXIT_CONFIG, "bad_input")
    try:
        from bambu_studio_ai.cad.build import (
            BuildError,
            MissingPackageError,
            build,
            uses_blender,
        )
    except ImportError as e:
        return fail(f"{e.name or e} is not installed. Run: pip install -r requirements.txt",
                    EXIT_DEPENDENCY, "dependency")
    try:
        blender = find_blender() if uses_blender(args.script) else ""
        if blender is None:
            return fail("This script needs Blender. Install it from https://www.blender.org/download/ "
                        "or write the part with build123d or manifold3d instead.",
                        EXIT_DEPENDENCY, "dependency")
        print(f"🔧 Running {args.script.name}{' in Blender' if blender else ''}...", file=sys.stderr)
        pieces = build(args.script, [blender], args.timeout)
        if pieces[0].parts:
            if args.output and output.suffix.lower() != ".3mf":
                return fail("A part in several colors is saved as one Bambu Studio project: "
                            f"use -o {output.with_suffix('.3mf').name}", EXIT_CONFIG, "bad_input")
            output = output.with_suffix(".3mf")
        parts = [save(piece, output) for piece in pieces]
    except MissingPackageError as e:
        return fail(f"The script needs {e.package}, which is not installed. "
                    f"Ask the user, then run: pip install {e.package}",
                    EXIT_DEPENDENCY, "dependency")
    except (BuildError, OSError) as e:
        return fail(str(e), EXIT_FAILED)

    out = sys.stderr if args.json else sys.stdout
    for part in parts:
        size = " x ".join(f"{edge:.2f}" for edge in part["size_mm"])
        print(f"✅ {part['file']}: {size} mm, {part['volume_cm3']:.2f} cm3, closed", file=out)
        for filament in part["filaments"]:
            print(f"   {describe_filament(filament)}", file=out)
        if part["overlap_mm3"] > OVERLAP_MM3:
            print(f"⚠️  Its parts overlap by {part['overlap_mm3']:.0f} mm3, so the slicer decides the "
                  "color there. Cut one out of the other: board - letters.", file=out)
        if part["bodies"] > 1:
            print(f"⚠️  It consists of {part['bodies']} pieces that don't touch each other; loose "
                  "pieces fall over or print in mid-air.", file=out)
        for key, label in (("step", "Exact CAD shape"), ("coloured", "With colours, for colorize")):
            if part[key]:
                print(f"   {label}: {part[key]}", file=out)
    if args.json:
        print(json.dumps({"parts": parts}, ensure_ascii=False))
    elif len(parts) == 1:
        print(f"➡️ Use this file: {parts[0]['file']}")
    return EXIT_OK


def save(piece, output):
    """Write one part and its extra files; return what was written."""
    name = re.sub(r"[^\w-]+", "_", piece.name)
    path = output.with_name(f"{output.stem}_{name}{output.suffix}") if name else output
    path.parent.mkdir(parents=True, exist_ok=True)
    if piece.parts:
        filaments = write_coloured(piece, path)
    else:
        filaments = []
        piece.solid.export(path)
    step = coloured = None
    if piece.step:
        step = path.with_suffix(".step")
        step.write_bytes(piece.step)
    if piece.coloured:
        coloured = path.with_suffix(".glb")
        piece.coloured.export(coloured)
    return {
        "name": piece.name or path.stem,
        "file": str(path),
        "size_mm": [round(float(edge), 3) for edge in piece.solid.extents],
        "volume_cm3": round(float(piece.solid.volume) / 1000, 3),
        "bodies": piece.bodies,
        "filaments": filaments,
        "overlap_mm3": round(piece.overlap_mm3, 1),
        "step": step and str(step),
        "coloured": coloured and str(coloured),
    }


def write_coloured(piece, path):
    """Write one object in several filaments; return its filaments, one per colour."""
    from bambu_studio_ai.color import Filament, ProjectPart, nearest_filaments, write_project
    from colorize.bambu_map import load_bambu_palette

    colours = list(dict.fromkeys(part.colour for part in piece.parts))
    path.write_bytes(write_project(
        [ProjectPart(part.name, part.vertices, part.faces, colours.index(part.colour) + 1)
         for part in piece.parts], colours, path.stem))
    catalogue = [Filament(entry["line"], entry["name"], entry["hex"]) for entry in load_bambu_palette()]
    return [
        {
            "slot": slot,
            "color": colour,
            "parts": [part.name for part in piece.parts if part.colour == colour],
            "suggested_filament": match and {
                "line": match.filament.line, "name": match.filament.name,
                "hex": match.filament.hex, "delta_e": match.delta_e},
        }
        for slot, (colour, match) in enumerate(
            zip(colours, nearest_filaments(colours, catalogue), strict=True), 1)
    ]


def describe_filament(filament):
    match = filament["suggested_filament"]
    hint = f", nearest Bambu filament: {match['line']} {match['name']}" if match else ""
    return f"Filament {filament['slot']} {filament['color']}: {', '.join(filament['parts'])}{hint}"


if __name__ == "__main__":
    use_utf8_stdio()
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
