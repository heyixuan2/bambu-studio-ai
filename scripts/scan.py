#!/usr/bin/env python3
"""
Turn a video around an object, or photos of it, into a closed model (macOS, experimental).

    python3 scripts/scan.py walkaround.mov --height 82 -o figure.stl
    python3 scripts/scan.py photos/ --height 82 -o figure.stl

--height is how tall the real object is as it stands, in mm: pictures alone don't show size.
Everything runs on this Mac; no pictures are uploaded. How to film: references/scan.md.

The result is a copy of the outer surface. Check it with verify.py and look at it before
printing: shiny, transparent, plain-coloured and very thin things come out wrong.

Exit codes: 0 saved, 1 no usable model, 2 bad arguments, 3 not a Mac that can do this.
"""

import argparse
import json
import sys
import tempfile
from pathlib import Path

from common import (
    EXIT_CONFIG,
    EXIT_DEPENDENCY,
    EXIT_FAILED,
    EXIT_OK,
    home_dir,
    positive_number,
    report_failure,
    use_utf8_stdio,
)

DEFAULT_TIMEOUT_S = 1800
DEFAULT_FRAMES = 80
FEWEST_PICTURES = 20
FORMATS = (".stl", ".3mf", ".obj", ".ply")
#: More patched surface than this means a side of the object was never seen.
PATCHED_WARN_PCT = 5


def build_parser():
    p = argparse.ArgumentParser(
        description="Turn a video around an object, or photos of it, into a closed model "
                    "(macOS only, experimental).",
        epilog="Exit codes: 0 saved, 1 no usable model, 2 bad arguments, "
               "3 not a Mac that can do this.")
    p.add_argument("source", type=Path, help="video (.mov, .mp4) or a folder of photos")
    p.add_argument("--height", type=positive_number, required=True, metavar="MM",
                   help="real height of the object as it stands")
    p.add_argument("-o", "--output", type=Path, help="mesh to write (default: <source>_scan.stl)")
    p.add_argument("--frames", type=int, default=DEFAULT_FRAMES, metavar="N",
                   help=f"frames to use from a video (default {DEFAULT_FRAMES})")
    p.add_argument("--detail", choices=("preview", "reduced", "medium", "full"), default="reduced",
                   help="more detail takes longer (default: reduced)")
    p.add_argument("--isolate", action="store_true",
                   help="let macOS cut the object out of each picture; try it if the "
                        "surroundings end up in the model")
    p.add_argument("--timeout", type=positive_number, default=DEFAULT_TIMEOUT_S, metavar="SECONDS")
    p.add_argument("--json", action="store_true", help="one JSON result on stdout")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        from bambu_studio_ai.scan import capture
        from bambu_studio_ai.scan.clean import ScanError
    except ImportError as e:
        return report_failure(f"{e.name or e} is not installed. Run: pip install -r requirements.txt",
                              EXIT_DEPENDENCY, as_json=args.json, kind="dependency")
    args.output = args.output or args.source.with_name(f"{args.source.stem}_scan.stl")
    problem = argument_problem(args, capture)
    if problem:
        return report_failure(problem, EXIT_CONFIG, as_json=args.json, kind="arguments")
    try:
        result = scan(args, capture)
    except capture.CaptureUnavailableError as e:
        return report_failure(f"Can't scan here: {e}.", EXIT_DEPENDENCY, as_json=args.json,
                              kind="unavailable")
    except (capture.CaptureError, ScanError, OSError) as e:
        return report_failure(f"No usable model: {e}. See references/scan.md for how to film it.",
                              EXIT_FAILED, as_json=args.json, kind="scan")
    if args.json:
        print(json.dumps(result))
    return EXIT_OK


def argument_problem(args, capture):
    if args.output.suffix.lower() not in FORMATS:
        return f"--output must end in {', '.join(FORMATS)}"
    if args.source.is_dir():
        photos = pictures_in(args.source, capture)
        if len(photos) < FEWEST_PICTURES:
            return f"{args.source} has {len(photos)} photos; at least {FEWEST_PICTURES} are needed"
    elif not args.source.is_file():
        return f"{args.source} doesn't exist"
    elif args.source.suffix.lower() not in capture.VIDEOS:
        return f"{args.source.name} is not a video (.mov, .mp4) or a folder of photos"
    elif args.frames < FEWEST_PICTURES:
        return f"--frames must be at least {FEWEST_PICTURES}"
    return None


def pictures_in(folder, capture):
    return [path for path in folder.iterdir() if path.suffix.lower() in capture.PHOTOS]


def scan(args, capture):
    from bambu_studio_ai.mesh import load_mesh, save_mesh
    from bambu_studio_ai.scan.clean import clean

    def say(text):
        print(text, file=sys.stderr if args.json else sys.stdout, flush=True)

    program = capture.helper(Path(home_dir()) / "cache")
    with tempfile.TemporaryDirectory(prefix="bsa_scan_") as scratch:
        pictures = args.source
        if not args.source.is_dir():
            pictures = Path(scratch) / "frames"
            count = capture.frames_from_video(program, args.source, pictures, args.frames)
            say(f"🎞️  Took the {count} sharpest frames from {args.source.name}")
        else:
            count = len(pictures_in(args.source, capture))
        say(f"📷 Building a model from {count} pictures (a few minutes) ...")
        shown = [0]

        def progress(share):
            if share * 100 >= shown[0] + 25:
                shown[0] = int(share * 4) * 25
                say(f"   {shown[0]} %")

        raw = capture.build_model(program, pictures, Path(scratch) / "model", detail=args.detail,
                                  isolate=args.isolate, timeout=args.timeout, progress=progress)
        cleaned = clean(load_mesh(raw).mesh, args.height)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    save_mesh(cleaned.mesh, args.output)
    size = [round(float(edge), 1) for edge in cleaned.mesh.extents]
    say(f"✅ Closed model, {size[0]} x {size[1]} x {size[2]} mm")
    notes = ["Experimental: compare it with the real object (preview.py, verify.py) before printing."]
    if cleaned.patched_pct > PATCHED_WARN_PCT:
        notes.append(f"{cleaned.patched_pct:.0f} % of the surface was never seen and is a flat patch; "
                     "film that side too.")
    for note in notes:
        say(f"⚠️  {note}")
    say(f"➡️ Use this file: {args.output}")
    return {"file": str(args.output), "size_mm": size, "pictures": count,
            "ground_removed": cleaned.ground_removed, "patched_pct": round(cleaned.patched_pct, 1),
            "warnings": notes}


if __name__ == "__main__":
    use_utf8_stdio()
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
