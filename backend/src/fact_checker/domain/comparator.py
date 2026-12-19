"""Compara una afirmación con todas sus lecturas razonables (hito 1, punto 1.4).

No elige nunca una lectura: las enumera, las clasifica y las combina.
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import timedelta
from decimal import Decimal
from enum import StrEnum

from fact_checker.domain.arithmetic import change, classify, neutral
from fact_checker.domain.claim import Claim, ClaimType, Magnitude, Period, Relation
from fact_checker.domain.comparison import ComparisonResult, Reading, ReadingOutcome, combine
from fact_checker.domain.indicator import Aggregation, Indicator
from fact_checker.domain.periods import (
    Frequency,
    previous_slot,
    same_season_only,
    shift_years,
    slot_containing,
    slots_within,
    year,
)

# Valor de cada periodo publicado
Series = Mapping[Period, Decimal]
# Por indicador y territorio. Si falta, no hay dato
SeriesByKey = Mapping[tuple[str, str], Series]


class FormKind(StrEnum):
    """Las formas de medir un periodo: su último dato, su media o su total."""

    VALUE = "value"
    MEAN = "mean"
    TOTAL = "total"


@dataclass(frozen=True, kw_only=True)
class PeriodForm:
    kind: FormKind
    slots: tuple[Period, ...]
    baseline: tuple[Period, ...] = ()
    # El periodo de la afirmación coincide con el que publica la serie
    exact: bool = True


@dataclass(frozen=True, kw_only=True)
class ComparedReading:
    """Una fila de la tabla de lecturas."""

    reading: Reading
    magnitude: Magnitude
    form: PeriodForm
    claimed: Decimal | None
    # El dato en la misma magnitud que la lectura. None si falta
    official: Decimal | None
    initial: Decimal | None = None
    final: Decimal | None = None
    conclusion_changes: bool = False


@dataclass(frozen=True, kw_only=True)
class Comparison:
    readings: tuple[ComparedReading, ...]
    result: ComparisonResult

    @property
    def conclusion_changes(self) -> bool:
        return any(r.conclusion_changes for r in self.readings)


_FALLING = {Relation.FALLS, Relation.KEEPS_FALLING, Relation.LESS_THAN, Relation.LOWEST}
_KEEPS = {Relation.KEEPS_RISING, Relation.KEEPS_FALLING}
_ORDERS = {Relation.LESS_THAN, Relation.GREATER_THAN}
_EXTREMES = {Relation.LOWEST, Relation.HIGHEST}
_SEVERITY = (ReadingOutcome.COMPATIBLE, ReadingOutcome.CLOSE, ReadingOutcome.INCOMPATIBLE)


def claimed_period(claim: Claim) -> Period | None:
    """Sin periodo en el texto, se usa el último dato del año anterior a su fecha."""
    if claim.period or claim.text_date is None:
        return claim.period
    day = Period(claim.text_date, claim.text_date)
    return Period(shift_years(day, -1).start, claim.text_date)


# --- Formas del periodo -----------------------------------------------------------------------


def _baseline_value_slot(slot: Period, baseline: Period, frequency: Frequency) -> Period:
    """El mismo mes o trimestre del periodo de partida, para no mezclar estaciones."""
    slots = slots_within(baseline, frequency)
    if not slots:
        return slot_containing(baseline.end, frequency)
    same_season = [s for s in slots if s.start.month == slot.start.month]
    return (same_season or slots)[-1]


def _with_baselines(claim: Claim, form: PeriodForm, frequency: Frequency) -> list[PeriodForm]:
    """Añade el periodo de partida. Si el texto no lo dice, todos los razonables."""

    def starting(baseline: Sequence[Period], exact: bool = form.exact) -> PeriodForm:
        return PeriodForm(kind=form.kind, slots=form.slots, baseline=tuple(baseline), exact=exact)

    if claim.baseline_period is None:
        year_before = [shift_years(s, -1) for s in form.slots]
        forms = [starting(year_before)]
        is_single = claim.period is not None and len(slots_within(claim.period, frequency)) <= 1
        if is_single and frequency is not Frequency.YEARLY:
            forms.append(starting([previous_slot(form.slots[0], frequency)]))
        return forms

    slots = slots_within(claim.baseline_period, frequency)
    if form.kind is FormKind.VALUE:
        return [
            starting(
                [_baseline_value_slot(form.slots[-1], claim.baseline_period, frequency)],
                form.exact and bool(slots),
            )
        ]
    # Solo se comparan medias o totales de la misma duración
    return [starting(slots)] if len(slots) == len(form.slots) else []


def period_forms(claim: Claim, indicator: Indicator) -> tuple[PeriodForm, ...]:
    period = claimed_period(claim)
    if period is None:
        return ()
    frequency = indicator.frequency
    slots = slots_within(period, frequency)
    last = PeriodForm(kind=FormKind.VALUE, slots=slots[-1:])
    if not slots:
        # La serie es menos frecuente: «en junio» con datos trimestrales
        containing = slot_containing(period.end, frequency)
        forms = [PeriodForm(kind=FormKind.VALUE, slots=(containing,), exact=False)]
    elif len(slots) == 1:
        forms = [last]
    elif indicator.aggregation is Aggregation.SUM:
        forms = [PeriodForm(kind=FormKind.TOTAL, slots=slots)]
    elif claim.period is None:
        forms = [last]
    elif "period" in claim.ambiguous:
        forms = [last, PeriodForm(kind=FormKind.MEAN, slots=slots)]
    else:
        forms = [PeriodForm(kind=FormKind.MEAN, slots=slots)]
    if claim.type is not ClaimType.CHANGE:
        return tuple(forms)
    return tuple(f for form in forms for f in _with_baselines(claim, form, frequency))


def _with_common_slot(
    claim: Claim, form: PeriodForm, series: Series, freq: Frequency
) -> PeriodForm:
    """Si en el año de partida no se publicaba ese dato, usa el último que tienen los dos años.

    No se aplica si lo que falta es el dato final: puede que aún no se haya publicado.
    """
    period, baseline = claimed_period(claim), claim.baseline_period
    is_gap = form.kind is FormKind.VALUE and form.baseline and form.baseline[0] not in series
    if not is_gap or period is None or baseline is None or form.slots[0] not in series:
        return form
    starts = slots_within(baseline, freq)
    for slot in reversed(slots_within(period, freq)):
        same_season = [s for s in starts if s.start.month == slot.start.month and s in series]
        if slot in series and same_season:
            return replace(form, slots=(slot,), baseline=(same_season[-1],))
    return form


# --- Magnitudes -------------------------------------------------------------------------------


def reading_magnitudes(
    claim: Claim, indicator: Indicator, main: Indicator
) -> tuple[Magnitude, ...]:
    """Las magnitudes en que la afirmación se puede medir con este indicador."""
    declared = claim.magnitude
    if claim.type in (ClaimType.POINT_VALUE, ClaimType.RECORD):
        # Un valor en porcentaje no se compara con un número de personas
        family = main.is_percentage
        if claim.claimed_value is not None and declared is not None:
            family = declared in (Magnitude.RATE, Magnitude.RELATIVE_CHANGE)
        return (indicator.magnitude,) if indicator.is_percentage is family else ()

    if claim.type is ClaimType.COMPARISON and indicator.is_percentage is not main.is_percentage:
        # Una comunidad siempre tiene menos parados que el país, sea cual sea su tasa
        return ()
    if claim.claimed_value is None:
        # Solo importa el sentido, que es el mismo en todas
        return (
            (Magnitude.POINT_DIFFERENCE,)
            if indicator.is_percentage
            else (Magnitude.RELATIVE_CHANGE,)
        )
    candidates: tuple[Magnitude, ...]
    if declared in (Magnitude.ABSOLUTE_VALUE, Magnitude.RATIO, Magnitude.POINT_DIFFERENCE):
        candidates = (declared,)
    elif "magnitude" in claim.ambiguous:
        # «Un 10 %» puede ser la variación relativa o, dicho mal, los puntos
        candidates = (Magnitude.RELATIVE_CHANGE, Magnitude.POINT_DIFFERENCE)
    else:
        candidates = (declared,) if declared is Magnitude.RELATIVE_CHANGE else ()
    unsuitable = Magnitude.ABSOLUTE_VALUE if indicator.is_percentage else Magnitude.POINT_DIFFERENCE
    return tuple(m for m in candidates if m is not unsuitable)


# --- Clasificación ----------------------------------------------------------------------------


def _aggregate(series: Series, slots: Sequence[Period], kind: FormKind) -> Decimal | None:
    """None si falta algún dato: una media de tres trimestres no es la media del año."""
    values = [series.get(slot) for slot in slots]
    present = [v for v in values if v is not None]
    if not present or len(present) != len(values):
        return None
    total = sum(present, Decimal(0))
    return total / len(present) if kind is FormKind.MEAN else total


def _sign(value: Decimal) -> int:
    return (value > 0) - (value < 0)


def _worst(*outcomes: ReadingOutcome) -> ReadingOutcome:
    return max(outcomes, key=_SEVERITY.index)


def _is_far(claimed: Decimal, official: Decimal) -> bool:
    """Regla 3 del paso 4: más del doble o menos de la mitad."""
    return abs(official) > 2 * abs(claimed) or 2 * abs(official) < abs(claimed)


def _signed_claim(claim: Claim, magnitude: Magnitude) -> Decimal | None:
    """«Un 30 % por debajo» es -30, aunque la cifra llegue sin signo."""
    claimed = claim.claimed_value
    if claimed is None or claim.type is not ClaimType.COMPARISON or magnitude is Magnitude.RATIO:
        return claimed
    return -abs(claimed) if claim.relation in _FALLING else abs(claimed)


@dataclass(frozen=True, kw_only=True)
class _Measure:
    outcome: ReadingOutcome
    official: Decimal | None = None
    initial: Decimal | None = None
    final: Decimal | None = None
    conclusion_changes: bool = False
    exact: bool = True


_NO_DATA = _Measure(outcome=ReadingOutcome.NO_DATA)


@dataclass(frozen=True)
class _Comparator:
    claim: Claim
    indicator: Indicator
    data: SeriesByKey

    def _series(self, territory: str | None) -> Series:
        return self.data.get((self.indicator.id, territory or ""), {})

    def _classify(self, official: Decimal, magnitude: Magnitude) -> ReadingOutcome:
        claimed = _signed_claim(self.claim, magnitude)
        assert claimed is not None and self.claim.precision is not None  # noqa: S101
        return classify(claimed, official, self.claim.precision, magnitude, self.claim.qualifier)

    def _is_far(self, official: Decimal, magnitude: Magnitude) -> bool:
        claimed = self.claim.claimed_value
        # Los puntos no están en la misma unidad que un «10 %» sin aclarar
        other_unit = (
            magnitude is Magnitude.POINT_DIFFERENCE
            and self.claim.magnitude is not Magnitude.POINT_DIFFERENCE
        )
        return claimed is not None and not other_unit and _is_far(claimed, official)

    def measure(self, form: PeriodForm, magnitude: Magnitude) -> _Measure:
        measures: dict[ClaimType, Callable[[PeriodForm, Magnitude], _Measure]] = {
            ClaimType.POINT_VALUE: self._point_value,
            ClaimType.CHANGE: self._change,
            ClaimType.COMPARISON: self._comparison,
            ClaimType.RECORD: self._record,
        }
        return measures[self.claim.type](form, magnitude)

    def _point_value(self, form: PeriodForm, magnitude: Magnitude) -> _Measure:
        official = _aggregate(self._series(self.claim.territory), form.slots, form.kind)
        if official is None:
            return _NO_DATA
        return _Measure(
            outcome=self._classify(official, magnitude),
            official=official,
            final=official,
            conclusion_changes=self._is_far(official, magnitude),
        )

    def _between(
        self, initial: Decimal | None, final: Decimal | None, magnitude: Magnitude
    ) -> _Measure:
        """Mide la diferencia entre dos datos y la compara con la cifra o con el sentido."""
        if initial is None or final is None:
            return _NO_DATA
        needs_base = magnitude in (Magnitude.RELATIVE_CHANGE, Magnitude.RATIO)
        if needs_base and initial == 0:
            return _NO_DATA
        official = change(initial, final, magnitude)
        direction = _sign(official - neutral(magnitude))
        claimed = _signed_claim(self.claim, magnitude)
        if claimed is None:
            expected = -1 if self.claim.relation in _FALLING else 1
            outcome = {
                expected: ReadingOutcome.COMPATIBLE,
                0: ReadingOutcome.CLOSE,
            }.get(direction, ReadingOutcome.INCOMPATIBLE)
        else:
            expected = _sign(claimed - neutral(magnitude))
            outcome = self._classify(official, magnitude)
        if self.claim.type is ClaimType.COMPARISON:
            # Un empate no invierte el orden
            turned = direction == -expected and direction != 0
        else:
            turned = direction != expected and outcome is not ReadingOutcome.COMPATIBLE
        return _Measure(
            outcome=outcome,
            official=official,
            initial=initial,
            final=final,
            conclusion_changes=turned or self._is_far(official, magnitude),
        )

    def _change(self, form: PeriodForm, magnitude: Magnitude) -> _Measure:
        series = self._series(self.claim.territory)
        measure = self._between(
            _aggregate(series, form.baseline, form.kind),
            _aggregate(series, form.slots, form.kind),
            magnitude,
        )
        if self.claim.claimed_value is None and self.claim.relation in _KEEPS:
            return self._without_interruption(series, form, measure)
        return measure

    def _without_interruption(
        self, series: Series, form: PeriodForm, measure: _Measure
    ) -> _Measure:
        """«No paró de subir»: cada dato se compara con el del mismo momento del año anterior."""
        if measure.outcome is not ReadingOutcome.COMPATIBLE:
            return measure
        whole = Period(form.baseline[0].start, form.slots[-1].end)
        slots = slots_within(whole, self.indicator.frequency)
        pairs = [
            (series.get(before), series.get(slot))
            for slot in slots
            if (before := shift_years(slot, -1)).start >= whole.start
        ]
        expected = -1 if self.claim.relation in _FALLING else 1
        steps = [_sign(b - a) for a, b in pairs if a is not None and b is not None]
        if not steps or len(steps) != len(pairs):
            return _NO_DATA
        if all(step == expected for step in steps):
            return measure
        return _Measure(
            outcome=ReadingOutcome.CLOSE,
            official=measure.official,
            initial=measure.initial,
            final=measure.final,
        )

    def _comparison(self, form: PeriodForm, magnitude: Magnitude) -> _Measure:
        if self.claim.relation not in _ORDERS:
            # «La mayor de toda la OCDE» exige los datos de todos los países
            return _NO_DATA
        return self._between(
            _aggregate(self._series(self.claim.comparison_target), form.slots, form.kind),
            _aggregate(self._series(self.claim.territory), form.slots, form.kind),
            magnitude,
        )

    def _rivals(self, series: Series, form: PeriodForm) -> list[tuple[Period, ...]] | None:
        """Los periodos que hay que superar, o None si la serie no los cubre todos.

        «Desde 2008» se compara con lo posterior a 2008: es la última vez que hubo algo igual.
        """
        frequency = self.indicator.frequency
        target = form.slots
        baseline = self.claim.baseline_period
        first = min(series, key=lambda slot: slot.start)
        since = slot_containing(baseline.start, frequency) if baseline else first
        if since.start < first.start or since.start >= target[0].start:
            return None
        if len(target) > 1:
            # Una media anual se compara con las de otros años completos
            start = baseline.end.year + 1 if baseline else first.start.year
            return [
                slots_within(year(number), frequency)
                for number in range(start, target[0].start.year)
            ]
        start_day = baseline.end + timedelta(days=1) if baseline else first.start
        before = slots_within(Period(min(start_day, target[0].start), target[0].end), frequency)
        seasonal = same_season_only(self.claim.literal_text)
        return [
            (slot,)
            for slot in before
            if slot != target[0] and (not seasonal or slot.start.month == target[0].start.month)
        ]

    def _record(self, form: PeriodForm, magnitude: Magnitude) -> _Measure:
        series = self._series(self.claim.territory)
        official = _aggregate(series, form.slots, form.kind)
        if official is None or self.claim.relation not in _EXTREMES:
            return _NO_DATA
        rivals = self._rivals(series, form)
        if not rivals:
            return _NO_DATA
        values = [_aggregate(series, slots, form.kind) for slots in rivals]
        present = [v for v in values if v is not None]
        if len(present) != len(values):
            return _NO_DATA
        lowest = self.claim.relation is Relation.LOWEST
        best = min(present) if lowest else max(present)
        margin = _sign(best - official if lowest else official - best)
        outcome = {1: ReadingOutcome.COMPATIBLE, 0: ReadingOutcome.CLOSE}.get(
            margin, ReadingOutcome.INCOMPATIBLE
        )
        broken = outcome is ReadingOutcome.INCOMPATIBLE
        if self.claim.claimed_value is not None:
            outcome = _worst(outcome, self._classify(official, magnitude))
        return _Measure(
            outcome=outcome,
            official=official,
            initial=best,
            final=official,
            conclusion_changes=broken or self._is_far(official, magnitude),
            # Sin «desde cuándo», solo se sabe que es el récord de la serie publicada
            exact=self.claim.baseline_period is not None,
        )


def _is_exact(claim: Claim, indicator: Indicator) -> bool:
    """Un grupo que el indicador no distingue, como «españoles», no es el mismo dato."""
    return claim.population is None or indicator.population is not None


def _available_forms(
    claim: Claim, indicator: Indicator, data: SeriesByKey
) -> tuple[PeriodForm, ...]:
    series = data.get((indicator.id, claim.territory or ""), {})
    forms = period_forms(claim, indicator)
    return tuple(_with_common_slot(claim, f, series, indicator.frequency) for f in forms)


def compare(claim: Claim, indicators: Sequence[Indicator], data: SeriesByKey) -> Comparison:
    """El primer indicador es el identificado; los demás, sus lecturas alternativas."""
    main = indicators[0]
    planned = [
        (indicator, form, magnitude)
        for indicator in indicators
        for form in _available_forms(claim, indicator, data)
        for magnitude in reading_magnitudes(claim, indicator, main)
    ]
    of_main = [p for p in planned if p[0] is main]
    is_fixed = len(of_main) == 1 and claim.ambiguous.isdisjoint(
        {"indicator", "magnitude", "period"}
    )
    rows = []
    for indicator, form, magnitude in planned:
        measure = _Comparator(claim, indicator, data).measure(form, magnitude)
        rows.append(
            ComparedReading(
                reading=Reading(
                    indicator_id=indicator.id,
                    outcome=measure.outcome,
                    fixed=is_fixed and indicator is main,
                    exact=form.exact and measure.exact and _is_exact(claim, indicator),
                    aggregated=indicator.summed or form.kind is not FormKind.VALUE,
                ),
                magnitude=magnitude,
                form=form,
                claimed=_signed_claim(claim, magnitude),
                official=measure.official,
                initial=measure.initial,
                final=measure.final,
                conclusion_changes=measure.conclusion_changes,
            )
        )
    return Comparison(readings=tuple(rows), result=combine([r.reading for r in rows]))
