#!/usr/bin/env python3
"""
Get a finished model ready for Bambu Studio in one step, or say what to change first.

    python3 scripts/prepare.py model.stl --card card.json --printer A1

    1. compares the model with the print card (as verify.py does)
    2. checks that it can be printed: closed, fits, thick enough
    3. slices several orientations and both support types with Bambu Studio, and picks the
       one whose supports come off without breaking the part
    4. calculates where the part is weak (as risk.py does)

If all is well it writes, next to the model:

    <name>_sliced.gcode.3mf   opens already sliced, with the Print button ready
    <name>_sliced.3mf         the same project, editable
    <name>_risk.html          3D page: which supports are dangerous, where the part breaks

Otherwise it says what to change, writes no print file and exits with 1. Fix the model and run it
again. A 3MF, coloured ones from cad.py and colorize included, keeps the orientation it was modelled in.

Exit codes: 0 ready (read the warnings), 1 not printable as it is, 2 bad arguments or settings,
3 Bambu Studio or a Python package is missing.
"""

import argparse
from bambu_studio_ai.slicing import materials
import json
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

import slice as slicing_cli
from common import (
    BUILD_VOLUMES,
    EXIT_CONFIG,
    EXIT_DEPENDENCY,
    EXIT_FAILED,
    EXIT_OK,
    positive_number,
    report_failure,
    use_utf8_stdio,
)
from results import remember_prediction

DEFAULT_ORIENTATIONS = 3
#: Two print lines side by side, in nozzle widths.
TWO_LINES = 2.1
#: Below this a careless grip is enough to snap something off.
FRAGILE_N = 5.0


class NotPrintable(Exception):
    """The model has to change first; carries the reasons."""


def build_parser():
    p = argparse.ArgumentParser(
        description="Check a model, choose orientation and supports, and write files for Bambu Studio.",
        epilog="Exit codes: 0 ready (read the warnings), 1 not printable as it is, "
               "2 bad arguments or settings, 3 Bambu Studio or a Python package is missing.")
    p.add_argument("model", type=Path, help="closed mesh in millimetres (STL, 3MF, OBJ)")
    p.add_argument("--card", type=Path, help="print card (JSON): checks size, holes and walls; also "
                                             "gives printer, nozzle and material")
    p.add_argument("--printer", metavar="MODEL", help="printer model (default: card, then settings)")
    p.add_argument("--nozzle", type=positive_number, metavar="MM", help="nozzle diameter (default 0.4)")
    p.add_argument("--material", help="filament type or Bambu Studio filament name (default: Bambu PLA Basic)")
    p.add_argument("--plate", help="build plate (default: the one the printer ships with)")
    p.add_argument("--quality", choices=slicing_cli.QUALITIES, default="standard", help="layer height preset")
    p.add_argument("--set", action="append", default=[], metavar="NAME=VALUE", dest="settings",
                   help="change a Bambu Studio print setting, e.g. --set wall_loops=4 (repeatable)")
    p.add_argument("--orientations", type=int, choices=range(1, 7), default=DEFAULT_ORIENTATIONS,
                   metavar="1-6", help="how many orientations to try; 1 keeps the model as it is "
                                       f"(default {DEFAULT_ORIENTATIONS})")
    p.add_argument("-o", "--output-dir", type=Path, help="folder for the results (default: next to the model)")
    p.add_argument("--timeout", type=positive_number, default=300, metavar="SECONDS",
                   help="time allowed for each slice (default 300)")
    p.add_argument("--json", action="store_true", help="one JSON result on stdout")
    ams=p.add_mutually_exclusive_group()
    ams.add_argument("--ams", action="store_true", help="check loaded trays via read-only MQTT")
    ams.add_argument("--ams-snapshot", type=Path, help="offline redacted print report JSON")
    p.add_argument("--open", choices=("project","print"), help="launch Studio after success only")
    p.add_argument("--layout", type=Path, help="verify planned piece positions and clearance")
    materials.options(p)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    out = sys.stderr if args.json else sys.stdout

    def say(text):
        print(text, file=out, flush=True)

    def fail(message, code, kind="failed"):
        return report_failure(message, code, as_json=args.json, kind=kind)

    for path in filter(None, (args.model, args.card, args.layout)):
        if not path.is_file():
            return fail(f"File not found: {path}", EXIT_CONFIG, "not_found")
    try:
        from bambu_studio_ai.mesh import MeshLoadError
        from bambu_studio_ai.slicing import ProfileError, ResolveError, SettingsError
        from bambu_studio_ai.strength.solver import SolverError
        from bambu_studio_ai.strength.toolpaths import ToolpathError
        from bambu_studio_ai.verify.card import CardError, read_card
    except ImportError as e:
        return fail(f"{e.name or e} is not installed. Run: pip install -r requirements.txt",
                    EXIT_DEPENDENCY, "dependency")
    try:
        card = read_card(args.card) if args.card else None
        requested = args.printer or (card.printer if card else "")
        printer, kind, problem = slicing_cli.configured_printer(requested)
        if printer is None:
            return fail(problem, EXIT_CONFIG, kind)
        cli, library, code = slicing_cli.load_library(as_json=args.json)
        if library is None:
            return code
        template = slice_template(args, card, printer, library)
        result = prepare(args, card, printer, cli, template, say)
    except NotPrintable as e:
        reasons, advice = e.args
        for reason in reasons:
            say(f"❌ {reason}")
        say(f"🔧 {advice}")
        if args.json:
            print(json.dumps({"ready": False, "reasons": reasons, "advice": advice}, ensure_ascii=False))
        return EXIT_FAILED
    except (CardError, ResolveError, SettingsError) as e:
        return fail(str(e), EXIT_CONFIG, "bad_input")
    except (MeshLoadError, ProfileError, SolverError, ToolpathError, OSError, zipfile.BadZipFile) as e:
        return fail(str(e), EXIT_FAILED)
    status = handoff(args, result, say)
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    return status


