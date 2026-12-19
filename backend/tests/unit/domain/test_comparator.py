from dataclasses import replace
from datetime import date
from decimal import Decimal as D

import pytest

from fact_checker.domain.claim import Claim, ClaimType, Magnitude, Period, Qualifier, Relation
from fact_checker.domain.comparator import FormKind, compare
from fact_checker.domain.comparison import ComparisonResult, ReadingOutcome
from fact_checker.domain.indicator import Aggregation, Indicator, Topic
from fact_checker.domain.periods import Frequency, month, quarter, slots_within, year
from fact_checker.domain.verdict import Confidence, assess_confidence

COMPATIBLE = ReadingOutcome.COMPATIBLE
CLOSE = ReadingOutcome.CLOSE
INCOMPATIBLE = ReadingOutcome.INCOMPATIBLE
NO_DATA = ReadingOutcome.NO_DATA


def indicator(id: str, magnitude: Magnitude = Magnitude.ABSOLUTE_VALUE, **fields) -> Indicator:
    defaults = {
        "name": id,
        "topic": Topic.EMPLOYMENT,
        "synonyms": (),
        "source": "INE",
        "operation": "EPA",
        "unit": "personas",
        "frequency": Frequency.QUARTERLY,
        "territories": frozenset({"ES", "ES-MD"}),
    }
    return Indicator(id=id, magnitude=magnitude, **(defaults | fields))


UNEMPLOYED = indicator("unemployed")
RATE = indicator("rate", Magnitude.RATE, unit="%")
YEARLY = indicator("yearly", frequency=Frequency.YEARLY)
SALES = indicator("sales", aggregation=Aggregation.SUM)


def quarters(first_year: int, *values: str) -> dict[Period, D]:
    slots = slots_within(Period(date(first_year, 1, 1), date(2030, 12, 31)), Frequency.QUARTERLY)
    return dict(zip(slots, map(D, values), strict=False))


def years(first_year: int, *values: str) -> dict[Period, D]:
    return {year(first_year + i): D(v) for i, v in enumerate(values)}


def claim(**fields) -> Claim:
    defaults = {"literal_text": "texto", "type": ClaimType.CHANGE, "territory": "ES"}
    if fields.get("claimed_value") is not None:
        fields["claimed_value"] = D(fields["claimed_value"])
        fields["precision"] = D(fields.get("precision", "1"))
    return Claim(**({"indicator": "paro"} | defaults | fields))


def outcomes(comparison) -> list[ReadingOutcome]:
    return [r.reading.outcome for r in comparison.readings]


# --- Caso guía, con los datos del INE ---------------------------------------------------------

YOUNG_UNEMPLOYED = quarters(
    2023, "468900", "470400", "525200", "481000", "465000", "470400", "523500", "434400"
)
YOUNG_RATE = quarters(2023, "29.85", "28.12", "28.28", "28.52", "27.7", "26.58", "26.89", "24.9")
GUIDE_DATA = {("unemployed", "ES"): YOUNG_UNEMPLOYED, ("rate", "ES"): YOUNG_RATE}


def guide_claim(**changes) -> Claim:
    return replace(
        claim(
            literal_text="El paro juvenil bajó un 10 % en 2024",
            claimed_value="-10",
            period=year(2024),
            baseline_period=year(2023),
            ambiguous_fields=frozenset({"indicator", "magnitude", "period"}),
        ),
        **changes,
    )


def test_guide_case_has_six_readings():
    comparison = compare(guide_claim(), [UNEMPLOYED, RATE], GUIDE_DATA)
    table = [
        (r.reading.indicator_id, r.form.kind, r.magnitude, round(r.official, 1))
        for r in comparison.readings
    ]
    relative, points = Magnitude.RELATIVE_CHANGE, Magnitude.POINT_DIFFERENCE
    assert table == [
        ("unemployed", FormKind.VALUE, relative, D("-9.7")),
        ("unemployed", FormKind.MEAN, relative, D("-2.7")),
        ("rate", FormKind.VALUE, relative, D("-12.7")),
        ("rate", FormKind.VALUE, points, D("-3.6")),
        ("rate", FormKind.MEAN, relative, D("-7.6")),
        ("rate", FormKind.MEAN, points, D("-2.2")),
    ]
    assert comparison.result is ComparisonResult.PARTIAL
    assert outcomes(comparison) == [COMPATIBLE] + [INCOMPATIBLE] * 5
    assert not any(r.reading.fixed for r in comparison.readings)


