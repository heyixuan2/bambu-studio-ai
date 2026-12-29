#!/usr/bin/env python3
"""
Measure how hard supports stick on your printer, so that risk.py stops guessing.

    python3 scripts/calibrate.py make --printer A1        # writes a small test piece
    python3 scripts/calibrate.py record --broke 1         # after pulling off its supports
    python3 scripts/calibrate.py show

The piece has four blades, marked with one to four dots, each on its own support. Print it, hold
the block, and pull every support straight down in one go with pliers. Then record which blades
broke off or cracked (`--broke 1,2`, or `--broke none`). The result is kept per filament in
~/.bambu-studio-ai/ and used by risk.py and prepare.py from then on. Nothing is sent anywhere.

Exit codes: 0 done, 1 failed, 2 bad arguments, 3 Bambu Studio or a Python package is missing.
"""

import argparse
import datetime
import json
import sys
from pathlib import Path

import slice as slicing_cli
from common import (
    EXIT_CONFIG,
    EXIT_DEPENDENCY,
    EXIT_FAILED,
    EXIT_OK,
    home_dir,
    positive_number,
    report_failure,
    use_utf8_stdio,
    write_private_json,
)

NAME = "support_test"
BLADES = 4


def filament_key(profile):
    """'Bambu PLA Basic @BBL A1' and '... @BBL X1C' are the same filament."""
    return profile.partition(" @")[0].strip()


def state_file(name):
    return Path(home_dir()) / name