def handoff(args, result, say):
    """Only called after a successful prepare. Never start a print."""
    import bambu
    if args.ams or args.ams_snapshot or args.filaments:
        result["ams"] = inventory_check(args, Path(result["project_file"]))
        for note in result["ams"]:
            say(note)
    if args.open:
        path = result["project_file" if args.open == "project" else "print_ready_file"]
        ok, message = bambu.open_in_bambu_studio(path)
        result["opened"] = path if ok else None
        say(message)
        if not ok:
            result["error"] = {"type": "open_failed", "message": message}
            return EXIT_FAILED
    return EXIT_OK


def inventory_check(args, project):
    import bambu
    from common import load_config
    from bambu_studio_ai.printer.inventory import compare, demands
    import xml.etree.ElementTree as ET
    hint = "Check AMS manually or supply --ams-snapshot (redacted print JSON)."
    try:
        if args.ams_snapshot:
            report = json.loads(args.ams_snapshot.read_text(encoding="utf-8"))
        elif args.ams:
            settings = bambu.printer_settings(load_config())
            if settings.missing():
                return ["Printer not configured; see configure.py show. "+hint]
            report = bambu.read_report(settings)
        else:
            return ["Offline. Use --ams for read-only status. "+hint]
        return compare(report.get("print", report), demands(project))
    except (bambu.PrinterConnectionError, ImportError, OSError, ValueError, TypeError, KeyError,
            OverflowError, AttributeError, ET.ParseError, zipfile.BadZipFile):
        return ["AMS unavailable or incomplete. "+hint]


def slice_template(args, card, printer, library):
    """A slicing job with everything decided except orientation and supports."""
    from bambu_studio_ai.slicing import (
        PrintRequest, SliceJob, check_names, parse_settings, resolve_profiles,
    )

    nozzle = args.nozzle or (card.nozzle if card else None) or 0.4
    material = args.material or (card.material if card else "") or None
    settings = parse_settings(args.settings)
    check_names(library, settings)
    choice = resolve_profiles(library, PrintRequest(
        printer=printer, nozzle_mm=nozzle, material=args.filaments[0] if args.filaments else material, quality=args.quality, plate=args.plate))
    return SliceJob(
        model=args.model.resolve(), output=args.model, timeout_s=args.timeout, bed_type=choice.bed_type,
        settings=settings, machine=library.flatten("machine", choice.machine),
        process=library.flatten("process", choice.process),
        materials=materials.resolve(args, library, choice.machine), filament=library.flatten("filament", choice.filament))


