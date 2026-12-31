#!/usr/bin/env python3
"""
Token City: each day's AI tokens become a printed tower, plugged into a board for the month.

    python3 examples/token-city/token_city.py strip             # once: find the slot width that fits
    python3 examples/token-city/token_city.py setup --printer H2D --gap 0.3
    python3 examples/token-city/token_city.py board 2027-01     # one two-colour file per month
    python3 examples/token-city/token_city.py tower today       # or yesterday, or 2027-01-15
    python3 examples/token-city/token_city.py tokens --days 7   # only the numbers

strip, board and tower check and slice their model with prepare.py and end with the file to open
in Bambu Studio; you start every print yourself. Token numbers come from the session logs of
Claude Code (and Codex, if you ask for it) on this computer: only counts and dates are read, and
nothing is sent anywhere.

Exit codes: 0 done, 1 failed or no tokens that day, 2 bad arguments, 3 Bambu Studio or a Python
package is missing.
"""

import argparse
import contextlib
import io
import json
import math
import os
import re
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "scripts")]

import usage  # noqa: E402
from common import (
    EXIT_CONFIG,
    EXIT_DEPENDENCY,
    EXIT_FAILED,
    EXIT_OK,
    home_dir,
    output_dir,
    positive_number,
    report_failure,
    use_utf8_stdio,
)

DEFAULTS = {"gap": 0.3, "colors": ["#1B2A41", "#FFFFFF"], "title": "TOKEN CITY {year}",
            "printer": None, "material": None, "scales": {}}
RECORD_MM = 80.0  # height of the busiest day so far when the scale is chosen for you
SMALLEST_MM = 2.0  # anything lower can't be pulled out of its slot again
WOBBLY_MM = 120.0
HISTORY_DAYS = 30


class CityError(Exception):
    """Carries the message and the exit code."""


def build_parser():
    p = argparse.ArgumentParser(
        description="A board for the month and a printed tower for each day's AI tokens.",
        epilog="Exit codes: 0 done, 1 failed or no tokens that day, 2 bad arguments, "
               "3 Bambu Studio or a Python package is missing.")
    p.add_argument("--json", action="store_true", help="one JSON result on stdout")
    commands = p.add_subparsers(dest="command", required=True)
    s = commands.add_parser("setup", help="save printer, slot width, colours and the year's scale")
    s.add_argument("--printer", help="printer model, e.g. H2D")
    s.add_argument("--material", help="filament (default: Bambu PLA Basic)")
    s.add_argument("--gap", type=positive_number, metavar="MM", help="how much wider a slot is than a tower")
    s.add_argument("--colors", metavar="BOARD,LETTERS", help='e.g. "#1B2A41,white"')
    s.add_argument("--title", help='on the front edge; {year} is replaced (default "TOKEN CITY {year}")')
    s.add_argument("--year", type=int, default=date.today().year, help="year the scale is for (default: this year)")
    s.add_argument("--scale", type=scale_of, metavar="TOKENS=MM",
                   help=f"e.g. 1e9=23: a day of a billion is 23 mm tall (default: your busiest of the last "
                        f"{HISTORY_DAYS} days is {RECORD_MM:g} mm)")
    s.add_argument("--count", choices=("all", "output"), help="all tokens (default) or only those the AI wrote")
    s.add_argument("--tools", type=tools_of, metavar="LIST", help="claude (default), codex, or claude,codex")
    s.add_argument("--force", action="store_true", help="change a year's scale although it is already set")
    b = commands.add_parser("board", help="the board for a month")
    b.add_argument("month", nargs="?", default=f"{date.today():%Y-%m}", help="e.g. 2027-01 (default: this month)")
    b.add_argument("--one-color", action="store_true", help="engraved letters instead of a second filament")
    t = commands.add_parser("tower", help="the tower for a day")
    t.add_argument("day", nargs="?", default="today", help="today (default), yesterday or 2027-01-15")
    n = commands.add_parser("tokens", help="show the numbers, print nothing")
    n.add_argument("--days", type=int, default=7, help="how many days back (default 7)")
    q = commands.add_parser("quarter", help="prepare three boards and every daily tower on H2D")
    q.add_argument("period",help="YYYY-Q1 through YYYY-Q4")
    source=q.add_mutually_exclusive_group(required=True)
    source.add_argument("--synthetic",action="store_true")
    source.add_argument("--daily",type=Path,help="explicit daily totals and estimate flags")
    q.add_argument("--spacing", type=positive_number, default=6.0, help="minimum piece spacing in mm")
    q.add_argument("--use-fit",type=int,help="1-based print number from results.py show")
    ams=q.add_mutually_exclusive_group()
    ams.add_argument("--ams",action="store_true")
    ams.add_argument("--ams-snapshot",type=Path)
    commands.add_parser("strip", help="test piece: which slot width fits your printer")
    return p


