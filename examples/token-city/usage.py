"""Count the tokens of a day from the session logs on this computer.

Only four things are taken from a log line: its time, its ids (to count a message once), and
its token numbers. Messages are never kept, shown or sent anywhere.

Claude Code writes several lines for one message and copies old messages into resumed and
forked sessions, so lines are counted by message id. Its own daily statistics
(stats-cache.json) aren't used: their total agrees with this count, but they put many tokens
on another day.
"""

import json
import os
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, time, timedelta
from pathlib import Path

KINDS = ("input", "cache_write", "cache_read", "output")
#: Several processes pay off above this much log text.
_LARGE_BYTES = 1_000_000_000
_PROCESSES = 4


def claude_logs():
    config = os.environ.get("CLAUDE_CONFIG_DIR")
    folders = [Path(p) for p in config.split(",")] if config else [Path.home() / ".claude",
                                                                  Path.home() / ".config" / "claude"]
    return [path for folder in folders for path in (folder / "projects").rglob("*.jsonl")]


def codex_logs():
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    return [path for name in ("sessions", "archived_sessions") for path in (home / name).rglob("*.jsonl")]


def count(days, tools=("claude",)):
    """``{day: {tool: {kind: tokens}}}`` for the given dates, in this computer's time zone."""
    found = {day: {} for day in days}
    begin = datetime.combine(min(days), time()).timestamp()
    for tool in tools:
        logs = [path for path in {"claude": claude_logs, "codex": codex_logs}[tool]()
                if path.stat().st_mtime >= begin]
        messages = {}
        for part in _read_all(_READERS[tool], logs, frozenset(days)):
            for key, (day, numbers) in part.items():
                known = messages.get(key, (day, numbers))[1]
                messages[key] = day, tuple(map(max, known, numbers))
        for day, numbers in messages.values():
            sums = found[day].setdefault(tool, dict.fromkeys(KINDS, 0))
            for kind, number in zip(KINDS, numbers, strict=True):
                sums[kind] += number
    return found


def _read_all(reader, logs, days):
    logs = sorted(logs, key=lambda path: path.stat().st_size, reverse=True)
    if sum(path.stat().st_size for path in logs) < _LARGE_BYTES:
        yield from (reader(path, days) for path in logs)
        return
    with ProcessPoolExecutor(_PROCESSES) as pool:
        yield from pool.map(reader, logs, [days] * len(logs))


def _lines(path, days, needle):
    """The log lines that hold token numbers and may be from one of the days, decoded."""
    # Logs are in UTC, so a local day can lie on the date before or after.
    dates = {day + timedelta(shift) for day in days for shift in (-1, 0, 1)}
    stamps = [f'"timestamp":"{day}'.encode() for day in dates]
    with open(path, "rb") as file:
        for line in file:
            if needle in line and any(stamp in line for stamp in stamps):
                try:
                    yield json.loads(line)
                except ValueError:
                    continue  # a line still being written


def _local_day(entry):
    return datetime.fromisoformat(entry["timestamp"].replace("Z", "+00:00")).astimezone().date()


def _read_claude(path, days):
    messages = {}
    for entry in _lines(path, days, b'"usage"'):
        message = entry.get("message")
        if entry.get("type") != "assistant" or not isinstance(message, dict) or not message.get("usage"):
            continue
        day = _local_day(entry)
        if day in days:
            usage = message["usage"]
            messages[message.get("id"), entry.get("requestId")] = day, tuple(
                int(usage.get(name) or 0) for name in ("input_tokens", "cache_creation_input_tokens",
                                                       "cache_read_input_tokens", "output_tokens"))
    return messages


def _read_codex(path, days):
    turns, last = {}, None
    for entry in _lines(path, days, b'"token_count"'):
        info = (entry.get("payload") or {}).get("info")
        if not info or not info.get("last_token_usage"):
            continue
        so_far, usage = info["total_token_usage"]["total_tokens"], info["last_token_usage"]
        if so_far == last:
            continue  # the same turn, reported again
        last, day = so_far, _local_day(entry)
        if day in days:
            cached = int(usage.get("cached_input_tokens") or 0)
            turns[entry["timestamp"], so_far] = day, (
                int(usage.get("input_tokens") or 0) - cached, 0, cached, int(usage.get("output_tokens") or 0))
    return turns


_READERS = {"claude": _read_claude, "codex": _read_codex}


def total(tools, what="all"):
    """Tokens of one day over its tools: ``"all"`` of them, or only the ``"output"``."""
    kinds = KINDS if what == "all" else ("output",)
    return sum(numbers[kind] for numbers in tools.values() for kind in kinds)


def parse_day(text, today=None):
    today = today or date.today()
    named = {"today": today, "yesterday": today - timedelta(1)}
    return named.get(text) or date.fromisoformat(text)