def test_guide_case_changes_the_conclusion_in_the_annual_average():
    # La media de parados baja un 2,7 %, menos de la mitad del 10 % declarado
    comparison = compare(guide_claim(), [UNEMPLOYED, RATE], GUIDE_DATA)
    changing = [r for r in comparison.readings if r.conclusion_changes]
    assert comparison.conclusion_changes
    assert [(r.reading.indicator_id, r.form.kind) for r in changing] == [
        ("unemployed", FormKind.MEAN)
    ]
    assert assess_confidence([r.reading for r in comparison.readings]) is Confidence.MEDIUM


def test_quarters_are_compared_with_quarters_and_averages_with_averages():
    value, mean = compare(guide_claim(), [UNEMPLOYED], GUIDE_DATA).readings
    assert (value.form.baseline, value.form.slots) == ((quarter(2023, 4),), (quarter(2024, 4),))
    assert mean.form.baseline == slots_within(year(2023), Frequency.QUARTERLY)
    assert (value.initial, value.final) == (481000, 434400)


def test_an_unpublished_quarter_leaves_the_readings_without_data():
    data = {("unemployed", "ES"): dict(list(YOUNG_UNEMPLOYED.items())[:7])}
    comparison = compare(guide_claim(), [UNEMPLOYED], data)
    assert outcomes(comparison) == [NO_DATA, NO_DATA]
    assert comparison.result is ComparisonResult.NO_DATA


# --- Lectura fijada ---------------------------------------------------------------------------


def fixed_claim(**changes) -> Claim:
    return guide_claim(
        magnitude=Magnitude.RELATIVE_CHANGE,
        period=quarter(2024, 4),
        baseline_period=quarter(2023, 4),
        ambiguous_fields=frozenset(),
        **changes,
    )


def test_a_text_without_ambiguity_fixes_its_reading():
    comparison = compare(fixed_claim(), [UNEMPLOYED, RATE], GUIDE_DATA)
    assert [r.reading.fixed for r in comparison.readings] == [True, False]
    assert comparison.result is ComparisonResult.COMPATIBLE


def test_if_the_fixed_reading_has_no_data_there_is_no_result():
    data = {("rate", "ES"): YOUNG_RATE}
    comparison = compare(fixed_claim(), [UNEMPLOYED, RATE], data)
    assert outcomes(comparison) == [NO_DATA, INCOMPATIBLE]
    assert comparison.result is ComparisonResult.NO_DATA


def test_an_unknown_baseline_gives_two_readings_and_fixes_none():
    # «Subió un 14,4 % en el segundo trimestre»: ¿frente al año o al trimestre anterior?
    comparison = compare(replace(fixed_claim(), baseline_period=None), [UNEMPLOYED], GUIDE_DATA)
    assert [r.form.baseline[0] for r in comparison.readings] == [
        quarter(2023, 4),
        quarter(2024, 3),
    ]
    assert not any(r.reading.fixed for r in comparison.readings)


# --- Valores puntuales ------------------------------------------------------------------------


def value_claim(**changes) -> Claim:
    defaults = {
        "type": ClaimType.POINT_VALUE,
        "claimed_value": "430000",
        "precision": "10000",
        "magnitude": Magnitude.ABSOLUTE_VALUE,
        "period": quarter(2024, 4),
    }
    return claim(**(defaults | changes))


def test_a_value_is_not_compared_with_another_unit():
    comparison = compare(value_claim(), [UNEMPLOYED, RATE], GUIDE_DATA)
    assert [r.reading.indicator_id for r in comparison.readings] == ["unemployed"]
    assert comparison.result is ComparisonResult.COMPATIBLE


@pytest.mark.parametrize(
    "claimed,expected", [("200000", True), ("900000", True), ("400000", False)]
)
def test_conclusion_changes_if_the_data_is_double_or_half(claimed, expected):
    comparison = compare(value_claim(claimed_value=claimed), [UNEMPLOYED], GUIDE_DATA)
    assert comparison.conclusion_changes is expected


def test_flows_are_added_up_and_never_measured_by_their_last_quarter():
    data = {("sales", "ES"): quarters(2024, "10", "20", "30", "40")}
    extracted = value_claim(
        claimed_value="100",
        precision="1",
        period=year(2024),
        ambiguous_fields=frozenset({"period"}),
    )
    (row,) = compare(extracted, [SALES], data).readings
    assert (row.form.kind, row.official) == (FormKind.TOTAL, 100)


