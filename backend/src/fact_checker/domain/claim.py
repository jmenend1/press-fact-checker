from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import StrEnum


class ClaimType(StrEnum):
    POINT_VALUE = "point_value"
    CHANGE = "change"
    COMPARISON = "comparison"
    RECORD = "record"


class Magnitude(StrEnum):
    ABSOLUTE_VALUE = "absolute_value"
    RATE = "rate"
    RELATIVE_CHANGE = "relative_change"
    POINT_DIFFERENCE = "point_difference"
    # Veces: «el doble» es 2; «la mitad», 0,5
    RATIO = "ratio"


class Qualifier(StrEnum):
    ALMOST = "almost"
    MORE_THAN = "more_than"
    LESS_THAN = "less_than"
    ABOUT = "about"


class Relation(StrEnum):
    LESS_THAN = "less_than"
    GREATER_THAN = "greater_than"
    LOWEST = "lowest"
    HIGHEST = "highest"
    RISES = "rises"
    FALLS = "falls"
    # Sin interrupción: «no paró de subir»
    KEEPS_RISING = "keeps_rising"
    KEEPS_FALLING = "keeps_falling"


@dataclass(frozen=True)
class Period:
    start: date
    end: date

    def __post_init__(self) -> None:
        if self.end < self.start:
            raise ValueError("el periodo termina antes de empezar")


# Campos propios que exige cada tipo (hito 1, punto 1.2)
REQUIRED_FIELDS = {
    ClaimType.POINT_VALUE: ("claimed_value",),
    # Necesita la cifra o, si no la hay, el sentido: se comprueba aparte
    ClaimType.CHANGE: (),
    ClaimType.COMPARISON: ("comparison_target", "relation"),
    ClaimType.RECORD: ("relation",),
}

# Sentido de una variación sin cifra
DIRECTIONS = {Relation.RISES, Relation.FALLS, Relation.KEEPS_RISING, Relation.KEEPS_FALLING}

# Sin estos campos no se pueden enumerar las lecturas: si faltan, son ambiguos
AMBIGUOUS_WHEN_MISSING = ("indicator", "magnitude", "period", "territory")
# Solo estos tipos se miden desde un periodo de partida
TYPES_WITH_BASELINE = {ClaimType.CHANGE, ClaimType.RECORD}


@dataclass(frozen=True, kw_only=True)
class Claim:
    literal_text: str
    type: ClaimType
    indicator: str | None = None
    claimed_value: Decimal | None = None
    precision: Decimal | None = None
    qualifier: Qualifier | None = None
    magnitude: Magnitude | None = None
    period: Period | None = None
    baseline_period: Period | None = None
    territory: str | None = None
    population: str | None = None
    comparison_target: str | None = None
    relation: Relation | None = None
    text_date: date | None = None
    speaker: str | None = None
    # Los que el texto no aclara aunque tengan valor, como «en 2024»
    ambiguous_fields: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        missing = [name for name in REQUIRED_FIELDS[self.type] if getattr(self, name) is None]
        if missing:
            raise ValueError(f"faltan campos obligatorios para {self.type}: {', '.join(missing)}")
        if self._is_change_without_figure and self.relation not in DIRECTIONS:
            raise ValueError("una variación necesita una cifra o un sentido")
        if self.claimed_value is not None and (self.precision is None or self.precision <= 0):
            raise ValueError("una cifra necesita una precisión positiva")
        if (
            self.magnitude is Magnitude.RATIO
            and self.claimed_value is not None
            and self.claimed_value <= 0
        ):
            raise ValueError("las veces son siempre mayores que cero")

    @property
    def _is_change_without_figure(self) -> bool:
        return self.type is ClaimType.CHANGE and self.claimed_value is None

    @property
    def ambiguous(self) -> frozenset[str]:
        missing = {name for name in AMBIGUOUS_WHEN_MISSING if getattr(self, name) is None}
        if self._is_change_without_figure:
            # El sentido es el mismo en cualquier magnitud
            missing.discard("magnitude")
        if self.type in TYPES_WITH_BASELINE and self.baseline_period is None:
            missing.add("baseline_period")
        return self.ambiguous_fields | missing
