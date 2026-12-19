from datetime import date
from decimal import Decimal as D

import pytest

from fact_checker.domain.claim import Claim, ClaimType, Magnitude, Qualifier, Relation
from fact_checker.domain.extraction_check import CheckStatus, check_extraction

MATCH = CheckStatus.MATCH
MISMATCH = CheckStatus.MISMATCH
NO_READABLE_FIGURE = CheckStatus.NO_READABLE_FIGURE


def claim(text: str, value: str | None = None, precision: str = "1", **fields) -> Claim:
    defaults = {
        "type": ClaimType.CHANGE,
        "claimed_value": D(value) if value else None,
        "precision": D(precision) if value else None,
        "text_date": date(2026, 1, 1),
    }
    return Claim(literal_text=text, **(defaults | fields))


RELATIVE = {"magnitude": Magnitude.RELATIVE_CHANGE}
POINTS = {"magnitude": Magnitude.POINT_DIFFERENCE}
ABSOLUTE = {"magnitude": Magnitude.ABSOLUTE_VALUE}
RATIO = {"magnitude": Magnitude.RATIO}
POINT_VALUE = {"type": ClaimType.POINT_VALUE}


@pytest.mark.parametrize(
    "extracted,mismatches",
    [
        (claim("bajó un 10 %", "-10", **RELATIVE), ()),
        (claim("bajó un 10 %", "10", **RELATIVE), ("sign",)),
        (claim("bajó un 10 %", "-1", **RELATIVE), ("claimed_value",)),
        (claim("bajó un 10 %", "-10", "0.1", **RELATIVE), ("precision",)),
        (claim("subió un 10 %", "-10", **RELATIVE), ("sign",)),
        (claim("2,6 millones", "2600000", "100000", **ABSOLUTE, **POINT_VALUE), ()),
        (
            claim("2,6 millones", "260000", "100000", **ABSOLUTE, **POINT_VALUE),
            ("claimed_value",),
        ),
        (claim("3,6 puntos", "3.6", "0.1", **RELATIVE), ("magnitude",)),
        (claim("3,6 puntos", "3.6", "0.1", **POINTS), ()),
        (claim("por ocho", "8", **RELATIVE), ("magnitude",)),
        (claim("por ocho", "8", **RATIO), ()),
        (
            claim("casi 500.000", "500000", "100000", **ABSOLUTE, **POINT_VALUE),
            ("qualifier",),
        ),
        (
            claim(
                "500.000", "500000", "100000", qualifier=Qualifier.ALMOST, **ABSOLUTE, **POINT_VALUE
            ),
            ("qualifier",),
        ),
    ],
)
def test_detects_what_the_extraction_changed(extracted, mismatches):
    result = check_extraction(extracted)
    assert result.mismatches == mismatches
    assert result.status is (MISMATCH if mismatches else MATCH)


@pytest.mark.parametrize("magnitude", [Magnitude.RATE, Magnitude.RELATIVE_CHANGE])
def test_a_percentage_can_be_a_rate_or_a_relative_change(magnitude):
    assert check_extraction(claim("un 10 %", "10", magnitude=magnitude)).status is MATCH


@pytest.mark.parametrize("fields", [{}, {"ambiguous_fields": frozenset({"magnitude"}), **POINTS}])
def test_an_ambiguous_magnitude_is_not_checked(fields):
    assert check_extraction(claim("bajó un 10 %", "-10", **fields)).status is MATCH


def test_one_matching_figure_is_enough():
    text = "el paro ha descendido en 70.593 personas (-2,91%)"
    assert check_extraction(claim(text, "-70593", **ABSOLUTE)).status is MATCH
    assert check_extraction(claim(text, "-2.91", "0.01", **RELATIVE)).status is MATCH


def test_the_fields_of_two_figures_are_not_mixed():
    # 10 va con «casi» y 3,6 con puntos: no se puede tomar un campo de cada una
    text = "bajó casi un 10 %, 3,6 puntos"
    assert check_extraction(claim(text, "-10", **POINTS)).status is MISMATCH


@pytest.mark.parametrize("value", ["38000", "-38000"])
def test_without_a_direction_verb_the_sign_is_not_checked(value):
    extracted = claim("38.000 parados en un mes", value, "1000", **ABSOLUTE)
    assert check_extraction(extracted).status is MATCH


def test_the_sign_is_not_checked_in_a_value():
    extracted = claim("el paro cayó hasta el 10 %", "10", magnitude=Magnitude.RATE, **POINT_VALUE)
    assert check_extraction(extracted).status is MATCH


@pytest.mark.parametrize(
    "text,value",
    [
        ("subió un -10 %", "-10"),
        ("bajó un -10 %", "-10"),
        ("el paro bajó un 5 % y el empleo subió un 10 %", "10"),
        ("no bajó un 10 %", "10"),
        ("500 autónomos menos: se destruyeron un 10 %", "-10"),
    ],
)
def test_the_sign_comes_from_the_figure_or_the_nearest_verb(text, value):
    assert check_extraction(claim(text, value, **RELATIVE)).status is MATCH


def test_an_explicit_negative_sign_cannot_become_a_rise():
    assert check_extraction(claim("subió un -10 %", "10", **RELATIVE)).mismatches == ("sign",)


def test_a_figure_the_parser_cannot_read_is_not_a_match():
    result = check_extraction(claim("bajó una barbaridad", "-10", **RELATIVE))
    assert result.status is NO_READABLE_FIGURE


def test_a_text_that_is_too_long_is_not_a_match():
    result = check_extraction(claim("bajó un 10 % " * 500, "-10", **RELATIVE))
    assert result.status is NO_READABLE_FIGURE


@pytest.mark.parametrize(
    "text,relation,status",
    [
        ("el precio no paró de subir", Relation.KEEPS_RISING, MATCH),
        ("el precio no paró de subir", Relation.KEEPS_FALLING, MISMATCH),
        ("el precio no paró de subir", Relation.FALLS, MISMATCH),
        ("el paro bajó", Relation.FALLS, MATCH),
        ("el paro bajó", Relation.RISES, MISMATCH),
        ("el paro no bajó", Relation.RISES, MATCH),
        ("el paro dejó de subir", Relation.FALLS, MATCH),
        ("el empleo va como una moto", Relation.RISES, MATCH),
    ],
)
def test_a_change_without_a_figure_only_checks_the_verb(text, relation, status):
    result = check_extraction(claim(text, relation=relation))
    assert result.status is status
    assert result.mismatches == (("relation",) if status is MISMATCH else ())


@pytest.mark.parametrize("kind", [ClaimType.COMPARISON, ClaimType.RECORD])
def test_comparisons_and_records_without_a_figure_have_nothing_to_check(kind):
    extracted = claim(
        "menos paro que la media", type=kind, relation=Relation.LESS_THAN, comparison_target="ES"
    )
    assert check_extraction(extracted).status is MATCH