def test_without_a_period_the_last_data_before_the_text_is_used():
    extracted = value_claim(period=None, text_date=date(2025, 2, 4))
    (row,) = compare(extracted, [UNEMPLOYED], GUIDE_DATA).readings
    assert row.form.slots == (quarter(2024, 4),)


def test_without_a_period_or_a_date_there_is_nothing_to_compare():
    comparison = compare(value_claim(period=None), [UNEMPLOYED], GUIDE_DATA)
    assert (comparison.readings, comparison.result) == ((), ComparisonResult.NO_DATA)


def test_a_month_measured_with_quarterly_data_is_not_exact():
    (row,) = compare(value_claim(period=month(2024, 11)), [UNEMPLOYED], GUIDE_DATA).readings
    assert row.form.slots == (quarter(2024, 4),)
    assert not row.reading.exact


def test_a_population_the_indicator_does_not_distinguish_is_not_exact():
    extracted = value_claim(population="españoles")
    (row,) = compare(extracted, [UNEMPLOYED], GUIDE_DATA).readings
    assert not row.reading.exact


def test_a_territory_without_a_series_has_no_data():
    comparison = compare(value_claim(territory="ES-MC"), [UNEMPLOYED], GUIDE_DATA)
    assert comparison.result is ComparisonResult.NO_DATA


# --- Variaciones ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "magnitude,claimed,expected",
    [
        (Magnitude.ABSOLUTE_VALUE, "-47000", COMPATIBLE),
        (Magnitude.RATIO, "0.9", COMPATIBLE),
        (Magnitude.RELATIVE_CHANGE, "10", INCOMPATIBLE),
    ],
)
def test_a_change_is_measured_in_its_own_magnitude(magnitude, claimed, expected):
    precision = {"0.9": "0.1", "-47000": "1000"}.get(claimed, "1")
    extracted = replace(
        fixed_claim(), magnitude=magnitude, claimed_value=D(claimed), precision=D(precision)
    )
    assert outcomes(compare(extracted, [UNEMPLOYED], GUIDE_DATA)) == [expected]


def test_conclusion_changes_if_the_direction_is_the_opposite():
    extracted = replace(fixed_claim(), claimed_value=D("10"))
    assert compare(extracted, [UNEMPLOYED], GUIDE_DATA).conclusion_changes


def test_points_fixed_by_the_text_do_not_apply_to_a_number_of_people():
    extracted = replace(
        fixed_claim(), claimed_value=D("-3.6"), magnitude=Magnitude.POINT_DIFFERENCE
    )
    comparison = compare(extracted, [RATE, UNEMPLOYED], GUIDE_DATA)
    assert [r.reading.indicator_id for r in comparison.readings] == ["rate"]
    assert comparison.result is ComparisonResult.COMPATIBLE


def test_a_rate_is_not_a_valid_magnitude_for_a_change():
    extracted = replace(fixed_claim(), magnitude=Magnitude.RATE)
    assert compare(extracted, [RATE], GUIDE_DATA).result is ComparisonResult.NO_DATA


def test_a_change_from_zero_has_no_data():
    data = {("unemployed", "ES"): {quarter(2023, 4): D(0), quarter(2024, 4): D(5)}}
    assert outcomes(compare(fixed_claim(), [UNEMPLOYED], data)) == [NO_DATA]


def test_averages_of_different_length_are_not_compared():
    extracted = guide_claim(baseline_period=quarter(2023, 4))
    comparison = compare(extracted, [UNEMPLOYED], GUIDE_DATA)
    assert [r.form.kind for r in comparison.readings] == [FormKind.VALUE]


def yearly_change(relation: Relation, first: int, last: int) -> Claim:
    return claim(relation=relation, period=year(last), baseline_period=year(first))


