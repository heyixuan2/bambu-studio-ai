"""A 3D page that shows where a part is weak and which supports break it.

One self-contained HTML file: no network, no installation, opens in any browser. The
supports are drawn from the slicer's own lines, each with its real width and layer height.
"""

from __future__ import annotations

import base64
import gzip
import html
import json
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from bambu_studio_ai._json import ASSETS_DIR
from bambu_studio_ai.strength._sparse import (
    FloatArray,
    Neighbours,
    nearest_source,
    row_lengths,
)
from bambu_studio_ai.strength.analysis import RiskReport
from bambu_studio_ai.strength.toolpaths import SupportPaths

_TEMPLATE = ASSETS_DIR / "risk-map.html"
_DATA_MARK = "/*DATA*/null"
_TITLE_MARK = "<!--TITLE-->"

#: Triangles larger than this are split, so a big flat face can show more than one colour.
_FACE_MM = 1.6
_MAX_TRIANGLES = 400_000
#: Colours cover 10^-3 to 10^3 on a log scale (N for pushes, MPa for bonds).
_DECADES = 3.0
_HARMLESS = 1e3
_NEAREST = 6
_FAR_MM = 2.5
_SUPPORT_LINK_MM = 0.6
_STEP = 65535
_NO_STEP_MM = 1e-6
#: A line that ends this close to its start is a closed loop.
_LOOP_GAP_MM = 0.05
#: Below this the line turns straight back, where a mitre makes no sense.
_HAIRPIN = 0.3
#: One point of a support line as the page's shader reads it, 12 bytes.
_BEAD = np.dtype(
    [("at", "<u2", 3), ("mitre", "i1", 2), ("width", "u1"), ("height", "u1"), ("spare", "u1"),
     ("value", "u1")]
)  # fmt: skip


def write_risk_map(
    report: RiskReport, name: str, path: Path, meta: dict[str, object] | None = None
) -> None:
    """Write the page for ``report`` to ``path``; ``name`` is shown as its title."""
    page = _TEMPLATE.read_text(encoding="utf-8")
    data = json.dumps(dict(_page_data(report, name), plate=meta), ensure_ascii=False).replace(
        "</", "<\\/"
    )
    page = page.replace(_TITLE_MARK, html.escape(name)).replace(_DATA_MARK, data)
    path.write_text(page, encoding="utf-8")


def _page_data(report: RiskReport, name: str) -> dict[str, object]:
    faces = _split_large(report.triangles)
    middles = faces.mean(axis=1)
    near = Neighbours(report.points)
    push = np.full(len(faces), _HARMLESS)
    if report.push_n is not None:
        push = _smooth(near, report.push_n, middles)
    bond = _smooth(near, report.bond_mpa, middles)
    corners = report.triangles.reshape(-1, 3)
    weakest = report.weakest_push
    return {
        "name": name,
        "low": corners.min(axis=0).round(2).tolist(),
        "high": corners.max(axis=0).round(2).tolist(),
        "mesh": _quantised(faces.reshape(-1, 3)),
        "colours": _pack(np.stack([_code(push), _code(bond)], axis=1)),
        "supports": _beads(report),
        "bond": {
            "low": report.bond.low_mpa,
            "high": report.bond.high_mpa,
            "calibrated": report.bond.calibrated,
        },
        "layers": report.strength.between_layers_mpa,
        "filament": report.strength.filament,
        "measured": report.strength.measured,
        "push": weakest and {"n": round(weakest[0], 2), "at": weakest[1].round(1).tolist()},
        "parts": [
            {
                "pulled": float(f"{removal.pulled_mpa:.4g}"),
                "peeled": float(f"{removal.peeled_mpa:.4g}"),
                "force": float(f"{removal.pull_force_n:.3g}"),
                "at": removal.contact.centre.round(1).tolist(),
                "breaks": removal.breaks_at.round(1).tolist(),
            }
            for removal in report.removals
        ],
    }


