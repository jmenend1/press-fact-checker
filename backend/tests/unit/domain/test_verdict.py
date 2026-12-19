import pytest

from fact_checker.domain.comparison import ComparisonResult, Reading, ReadingOutcome
from fact_checker.domain.verdict import (
    Confidence,
    Verdict,
    admissible_verdicts,
    assess_confidence,
)


@pytest.mark.parametrize("result", list(ComparisonResult))
def test_unverifiable_is_always_admissible(result):
    assert Verdict.UNVERIFIABLE in admissible_verdicts(result)


def test_incompatible_does_not_admit_true():
    admitted = admissible_verdicts(ComparisonResult.INCOMPATIBLE)
    assert Verdict.TRUE not in admitted


def test_partial_does_not_admit_true():
    assert Verdict.TRUE not in admissible_verdicts(ComparisonResult.PARTIAL)


@pytest.mark.parametrize(
    "result,expected",
    [
        (ComparisonResult.COMPATIBLE, {Verdict.TRUE, Verdict.MOSTLY_TRUE, Verdict.MISLEADING}),
        (ComparisonResult.CLOSE, {Verdict.MOSTLY_TRUE, Verdict.MISLEADING}),
        (ComparisonResult.PARTIAL, {Verdict.MOSTLY_TRUE, Verdict.MISLEADING}),
        (ComparisonResult.INCOMPATIBLE, {Verdict.FALSE}),
        (ComparisonResult.NO_DATA, set()),
    ],
)
def test_matrix_matches_milestone_1(result, expected):
    assert admissible_verdicts(result) == expected | {Verdict.UNVERIFIABLE}


def reading(outcome=ReadingOutcome.COMPATIBLE, **changes) -> Reading:
    return Reading(indicator_id="unemployed_under_25", outcome=outcome, **changes)


@pytest.mark.parametrize(
    "readings,expected",
    [
        pytest.param([reading()], Confidence.HIGH, id="single-exact-reading"),
        pytest.param(
            [reading(fixed=True), reading(ReadingOutcome.INCOMPATIBLE)],
            Confidence.HIGH,
            id="fixed-reading-among-several",
        ),
        pytest.param(
            [reading(), reading(ReadingOutcome.INCOMPATIBLE)],
            Confidence.MEDIUM,
            id="several-readings-none-fixed",
        ),
        pytest.param([reading(aggregated=True)], Confidence.MEDIUM, id="aggregated-data"),
        pytest.param(
            [reading(), reading(ReadingOutcome.NO_DATA)],
            Confidence.LOW,
            id="a-reading-without-data",
        ),
        pytest.param([reading(exact=False)], Confidence.LOW, id="inexact-official-data"),
        pytest.param(
            [reading(aggregated=True), reading(ReadingOutcome.NO_DATA)],
            Confidence.LOW,
            id="lowest-level-wins",
        ),
        pytest.param([], Confidence.LOW, id="no-readings"),
    ],
)
def test_confidence_follows_milestone_1_rules(readings, expected):
    assert assess_confidence(readings) is expected
