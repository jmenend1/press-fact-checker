import pytest

from fact_checker.domain.comparison import (
    ComparisonResult,
    Reading,
    ReadingOutcome,
    combine,
)

COMPATIBLE = ReadingOutcome.COMPATIBLE
CLOSE = ReadingOutcome.CLOSE
INCOMPATIBLE = ReadingOutcome.INCOMPATIBLE
NO_DATA = ReadingOutcome.NO_DATA


def readings(*outcomes: ReadingOutcome, fixed: int | None = None) -> list[Reading]:
    return [
        Reading(indicator_id=f"indicator_{i}", outcome=outcome, fixed=(i == fixed))
        for i, outcome in enumerate(outcomes)
    ]


@pytest.mark.parametrize(
    "outcomes,fixed,expected",
    [
        ((COMPATIBLE, INCOMPATIBLE), 0, ComparisonResult.COMPATIBLE),
        ((COMPATIBLE, COMPATIBLE), None, ComparisonResult.COMPATIBLE),
        ((CLOSE, COMPATIBLE), 0, ComparisonResult.CLOSE),
        ((COMPATIBLE, CLOSE), None, ComparisonResult.CLOSE),
        ((COMPATIBLE, INCOMPATIBLE), None, ComparisonResult.PARTIAL),
        ((INCOMPATIBLE, COMPATIBLE), 0, ComparisonResult.PARTIAL),
        ((NO_DATA, COMPATIBLE), None, ComparisonResult.PARTIAL),
        ((INCOMPATIBLE, INCOMPATIBLE), None, ComparisonResult.INCOMPATIBLE),
        ((INCOMPATIBLE, NO_DATA), 0, ComparisonResult.INCOMPATIBLE),
        ((NO_DATA, COMPATIBLE), 0, ComparisonResult.NO_DATA),
        ((NO_DATA, INCOMPATIBLE), None, ComparisonResult.NO_DATA),
        ((), None, ComparisonResult.NO_DATA),
    ],
)
def test_combine_applies_the_first_matching_rule(outcomes, fixed, expected):
    assert combine(readings(*outcomes, fixed=fixed)) is expected


def test_guide_case_without_annual_averages_is_partial():
    # Cuarto trimestre: parados, variación de la tasa y puntos. Medias anuales: sin dato
    guide = readings(COMPATIBLE, INCOMPATIBLE, INCOMPATIBLE, NO_DATA, NO_DATA, NO_DATA)
    assert combine(guide) is ComparisonResult.PARTIAL


def test_more_than_one_fixed_reading_is_rejected():
    two_fixed = [
        Reading(indicator_id="a", outcome=COMPATIBLE, fixed=True),
        Reading(indicator_id="b", outcome=COMPATIBLE, fixed=True),
    ]
    with pytest.raises(ValueError):
        combine(two_fixed)
