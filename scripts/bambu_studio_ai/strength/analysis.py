"""From a sliced 3MF to an answer: where the part is weak, and which supports break it."""

from __future__ import annotations

import json
import zipfile
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Literal, cast

import numpy as np

from bambu_studio_ai.mesh import _backend
from bambu_studio_ai.mesh.load import load_mesh
from bambu_studio_ai.strength._sparse import FloatArray
from bambu_studio_ai.strength.contacts import Surface, find_contacts
from bambu_studio_ai.strength.grid import solid_grid
from bambu_studio_ai.strength.material import Strength, strength_of
from bambu_studio_ai.strength.push import breaking_push, press_spots
from bambu_studio_ai.strength.removal import PEAK_POINTS, Removal, pull_off
from bambu_studio_ai.strength.solver import ElasticPart
from bambu_studio_ai.strength.toolpaths import SupportPaths, read_supports

_SETTINGS = "Metadata/project_settings.config"
#: Finest and coarsest cells; the size is chosen so the part has about ``_TARGET_CELLS``.
_FINEST_MM = 0.4
_COARSEST_MM = 2.0
_TARGET_CELLS = 130_000
#: Above this cell size a wall of two print lines is thinner than a cell and gets blurred.
BLURRED_MM = 0.9
_CONTACT_SAMPLES = 700_000
_RESULT_SAMPLES = 24_000
#: Results closer to the plate than this are the plate holding on, not the part breaking.
_ABOVE_BASE_MM = 1.0
_BELOW_SURFACE_MM = 0.05
_LOOSE_SHARE = 0.01
#: Features much thinner than this are pressed more densely.
_THIN_BOX_MM = 6.0
DEFAULT_PRESSES = 128

Verdict = Literal["breaks", "risky", "ok", "no supports"]


@dataclass(frozen=True)
class BondRange:
    """How hard supports stick to the part (MPa), as a range because nobody publishes it."""

    low_mpa: float
    high_mpa: float
    calibrated: bool
    """True once it comes from a test piece printed on the user's own machine."""


#: From a support that nearly falls off to one that has to be levered off with pliers.
#: These are assumptions, not measurements; ``calibrate.py`` replaces them.
ASSUMED_BOND = BondRange(low_mpa=0.1, high_mpa=1.0, calibrated=False)


@dataclass(frozen=True)
class RiskReport:
    """Everything the command line, the plan and the 3D map need."""

    triangles: FloatArray
    supports: SupportPaths
    strength: Strength
    bond: BondRange
    removals: list[Removal]
    """One per support patch, the most dangerous first."""
    points: FloatArray
    """Surface points the two arrays below belong to."""
    push_n: FloatArray | None
    """Fingertip push that breaks the part at each point; ``None`` if not asked for."""
    bond_mpa: FloatArray
    """Lowest support bond at which removing a support breaks the part at each point."""
    cell_mm: float
    pieces_ignored: bool
    """The plate holds more than one loose body; only the largest was analysed."""

    @property
    def breaking(self) -> list[Removal]:
        """Supports that break the part even if they barely stick."""
        return [r for r in self.removals if r.pulled_mpa < self.bond.low_mpa]

    @property
    def risky(self) -> list[Removal]:
        """Supports that break the part if they stick well."""
        low, high = self.bond.low_mpa, self.bond.high_mpa
        return [r for r in self.removals if low <= r.pulled_mpa < high]

    @property
    def verdict(self) -> Verdict:
        """``breaks`` is a veto; ``risky`` is a warning."""
        if not self.removals:
            return "no supports" if len(self.supports.points) == 0 else "ok"
        if self.breaking:
            return "breaks"
        return "risky" if self.risky else "ok"

    @property
    def weakest_push(self) -> tuple[float, FloatArray] | None:
        """The smallest fingertip push that breaks the part (N), and where."""
        if self.push_n is None or len(self.push_n) == 0:
            return None
        order = np.argsort(self.push_n)[:PEAK_POINTS]
        return float(self.push_n[order].mean()), self.points[int(order[0])]