def scale_of(text):
    tokens, _, height = text.partition("=")
    try:
        return {"tokens": positive_number(tokens), "mm": positive_number(height)}
    except argparse.ArgumentTypeError:
        raise argparse.ArgumentTypeError(f"{text!r} is not TOKENS=MM such as 1e9=23") from None


def tools_of(text):
    tools = [name.strip() for name in text.split(",")]
    if not set(tools) <= {"claude", "codex"}:
        raise argparse.ArgumentTypeError(f"{text!r}: use claude, codex or claude,codex")
    return tools


# ─── What is remembered ─────────────────────────────────────────────


def _load(name):
    try:
        return json.loads(Path(home_dir(), "token-city", name).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except ValueError as e:
        raise CityError(f"{Path(home_dir(), 'token-city', name)} is damaged: {e}", EXIT_CONFIG) from e


def _save(name, data):
    path = Path(home_dir(), "token-city", name)
    path.parent.mkdir(parents=True, exist_ok=True)
    draft = path.with_suffix(".new")
    draft.write_text(json.dumps(data, indent=1), encoding="utf-8")
    os.replace(draft, path)


def tokens_of(days, tools):
    """Tokens per day. Finished days are kept, because session logs are deleted after a while."""
    saved, today = _load("days.json"), date.today()
    missing = [day for day in days if day <= today
               and not (set(tools) <= set(saved.get(f"{day}", {}).get("read", [])))]
    if missing:
        for day, found in usage.count(missing, tools).items():
            known = saved.setdefault(f"{day}", {"read": [], "tokens": {}})
            known["tokens"].update(found)
            if day < today:
                known["read"] = sorted({*known["read"], *tools})
        _save("days.json", saved)
    return {day: {tool: numbers for tool, numbers in saved.get(f"{day}", {}).get("tokens", {}).items()
                  if tool in tools} for day in days}


def scale_for(year, settings, say):
    """The year's scale; the first time it is chosen from the last weeks and then stays."""
    scale = settings["scales"].get(f"{year}")
    if not scale:
        scale = choose_scale({}, say)
        settings["scales"][f"{year}"] = scale
        _save("settings.json", settings)
        say(f"📏 Scale for {year}, the same all year: {describe_scale(scale)}. "
            "To choose it yourself: token_city.py setup")
    return scale


def choose_scale(wanted, say):
    scale = {"count": wanted.get("count") or "all", "tools": wanted.get("tools") or ["claude"]}
    if wanted.get("scale"):
        return scale | wanted["scale"]
    say(f"🔍 Reading the token numbers of the last {HISTORY_DAYS} days (up to a minute) ...")
    days = [date.today() - timedelta(back) for back in range(HISTORY_DAYS)]
    record = max(usage.total(found, scale["count"]) for found in tokens_of(days, scale["tools"]).values())
    if not record:
        raise CityError("No tokens found in the session logs of " + " and ".join(scale["tools"])
                        + " on this computer. Give a scale yourself: setup --scale 1e9=23", EXIT_FAILED)
    return scale | {"tokens": record, "mm": RECORD_MM}


# ─── Words ──────────────────────────────────────────────────────────


def short(tokens):
    for size, name in ((1e9, " billion"), (1e6, " million"), (1e3, " thousand")):
        if tokens >= size:
            return f"{tokens / size:.3g}{name}"
    return f"{tokens:g}"


def describe_scale(scale):
    kind = "tokens" if scale["count"] == "all" else "output tokens"
    return f"{short(scale['tokens'])} {kind} ({' + '.join(scale['tools'])}) are {scale['mm']:g} mm"


def describe_day(day, found):
    whole = usage.total(found)
    if not whole:
        return f"{day}: no tokens"
    sums = {kind: sum(numbers[kind] for numbers in found.values()) for kind in usage.KINDS}
    return (f"{day}: {short(whole)} tokens ({' + '.join(sorted(found))}): {short(sums['output'])} written by the AI, "
            f"{short(sums['input'] + sums['cache_write'])} new input, {short(sums['cache_read'])} read again from "
            f"the cache ({100 * sums['cache_read'] / whole:.0f} %)")


# ─── Commands ───────────────────────────────────────────────────────


def cmd_setup(args, settings, say):
    for name in ("printer", "material", "gap", "title"):
        if getattr(args, name) is not None:
            settings[name] = getattr(args, name)
    if args.colors:
        settings["colors"] = [color.strip() for color in args.colors.split(",")]
        if len(settings["colors"]) != 2:
            raise CityError('--colors needs two, e.g. --colors "#1B2A41,white"', EXIT_CONFIG)
    known = settings["scales"].get(f"{args.year}")
    wants_scale = args.scale or args.count or args.tools
    if known and wants_scale and not args.force:
        raise CityError(f"{args.year} already has a scale: {describe_scale(known)}. Towers printed with another "
                        "one can't be compared; add --force to change it anyway.", EXIT_CONFIG)
    if wants_scale or not known:
        settings["scales"][f"{args.year}"] = choose_scale(vars(args), say)
    _save("settings.json", settings)
    say(f"✅ Saved. {args.year}: {describe_scale(settings['scales'][f'{args.year}'])}. "
        f"Slots are {settings['gap']:g} mm wider than a tower.")
    return settings


def cmd_tokens(args, settings, say):
    if args.days < 1:
        raise CityError("--days must be 1 or more", EXIT_CONFIG)
    days = [date.today() - timedelta(back) for back in reversed(range(args.days))]
    scale = settings["scales"].get(f"{date.today().year}")
    found = tokens_of(days, scale["tools"] if scale else ["claude"])
    for day in days:
        say(describe_day(day, found[day]) + (", so far" if day == date.today() else ""))
    return {"days": {f"{day}": found[day] for day in days}}


def cmd_board(args, settings, say):
    match = re.fullmatch(r"(\d{4})-(\d{1,2})", args.month)
    if not match or not 1 <= int(match[2]) <= 12 or int(match[1]) < 1:
        raise CityError(f"{args.month!r} is not a month such as 2027-01", EXIT_CONFIG)
    import city

    year, month = int(match[1]), int(match[2])
    lines = [f"board, letters = city.board({year}, {month}, {settings['gap']!r}, {settings['title']!r})"]
    if args.one_color:
        lines += ["result = board"]
    else:
        lines += ['result = {"board": board, "letters": letters}',
                  f'colors = {{"board": {settings["colors"][0]!r}, "letters": {settings["colors"][1]!r}}}']
    card = {"name": f"Token City board {year}-{month:02d}", "purpose": "stands on a desk and holds small towers",
            "size_mm": list(city.BOARD_SIZE), "bodies": 1, "min_wall_mm": 2}
    return make(f"board-{year}-{month:02d}", ".stl" if args.one_color else ".3mf", lines, card, args, settings, say)


def cmd_tower(args, settings, say):
    try:
        day = usage.parse_day(args.day)
    except ValueError:
        raise CityError(f"{args.day!r} is not today, yesterday or a date such as 2027-01-15", EXIT_CONFIG) from None
    if day > date.today():
        raise CityError(f"{day} hasn't happened yet", EXIT_CONFIG)
    import city

    scale = scale_for(day.year, settings, say)
    found = tokens_of([day], scale["tools"])[day]
    tokens = usage.total(found, scale["count"])
    if not tokens:
        raise CityError(f"No tokens on {day}, so there is nothing to print.", EXIT_FAILED)
    height = max(SMALLEST_MM, round(scale["mm"] * math.sqrt(tokens / scale["tokens"]), 1))
    say(f"🔢 {describe_day(day, found)}{', so far' if day == date.today() else ''}")
    say(f"🏙️ {height:g} mm above the board, for {'all tokens' if scale['count'] == 'all' else 'output tokens only'} "
        f"({describe_scale(scale)}; four times the tokens is twice the height)")
    if height > WOBBLY_MM:
        say("⚠️  That is tall for its 12 mm foot. Watch the print, or set a smaller scale for next year.")
    size = [city.TOWER, city.TOWER, round(city.FOOT + height, 2)]
    card = {"name": f"Token City tower {day}", "purpose": "stands in its slot on the board", "size_mm": size, "bodies": 1}
    result = make(f"tower-{day}", ".stl", [f"result = city.tower({height})"], card, args, settings, say)
    return result | {"day": f"{day}", "complete": day < date.today(), "tokens": found, "counted": tokens,
                     "count": scale["count"], "height_mm": height, "scale": scale}


def cmd_quarter(args, settings, say):
    import quarter
    try:
        return quarter.generate(args,Path(output_dir("token-city")),run,say)
    except ValueError as e:
        raise CityError(str(e), EXIT_FAILED) from e


def cmd_strip(args, settings, say):
    import city

    card = {"name": "Token City test strip", "purpose": "shows which slot width fits a tower",
            "size_mm": list(city.STRIP_SIZE), "bodies": 3}
    result = make("test-strip", ".stl", ["result = city.strip()"], card, args, settings, say)
    say("   Try a tower in each slot. The number of the one that holds it, but lets go when you pull, goes "
        "into: token_city.py setup --gap")
    return result


def make(name, suffix, lines, card, args, settings, say):
    """Model it with cad.py, then check and slice it with prepare.py."""
    import cad
    import prepare

    folder = Path(output_dir("token-city"))
    model = folder / f"{name}{suffix}"
    card_file = folder / f"{name}.json"
    card_file.write_text(json.dumps(card), encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="token_city_") as scratch:
        script = Path(scratch) / f"{name}.py"
        script.write_text("\n".join(["import sys", f"sys.path.insert(0, {str(HERE)!r})", "import city", *lines, ""]),
                          encoding="utf-8")
        run(cad.main, [str(script), "-o", str(model)], args)
    options = [f"--{key}={settings[key]}" for key in ("printer", "material") if settings[key]]
    return run(prepare.main, [str(model), "--card", str(card_file), "--orientations", "1", *options], args) or {}


def run(main, argv, args):
    """Run another command of this skill; its JSON result with --json."""
    if not args.json:
        code, result = main(argv), None
    else:
        with contextlib.redirect_stdout(io.StringIO()) as text:
            code = main([*argv, "--json"])
        result = json.loads(text.getvalue() or "{}")
    if code != EXIT_OK:
        error = (result or {}).get("error", {}).get("message") or "; ".join((result or {}).get("reasons", []))
        raise CityError(error, code)
    return result


def main(argv=None):
    args = build_parser().parse_args(argv)
    out = sys.stderr if args.json else sys.stdout

    def say(message):
        print(message, file=out, flush=True)

    try:
        settings = DEFAULTS | {"scales": {}} | _load("settings.json")
        result = globals()[f"cmd_{args.command}"](args, settings, say)
    except CityError as e:
        message, code = e.args
        # Without a message the command that failed has already said why.
        return report_failure(message, code, as_json=args.json) if message else code
    except ImportError as e:
        return report_failure(f"{e.name or e} is not installed. Run: {sys.executable} -m pip install -r requirements.txt",
                              EXIT_DEPENDENCY, as_json=args.json, kind="dependency")
    except OSError as e:
        return report_failure(str(e), EXIT_FAILED, as_json=args.json)
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    return EXIT_OK


if __name__ == "__main__":
    use_utf8_stdio()
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