@pytest.mark.parametrize(
    "relation,values,expected,changes",
    [
        (Relation.RISES, ("1", "2"), COMPATIBLE, False),
        (Relation.RISES, ("2", "1"), INCOMPATIBLE, True),
        (Relation.RISES, ("1", "1"), CLOSE, True),
        (Relation.FALLS, ("2", "1"), COMPATIBLE, False),
        (Relation.KEEPS_RISING, ("1", "2", "3"), COMPATIBLE, False),
        (Relation.KEEPS_RISING, ("1", "3", "2"), CLOSE, False),
        (Relation.KEEPS_RISING, ("3", "4", "2"), INCOMPATIBLE, True),
        (Relation.KEEPS_FALLING, ("3", "2", "1"), COMPATIBLE, False),
    ],
)
def test_changes_without_a_figure(relation, values, expected, changes):
    extracted = yearly_change(relation, 2020, 2020 + len(values) - 1)
    comparison = compare(extracted, [YEARLY], {("yearly", "ES"): years(2020, *values)})
    assert outcomes(comparison) == [expected]
    assert comparison.conclusion_changes is changes


def test_a_gap_in_the_series_hides_if_it_kept_rising():
    data = years(2020, "1", "2", "3")
    del data[year(2021)]
    extracted = yearly_change(Relation.KEEPS_RISING, 2020, 2022)
    assert outcomes(compare(extracted, [YEARLY], {("yearly", "ES"): data})) == [NO_DATA]


# --- Comparaciones ----------------------------------------------------------------------------


def comparison_claim(**changes) -> Claim:
    defaults = {
        "type": ClaimType.COMPARISON,
        "territory": "ES-MD",
        "comparison_target": "ES",
        "relation": Relation.LESS_THAN,
        "magnitude": Magnitude.RATE,
        "period": quarter(2024, 4),
    }
    return claim(**(defaults | changes))


@pytest.mark.parametrize(
    "madrid,spain,expected,changes",
    [("8", "10", COMPATIBLE, False), ("10", "10", CLOSE, False), ("12", "10", INCOMPATIBLE, True)],
)
def test_comparison_without_a_figure_checks_the_order(madrid, spain, expected, changes):
    data = {
        ("rate", "ES-MD"): {quarter(2024, 4): D(madrid)},
        ("rate", "ES"): {quarter(2024, 4): D(spain)},
    }
    comparison = compare(comparison_claim(), [RATE], data)
    assert outcomes(comparison) == [expected]
    assert comparison.conclusion_changes is changes


@pytest.mark.parametrize("claimed", ["2", "-2"])
def test_comparison_with_a_figure_takes_the_sign_from_the_relation(claimed):
    data = {
        ("rate", "ES-MD"): {quarter(2024, 4): D("8")},
        ("rate", "ES"): {quarter(2024, 4): D("10")},
    }
    extracted = comparison_claim(claimed_value=claimed, magnitude=Magnitude.POINT_DIFFERENCE)
    comparison = compare(extracted, [RATE], data)
    assert (outcomes(comparison), comparison.readings[0].claimed) == ([COMPATIBLE], -2)


def test_a_ranking_against_many_territories_has_no_data():
    extracted = comparison_claim(relation=Relation.HIGHEST)
    data = {("rate", "ES-MD"): YOUNG_RATE, ("rate", "ES"): YOUNG_RATE}
    assert outcomes(compare(extracted, [RATE], data)) == [NO_DATA]


# --- Récords ----------------------------------------------------------------------------------


def record_claim(**changes) -> Claim:
    defaults = {
        "type": ClaimType.RECORD,
        "relation": Relation.LOWEST,
        "period": year(2024),
        "baseline_period": year(2020),
    }
    return claim(**(defaults | changes))


@pytest.mark.parametrize(
    "values,expected,changes",
    [
        # El año de partida no cuenta: «desde 2020» es la última vez que fue tan bajo
        (("1", "5", "4", "3", "2"), COMPATIBLE, False),
        (("9", "5", "4", "2", "2"), CLOSE, False),
        (("9", "5", "1", "3", "2"), INCOMPATIBLE, True),
    ],
)
def test_record_is_checked_against_the_whole_period(values, expected, changes):
    comparison = compare(record_claim(), [YEARLY], {("yearly", "ES"): years(2020, *values)})
    assert outcomes(comparison) == [expected]
    assert comparison.conclusion_changes is changes
    assert comparison.readings[0].reading.exact


@pytest.mark.parametrize("missing", [2020, 2022])
def test_record_without_the_whole_series_has_no_data(missing):
    data = years(2020, "9", "5", "4", "3", "2")
    del data[year(missing)]
    assert outcomes(compare(record_claim(), [YEARLY], {("yearly", "ES"): data})) == [NO_DATA]


