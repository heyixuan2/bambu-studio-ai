"""The Token City example: its shapes, its counting and its command line."""

import json
import sys
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

import pytest

pytest.importorskip("fontTools")
FOLDER = Path(__file__).resolve().parent.parent / "examples" / "token-city"
sys.path.append(str(FOLDER))

import city
import token_city
import usage

DAY = date(2026, 1, 15)  # in the past: logs last changed before a day are skipped


def stamp(day, hour=12, minute=0):
    """The UTC time a log writes for a local time."""
    local = datetime.combine(day, time(hour, minute)).astimezone()
    return local.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.123Z")


def claude_line(number, day, output=10, cached=1000, hour=12):
    return {"type": "assistant", "timestamp": stamp(day, hour), "requestId": f"r{number}", "message": {
        "id": f"m{number}", "content": "secret words", "usage": {
            "input_tokens": 1, "cache_creation_input_tokens": 20, "cache_read_input_tokens": cached,
            "output_tokens": output}}}


@pytest.fixture
def logs(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "claude"))
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "codex"))

    def write(name, lines):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(line, separators=(",", ":")) + "\n" for line in lines), encoding="utf-8")
    return write


# ─── Shapes ─────────────────────────────────────────────────────────


@pytest.mark.parametrize("year", [2027, 2028])
@pytest.mark.parametrize("month", range(1, 13))
def test_every_month_is_one_flush_board(year, month):
    base, letters = city.board(year, month, 0.3, "TOKEN CITY {year}")
    whole = base + letters
    assert (whole.volume(), len(whole.decompose())) == (pytest.approx(base.volume() + letters.volume()), 1)
    low_x, low_y, low_z, high_x, high_y, high_z = whole.bounding_box()
    assert (high_x - low_x, high_y - low_y, high_z - low_z) == pytest.approx(city.BOARD_SIZE, abs=1e-3)
    # A tower fits every slot, and no letter stands in its way.
    where, _ = city.cells(year, month)
    for place in where.values():
        x, y = city.centre(*place)
        tower = city.tower(20).translate([x, y, city.FLOOR + 0.01])
        assert (tower ^ whole).volume() == pytest.approx(0, abs=1e-6)


def test_days_stand_under_their_weekday():
    where, empty = city.cells(2027, 1)  # starts on a Friday
    assert where[1] == (0, 4) and where[4] == (1, 0) and where[31] == (4, 6)
    assert len(where) + len(empty) == 35
    where, _ = city.cells(2027, 5)  # starts on a Saturday: the 31st is in a sixth week
    assert where[31] == (0, 0)


@pytest.mark.parametrize("height", [2, 9.9, 10, 80])
def test_a_tower_is_as_tall_as_asked(height):
    tower = city.tower(height)
    low_x, _, low_z, high_x, _, high_z = tower.bounding_box()
    assert (low_z, high_z) == pytest.approx((0, city.FOOT + height), abs=0.01)
    assert high_x - low_x == pytest.approx(city.TOWER) and len(tower.decompose()) == 1


# ─── Counting ───────────────────────────────────────────────────────


def test_a_message_counts_once_on_its_local_day(logs):
    lines = [claude_line(1, DAY), claude_line(1, DAY), claude_line(2, DAY, hour=23), claude_line(3, DAY, hour=0),
             claude_line(4, DAY - timedelta(1), hour=23), claude_line(5, DAY + timedelta(1), hour=0)]
    logs("claude/projects/a/one.jsonl", [*lines, {"type": "user", "message": {"usage": 1}, "timestamp": stamp(DAY)}])
    logs("claude/projects/a/resumed.jsonl", lines)  # a resumed session repeats the old messages
    found = usage.count([DAY], ["claude"])[DAY]
    assert found == {"claude": {"input": 3, "cache_write": 60, "cache_read": 3000, "output": 30}}
    assert usage.total(found) == 3093 and usage.total(found, "output") == 30


def test_codex_turns_are_added_up(logs):
    def turn(minute, so_far, new):
        return {"timestamp": stamp(DAY, 12, minute), "type": "event_msg", "payload": {"type": "token_count", "info": {
            "total_token_usage": {"total_tokens": so_far},
            "last_token_usage": {"input_tokens": new - 5, "cached_input_tokens": 50, "output_tokens": 5,
                                 "total_tokens": new}}}}
    logs("codex/sessions/2027/01/15/x.jsonl", [turn(0, 100, 100), turn(1, 100, 100), turn(2, 220, 120),
                                               {"payload": {"type": "token_count", "info": None}, "timestamp": stamp(DAY)}])
    found = usage.count([DAY], ["codex"])[DAY]
    assert found == {"codex": {"input": 110, "cache_write": 0, "cache_read": 100, "output": 10}}


