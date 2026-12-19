from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

from fact_checker.domain.claim import Claim, ClaimType, Magnitude, Period, Relation

YEAR_2024 = Period(date(2024, 1, 1), date(2024, 12, 31))
YEAR_2023 = Period(date(2023, 1, 1), date(2023, 12, 31))


def guide_claim(**changes) -> Claim:
    claim = Claim(
        literal_text="El paro juvenil bajó un 10 % en 2024",
        type=ClaimType.CHANGE,
        indicator="paro juvenil",
        claimed_value=Decimal("-10"),
        precision=Decimal("1"),
        magnitude=Magnitude.RELATIVE_CHANGE,
        period=YEAR_2024,
        baseline_period=YEAR_2023,
        territory="ES",
    )
    return replace(claim, **changes)


def test_claim_without_magnitude_is_ambiguous():
    assert "magnitude" in guide_claim(magnitude=None).ambiguous


def test_declared_ambiguity_is_kept_even_if_the_field_has_a_value():
    claim = guide_claim(ambiguous_fields=frozenset({"period"}))
    assert claim.ambiguous == {"period"}


def test_complete_claim_has_no_ambiguous_fields():
    assert guide_claim().ambiguous == frozenset()


def test_filling_a_missing_field_removes_its_ambiguity():
    claim = replace(guide_claim(magnitude=None), magnitude=Magnitude.RATE)
    assert "magnitude" not in claim.ambiguous


@pytest.mark.parametrize(
    "changes",
    [
        pytest.param({}, id="change"),
        pytest.param({"type": ClaimType.RECORD, "relation": Relation.HIGHEST}, id="record"),
    ],
)
def test_missing_baseline_is_ambiguous_when_the_type_needs_it(changes):
    assert guide_claim(baseline_period=None, **changes).ambiguous == {"baseline_period"}


def test_missing_baseline_is_not_ambiguous_in_a_point_value():
    claim = guide_claim(type=ClaimType.POINT_VALUE, baseline_period=None)
    assert claim.ambiguous == frozenset()


def test_period_ending_before_start_is_rejected():
    with pytest.raises(ValueError):
        Period(date(2024, 12, 31), date(2024, 1, 1))


def test_comparison_without_figure_is_valid():
    claim = guide_claim(
        type=ClaimType.COMPARISON,
        claimed_value=None,
        precision=None,
        baseline_period=None,
        comparison_target="ES",
        relation=Relation.LESS_THAN,
    )
    assert claim.claimed_value is None


@pytest.mark.parametrize(
    "relation",
    [Relation.RISES, Relation.FALLS, Relation.KEEPS_RISING, Relation.KEEPS_FALLING],
)
def test_change_without_figure_is_valid_if_it_says_the_direction(relation):
    claim = guide_claim(claimed_value=None, precision=None, magnitude=None, relation=relation)
    # Sin cifra, el sentido es el mismo en cualquier magnitud
    assert claim.ambiguous == frozenset()


def test_change_can_be_expressed_as_a_ratio():
    claim = guide_claim(
        literal_text="Hemos multiplicado por ocho el presupuesto",
        claimed_value=Decimal("8"),
        magnitude=Magnitude.RATIO,
    )
    assert claim.magnitude is Magnitude.RATIO


@pytest.mark.parametrize(
    "changes",
    [
        pytest.param(
            {"claimed_value": None, "precision": None}, id="change-without-figure-or-direction"
        ),
        pytest.param(
            {"claimed_value": None, "precision": None, "relation": Relation.HIGHEST},
            id="change-without-figure-and-wrong-relation",
        ),
        pytest.param(
            {"claimed_value": Decimal("0"), "magnitude": Magnitude.RATIO}, id="non-positive-ratio"
        ),
        pytest.param({"precision": None}, id="figure-without-precision"),
        pytest.param({"precision": Decimal("0")}, id="zero-precision"),
        pytest.param(
            {"type": ClaimType.COMPARISON, "relation": Relation.LESS_THAN},
            id="comparison-without-target",
        ),
        pytest.param(
            {"type": ClaimType.COMPARISON, "comparison_target": "ES"},
            id="comparison-without-relation",
        ),
        pytest.param({"type": ClaimType.RECORD}, id="record-without-relation"),
        pytest.param(
            {"type": ClaimType.POINT_VALUE, "claimed_value": None, "precision": None},
            id="point-value-without-figure",
        ),
    ],
)
def test_claim_missing_a_required_field_is_rejected(changes):
    with pytest.raises(ValueError):
        guide_claim(**changes)
