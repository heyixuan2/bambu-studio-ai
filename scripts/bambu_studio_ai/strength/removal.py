"""Pull every support off the part, one at a time: does the support let go, or the part break?

How hard a support sticks isn't known in advance, so the question is turned round: how hard
may it stick before the part breaks first? Each patch is pulled off in one go, and once more
by peeling it from the end that gives way most.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from bambu_studio_ai.strength._sparse import FloatArray, row_lengths
from bambu_studio_ai.strength.contacts import Contact
from bambu_studio_ai.strength.material import Strength
from bambu_studio_ai.strength.solver import ElasticPart

#: When peeling, this much of the patch (mm from its loosest end) carries the pull.
PEEL_MM = 3.0
#: The break is judged on the mean of this many most stressed points, not on a single peak.
PEAK_POINTS = 6
#: Load cases solved together; more would only use more memory.
_BATCH = 24
_TINY = 1e-9


@dataclass(frozen=True)
class Removal:
    """What happens when one support patch is pulled off."""

    contact: Contact
    pulled_mpa: float
    """The part breaks first if the support sticks harder than this and is pulled off whole."""
    peeled_mpa: float
    """The same when it is peeled off from one end."""
    breaks_at: FloatArray
    """Where the part gives way."""

    @property
    def pull_force_n(self) -> float:
        """Force on the patch when the part breaks."""
        return self.pulled_mpa * self.contact.area


def pull_off(
    part: ElasticPart, contacts: Sequence[Contact], points: FloatArray, strength: Strength
) -> tuple[list[Removal], FloatArray]:
    """Pull off each contact in turn.

    Args:
        part: the part, held at its base.
        contacts: the support patches.
        points: surface points where a break is looked for.
        strength: what the filament takes.

    Returns:
        One result per contact, and for each of ``points`` the lowest bond (MPa) at which
        pulling some support breaks the part there.
    """
    results: list[Removal] = []
    worst = np.zeros(len(points))
    for start in range(0, len(contacts), _BATCH):
        batch = contacts[start : start + _BATCH]
        moved = part.solve(np.stack([_unit_pull(part, contact) for contact in batch], axis=-1))
        whole = strength.utilisation(part.stress(moved, points))
        ends = [_loose_end(part, moved[..., i], contact) for i, contact in enumerate(batch)]
        moved = part.solve(np.stack([_unit_pull(part, end) for end in ends], axis=-1))
        peeled = strength.utilisation(part.stress(moved, points))
        for i, contact in enumerate(batch):
            order = np.argsort(-whole[:, i])[:PEAK_POINTS]
            results.append(
                Removal(
                    contact=contact,
                    pulled_mpa=1 / max(float(whole[order, i].mean()), _TINY),
                    peeled_mpa=1 / max(peak(peeled[:, i]), _TINY),
                    breaks_at=points[int(order[0])],
                )
            )
        worst = np.maximum(worst, whole.max(axis=1))
    return results, 1 / np.maximum(worst, _TINY)


def peak(values: FloatArray) -> float:
    """Mean of the few largest values."""
    return float(np.sort(values)[-PEAK_POINTS:].mean())


def _unit_pull(part: ElasticPart, contact: Contact) -> FloatArray:
    """The support pulling straight off the surface with 1 MPa over the patch."""
    return part.spread(contact.points, contact.normals * contact.areas[:, None])


def _loose_end(part: ElasticPart, moved: FloatArray, contact: Contact) -> Contact:
    """The end of a patch that moves most under the pull: where peeling starts."""
    travel = row_lengths(part.displacement_at(moved, contact.points))
    start = contact.points[int(np.argmax(travel))]
    return contact.part_of(row_lengths(contact.points - start) < PEEL_MM)
