#!/usr/bin/env python3
"""
Show where a sliced part is weak and which supports break it when they come off.

    python3 scripts/slice.py model.stl --printer A1 --set enable_support=1
    python3 scripts/risk.py model_sliced.3mf

Reads the real supports out of the sliced file, calculates what happens when each one is
pulled off, and writes a 3D page (HTML, opens in any browser). Everything runs on this
computer. The answer is one of:

    breaks       at least one support breaks the part even if it barely sticks: change the
                 model, the orientation or the supports before printing
    risky        it depends on how hard the supports stick
    ok           the supports come off and the part holds
    no supports  nothing to remove

How hard supports stick is an assumed range until you print the test piece
(scripts/calibrate.py). The forces compare designs; they don't rate a load.
"""

import argparse
import json
import sys
import time
import zipfile
from pathlib import Path

import calibrate
from common import (
    EXIT_CONFIG,
    EXIT_DEPENDENCY,
    EXIT_FAILED,
    EXIT_OK,
    positive_number,
    report_failure,
    use_utf8_stdio,
)

GRAM_FORCE_N = 0.00981


def bond_range(text):
    low, _, high = text.partition("-")
    try:
        values = float(low), float(high or low)
    except ValueError:
        values = (0.0, 0.0)
    if not 0 < values[0] <= values[1]:
        raise argparse.ArgumentTypeError(f"{text!r} is not a range of MPa such as 0.1-1.0")
    return values


def build_parser():
    p = argparse.ArgumentParser(
        description="Show where a sliced part is weak and which supports break it.",
        epilog="Exit codes: 0 analysed (read the verdict), 1 failed, 2 bad arguments, "
               "3 a Python package is missing.")
    p.add_argument("sliced", type=Path, help="a file sliced by scripts/slice.py (*_sliced.3mf)")
    p.add_argument("-o", "--output", type=Path,
                   help="where to write the 3D page (default: <name>_risk.html next to it)")
    p.add_argument("--no-page", action="store_true", help="don't write the 3D page")
    p.add_argument("--supports-only", action="store_true",
                   help="only look at removing supports; skip where a push breaks the part")
    p.add_argument("--bond", type=bond_range, metavar="LOW-HIGH",
                   help="how hard supports stick, in MPa (default: your test piece, "
                        "otherwise 0.1-1.0, which is an assumption)")
    p.add_argument("--cell", type=positive_number, metavar="MM",
                   help="cell size of the calculation (default: chosen from the part's size)")
    p.add_argument("--json", action="store_true", help="one JSON result on stdout")
    return p


def as_json(report, page):
    """Coordinates are those of the printer's plate; ``weakest_push_where`` is for people."""
    from bambu_studio_ai.strength.place import describe_place

    push = report.weakest_push
    return {
        "verdict": report.verdict,
        "breaks_part": report.verdict == "breaks",
        "supports": len(report.removals),
        "supports_that_break_it": len(report.breaking),
        "supports_at_risk": len(report.risky),
        "worst_supports": [
            {
                "at": removal.contact.centre.round(1).tolist(),
                "holds_part_up": removal.contact.holds_up,
                "area_mm2": round(removal.contact.area, 1),
                "breaks_above_mpa": float(f"{removal.pulled_mpa:.3g}"),
                "breaks_above_mpa_when_peeled": float(f"{removal.peeled_mpa:.3g}"),
                "part_breaks_at": removal.breaks_at.round(1).tolist(),
            }
            for removal in report.removals[:8]
        ],
        "weakest_push_n": push and round(push[0], 2),
        "weakest_push_at": push and push[1].round(1).tolist(),
        "weakest_push_where": push and describe_place(push[1], report.triangles),
        "bond_mpa": [report.bond.low_mpa, report.bond.high_mpa],
        "bond_calibrated": report.bond.calibrated,
        "filament": report.strength.filament,
        "filament_measured": report.strength.measured,
        "cell_mm": round(report.cell_mm, 2),
        "warnings": warnings(report),
        "page": page and str(page),
    }


def warnings(report):
    from bambu_studio_ai.strength.analysis import BLURRED_MM

    notes = []
    if report.removals and not report.bond.calibrated:
        notes.append("How hard supports stick is assumed, not measured; print the test piece "
                     "(scripts/calibrate.py) to replace the guess.")
    if not report.strength.measured:
        notes.append(f"No strength data for this filament; {report.strength.filament} stands in.")
    if report.pieces_ignored:
        notes.append("The plate holds several loose pieces; only the largest was analysed.")
    if report.cell_mm > BLURRED_MM:
        notes.append(f"The part is large, so the calculation used {report.cell_mm:.1f} mm cells "
                     "and thin walls are blurred; --cell 0.6 is finer but slower.")
    return notes


