#!/usr/bin/env python3
"""
Keep track of how prints turned out, so the predictions can be checked against reality.

    python3 scripts/results.py add cat_sliced.gcode.3mf --printed yes --supports easy
    python3 scripts/results.py add hook_sliced.gcode.3mf --printed yes --supports broke \\
        --broke "the thin arm, while pulling the support off"
    python3 scripts/results.py show

Ask the user three things after a print: did it finish and look right, how did the supports
come off, and did anything break, and where. For files made by prepare.py the printer, filament
and prediction are filled in. Everything stays in ~/.bambu-studio-ai/prints.json on this
computer; nothing is sent anywhere.

Exit codes: 0 done, 1 failed, 2 bad arguments.
"""

import argparse
import datetime
import json
import sys
from pathlib import Path

from common import EXIT_FAILED, EXIT_OK, home_dir, report_failure, use_utf8_stdio, write_private_json

#: How the supports came off; "broke" means the part broke with them.
SUPPORTS = ("none", "easy", "hard", "broke")
#: Predictions of prepare.py that are remembered until the print has been done.
KEPT_PREDICTIONS = 200


def _file(name):
    return Path(home_dir()) / name


def _read(name, empty):
    """The saved list or dict, or ``empty`` if there is none yet.

    Raises:
        ValueError: the file exists but can't be used; it must not be overwritten.
    """
    try:
        data = json.loads(_file(name).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return empty
    except ValueError as e:
        raise ValueError(f"{_file(name)} is damaged: {e}. Repair or move it first.") from e
    if not isinstance(data, type(empty)):
        raise ValueError(f"{_file(name)} doesn't look like results. Repair or move it first.")
    return data


def remember_prediction(print_file, prediction):
    """Keep what prepare.py predicted for a file, to fill it in when the result is added."""
    kept = _read("predictions.json", {})
    kept.pop(str(Path(print_file).resolve()), None)
    kept[str(Path(print_file).resolve())] = prediction
    newest = dict(list(kept.items())[-KEPT_PREDICTIONS:])
    write_private_json(str(_file("predictions.json")), newest)


def build_parser():
    p = argparse.ArgumentParser(
        description="Keep track of how prints turned out (on this computer only).",
        epilog="Exit codes: 0 done, 1 failed, 2 bad arguments.")
    sub = p.add_subparsers(dest="command", required=True)
    add = sub.add_parser("add", help="save the result of one print")
    add.add_argument("file", type=Path, help="the file that was printed")
    add.add_argument("--printed", choices=("yes", "no"), required=True,
                     help="did the print finish and look right")
    add.add_argument("--supports", choices=SUPPORTS, required=True,
                     help="how the supports came off (broke: the part broke with them)")
    add.add_argument("--broke", default="", metavar="WHERE", help="what broke, and where")
    add.add_argument("--printer", help="printer model, if prepare.py didn't make the file")
    add.add_argument("--material", help="filament, if prepare.py didn't make the file")
    add.add_argument("--notes", default="", help="anything else worth knowing")
    add.add_argument("--fit",choices=("tight","good","loose"))
    add.add_argument("--measured-gap", type=float, help="measured total clearance, mm")
    add.add_argument("--tested-gap", type=float, help="nominal total clearance of tested slot, mm")
    show = sub.add_parser("show", help="success rate and the prints so far")
    for command in (add, show):
        command.add_argument("--json", action="store_true", help="one JSON result on stdout")
    return p


def add_result(args):
    prediction = _read("predictions.json", {}).get(str(args.file.resolve()), {})
    prints = _read("prints.json", [])
    entry = {
        "date": datetime.date.today().isoformat(),
        "file": args.file.name,
        "printer": args.printer or prediction.get("printer"),
        "material": args.material or prediction.get("material"),
        "printed": args.printed == "yes",
        "supports": args.supports,
        "broke": args.broke,
        "notes": args.notes,
        "predicted": prediction.get("verdict"),
        "support_type": prediction.get("supports"),
    }
    if args.fit:
        entry["fit"] = args.fit
    for field in ("measured_gap", "tested_gap"):
        value = getattr(args, field)
        if value is not None:
            if not 0 <= value <= 5:
                raise ValueError("Expected total clearance in mm (0 to 5)")
            entry[field + "_mm"] = value
    prints.append(entry)
    write_private_json(str(_file("prints.json")), prints)
    if args.json:
        print(json.dumps(entry, ensure_ascii=False))
    else:
        print(f"✅ Saved. {rate(prints)}")
    return EXIT_OK


def calibrated_gap(number, printer):
    """Reuse only a successful nominal fit on the same machine, explicitly selected."""
    prints = _read("prints.json", [])
    if not 1 <= number <= len(prints):
        raise ValueError("Unknown print number")
    entry = prints[number - 1]
    gap = entry.get("tested_gap_mm")
    if (
        entry.get("printer") != printer
        or not good(entry)
        or entry.get("fit") != "good"
        or type(gap) not in (int, float)
        or not 0.1 <= gap <= 0.5
    ):
        raise ValueError("Select a successful good fit for this printer with tested gap 0.1–0.5 mm")
    return gap


def good(entry):
    """A print counts as a success if it finished, looks right and nothing broke."""
    return entry["printed"] and entry["supports"] != "broke" and not entry["broke"]


def rate(prints):
    if not prints:
        return "No prints recorded yet."
    return f"{sum(map(good, prints))} of {len(prints)} prints worked the first time."


def surprises(prints):
    """Prints where the supports did something else than predicted."""
    return [entry for entry in prints if entry["printed"] and (
        (entry["predicted"] == "ok" and entry["supports"] == "broke")
        or (entry["predicted"] == "breaks" and entry["supports"] in ("easy", "hard")))]


def show_results(args):
    prints = _read("prints.json", [])
    if args.json:
        print(json.dumps({"prints": prints, "total": len(prints), "worked": sum(map(good, prints)),
                          "wrong_predictions": len(surprises(prints))}, ensure_ascii=False))
        return EXIT_OK
    print(rate(prints))
    for number, entry in enumerate(prints,1):
        details = [entry["printer"], entry["material"], f"supports: {entry['supports']}",
                   entry["broke"] and f"broke: {entry['broke']}", entry["notes"], entry.get("fit"), *[f"{key}: {entry[key]}" for key in ("measured_gap_mm","tested_gap_mm") if key in entry]]
        print(f"  #{number} {'✅' if good(entry) else '❌'} {entry['date']} {entry['file']}: "
              + ", ".join(detail for detail in details if detail))
    wrong = surprises(prints)
    if wrong:
        print(f"⚠️  The support prediction was wrong for: {', '.join(entry['file'] for entry in wrong)}. "
              "Print the test piece (scripts/calibrate.py) to correct it.")
    return EXIT_OK


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return {"add": add_result, "show": show_results}[args.command](args)
    except (ValueError, OSError) as e:
        return report_failure(str(e), EXIT_FAILED, as_json=args.json)


if __name__ == "__main__":
    use_utf8_stdio()
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