def analyse(
    path: Path,
    bond: BondRange = ASSUMED_BOND,
    presses: int = DEFAULT_PRESSES,
    cell_mm: float | None = None,
) -> RiskReport:
    """Analyse the one part in a sliced 3MF, together with the supports in its G-code.

    Args:
        path: a file sliced by Bambu Studio that still contains the model.
        bond: how hard the supports stick.
        presses: how many spots to press with a fingertip; 0 skips that part.
        cell_mm: cell size of the calculation; chosen from the part's volume if ``None``.

    Raises:
        MeshLoadError, ToolpathError: the file has no model or no single sliced plate.
        SolverError: the part can't be analysed.
        OSError, zipfile.BadZipFile: the file can't be read.
    """
    supports = read_supports(path)
    model = _Model(path, cell_mm)
    contacts = find_contacts(supports, model.surface, model.base)
    removals, bond_mpa = pull_off(model.part, contacts, model.looked_at, model.strength)
    return RiskReport(
        triangles=model.triangles,
        supports=supports,
        strength=model.strength,
        bond=bond,
        removals=sorted(removals, key=lambda removal: removal.pulled_mpa),
        points=model.looked_at,
        push_n=model.press(presses) if presses else None,
        bond_mpa=bond_mpa,
        cell_mm=model.grid.size,
        pieces_ignored=model.grid.dropped > _LOOSE_SHARE,
    )


def add_pushes(report: RiskReport, path: Path, presses: int = DEFAULT_PRESSES) -> RiskReport:
    """``report``, which :func:`analyse` made from ``path`` without pushes, with them."""
    return replace(report, push_n=_Model(path, report.cell_mm).press(presses))


class _Model:
    """The part from a sliced file, ready to be loaded, and the points to look at."""

    def __init__(self, path: Path, cell_mm: float | None) -> None:
        mesh = load_mesh(path).mesh
        self.strength = strength_of(*filament_of(path))
        self.triangles = np.asarray(mesh.triangles, dtype=np.float64)
        self.grid = solid_grid(self.triangles, cell_mm or _cell_size(abs(float(mesh.volume))))
        self.base = float(self.triangles[:, :, 2].min())
        self.part = ElasticPart(self.grid, held_below=self.grid.rigid_base())
        points, faces = _backend.sample_surface(mesh, _CONTACT_SAMPLES, seed=0)
        normals = np.asarray(mesh.face_normals, dtype=np.float64)[faces]
        mine = self.part.touches(points)
        self.surface = Surface(points[mine], normals[mine])
        upper = np.flatnonzero(self.surface.points[:, 2] > self.base + _ABOVE_BASE_MM)
        self._upper = Surface(self.surface.points[upper], self.surface.normals[upper])
        # Random points come in random order, so the first ones are an even sample.
        inwards = self._upper.normals[:_RESULT_SAMPLES] * _BELOW_SURFACE_MM
        self.looked_at: FloatArray = self._upper.points[:_RESULT_SAMPLES] - inwards

    def press(self, presses: int) -> FloatArray:
        """Fingertip push that breaks the part at each point looked at (N)."""
        share = self.grid.solid_share(self._upper.points, _THIN_BOX_MM)
        spots = press_spots(self._upper, share, presses)
        return breaking_push(self.part, self._upper, spots, self.looked_at, self.strength)


def _cell_size(volume: float) -> float:
    return float(np.clip((volume / _TARGET_CELLS) ** (1 / 3), _FINEST_MM, _COARSEST_MM))


def filament_of(path: Path) -> tuple[str, str]:
    """Profile name and type of the first filament in a sliced 3MF; empty if it has none."""
    with zipfile.ZipFile(path) as archive:
        try:
            settings: object = json.loads(archive.read(_SETTINGS))
        except (KeyError, ValueError):
            return "", ""
    if not isinstance(settings, dict):
        return "", ""
    known = cast("dict[str, object]", settings)
    return _first(known.get("filament_settings_id")), _first(known.get("filament_type"))


def _first(value: object) -> str:
    if isinstance(value, list) and value:
        return str(cast("list[object]", value)[0])
    return ""
