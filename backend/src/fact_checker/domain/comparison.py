from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum


class ReadingOutcome(StrEnum):
    COMPATIBLE = "compatible"
    CLOSE = "close"
    INCOMPATIBLE = "incompatible"
    NO_DATA = "no_data"


class ComparisonResult(StrEnum):
    COMPATIBLE = "compatible"
    CLOSE = "close"
    PARTIAL = "partial"
    INCOMPATIBLE = "incompatible"
    NO_DATA = "no_data"


@dataclass(frozen=True, kw_only=True)
class Reading:
    indicator_id: str
    outcome: ReadingOutcome
    # El texto fija esta lectura: indicador, magnitud y periodo sin ambigüedad
    fixed: bool = False
    # El dato oficial coincide en indicador, periodo, territorio, definición y población
    exact: bool = True
    # Hubo que agregar datos oficiales, por ejemplo para una media anual
    aggregated: bool = False


SUPPORTING = {ReadingOutcome.COMPATIBLE, ReadingOutcome.CLOSE}


def combine(readings: Sequence[Reading]) -> ComparisonResult:
    """Paso 3 del punto 1.4 del hito 1: se aplica la primera regla que se cumpla."""
    fixed = [r for r in readings if r.fixed]
    if len(fixed) > 1:
        raise ValueError("solo puede haber una lectura fijada")
    outcomes = {r.outcome for r in readings}

    if fixed:
        main = fixed[0].outcome
        if main is ReadingOutcome.NO_DATA:
            return ComparisonResult.NO_DATA
        if main is ReadingOutcome.COMPATIBLE:
            return ComparisonResult.COMPATIBLE
        if main is ReadingOutcome.CLOSE:
            return ComparisonResult.CLOSE
    else:
        if not outcomes or (ReadingOutcome.NO_DATA in outcomes and not outcomes & SUPPORTING):
            return ComparisonResult.NO_DATA
        if outcomes == {ReadingOutcome.COMPATIBLE}:
            return ComparisonResult.COMPATIBLE
        if outcomes <= SUPPORTING:
            return ComparisonResult.CLOSE

    if outcomes & SUPPORTING:
        return ComparisonResult.PARTIAL
    return ComparisonResult.INCOMPATIBLE
