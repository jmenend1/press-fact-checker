from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from fact_checker.application.ports import (
    IndicatorCatalog,
    OfficialData,
    OfficialDataSource,
    SourceUnavailable,
)
from fact_checker.domain.claim import Claim, ClaimType, Magnitude, Period
from fact_checker.domain.comparator import (
    ComparedReading,
    Comparison,
    FormKind,
    PeriodForm,
    claimed_period,
    compare,
)
from fact_checker.domain.comparison import ReadingOutcome
from fact_checker.domain.evidence import Evidence
from fact_checker.domain.formatting import MINUS, format_number
from fact_checker.domain.indicator import Indicator
from fact_checker.domain.periods import shift_years

# Anterior a cualquier serie: un récord sin «desde cuándo» necesita la serie entera
SERIES_START = date(1900, 1, 1)

MATCH_LABELS = {
    ReadingOutcome.COMPATIBLE: "Sí",
    ReadingOutcome.CLOSE: "Casi",
    ReadingOutcome.INCOMPATIBLE: "No",
    ReadingOutcome.NO_DATA: "Sin dato",
}
_MEASURES = {
    Magnitude.ABSOLUTE_VALUE: "diferencia",
    Magnitude.RELATIVE_CHANGE: "variación relativa",
    Magnitude.POINT_DIFFERENCE: "diferencia en puntos",
    Magnitude.RATIO: "veces",
}
_FORMS = {FormKind.VALUE: "", FormKind.MEAN: "media de ", FormKind.TOTAL: "total de "}


@dataclass(frozen=True, kw_only=True)
class ReadingRow:
    """Una fila de la tabla, con los textos que lee el periodista."""

    compares: str
    official: str
    claimed: str
    matches: str
    fixed_by_text: bool
    formula: str | None
    indicator_name: str
    period: str
    warnings: tuple[str, ...]
    evidence_ids: tuple[str, ...]


@dataclass(frozen=True, kw_only=True)
class CheckedFigure:
    comparison: Comparison
    table: tuple[ReadingRow, ...]
    evidence: tuple[Evidence, ...]


def _needed_period(claim: Claim) -> Period | None:
    """Un margen de un año cubre el periodo de partida que el texto no dice."""
    period = claimed_period(claim)
    if period is None:
        return None
    if claim.baseline_period:
        start = min(claim.baseline_period.start, period.start)
    elif claim.type is ClaimType.RECORD:
        return Period(SERIES_START, period.end)
    else:
        start = period.start
    return Period(shift_years(Period(start, start), -1).start, period.end)


def _describe_slot(slot: Period) -> str:
    start, end = slot.start, slot.end
    if start.month == 1 and end.month == 12:
        return str(start.year)
    if start.month == end.month:
        return f"{start.month:02}/{start.year}"
    return f"{(start.month + 2) // 3}T {start.year}"


def _describe_slots(kind: FormKind, slots: tuple[Period, ...]) -> str:
    first, last = slots[0], slots[-1]
    if len(slots) == 1:
        text = _describe_slot(first)
    elif (first.start.month, last.end.month) == (1, 12) and first.start.year == last.end.year:
        text = str(first.start.year)
    else:
        text = f"{_describe_slot(first)} a {_describe_slot(last)}"
    return _FORMS[kind] + text


def _describe_period(form: PeriodForm) -> str:
    text = _describe_slots(form.kind, form.slots)
    if form.baseline:
        return f"{text} frente a {_describe_slots(form.kind, form.baseline)}"
    return text


def _decimals(value: Decimal) -> int:
    # Sin los ceros que deja pasar de miles de personas a personas
    exponent = value.normalize().as_tuple().exponent
    return max(0, -exponent) if isinstance(exponent, int) else 0


def _with_unit(value: Decimal, magnitude: Magnitude, unit: str, decimals: int) -> str:
    number = format_number(value, decimals)
    suffix = {
        Magnitude.RATE: "%",
        Magnitude.RELATIVE_CHANGE: "%",
        Magnitude.POINT_DIFFERENCE: "puntos",
        Magnitude.RATIO: "veces",
    }.get(magnitude, unit)
    return f"{number} {suffix}"