def prepare(args, card, printer, cli, template, say):
    """Run the four steps; returns the --json result or raises NotPrintable."""
    from bambu_studio_ai.prepare.choose import choose
    from bambu_studio_ai.prepare.trials import slice_trials
    from bambu_studio_ai.strength.analysis import analyse
    from risk import saved_bond

    nozzle = args.nozzle or (card.nozzle if card else None) or 0.4
    from bambu_studio_ai.mesh.topology import body_labels
    from bambu_studio_ai.prepare.batch import Inspection, finish_plate
    mesh = check_model(args.model, card, nozzle, say)
    count, _ = body_labels(mesh)
    batch = count > 1 or args.layout is not None
    poses = find_poses(mesh, printer, 1 if args.model.suffix.lower() == ".3mf" else args.orientations)
    with tempfile.TemporaryDirectory(prefix="bsa_prepare_") as scratch:
        say(f"🔪 Slicing {len(poses)} orientation(s) with Bambu Studio ...")
        trials, problems = slice_trials(cli, template, poses, Path(scratch))
        for problem in problems:
            say(f"⚠️  {problem}")
        if not trials:
            raise NotPrintable(["Bambu Studio could not slice it: " + problems[0]],
                               "Read the message; usually a wall is too thin or the part too large.")
        if batch:
            trials = [trial for trial in trials if trial.supports == "none"]
            if not trials:
                raise NotPrintable(["Multi-piece support removal is unverified."], "Prepare separately.")
        bond = saved_bond(trials[0].sliced)
        if any(trial.supports != "none" for trial in trials):
            say("🔍 Calculating whether the supports come off without breaking it (1-3 minutes) ...")
        best, judged = choose(trials, lambda trial: analyse(trial.sliced, bond, presses=0))
        for option in judged:
            say(f"   {'➤' if option is best else ' '} {describe(option)}")
        if batch:
            try:
                wall = max(TWO_LINES * nozzle, (card.min_wall_mm if card else None) or 0)
                destination = (args.output_dir or args.model.parent) / args.model.stem
                result = finish_plate(best.trial, count, template.machine, wall, destination,
                                      inspection=Inspection(args.model, args.layout))
            except (ValueError, KeyError, TypeError, IndexError) as exc:
                raise NotPrintable([f"Plate audit failed: {exc}"], "Check each piece and tower clearance.") from exc
            result.update(chosen=option_dict(best), options=list(map(option_dict, judged)))
            say(f"Geometry checked: {count}/{count}. See {result['risk']['page']}")
            for note in result["warnings"]:
                say(note)
            say(f"➡️ Use this file: {result['print_ready_file']}")
        else:
            result = finish(args, best, judged, bond, say)
    if template.materials:
        result["filament_profiles"] = template.materials.names
        result["nozzles"] = dict(best.trial.nozzles)
        for i,name in enumerate(template.materials.names,1):
            say(f"   Project {i}: {name} {best.trial.nozzles.get(i, '')}")
    remember(result, printer, say)
    return result


def check_model(path, card, nozzle, say):
    """Load the mesh and apply the checks that don't need slicing."""
    from bambu_studio_ai.mesh import decide_units, diagnose, load_mesh
    from bambu_studio_ai.mesh.thickness import THIN_FAIL_PCT, check_wall_thickness
    from bambu_studio_ai.verify.compare import compare

    loaded = load_mesh(path)
    mesh = loaded.mesh
    units = decide_units(float(max(mesh.extents)), requested=None, declared=loaded.declared_unit)
    if units.scale != 1:
        raise NotPrintable([units.note], f"Run analyze.py on {path.name} and use the file it writes.")
    if card:
        findings = compare(mesh, card)
        for finding in findings:
            say(f"{'✅' if finding.passed else '❌'} {finding.requirement}: found {finding.found}")
        missing = [f"Not as asked for: {f.requirement}, found {f.found}" for f in findings if not f.passed]
        if missing:
            raise NotPrintable(missing, "Fix the model; don't rescale or fill it to make this pass.")
    diagnosis = diagnose(mesh)
    if not diagnosis.watertight or not diagnosis.winding_consistent or diagnosis.inside_out:
        raise NotPrintable(["The mesh isn't a closed solid."],
                           "Fix it in the modelling script, or run analyze.py --repair on a download.")
    thickness = check_wall_thickness(mesh, diagnosis, TWO_LINES * nozzle)
    if thickness.thin_area_pct is not None and thickness.thin_area_pct > THIN_FAIL_PCT:
        raise NotPrintable(
            [f"{thickness.thin_area_pct:.0f} % of the surface is thinner than two print lines "
             f"({thickness.min_wall_mm:.2f} mm)."], "Thicken those walls in the model.")
    say("✅ Closed, and thick enough to print")
    return mesh


def find_poses(mesh, printer, limit):
    from bambu_studio_ai.prepare.poses import propose_poses

    volume = tuple(float(edge) for edge in BUILD_VOLUMES[printer])
    poses = propose_poses(mesh, volume, limit)
    if not poses:
        size = " x ".join(f"{edge:.0f}" for edge in mesh.extents)
        room = " x ".join(f"{edge:.0f}" for edge in volume)
        raise NotPrintable([f"{size} mm doesn't fit the {printer} ({room} mm)."],
                           "Split the part and join the pieces with pegs, or ask for a smaller size.")
    return poses