def read_state(name):
    try:
        data = json.loads(state_file(name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def saved_ranges():
    """Measured support bond per filament: {"Bambu PLA Basic": {"bond_mpa": [low, high], ...}}."""
    return read_state("support-bond.json")


def blades(text):
    if text.strip().lower() == "none":
        return set()
    try:
        numbers = {int(part) for part in text.split(",")}
    except ValueError:
        numbers = {0}
    if not numbers <= set(range(1, BLADES + 1)):
        raise argparse.ArgumentTypeError(f"{text!r}: give blade numbers such as 1,2 or none")
    return numbers


def build_parser():
    p = argparse.ArgumentParser(
        description="Measure how hard supports stick, with a small test piece.",
        epilog="Exit codes: 0 done, 1 failed, 2 bad arguments, "
               "3 Bambu Studio or a Python package is missing.")
    sub = p.add_subparsers(dest="command", required=True)
    make = sub.add_parser("make", help="write the sliced test piece")
    make.add_argument("--printer", metavar="MODEL", help="printer model (default: from the settings)")
    make.add_argument("--nozzle", type=positive_number, default=0.4, metavar="MM")
    make.add_argument("--material", help="filament to test (default: Bambu PLA Basic)")
    make.add_argument("-o", "--output-dir", type=Path, default=Path("."), help="folder for the files")
    record = sub.add_parser("record", help="save which blades broke")
    record.add_argument("--broke", type=blades, required=True, metavar="1,2|none",
                        help="blades (counted by their dots) that broke off or cracked")
    show = sub.add_parser("show", help="show what has been measured")
    for command in (make, record, show):
        command.add_argument("--json", action="store_true", help="one JSON result on stdout")
    return p


def make(args):
    from bambu_studio_ai.mesh import save_mesh
    from bambu_studio_ai.slicing import PrintRequest, SliceJob, resolve_profiles, run_slice
    from bambu_studio_ai.strength.analysis import analyse
    from bambu_studio_ai.strength.calibration import BLADES_MM, blade_limits, make_test_piece

    printer, kind, problem = slicing_cli.configured_printer(args.printer)
    if printer is None:
        return report_failure(problem, EXIT_CONFIG, as_json=args.json, kind=kind)
    cli, library, code = slicing_cli.load_library(as_json=args.json)
    if library is None:
        return code
    choice = resolve_profiles(library, PrintRequest(printer=printer, nozzle_mm=args.nozzle,
                                                    material=args.material))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    model = args.output_dir / f"{NAME}.stl"
    save_mesh(make_test_piece(), model)
    print("🔪 Slicing the test piece and calculating when each blade breaks ...", file=sys.stderr)
    result = run_slice(cli, SliceJob(
        model=model.resolve(), output=args.output_dir / f"{NAME}_sliced.3mf",
        print_ready=args.output_dir / f"{NAME}_sliced.gcode.3mf", bed_type=choice.bed_type,
        settings={"enable_support": "1", "support_type": "normal(auto)"},
        machine=library.flatten("machine", choice.machine),
        process=library.flatten("process", choice.process),
        filament=library.flatten("filament", choice.filament)))
    report = analyse(result.output_file, presses=0)
    corner = report.triangles.reshape(-1, 3).min(axis=0)
    limits = [round(limit, 4) for limit in blade_limits(report.removals, corner[0], corner[1])]
    pending = {"filament": filament_key(choice.filament), "printer": printer, "nozzle_mm": args.nozzle,
               "blades_mm": list(BLADES_MM), "breaks_above_mpa": limits}
    write_private_json(str(state_file("support-test.json")), pending)
    if args.json:
        print(json.dumps({**pending, "print_ready_file": str(result.print_ready_file),
                          "project_file": str(result.output_file)}))
        return EXIT_OK
    print(f"✅ Test piece for {pending['filament']} on the {printer}: "
          f"{slicing_cli.format_duration(result.estimate.print_time_s)}, {result.estimate.filament_g:.0f} g")
    print("   1. Print it and let it cool down.\n"
          "   2. Hold the block. Pull each support straight down in one go with pliers; don't peel it.\n"
          "   3. Run: python3 scripts/calibrate.py record --broke 1,2   (the dots of the blades that\n"
          "      broke off or cracked, or none)")
    print(f"➡️ Use this file: {result.print_ready_file}")
    return EXIT_OK


def record(args):
    from bambu_studio_ai.strength.calibration import bond_from

    pending = read_state("support-test.json")
    if not pending:
        return report_failure("No test piece yet. Run: python3 scripts/calibrate.py make",
                              EXIT_FAILED, as_json=args.json)
    bond = bond_from(pending["breaks_above_mpa"], args.broke)
    entry = {"bond_mpa": [round(bond.low_mpa, 4), round(bond.high_mpa, 4)],
             "broke": sorted(args.broke), "printer": pending["printer"],
             "nozzle_mm": pending["nozzle_mm"], "date": datetime.date.today().isoformat()}
    write_private_json(str(state_file("support-bond.json")), {**saved_ranges(), pending["filament"]: entry})
    if args.json:
        print(json.dumps({"filament": pending["filament"], **entry}))
    else:
        print(f"✅ Saved: supports on {pending['filament']} stick with about "
              f"{bond.low_mpa:.2g} to {bond.high_mpa:.2g} MPa. risk.py and prepare.py use this now.")
    return EXIT_OK


def show(args):
    ranges = saved_ranges()
    if args.json:
        print(json.dumps(ranges, ensure_ascii=False))
    elif not ranges:
        print("Nothing measured yet; risk.py assumes 0.1 to 1.0 MPa. "
              "Run: python3 scripts/calibrate.py make")
    for name, entry in ranges.items() if not args.json else ():
        low, high = entry["bond_mpa"]
        print(f"{name}: {low:.2g} to {high:.2g} MPa ({entry['printer']}, {entry['date']})")
    return EXIT_OK


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return {"make": make, "record": record, "show": show}[args.command](args)
    except ImportError as e:
        return report_failure(f"{e.name or e} is not installed. Run: pip install -r requirements.txt",
                              EXIT_DEPENDENCY, as_json=args.json, kind="dependency")
    except (ValueError, RuntimeError, OSError) as e:
        return report_failure(str(e), EXIT_FAILED, as_json=args.json)
    except Exception as e:  # noqa: BLE001 (slicing errors have no common base class)
        if type(e).__module__.startswith("bambu_studio_ai."):
            return report_failure(str(e), EXIT_FAILED, as_json=args.json)
        raise


if __name__ == "__main__":
    use_utf8_stdio()
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