def explain(report):
    """The verdict in plain words, for people."""
    from bambu_studio_ai.strength.place import describe_place

    supports, bad = len(report.removals), report.breaking
    if report.verdict == "no supports":
        lines = ["✅ This print has no supports to remove."]
    elif report.verdict == "breaks":
        peel = sum(1 for removal in bad if removal.peeled_mpa < report.bond.low_mpa)
        lines = [f"❌ {len(bad)} of {supports} supports break the part when pulled off, "
                 "even if they barely stick.",
                 "   " + (f"{peel} still do when peeled slowly from one end."
                          if peel else "Peeled slowly from one end they might come off.")]
    elif report.verdict == "risky":
        lines = [f"⚠️  {len(report.risky)} of {supports} supports break the part if they stick "
                 "well."]
    else:
        lines = ["✅ " + (f"All {supports} supports come" if supports > 1 else "The support comes")
                 + " off without breaking the part."]
    for removal in (bad or report.risky)[:3]:
        lines.append(f"   Breaks {describe_place(removal.breaks_at, report.triangles)} "
                     f"(support above {removal.pulled_mpa:.2g} MPa).")
    push = report.weakest_push
    if push:
        force = (f"{push[0] / GRAM_FORCE_N:.0f} g" if push[0] < 1000 * GRAM_FORCE_N
                 else f"{push[0] / GRAM_FORCE_N / 1000:.1f} kg")
        lines.append(f"   Weakest place: about {force} of push "
                     f"{describe_place(push[1], report.triangles)}.")
    return lines


def main(argv=None):
    args = build_parser().parse_args(argv)
    say = lambda text: print(text, file=sys.stderr if args.json else sys.stdout)  # noqa: E731
    if not args.sliced.is_file():
        return report_failure(f"File not found: {args.sliced}", EXIT_CONFIG,
                              as_json=args.json, kind="not_found")
    try:
        from bambu_studio_ai.mesh.load import MeshLoadError
        from bambu_studio_ai.strength.analysis import DEFAULT_PRESSES, BondRange, analyse
        from bambu_studio_ai.strength.risk_map import write_risk_map
        from bambu_studio_ai.strength.solver import SolverError
        from bambu_studio_ai.strength.toolpaths import ToolpathError

        bond = BondRange(*args.bond, calibrated=False) if args.bond else saved_bond(args.sliced)
        say(f"🔍 Analysing {args.sliced.name} (1-3 minutes) ...")
        started = time.monotonic()
        report = analyse(args.sliced, bond, 0 if args.supports_only else DEFAULT_PRESSES,
                         args.cell)
        page = None
        if not args.no_page:
            page = args.output or args.sliced.with_name(
                args.sliced.stem.removesuffix("_sliced") + "_risk.html")
            page.parent.mkdir(parents=True, exist_ok=True)
            write_risk_map(report, args.sliced.stem.removesuffix("_sliced"), page)
    except ImportError as e:
        return report_failure(
            f"{e.name or e} is not installed. Run: pip install -r requirements.txt",
            EXIT_DEPENDENCY, as_json=args.json, kind="dependency")
    except (MeshLoadError, ToolpathError, SolverError, OSError, zipfile.BadZipFile) as e:
        return report_failure(str(e), EXIT_FAILED, as_json=args.json)
    for line in [*explain(report), *(f"ℹ️  {note}" for note in warnings(report))]:
        say(line)
    say(f"   Took {time.monotonic() - started:.0f} s.")
    if page:
        say(f"➡️ Open this page: {page}")
    if args.json:
        print(json.dumps(as_json(report, page), ensure_ascii=False))
    return EXIT_OK


def saved_bond(sliced):
    """How hard supports stick with this file's filament: from the test piece, or assumed."""
    from bambu_studio_ai.strength.analysis import ASSUMED_BOND, BondRange, filament_of

    saved = calibrate.saved_ranges().get(calibrate.filament_key(filament_of(sliced)[0]))
    return BondRange(*saved["bond_mpa"], calibrated=True) if saved else ASSUMED_BOND


if __name__ == "__main__":
    use_utf8_stdio()
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
