"""Read the supports Bambu Studio really prints out of a sliced 3MF.

The support is taken from the G-code, not re-created: arcs are followed, and every line keeps
the width and layer height the slicer gave it. Coordinates are plate millimetres, the same
as the model's in that file. ``extruded_mm3`` is what the printer pushes out for a line, so
tests can check the drawn lines against it.
"""

from __future__ import annotations

import math
import re
import zipfile
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from bambu_studio_ai.strength._sparse import BoolArray, FloatArray

_PLATE = re.compile(r"Metadata/plate_\d+\.gcode")
_FILAMENT_AREA_MM2 = math.pi * (1.75 / 2) ** 2
#: Arcs are split so that no chord strays further than this from the true arc.
_ARC_TOLERANCE_MM = 0.02
_MOVES = ("G0 ", "G1 ", "G2 ", "G3 ")


class ToolpathError(ValueError):
    """The file has no G-code, or more than one plate."""


@dataclass(frozen=True)
class SupportPaths:
    """Every support line as a chain of points; ``ends`` marks the last point of each chain."""

    points: FloatArray
    """``(n, 3)`` positions; z is the top of the layer."""
    widths: FloatArray
    heights: FloatArray
    ends: BoolArray
    extruded_mm3: float

    @property
    def lengths(self) -> FloatArray:
        """Length of the line from each point to the next; 0 at the end of a chain."""
        if len(self.points) == 0:
            return np.zeros(0)
        steps = np.append(np.hypot(*np.diff(self.points[:, :2], axis=0).T), 0.0)
        return np.where(self.ends, 0.0, steps)

    @property
    def middles(self) -> FloatArray:
        """Middle of the line from each point to the next."""
        middles = self.points.copy()
        if len(middles):
            middles[:-1] = (self.points[1:] + self.points[:-1]) / 2
        return middles

    @property
    def drawn_mm3(self) -> float:
        """Volume of the lines as drawn: rounded sides, flat top and bottom."""
        flat = self.widths - self.heights * (1 - math.pi / 4)
        return float((self.lengths * self.heights * flat).sum())


@dataclass
class _Reader:
    """G-code state that matters here, and the support lines collected so far."""

    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    width: float = 0.0
    height: float = 0.0
    in_support: bool = False
    feature: str = "Support"
    """Start of the line types to collect."""
    extruded: float = 0.0
    chain: list[tuple[float, float]] = field(default_factory=list[tuple[float, float]])
    rows: list[FloatArray] = field(default_factory=list[FloatArray])
    ends: list[BoolArray] = field(default_factory=list[BoolArray])

    def finish_chain(self) -> None:
        if len(self.chain) > 1:
            row = np.empty((len(self.chain), 5))
            row[:, :2] = self.chain
            row[:, 2:] = self.z, self.width, self.height
            end = np.zeros(len(row), dtype=np.bool_)
            end[-1] = True
            self.rows.append(row)
            self.ends.append(end)
        self.chain = []

    def comment(self, line: str) -> None:
        name, _, value = line[1:].partition(":")
        name = name.strip()
        if name == "FEATURE":
            self.finish_chain()
            self.in_support = value.strip().startswith(self.feature)
        elif name in ("Z_HEIGHT", "LAYER_HEIGHT", "LINE_WIDTH"):
            self.finish_chain()
            attribute = {"Z_HEIGHT": "z", "LAYER_HEIGHT": "height", "LINE_WIDTH": "width"}[name]
            setattr(self, attribute, float(value))

    def move(self, line: str) -> None:
        words = {word[0]: word[1:] for word in line.partition(";")[0].split()[1:]}
        start = (self.x, self.y)
        self.x = float(words.get("X", self.x))
        self.y = float(words.get("Y", self.y))
        travels = "X" in words or "Y" in words or "I" in words
        extrusion = float(words.get("E", 0))
        if not travels:
            return
        if extrusion <= 0 or not self.in_support:
            self.finish_chain()
            return
        if not self.chain:
            self.chain.append(start)
        if line[1] in "23":
            centre = (float(words.get("I", 0)), float(words.get("J", 0)))
            self.chain.extend(_arc(start, (self.x, self.y), centre, clockwise=line[1] == "2"))
        else:
            self.chain.append((self.x, self.y))
        self.extruded += extrusion * _FILAMENT_AREA_MM2


