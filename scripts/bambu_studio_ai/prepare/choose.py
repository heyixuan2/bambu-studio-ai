"""Pick the way of printing that is least likely to end in a broken part."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from bambu_studio_ai.prepare.trials import Trial
from bambu_studio_ai.strength.analysis import RiskReport, Verdict

#: Differences in support weight below this don't outweigh the modelled orientation.
_SUPPORT_STEP_G = 0.5
#: Calculating takes much longer than slicing, so only the most promising are calculated.
MAX_ANALYSED = 6
_BADNESS: dict[Verdict, int] = {"no supports": 0, "ok": 0, "risky": 1, "breaks": 2}


@dataclass(frozen=True)
class Judged:
    """A trial and what removing its supports does; ``verdict`` is ``None`` if not calculated."""

    trial: Trial
    verdict: Verdict | None
    report: RiskReport | None = None

    @property
    def weakest_mpa(self) -> float | None:
        """Support bond at which the first support breaks the part."""
        removals = self.report.removals if self.report else []
        return min((removal.pulled_mpa for removal in removals), default=None)


def choose(
    trials: Sequence[Trial], analyse: Callable[[Trial], RiskReport]
) -> tuple[Judged, list[Judged]]:
    """The best trial and all of them, in the order they were considered.

    The order is: little support, then the orientation the part was modelled in, then a short
    print. The first one whose supports come off safely wins; if none is safe, the one that
    comes closest does.
    """
    ordered = sorted(trials, key=_preference)
    judged: list[Judged] = []
    best: Judged | None = None
    analysed = 0
    for trial in ordered:
        if (best and _badness(best) == 0) or analysed >= MAX_ANALYSED:
            judged.append(Judged(trial, None))
            continue
        if trial.supports == "none":
            current = Judged(trial, "no supports")
        else:
            report = analyse(trial)
            current = Judged(trial, report.verdict, report)
            analysed += 1
        judged.append(current)
        if best is None or _rank(current) < _rank(best):
            best = current
    if best is None:
        raise ValueError("no trials to choose from")
    return best, judged


def _preference(trial: Trial) -> tuple[int, bool, float]:
    weight = round(trial.support_g / _SUPPORT_STEP_G)
    return weight, not trial.pose.as_modelled, trial.estimate.print_time_s


def _badness(judged: Judged) -> int:
    return _BADNESS[judged.verdict] if judged.verdict else max(_BADNESS.values())


def _rank(judged: Judged) -> tuple[int, float]:
    return _badness(judged), -(judged.weakest_mpa or 0.0)