def test_record_without_a_baseline_uses_the_published_series_and_is_not_exact():
    extracted = record_claim(baseline_period=None)
    data = {("yearly", "ES"): years(2020, "9", "5", "4", "3", "2")}
    (row,) = compare(extracted, [YEARLY], data).readings
    assert (row.reading.outcome, row.reading.exact) == (COMPATIBLE, False)


def test_record_with_a_figure_needs_both():
    data = {("yearly", "ES"): years(2020, "9", "5", "4", "3", "2")}
    extracted = record_claim(claimed_value="3", magnitude=Magnitude.ABSOLUTE_VALUE)
    assert outcomes(compare(extracted, [YEARLY], data)) == [INCOMPATIBLE]
    extracted = record_claim(
        claimed_value="3", magnitude=Magnitude.ABSOLUTE_VALUE, qualifier=Qualifier.LESS_THAN
    )
    assert outcomes(compare(extracted, [YEARLY], data)) == [COMPATIBLE]


def test_annual_averages_are_compared_with_complete_years():
    data = {("rate", "ES"): quarters(2022, *["10"] * 4, *["8"] * 4, "9", "8", "7", "6")}
    extracted = record_claim(baseline_period=year(2022), ambiguous_fields=frozenset({"period"}))
    value, mean = compare(extracted, [RATE], data).readings
    assert (value.final, mean.final) == (6, D("7.5"))
    assert (value.reading.outcome, mean.reading.outcome) == (COMPATIBLE, COMPATIBLE)


def test_a_seasonal_record_only_looks_at_the_same_quarter():
    data = {("rate", "ES"): quarters(2022, "9", "1", "1", "1", "8", "1", "1", "1", "7")}
    extracted = record_claim(
        literal_text="la más baja en un primer trimestre desde 2022",
        baseline_period=quarter(2022, 1),
        period=quarter(2024, 1),
    )
    assert outcomes(compare(extracted, [RATE], data)) == [COMPATIBLE]
    always = replace(extracted, literal_text="la más baja desde 2022")
    assert outcomes(compare(always, [RATE], data)) == [INCOMPATIBLE]


# --- Casos que aparecieron al probar con datos reales -----------------------------------------


def test_territories_are_not_compared_by_their_number_of_people():
    # Una comunidad siempre tiene menos parados que toda España
    data = {
        ("rate", "ES-MD"): {quarter(2024, 4): D("12")},
        ("rate", "ES"): {quarter(2024, 4): D("10")},
        ("unemployed", "ES-MD"): {quarter(2024, 4): D("300")},
        ("unemployed", "ES"): {quarter(2024, 4): D("2500")},
    }
    comparison = compare(comparison_claim(), [RATE, UNEMPLOYED], data)
    assert [r.reading.indicator_id for r in comparison.readings] == ["rate"]
    assert comparison.result is ComparisonResult.INCOMPATIBLE


def half_yearly_then_quarterly() -> dict[Period, D]:
    """Como la población: en 2018 solo se publicaban el primer y el tercer trimestre."""
    return {
        quarter(2018, 1): D(46),
        quarter(2018, 3): D(47),
        quarter(2026, 1): D(49),
        quarter(2026, 3): D(50),
        quarter(2026, 4): D(51),
    }


def growth_since_2018() -> Claim:
    return claim(
        claimed_value="3",
        magnitude=Magnitude.ABSOLUTE_VALUE,
        period=year(2026),
        baseline_period=year(2018),
        ambiguous_fields=frozenset({"period"}),
    )


def test_if_the_baseline_year_lacks_a_quarter_the_last_common_one_is_used():
    data = {("unemployed", "ES"): half_yearly_then_quarterly()}
    value, mean = compare(growth_since_2018(), [UNEMPLOYED], data).readings
    assert (value.form.baseline, value.form.slots) == ((quarter(2018, 3),), (quarter(2026, 3),))
    assert value.official == 3
    assert mean.reading.outcome is NO_DATA


def test_an_unpublished_last_quarter_is_not_replaced_by_an_earlier_one():
    series = half_yearly_then_quarterly() | {quarter(2018, 4): D(48)}
    del series[quarter(2026, 4)]
    value, _ = compare(growth_since_2018(), [UNEMPLOYED], {("unemployed", "ES"): series}).readings
    assert value.reading.outcome is NO_DATA
