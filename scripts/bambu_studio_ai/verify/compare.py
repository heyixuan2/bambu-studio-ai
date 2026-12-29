"""Check a model against its print card, one line per requirement."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import trimesh

from bambu_studio_ai.mesh import _backend, diagnose
from bambu_studio_ai.mesh.thickness import THIN_FAIL_PCT, check_wall_thickness
from bambu_studio_ai.verify.card import HoleRequest, PrintCard
from bambu_studio_ai.verify.holes import Hole, find_holes


@dataclass(frozen=True)
class Finding:
    """One requirement and whether the model meets it."""

    requirement: str
    passed: bool
    found: str


def compare(mesh: trimesh.Trimesh, card: PrintCard) -> list[Finding]:
    """Check everything on ``card`` that can be measured on ``mesh`` (in millimetres)."""
    bounds = np.asarray(mesh.bounds, dtype=np.float64)
    edges = np.sort(bounds[1] - bounds[0])[::-1]
    size = " x ".join(f"{edge:.2f}" for edge in edges)
    tolerance = card.tolerance_mm
    findings: list[Finding] = []
    if card.size_mm:
        # The part may lie differently from how it was described, so compare sorted edges.
        wanted = np.sort(np.array(card.size_mm))[::-1]
        text = " x ".join(f"{edge:g}" for edge in wanted)
        fits = bool((np.abs(edges - wanted) <= tolerance + 1e-6).all())
        findings.append(Finding(f"size {text} mm (± {tolerance:g})", fits, f"{size} mm"))
    if card.longest_mm:
        fits = abs(float(edges[0]) - card.longest_mm) <= tolerance + 1e-6
        text = f"longest side {card.longest_mm:g} mm (± {tolerance:g})"
        findings.append(Finding(text, fits, f"{edges[0]:.2f} mm"))
    faces = np.asarray(mesh.face_adjacency, dtype=np.int64).reshape(-1, 2)
    bodies = int(_backend.connected_labels(len(mesh.faces), faces).max()) + 1
    findings.append(Finding(f"{card.bodies} separate piece(s)", bodies == card.bodies, f"{bodies}"))
    if card.holes:
        findings += _check_holes(find_holes(mesh), card.holes)
    if card.min_wall_mm:
        findings.append(_check_wall(mesh, card.min_wall_mm))
    return findings


def _check_holes(holes: list[Hole], requests: tuple[HoleRequest, ...]) -> list[Finding]:
    found = ", ".join(
        f"{hole.diameter_mm:.2f} mm {'through' if hole.through else 'blind'}" for hole in holes
    )
    findings: list[Finding] = []
    for request in requests:
        matching = [
            hole
            for hole in holes
            if abs(hole.diameter_mm - request.diameter_mm) <= request.tolerance_mm
            and request.through in (None, hole.through)
        ]
        kind = {None: "", True: "through ", False: "blind "}[request.through]
        text = f"{request.count} {kind}hole(s) of {request.diameter_mm:g} mm"
        text += f" (± {request.tolerance_mm:g})"
        count = f"{len(matching)}; all round holes: {found or 'none'}"
        findings.append(Finding(text, len(matching) == request.count, count))
    return findings


def _check_wall(mesh: trimesh.Trimesh, wall_mm: float) -> Finding:
    result = check_wall_thickness(mesh, diagnose(mesh), wall_mm)
    text = f"walls of at least {wall_mm:g} mm"
    if result.thin_area_pct is None:
        return Finding(text, passed=False, found="not measurable: the mesh isn't closed")
    passed = result.thin_area_pct <= THIN_FAIL_PCT
    return Finding(text, passed, f"{result.thin_area_pct:.1f} % of the surface is thinner")