def read_supports(path: Path) -> SupportPaths:
    """The support lines of a sliced 3MF with one plate (empty if it has no supports).

    Raises:
        ToolpathError: there is no G-code in the file, or several plates.
        OSError, zipfile.BadZipFile: the file can't be read.
    """
    with zipfile.ZipFile(path) as archive:
        plates = [name for name in archive.namelist() if _PLATE.fullmatch(name)]
        if len(plates) != 1:
            found = f"{len(plates)} sliced plates" if plates else "no G-code"
            raise ToolpathError(f"{path.name} has {found}; slice one plate with slice.py first")
        text = archive.read(plates[0]).decode("utf-8", errors="replace")
    return parse_supports(text.splitlines())


def parse_supports(lines: Iterable[str]) -> SupportPaths:
    """The support lines in Bambu Studio G-code (relative extrusion, as it always writes)."""
    reader = _Reader()
    for line in lines:
        if line.startswith(";"):
            reader.comment(line)
        elif line.startswith(_MOVES):
            reader.move(line)
    reader.finish_chain()
    if not reader.rows:
        empty = np.zeros(0)
        return SupportPaths(np.zeros((0, 3)), empty, empty, np.zeros(0, dtype=np.bool_), 0.0)
    table = np.concatenate(reader.rows)
    return SupportPaths(
        points=table[:, :3],
        widths=table[:, 3],
        heights=table[:, 4],
        ends=np.concatenate(reader.ends),
        extruded_mm3=reader.extruded,
    )


def read_brim(path: Path) -> FloatArray:
    """``(n, 2)`` points at most 1 mm apart along the brim of a sliced 3MF; empty without one.

    Only the first layer is read, because a brim has no other.
    """
    reader = _Reader(feature="Brim")
    layers = 0
    with zipfile.ZipFile(path) as archive:
        plates = [name for name in archive.namelist() if _PLATE.fullmatch(name)]
        if len(plates) != 1:
            raise ToolpathError(f"{path.name} needs exactly one sliced plate")
        with archive.open(plates[0]) as lines:
            for raw in lines:
                line = raw.decode("utf-8", errors="replace").rstrip()
                if line.startswith("; Z_HEIGHT:"):
                    layers += 1
                    if layers > 1:
                        break
                if line.startswith(";"):
                    reader.comment(line)
                elif line.startswith(_MOVES):
                    reader.move(line)
    reader.finish_chain()
    points: list[FloatArray] = [np.zeros((0, 2))]
    for row in reader.rows:
        for start, end in zip(row[:-1, :2], row[1:, :2], strict=True):
            steps = max(1, math.ceil(math.dist(start, end)))
            along = np.linspace(0.0, 1.0, steps + 1)[:, None]
            points.append(start + (end - start) * along)
    return np.concatenate(points)


def _arc(
    start: tuple[float, float],
    end: tuple[float, float],
    centre: tuple[float, float],
    *,
    clockwise: bool,
) -> list[tuple[float, float]]:
    """Points along a G2/G3 arc after its start; ``centre`` is relative to the start."""
    cx, cy = start[0] + centre[0], start[1] + centre[1]
    radius = math.hypot(*centre)
    first = math.atan2(start[1] - cy, start[0] - cx)
    last = math.atan2(end[1] - cy, end[0] - cx)
    sweep = ((first - last) if clockwise else (last - first)) % (2 * math.pi) or 2 * math.pi
    slack = max(1 - _ARC_TOLERANCE_MM / max(radius, 1.01 * _ARC_TOLERANCE_MM), -0.9)
    count = max(2, math.ceil(sweep / (2 * math.acos(slack))))
    turn = -sweep / count if clockwise else sweep / count
    points = [
        (cx + radius * math.cos(first + turn * i), cy + radius * math.sin(first + turn * i))
        for i in range(1, count)
    ]
    return [*points, end]