def _level(value: Decimal) -> str:
    """Los datos se enseñan como se publican; las medias, con dos decimales como mucho."""
    return format_number(value, min(_decimals(value), 2))


def _formula(row: ComparedReading, unit: str, decimals: int) -> str | None:
    if row.official is None or row.initial is None or row.final is None or not row.form.baseline:
        return None
    initial, final = _level(row.initial), _level(row.final)
    result = _with_unit(row.official, row.magnitude, unit, decimals)
    if row.magnitude is Magnitude.RELATIVE_CHANGE:
        return f"({final} {MINUS} {initial}) / {initial} = {result}"
    if row.magnitude is Magnitude.RATIO:
        return f"{final} / {initial} = {result}"
    return f"{final} {MINUS} {initial} = {result}"


def _row(claim: Claim, row: ComparedReading, indicator: Indicator, ids: list[str]) -> ReadingRow:
    is_change = claim.type in (ClaimType.CHANGE, ClaimType.COMPARISON)
    # La precisión conserva los ceros que sí dijo la persona: «10,0 %»
    claimed_decimals = _decimals(claim.precision) if claim.precision is not None else 0
    if row.official is None:
        decimals = 0
    elif is_change and row.magnitude is not Magnitude.ABSOLUTE_VALUE:
        # Un decimal más que el texto deja ver si la cifra se ha redondeado
        decimals = max(1, claimed_decimals)
    else:
        decimals = min(_decimals(row.official), 2)
    name = indicator.name
    if is_change:
        name = f"{name}, {_MEASURES[row.magnitude]}"
    return ReadingRow(
        compares=name,
        official=(
            MATCH_LABELS[ReadingOutcome.NO_DATA]
            if row.official is None
            else _with_unit(row.official, row.magnitude, indicator.unit, decimals)
        ),
        claimed=(
            "Sin cifra" if row.claimed is None else format_number(row.claimed, claimed_decimals)
        ),
        matches=MATCH_LABELS[row.reading.outcome],
        fixed_by_text=row.reading.fixed,
        formula=_formula(row, indicator.unit, decimals),
        indicator_name=indicator.name,
        period=_describe_period(row.form),
        warnings=indicator.warnings,
        evidence_ids=tuple(ids),
    )


@dataclass(frozen=True)
class CheckFigure:
    """Compara una afirmación ya estructurada con los datos oficiales, sin ningún LLM."""

    catalog: IndicatorCatalog
    source: OfficialDataSource

    def _get(self, indicator: Indicator, period: Period, territory: str) -> OfficialData | None:
        if territory not in indicator.territories:
            return None
        try:
            return self.source.get_data(indicator.id, period, territory)
        except SourceUnavailable:
            # Sin respuesta no hay dato. Nunca se supone
            return None

    def execute(self, claim: Claim, indicator_id: str) -> CheckedFigure:
        main = self.catalog.get(indicator_id)
        indicators = [main, *(self.catalog.get(i) for i in main.alternative_readings)]
        period = _needed_period(claim)
        territories = [t for t in (claim.territory, claim.comparison_target) if t]
        found = {
            (indicator.id, territory): data
            for indicator in indicators
            for territory in territories
            if period and (data := self._get(indicator, period, territory))
        }
        series = {
            key: {o.period: o.value for o in data.observations} for key, data in found.items()
        }
        comparison = compare(claim, indicators, series)
        by_id = {indicator.id: indicator for indicator in indicators}
        table = tuple(
            _row(
                claim,
                row,
                by_id[row.reading.indicator_id],
                [
                    data.evidence.evidence_id
                    for (indicator, _), data in found.items()
                    if indicator == row.reading.indicator_id
                ],
            )
            for row in comparison.readings
        )
        return CheckedFigure(
            comparison=comparison,
            table=table,
            evidence=tuple(data.evidence for data in found.values()),
        )
