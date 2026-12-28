#!/usr/bin/env python3
"""
Check that a model is the part that was asked for: size, holes, pieces, walls, outline.

    python3 scripts/verify.py model.stl --card card.json
    python3 scripts/verify.py model.stl --photo photo.png

The print card is a small JSON file written before modelling starts:

    {"name": "headphone hook", "size_mm": [84, 28, 54], "tolerance_mm": 0.2,
     "holes": [{"diameter_mm": 4.5, "count": 2, "through": true}],
     "bodies": 1, "min_wall_mm": 2, "printer": "A1", "material": "PLA"}

Leave out what the user didn't ask for. For a figure, "longest_mm" alone is enough.
scripts/analyze.py answers a different question: whether the model can be printed.

Exit codes: 0 everything on the card is met, 1 something isn't (go back to modelling),
2 bad arguments or card, 3 a Python package is missing.
"""

import argparse
import json
import sys
from pathlib import Path

from common import (
    EXIT_CONFIG,
    EXIT_DEPENDENCY,
    EXIT_FAILED,
    EXIT_OK,
    report_failure,
    use_utf8_stdio,
)


def build_parser():
    p = argparse.ArgumentParser(
        description="Check that a model is the part that was asked for.",
        epilog="Exit codes: 0 everything asked for is there, 1 something is missing or wrong, "
               "2 bad arguments or card, 3 a Python package is missing.")
    p.add_argument("model", type=Path, help="mesh file in millimetres (STL, 3MF, OBJ, GLB)")
    p.add_argument("--card", type=Path, help="print card (JSON) with the wanted size and holes")
    p.add_argument("--photo", type=Path,
                   help="photo of the object on a plain background: compares outlines "
                        "(experimental, only a hint)")
    p.add_argument("--json", action="store_true", help="one JSON result on stdout")
    return p


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.card and not args.photo:
        parser.error("give a print card (--card), a photo (--photo) or both")

    def fail(message, code, kind="failed"):
        return report_failure(message, code, as_json=args.json, kind=kind)

    for path in filter(None, (args.model, args.card, args.photo)):
        if not path.is_file():
            return fail(f"File not found: {path}", EXIT_CONFIG, "not_found")
    try:
        from bambu_studio_ai.mesh import MeshLoadError, load_mesh
        from bambu_studio_ai.verify.card import CardError, read_card
        from bambu_studio_ai.verify.compare import compare
        from bambu_studio_ai.verify.silhouette import PhotoError, match_photo, save_overlay

        card = read_card(args.card) if args.card else None
        mesh = load_mesh(args.model).mesh
        findings = compare(mesh, card) if card else []
        match = overlay = None
        if args.photo:
            match = match_photo(mesh, args.photo)
            overlay = args.model.with_name(f"{args.model.stem}_outline.png")
            save_overlay(match, overlay)
    except ImportError as e:
        return fail(f"{e.name or e} is not installed. Run: pip install -r requirements.txt",
                    EXIT_DEPENDENCY, "dependency")
    except (CardError, PhotoError) as e:
        return fail(str(e), EXIT_CONFIG, "bad_input")
    except (MeshLoadError, OSError) as e:
        return fail(str(e), EXIT_FAILED)

    out = sys.stderr if args.json else sys.stdout
    passed = all(finding.passed for finding in findings)
    for finding in findings:
        print(f"{'✅' if finding.passed else '❌'} {finding.requirement}: found {finding.found}",
              file=out)
    if match:
        print(f"ℹ️  Outline overlaps the photo by {match.overlap:.0%} at best (seen from "
              f"{match.azimuth}°, {match.elevation}° up). Show the user {overlay}; "
              "only they can say whether it looks right.", file=out)
    if findings and not passed:
        print("🔧 Fix the model and check again; don't rescale or fill to make it pass.", file=out)
    if args.json:
        print(json.dumps({
            "passed": passed if card else None,
            "checks": [{"requirement": f.requirement, "passed": f.passed, "found": f.found}
                       for f in findings],
            "photo": match and {"overlap": round(match.overlap, 3), "azimuth": match.azimuth,
                                "elevation": match.elevation, "overlay": str(overlay)},
        }, ensure_ascii=False))
    return EXIT_OK if passed else EXIT_FAILED


if __name__ == "__main__":
    use_utf8_stdio()
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
