from dataclasses import dataclass
from enum import StrEnum

from fact_checker.domain.claim import Magnitude
from fact_checker.domain.periods import Frequency


class Topic(StrEnum):
    EMPLOYMENT = "employment"
    PRICES = "prices"
    POPULATION = "population"
    HOUSING = "housing"


class Aggregation(StrEnum):
    """Cómo se resume un año: los parados se promedian y las compraventas se suman."""

    MEAN = "mean"
    SUM = "sum"


@dataclass(frozen=True, kw_only=True)
class Indicator:
    id: str
    name: str
    topic: Topic
    synonyms: tuple[str, ...]
    source: str
    operation: str
    magnitude: Magnitude
    unit: str
    frequency: Frequency
    aggregation: Aggregation = Aggregation.MEAN
    # Grupo al que se limita: «menores de 25 años»
    population: str | None = None
    # El dato se obtiene sumando varias series oficiales
    summed: bool = False
    territories: frozenset[str]
    alternative_readings: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()

    @property
    def is_percentage(self) -> bool:
        return self.magnitude in (Magnitude.RATE, Magnitude.RELATIVE_CHANGE)
