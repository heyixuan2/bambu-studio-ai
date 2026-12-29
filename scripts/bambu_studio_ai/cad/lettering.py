"""Letters and numbers as solids, for modelling scripts that use manifold3d.

    from bambu_studio_ai.cad.lettering import text

    plate -= text("JAN", size=8, depth=0.6).translate([0, 0, top - 0.6])   # engraved

``cad.py`` makes this import work in every script it runs.
"""

from __future__ import annotations

import functools
import importlib
import itertools
import os
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Final, Literal, cast

import manifold3d

_m3d = cast("Any", manifold3d)
Align = Literal["left", "center", "right"]
Point = tuple[float, float]

DEFAULT_FONT: Final = (
    Path(__file__).resolve().parents[3] / "assets" / "fonts" / "BarlowCondensed-Bold.ttf"
)
"""Bold and narrow, so that small letters still get strokes a nozzle can print."""
_SUFFIXES: Final = (".ttf", ".otf", ".ttc")
_CURVE_STEPS: Final = 6


class LetteringError(ValueError):
    """The font isn't there, or it has no such letter."""


def text(
    words: str,
    size: float,
    depth: float,
    font: str | os.PathLike[str] | None = None,
    align: Align = "center",
) -> Any:  # noqa: ANN401 (a manifold3d.Manifold, which has no types)
    """One line of letters standing on z = 0, ``depth`` tall, readable from above.

    Args:
        words: the text; spaces are kept, line breaks are not supported.
        size: height of a capital letter in millimetres.
        depth: thickness in millimetres.
        font: a font file, or the name of an installed font such as ``"Arial Bold"``.
            The default has Latin letters only.
        align: which end of the line, or its middle, is at x = 0. Capitals are centred on
            y = 0.

    Raises:
        LetteringError: no such font, a letter it doesn't have, or nothing to draw.
    """
    face = _load(str(font) if font else str(DEFAULT_FONT))
    glyphs, names = face.getGlyphSet(), face.getBestCmap()
    missing = sorted({letter for letter in words if ord(letter) not in names})
    if missing:
        raise LetteringError(
            f"the font has no {' '.join(missing)}; name one that does, e.g. font='Arial Unicode'"
        )
    capital = _capital_height(face)
    scale = size / capital
    outlines: list[list[Point]] = []
    width = 0.0
    for letter in words:
        name = names[ord(letter)]
        outlines += [
            [((x + width) * scale, y * scale - size / 2) for x, y in outline]
            for outline in _outlines(glyphs, name)
        ]
        width += glyphs[name].width
    if not outlines:
        raise LetteringError(f"nothing to draw in {words!r}")
    start = {"left": 0.0, "center": -width * scale / 2, "right": -width * scale}[align]
    return _m3d.Manifold.extrude(_filled(outlines), depth).translate([start, 0, 0])


def _filled(outlines: list[list[Point]]) -> Any:  # noqa: ANN401
    """The area inside the outlines; the holes of 0, 4, 8 and A run the other way round."""
    if hasattr(_m3d, "FillRule"):  # manifold3d 3
        return _m3d.CrossSection(outlines, _m3d.FillRule.NonZero)
    return _m3d.CrossSection.non_zero(outlines)


def _outlines(glyphs: Any, name: str) -> Iterator[list[Point]]:  # noqa: ANN401
    """The closed outlines of one letter, curves cut into short lines."""
    split = importlib.import_module("fontTools.pens.basePen").decomposeQuadraticSegment
    pen = importlib.import_module("fontTools.pens.recordingPen").DecomposingRecordingPen(glyphs)
    glyphs[name].draw(pen)
    points: list[Point] = []
    strokes: list[tuple[str, tuple[Any, ...]]] = pen.value
    for kind, stroke in strokes:
        at = stroke
        if kind == "moveTo":
            points = [at[0]]
        elif kind == "lineTo":
            points.append(at[0])
        elif kind == "curveTo":
            points += _curve([points[-1], *at])
        elif kind == "qCurveTo":
            if at[-1] is None:  # an outline without a point on the curve
                first, last = at[0], at[-2]
                middle = ((first[0] + last[0]) / 2, (first[1] + last[1]) / 2)
                points, at = [middle], (*at[:-1], middle)
            for piece in split(at) if len(at) > 1 else [at]:
                points += _curve([points[-1], *piece])
        elif len(points) > 2:  # noqa: PLR2004 (closePath or endPath: fewer enclose nothing)
            yield points


def _curve(controls: list[Point]) -> list[Point]:
    """Points along a Bezier curve, without its start (de Casteljau)."""
    found: list[Point] = []
    for step in range(1, _CURVE_STEPS + 1):
        share = step / _CURVE_STEPS
        row: list[Point] = controls
        while len(row) > 1:
            row = [
                (a[0] + (b[0] - a[0]) * share, a[1] + (b[1] - a[1]) * share)
                for a, b in itertools.pairwise(row)
            ]
        found.append(row[0])
    return found


def _capital_height(face: Any) -> float:  # noqa: ANN401
    declared = getattr(face["OS/2"], "sCapHeight", 0) if "OS/2" in face else 0
    return float(declared or 0.7 * face["head"].unitsPerEm)


@functools.lru_cache(maxsize=8)
def _load(font: str) -> Any:  # noqa: ANN401
    try:
        read_font = importlib.import_module("fontTools.ttLib").TTFont
    except ImportError as error:
        raise LetteringError(
            f"letters need fonttools. Run: {sys.executable} -m pip install fonttools"
        ) from error
    path = Path(font).expanduser()
    if not path.is_file():
        path = _installed(font)
    try:
        return read_font(path, fontNumber=0)
    except Exception as error:
        raise LetteringError(f"{path} can't be read as a font: {error}") from error


def _installed(name: str) -> Path:
    """The font file called ``name``, ignoring case, spaces and hyphens."""
    wanted = _plain(name)
    for folder in _font_folders():
        for path in sorted(folder.rglob("*")) if folder.is_dir() else ():
            if path.suffix.lower() in _SUFFIXES and _plain(path.stem) == wanted:
                return path
    raise LetteringError(f"no font called {name!r}; give the path of a .ttf or .otf file")


def _plain(name: str) -> str:
    return "".join(letter for letter in name.lower() if letter.isalnum())


def _font_folders() -> list[Path]:
    home = Path.home()
    if sys.platform == "darwin":
        return [home / "Library/Fonts", Path("/Library/Fonts"), Path("/System/Library/Fonts")]
    if sys.platform == "win32":
        windows = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
        return [Path(os.environ.get("LOCALAPPDATA", home)) / "Microsoft/Windows/Fonts", windows]
    return [home / ".local/share/fonts", home / ".fonts", Path("/usr/share/fonts")]