def _split_large(triangles: FloatArray) -> FloatArray:
    """Cut triangles with long edges into four, until all are small or there are too many."""
    while True:
        edges = triangles - np.roll(triangles, -1, axis=1)
        large = np.sqrt((edges**2).sum(axis=2)).max(axis=1) > _FACE_MM
        if not large.any() or len(triangles) + 3 * int(large.sum()) > _MAX_TRIANGLES:
            return triangles
        a, b, c = np.moveaxis(triangles[large], 1, 0)
        ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
        quarters = [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
        pieces = [np.stack(corners, axis=1) for corners in quarters]
        triangles = np.concatenate([triangles[~large], *pieces])


def _smooth(near: Neighbours, values: FloatArray, at: FloatArray) -> FloatArray:
    """Values at ``at`` from the nearest analysed points, averaged on a log scale."""
    distance, index = near.nearest(at, _NEAREST)
    weight = 1 / (distance + 0.15) ** 2
    mean = (np.log10(values)[index] * weight).sum(axis=1) / weight.sum(axis=1)
    # Close to the plate nothing was analysed: there the plate holds the part.
    return np.where(distance[:, 0] > _FAR_MM, _HARMLESS, 10**mean)


def _beads(report: RiskReport) -> dict[str, object] | None:
    """The support lines, coloured by what happens when their patch is pulled off."""
    supports = report.supports
    if len(supports.points) == 0:
        return None
    low = supports.points.min(axis=0)
    step = float(np.ptp(supports.points, axis=0).max()) / _STEP or 1.0
    beads = np.zeros(len(supports.points), dtype=_BEAD)
    beads["at"] = np.round((supports.points - low) / step)
    beads["mitre"] = np.round(np.clip(_mitres(supports) * 60, -127, 127))
    beads["width"] = np.clip(np.round(supports.widths * 100), 0, 255)
    beads["height"] = np.clip(np.round(supports.heights * 100), 0, 255)
    shade = 1 + np.round(_code(_line_values(report)).astype(np.float64) * 254 / 255)
    beads["value"] = np.where(supports.ends, 0, shade)
    return {"origin": low.tolist(), "step": step, "points": _pack(beads)}


def _line_values(report: RiskReport) -> FloatArray:
    """For each support point, the bond at which pulling off its patch breaks the part."""
    points = report.supports.points
    values = np.full(len(points), _HARMLESS)
    if not report.removals:
        return values
    near = Neighbours(points)
    seeds = np.full(len(points), np.inf)
    for removal in report.removals:
        touched = near.nearest(removal.contact.points)[1]
        seeds[touched] = np.minimum(seeds[touched], removal.pulled_mpa)
    pairs = near.pairs(_SUPPORT_LINK_MM)
    lengths = row_lengths(points[pairs[:, 0]] - points[pairs[:, 1]]) + 1e-3
    source = nearest_source(len(points), pairs, lengths, np.flatnonzero(np.isfinite(seeds)))
    linked = source >= 0
    values[linked] = seeds[source[linked]]
    return values


def _mitres(supports: SupportPaths) -> FloatArray:
    """Sideways direction of the line's edge at each point, so bends and loops stay closed."""
    points, ends = supports.points[:, :2], supports.ends
    count = len(points)
    steps = np.zeros((count, 2))
    steps[:-1] = points[1:] - points[:-1]
    steps[ends] = 0
    lengths = np.hypot(steps[:, 0], steps[:, 1])
    # A point without a step of its own (the end of a line) keeps the last direction.
    last = np.maximum.accumulate(np.where(lengths > _NO_STEP_MM, np.arange(count), 0))
    ahead = steps[last] / np.maximum(lengths[last], 1e-9)[:, None]
    starts = np.roll(ends, 1)
    behind = np.where(starts[:, None], ahead, np.roll(ahead, 1, axis=0))
    first, final = np.flatnonzero(starts), np.flatnonzero(ends)
    gap = points[first] - points[final]
    loop = np.hypot(gap[:, 0], gap[:, 1]) < _LOOP_GAP_MM
    behind[first[loop]] = ahead[final[loop]]
    ahead[final[loop]] = ahead[first[loop]]
    side = np.stack([-ahead[:, 1], ahead[:, 0]], axis=1)
    both = side + np.stack([-behind[:, 1], behind[:, 0]], axis=1)
    size = np.hypot(both[:, 0], both[:, 1])[:, None]
    mitre = both / np.maximum(size, 1e-9)
    stretch = 1 / np.clip((mitre * side).sum(axis=1), 0.5, 1)[:, None]
    return np.where(size < _HAIRPIN, side, mitre * stretch)


def _quantised(points: FloatArray) -> dict[str, object]:
    low = points.min(axis=0)
    step = float(np.ptp(points, axis=0).max()) / _STEP or 1.0
    return {
        "origin": low.tolist(),
        "step": step,
        "points": _pack(np.round((points - low) / step).astype("<u2")),
    }


def _code(values: FloatArray) -> NDArray[np.uint8]:
    """Values on the log scale the page's colours use, as one byte each."""
    share = (np.log10(np.maximum(values, 1e-9)) + _DECADES) / (2 * _DECADES)
    return np.round(np.clip(share, 0, 1) * 255).astype(np.uint8)


def _pack(array: NDArray[np.generic]) -> str:
    return base64.b64encode(gzip.compress(array.tobytes(), 6, mtime=0)).decode("ascii")