def describe(option):
    trial = option.trial
    result = {
        None: "not calculated", "no supports": "nothing to remove", "ok": "supports come off safely",
        "risky": "may break when supports are removed", "breaks": "breaks when supports are removed",
    }[option.verdict]
    return (f"{trial.name}: {trial.support_g:.1f} g of supports, "
            f"{slicing_cli.format_duration(trial.estimate.print_time_s)}, "
            f"{trial.estimate.filament_g:.0f} g in total, {result}")


def finish(args, best, judged, bond, say):
    """Analyse the chosen option completely and copy its files next to the model."""
    import risk
    from bambu_studio_ai.strength.analysis import add_pushes, analyse
    from bambu_studio_ai.strength.place import describe_place
    from bambu_studio_ai.prepare.preview import single_summary
    from bambu_studio_ai.strength.risk_map import write_risk_map

    folder = args.output_dir or args.model.parent
    folder.mkdir(parents=True, exist_ok=True)
    name, trial = args.model.stem, best.trial
    report = add_pushes(best.report, trial.sliced) if best.report else analyse(trial.sliced, bond)
    page = folder / f"{name}_risk.html"
    write_risk_map(report, "单件打印预览", page, single_summary(trial.sliced, len(trial.estimate.warnings)))
    for line in risk.explain(report):
        say(line)
    if best.verdict == "breaks":
        say(f"➡️ Open this page to see where: {page}")
        where = (describe_place(report.breaking[0].breaks_at, report.triangles)
                 if report.breaking else "where the page shows red")
        raise NotPrintable(
            ["Every way of printing it that was tried breaks the part when its supports come off."],
            f"Thicken the part {where}, lean that spot so that it "
            "needs no support, or split the part there; then run this again.")
    notes = [*trial.estimate.warnings, *risk.warnings(report)]
    push = report.weakest_push
    if push and push[0] < FRAGILE_N:
        notes.append("It is fragile: a careless grip can snap it. Thicken the weakest place if it "
                     "will be handled.")
    for note in notes:
        say(f"⚠️  {note}")
    project, ready = folder / f"{name}_sliced.3mf", folder / f"{name}_sliced.gcode.3mf"
    shutil.copyfile(trial.sliced, project)
    shutil.copyfile(trial.print_ready, ready)
    say(f"Preview before opening Studio: {page.resolve()}")
    say(f"✅ Ready: {trial.name}, "
        f"{slicing_cli.format_duration(trial.estimate.print_time_s)}, {trial.estimate.filament_g:.0f} g")
    if len(trial.colours) > 1:
        say("   " + slicing_cli.describe_filaments(trial.estimate, trial.colours, trial.nozzles))
    say(f"   To change something first, open {project}")
    say("   After printing, record how it went: scripts/results.py add")
    say(f"➡️ Use this file: {ready}")
    return {
        "ready": True,
        "preview_file": str(page.resolve()),
        "print_ready_file": str(ready),
        "project_file": str(project),
        "chosen": option_dict(best),
        "options": [option_dict(option) for option in judged],
        "risk": risk.as_json(report, page),
        "warnings": notes,
    }


def remember(result, printer, say):
    """Keep the prediction, so that results.py can compare it with the real print."""
    from bambu_studio_ai.strength.analysis import filament_of
    from calibrate import filament_key

    prediction = {"printer": printer, "verdict": result["chosen"]["verdict"],
                  "supports": result["chosen"]["supports"],
                  "material": filament_key(filament_of(Path(result["project_file"]))[0])}
    try:
        remember_prediction(result["print_ready_file"], prediction)
    except (OSError, ValueError) as e:
        say(f"⚠️  Could not save the prediction for results.py: {e}")


def option_dict(option):
    trial = option.trial
    return {
        "orientation": trial.pose.name,
        "supports": trial.supports,
        "support_g": round(trial.support_g, 2),
        "print_time_s": round(trial.estimate.print_time_s),
        "filament_g": round(trial.estimate.filament_g, 2),
        "filaments": [{"slot": use.slot, "color": trial.colours[use.slot - 1],
                       "filament_id": use.filament_id, "grams": round(use.grams, 2), "nozzle": trial.nozzles.get(use.slot)}
                      for use in trial.estimate.filaments if use.slot <= len(trial.colours)],
        "verdict": option.verdict,
        "breaks_above_mpa": option.weakest_mpa and float(f"{option.weakest_mpa:.3g}"),
    }


if __name__ == "__main__":
    use_utf8_stdio()
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
