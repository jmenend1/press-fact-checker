from datetime import date

import pytest

from fact_checker.domain.claim import Period
from fact_checker.domain.periods import (
    Frequency,
    ResolvedPeriod,
    parse_period,
    same_season_only,
    shift_years,
    slot_containing,
    slots_within,
    year,
)

TEXT_DATE = date(2026, 4, 29)


def period(start: str, end: str) -> Period:
    return Period(date.fromisoformat(start), date.fromisoformat(end))


Q4_2024 = period("2024-10-01", "2024-12-31")


@pytest.mark.parametrize(
    "text,expected",
    [
        ("en 2024", ResolvedPeriod(year(2024), year(2023), True)),
        (
            "en el cuarto trimestre de 2024",
            ResolvedPeriod(Q4_2024, None, False),
        ),
        ("el 4.º trimestre de 2024", ResolvedPeriod(Q4_2024, None, False)),
        ("el último trimestre de 2024", ResolvedPeriod(Q4_2024, None, False)),
        (
            "el segundo trimestre de este año 2026",
            ResolvedPeriod(period("2026-04-01", "2026-06-30"), None, False),
        ),
        (
            "en agosto de 2025",
            ResolvedPeriod(period("2025-08-01", "2025-08-31"), None, False),
        ),
        # Relativas a la fecha del texto, no a la de hoy
        (
            "el último trimestre",
            ResolvedPeriod(period("2026-01-01", "2026-03-31"), None, False),
        ),
        ("el primer trimestre", ResolvedPeriod(period("2026-01-01", "2026-03-31"), None, False)),
        ("el tercer trimestre", ResolvedPeriod(period("2025-07-01", "2025-09-30"), None, False)),
        ("en agosto", ResolvedPeriod(period("2025-08-01", "2025-08-31"), None, False)),
        ("el mes pasado", ResolvedPeriod(period("2026-03-01", "2026-03-31"), None, False)),
        (
            "en el último año",
            ResolvedPeriod(
                period("2025-04-30", "2026-04-29"), period("2024-04-30", "2025-04-29"), True
            ),
        ),
        ("el año pasado", ResolvedPeriod(year(2025), year(2024), True)),
        (
            "este año",
            ResolvedPeriod(period("2026-01-01", "2026-04-29"), year(2025), True),
        ),
        # «Desde» fija la partida, no el periodo
        ("el más bajo desde 2008", ResolvedPeriod(None, year(2008), True)),
        (
            "desde abril de 2023",
            ResolvedPeriod(None, period("2023-04-01", "2023-04-30"), True),
        ),
        (
            "en agosto de 2026 fue el más bajo desde 2007",
            ResolvedPeriod(period("2026-08-01", "2026-08-31"), year(2007), False),
        ),
    ],
)
def test_resolves_the_period(text, expected):
    assert parse_period(text, TEXT_DATE) == expected


@pytest.mark.parametrize("text", ["el último trimestre", "en agosto", "en el último año"])
def test_a_relative_period_needs_the_date_of_the_text(text):
    assert parse_period(text, None) is None


@pytest.mark.parametrize("text", ["", "subió un 10 %", "hay 2.024 parados", "2000,5 euros"])
def test_text_without_a_period(text):
    assert parse_period(text, TEXT_DATE) is None


def test_last_year_of_a_leap_day():
    resolved = parse_period("en el último año", date(2024, 2, 29))
    assert resolved.period == period("2023-03-01", "2024-02-29")


def test_slots_within_a_year():
    quarters = slots_within(year(2024), Frequency.QUARTERLY)
    assert len(quarters) == 4
    assert quarters[-1] == Q4_2024
    assert len(slots_within(year(2024), Frequency.MONTHLY)) == 12
    assert slots_within(year(2024), Frequency.YEARLY) == (year(2024),)


def test_incomplete_slots_are_left_out():
    assert slots_within(period("2024-02-01", "2024-07-31"), Frequency.QUARTERLY) == (
        period("2024-04-01", "2024-06-30"),
    )


def test_slot_containing_a_day():
    assert slot_containing(date(2024, 11, 5), Frequency.QUARTERLY) == Q4_2024


def test_shift_years_keeps_the_end_of_february():
    february = period("2024-02-01", "2024-02-29")
    assert shift_years(february, -1) == period("2023-02-01", "2023-02-28")


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Es su nivel más bajo en un mes de agosto desde 2007", True),
        ("el mayor incremento en un primer trimestre desde 2013", True),
        ("el mejor agosto de la serie", True),
        ("la tasa más baja desde 2008", False),
        ("en agosto fue la más baja desde 2008", False),
    ],
)
def test_detects_records_of_the_same_month_or_quarter(text, expected):
    assert same_season_only(text) is expected