def test_broken_lines_are_skipped(logs, tmp_path):
    logs("claude/projects/a/one.jsonl", [claude_line(1, DAY)])
    with open(tmp_path / "claude/projects/a/one.jsonl", "a", encoding="utf-8") as file:
        file.write(json.dumps(claude_line(2, DAY), separators=(",", ":"))[:-5])
    assert usage.count([DAY])[DAY]["claude"]["output"] == 10


# ─── Command line ───────────────────────────────────────────────────


@pytest.fixture
def made(monkeypatch):
    """Records what would be modelled and sliced."""
    calls = []

    def make(name, suffix, lines, card, args, settings, say):
        calls.append((name, suffix, lines, card))
        return {"ready": True}
    monkeypatch.setattr(token_city, "make", make)
    return calls


def run(capsys, *argv):
    code = token_city.main(["--json", *argv])
    captured = capsys.readouterr()
    return code, json.loads(captured.out), captured.err


def test_the_first_tower_sets_the_scale_and_the_next_keeps_it(logs, made, capsys):
    today, yesterday = date.today(), date.today() - timedelta(1)
    logs("claude/projects/a/one.jsonl", [claude_line(1, yesterday, cached=4000 - 31), claude_line(2, today, cached=1000 - 31)])
    code, result, said = run(capsys, "tower", "today")
    # A quarter of the record day is half its 80 mm.
    assert code == 0 and result["height_mm"] == pytest.approx(40) and result["complete"] is False
    assert "same all year" in said and "secret" not in said
    assert made[0][3]["size_mm"] == [12, 12, pytest.approx(44.8)]
    logs("claude/projects/a/two.jsonl", [claude_line(3, today, cached=16_000 - 1000 - 31)])
    code, result, _ = run(capsys, "tower", "today")
    assert result["counted"] == 16_000 and result["height_mm"] == pytest.approx(160)


def test_finished_days_survive_deleted_logs(logs, made, capsys, tmp_path):
    yesterday = date.today() - timedelta(1)
    logs("claude/projects/a/one.jsonl", [claude_line(1, yesterday)])
    assert run(capsys, "setup", "--scale", "1e3=20", "--year", str(yesterday.year))[0] == 0
    first = run(capsys, "tower", "yesterday")[1]["counted"]
    (tmp_path / "claude/projects/a/one.jsonl").unlink()
    assert run(capsys, "tower", "yesterday")[1]["counted"] == first == 1031


def test_a_scale_is_not_changed_by_accident(logs, capsys):
    assert run(capsys, "setup", "--scale", "1e9=23", "--year", "2027", "--gap", "0.2")[0] == 0
    code, result, _ = run(capsys, "setup", "--scale", "1e9=30", "--year", "2027")
    assert code == 2 and "--force" in result["error"]["message"]
    code, result, _ = run(capsys, "setup", "--gap", "0.4", "--year", "2027")
    assert code == 0 and result["gap"] == 0.4 and result["scales"]["2027"]["mm"] == 23
    assert run(capsys, "setup", "--scale", "1e9=30", "--year", "2027", "--force")[1]["scales"]["2027"]["mm"] == 30


def test_the_board_uses_the_saved_settings(logs, made, capsys):
    run(capsys, "setup", "--scale", "1e9=23", "--gap", "0.2", "--colors", "navy,white")
    assert run(capsys, "board", "2027-02")[0] == run(capsys, "board", "2027-02", "--one-color")[0] == 0
    two, one = made
    assert two[:2] == ("board-2027-02", ".3mf") and "board(2027, 2, 0.2," in two[2][0] and "'navy'" in two[2][2]
    assert one[1] == ".stl" and one[2][1:] == ["result = board"]


@pytest.mark.parametrize(("argv", "expected", "code"), [
    (["tower", "2027-13-01"], "not today", 2), (["tower", "2999-01-01"], "hasn't happened", 2),
    (["tower", "yesterday"], "No tokens found", 1), (["board", "January"], "not a month", 2),
    (["board", "2027-13"], "not a month", 2), (["setup", "--colors", "white", "--scale", "1=1"], "needs two", 2),
    (["tokens", "--days", "0"], "1 or more", 2)])
