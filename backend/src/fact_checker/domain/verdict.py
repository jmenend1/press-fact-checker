from collections.abc import Sequence
from enum import StrEnum

from fact_checker.domain.comparison import ComparisonResult, Reading, ReadingOutcome


class Verdict(StrEnum):
    TRUE = "TRUE"
    MOSTLY_TRUE = "MOSTLY_TRUE"
    MISLEADING = "MISLEADING"
    FALSE = "FALSE"
    UNVERIFIABLE = "UNVERIFIABLE"


class Confidence(StrEnum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


# Matriz de veredictos admisibles (hito 1, punto 1.4). «No verificable» se añade siempre
_ADMISSIBLE = {
    ComparisonResult.COMPATIBLE: {Verdict.TRUE, Verdict.MOSTLY_TRUE, Verdict.MISLEADING},
    ComparisonResult.CLOSE: {Verdict.MOSTLY_TRUE, Verdict.MISLEADING},
    ComparisonResult.PARTIAL: {Verdict.MOSTLY_TRUE, Verdict.MISLEADING},
    ComparisonResult.INCOMPATIBLE: {Verdict.FALSE},
    ComparisonResult.NO_DATA: set(),
}


def admissible_verdicts(result: ComparisonResult) -> frozenset[Verdict]:
    return frozenset(_ADMISSIBLE[result] | {Verdict.UNVERIFIABLE})


def assess_confidence(readings: Sequence[Reading]) -> Confidence:
    """Punto 1.5 del hito 1: se aplica el nivel más bajo cuya condición se cumpla."""
    if not readings or any(r.outcome is ReadingOutcome.NO_DATA or not r.exact for r in readings):
        return Confidence.LOW
    several_unfixed = len(readings) > 1 and not any(r.fixed for r in readings)
    if several_unfixed or any(r.aggregated for r in readings):
        return Confidence.MEDIUM
    return Confidence.HIGH
