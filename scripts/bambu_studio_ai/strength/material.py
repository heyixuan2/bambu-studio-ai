"""How much stress a printed filament takes, along the layers and between them.

The numbers live in ``assets/strengths.json``. Filaments without a data sheet there borrow
the weakest known one of their type, or the weakest of all, and say so.
"""

from __future__ import annotations

import functools
from dataclasses import dataclass, replace

import numpy as np

from bambu_studio_ai import _json
from bambu_studio_ai.strength._sparse import FloatArray, smallest_eigenpairs


@dataclass(frozen=True)
class Strength:
    """Tensile strength of printed, solid material."""

    filament: str
    filament_type: str
    in_layer_mpa: float
    between_layers_mpa: float
    source: str
    measured: bool = True
    """False when another filament's numbers stand in for this one's."""

    def utilisation(self, stress: FloatArray) -> FloatArray:
        """How close ``(points, 6, cases)`` stresses come to breaking the part; 1 = breaks.

        The worst pull in any direction counts against the strength within a layer, and the
        pull straight across the layers against the weaker bond between them. Squeezing
        doesn't break a printed part, so only pulling counts.
        """
        tensor = np.moveaxis(stress[:, [[0, 3, 5], [3, 1, 4], [5, 4, 2]]], 3, 1)
        worst = smallest_eigenpairs(tensor)[0][..., 2]
        across = stress[:, 2] / self.between_layers_mpa
        return np.maximum(np.maximum(worst / self.in_layer_mpa, across), 0.0)


def strength_of(filament: str, filament_type: str) -> Strength:
    """Strength of a Bambu Studio filament profile, e.g. ``"Bambu PLA Matte @BBL A1"``."""
    known = _known()
    name = filament.partition("@")[0].strip()
    for entry in known:
        if entry.filament.casefold() == name.casefold():
            return entry
    alike = [entry for entry in known if entry.filament_type == filament_type.upper()]
    stand_in = min(alike or known, key=lambda entry: entry.between_layers_mpa)
    return replace(stand_in, measured=False)


@functools.cache
def _known() -> tuple[Strength, ...]:
    where = "strengths.json"
    data = _json.load_asset(where)
    filaments = _json.obj(_json.field(data, "filaments", where), where)
    return tuple(_parse(name, _json.obj(entry, name)) for name, entry in filaments.items())


def _parse(name: str, entry: _json.JsonObject) -> Strength:
    return Strength(
        filament=name,
        filament_type=_json.text(entry, "filament_type", name),
        in_layer_mpa=_json.number(_json.field(entry, "in_layer", name), name),
        between_layers_mpa=_json.number(_json.field(entry, "between_layers", name), name),
        source=_json.text(entry, "source", name),
    )