def test_mistakes_are_explained(logs, made, capsys, argv, expected, code):
    exit_code, result, _ = run(capsys, *argv)
    assert exit_code == code and expected in result["error"]["message"] and not made


@pytest.mark.slicer
@pytest.mark.parametrize("command", [["strip"], ["board", "2027-05"], ["tower", "today"]])
def test_real_files_come_out(logs, capsys, command):
    from bambu_studio_ai.slicing import find_cli
    if find_cli() is None:
        pytest.skip("Bambu Studio is not installed")
    logs("claude/projects/a/one.jsonl", [claude_line(1, date.today())])
    assert run(capsys, "setup", "--printer", "A1")[0] == 0
    code, result, _ = run(capsys, *command)
    assert code == 0 and result["ready"] and Path(result["print_ready_file"]).stat().st_size > 10_000
    assert len(result["chosen"]["filaments"]) == (2 if command[0] == "board" else 0)


def test_quarter_excludes_estimated_record_and_keeps_white_foot():
    import quarter
    from bambu_studio_ai.prepare.batch import Piece

    days = quarter.schedule("2026-Q4", None)
    assert len(days) == 92 and days["2026-12-31"]["estimated"]
    assert not days["2026-12-31"]["peak"]
    peaks = [k for k,d in days.items() if d["peak"]]
    assert [key[:7] for key in peaks] == ["2026-10", "2026-11", "2026-12"]
    for key in peaks:
        volumes = quarter.solids(Piece(key, 12, 12, 80), days, .3)
        assert volumes["yellow"].bounding_box()[2] == pytest.approx(4.8)
        assert volumes["white"].bounding_box()[5] == pytest.approx(4.8)


@pytest.mark.slicer
def test_real_h2d_quarter(capsys):
    from bambu_studio_ai.slicing import find_cli
    if find_cli() is None:
        pytest.skip("Requires Bambu Studio with H2D profiles")
    code, result, log = run(capsys, "quarter", "2026-Q4", "--synthetic")
    assert code == 0, (result, log)
    plate, = result["plates"]
    assert plate["pieces"] == 95 and plate["volumes"] == 101
    assert plate["paths"] == {"layers": 424, "white_feet": 92, "yellow_bodies": 3}
    actual = plate["result"]
    assert result["preview_file"] == actual["preview_file"]
    page = Path(result["preview_file"]).read_text(encoding="utf-8")
    assert "/Users/" not in page and "https:" not in page
    data = json.loads(page.split("const DATA = ")[1].split(";\n")[0])
    view, = data["plates"]
    assert view["synthetic"] and "合成样例" in page
    assert len(view["parts"]) == 95 and len(view["sections"]) == 101
    sockets = [part["assembly"] for part in view["parts"] if "assembly" in part]
    assert len(sockets) == 92 and sum(d["peak"] for d in sockets) == 3
    assert all(d["foot"] == 4.8 and "tokens" not in d for d in sockets)
    assert [m["id"] for m in view["materials"]] == ["GFA01", "GFA10", "GFL99"]
    assert [m["side"] for m in view["materials"]] == ["左", "右", "右"]
    assert actual["nozzles"] == {"1": "left", "2": "right", "3": "right"}
    assert actual["risk"]["without_brim"] == []
    assert actual["risk"]["checked"] == 95 and actual["risk"]["tower_gap_mm"] >= 6
    assert not actual["risk"]["strength_verified"]
    assert actual["chosen"]["filament_g"] > 0 and actual["chosen"]["print_time_s"] > 0


def test_wrong_tool_at_the_foot_is_rejected(tmp_path):
    import quarter
    import zipfile

    project = tmp_path / "wrong.3mf"
    with zipfile.ZipFile(project, "w") as z:
        z.writestr("Metadata/plate_1.gcode",
                   "T0 H-1\n; Z_HEIGHT: 0.2\n; FEATURE: Outer wall\nG1 X9 Y10 E0.2\n")
    days = {"day": {"plate": 1, "xy_mm": [10, 10], "height_mm": 8, "peak": True}}
    with pytest.raises(ValueError, match="expected white"):
        quarter.check_paths(project, days, 1, ["yellow", "white"])
