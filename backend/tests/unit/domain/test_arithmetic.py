from decimal import Decimal as D

import pytest

from fact_checker.domain.arithmetic import (
    change,
    classify,
    effective_precision,
    is_close,
    is_compatible,
)
from fact_checker.domain.claim import Magnitude, Qualifier
from fact_checker.domain.comparison import ReadingOutcome

COMPATIBLE = ReadingOutcome.COMPATIBLE
CLOSE = ReadingOutcome.CLOSE
INCOMPATIBLE = ReadingOutcome.INCOMPATIBLE


def test_same_data_three_readings():
    unemployed = change(D("481.0"), D("434.4"), Magnitude.RELATIVE_CHANGE)
    rate = change(D("28.5"), D("24.9"), Magnitude.RELATIVE_CHANGE)
    points = change(D("28.5"), D("24.9"), Magnitude.POINT_DIFFERENCE)
    assert round(unemployed, 1) == D("-9.7")
    assert round(rate, 1) == D("-12.6")
    assert points == D("-3.6")


def test_change_in_absolute_value_is_a_difference():
    # «38.000 parados más» no es un porcentaje
    assert change(D("2560000"), D("2598000"), Magnitude.ABSOLUTE_VALUE) == D("38000")


def test_ratio_divides_the_final_value_by_the_initial_one():
    assert change(D("50"), D("400"), Magnitude.RATIO) == 8


@pytest.mark.parametrize("magnitude", [Magnitude.RELATIVE_CHANGE, Magnitude.RATIO])
def test_change_from_zero_is_undefined(magnitude):
    with pytest.raises(ValueError):
        change(D("0"), D("5"), magnitude)


def test_difference_from_zero_is_defined():
    assert change(D("0"), D("5"), Magnitude.POINT_DIFFERENCE) == 5


def test_relative_change_from_a_negative_base_keeps_the_direction():
    # De -2 a -1 sube: dividir entre -2 daría una bajada
    assert change(D("-2"), D("-1"), Magnitude.RELATIVE_CHANGE) == 50


def test_a_rate_is_not_a_change():
    with pytest.raises(ValueError):
        change(D("1"), D("2"), Magnitude.RATE)


@pytest.mark.parametrize(
    "claimed,precision,expected",
    [("-10", "1", True), ("-9.7", "0.1", True), ("-9", "1", False), ("-10.0", "0.1", False)],
)
def test_rounding_follows_claimed_precision(claimed, precision, expected):
    assert is_compatible(D(claimed), D("-9.69"), D(precision)) is expected


@pytest.mark.parametrize(
    "claimed,official,precision,magnitude,expected",
    [
        ("-9", "-9.7", "1", Magnitude.RELATIVE_CHANGE, True),
        ("2.0", "2.2", "0.1", Magnitude.RELATIVE_CHANGE, True),
        ("2500000", "2600000", "100000", Magnitude.ABSOLUTE_VALUE, True),
        ("49000000", "47000000", "1000000", Magnitude.ABSOLUTE_VALUE, False),
        ("0.1", "-0.1", "0.1", Magnitude.RELATIVE_CHANGE, False),
        ("2", "1.85", "0.2", Magnitude.RATIO, True),
        ("2", "1.6", "0.2", Magnitude.RATIO, False),
        ("1.05", "0.98", "0.1", Magnitude.RATIO, False),
    ],
)
def test_close_margin_depends_on_magnitude(claimed, official, precision, magnitude, expected):
    assert is_close(D(claimed), D(official), D(precision), magnitude) is expected


@pytest.mark.parametrize("official,expected", [("1040000", True), ("600000", False)])
def test_round_figures_do_not_admit_any_value(official, expected):
    precision = effective_precision(D("1000000"), D("1000000"), Magnitude.ABSOLUTE_VALUE)
    assert is_compatible(D("1000000"), D(official), precision) is expected


@pytest.mark.parametrize(
    "claimed,precision,magnitude,qualifier,official,expected",
    [
        # Sin matiz, con los ejemplos del hito 1
        ("-10", "1", Magnitude.RELATIVE_CHANGE, None, "-9.7", COMPATIBLE),
        ("2", "1", Magnitude.RATIO, None, "1.85", CLOSE),
        ("2", "1", Magnitude.RATIO, None, "1.6", INCOMPATIBLE),
        ("-10", "1", Magnitude.RELATIVE_CHANGE, None, "10", INCOMPATIBLE),
        # «Casi»: por debajo y dentro del margen
        ("500000", "100000", Magnitude.ABSOLUTE_VALUE, Qualifier.ALMOST, "488000", COMPATIBLE),
        ("500000", "100000", Magnitude.ABSOLUTE_VALUE, Qualifier.ALMOST, "505000", CLOSE),
        ("500000", "100000", Magnitude.ABSOLUTE_VALUE, Qualifier.ALMOST, "300000", INCOMPATIBLE),
        ("-10", "1", Magnitude.RELATIVE_CHANGE, Qualifier.ALMOST, "-9.7", COMPATIBLE),
        ("-10", "1", Magnitude.RELATIVE_CHANGE, Qualifier.ALMOST, "-10.3", CLOSE),
        # «Menos de»: por debajo, sin margen
        ("500000", "100000", Magnitude.ABSOLUTE_VALUE, Qualifier.LESS_THAN, "300000", COMPATIBLE),
        ("500000", "100000", Magnitude.ABSOLUTE_VALUE, Qualifier.LESS_THAN, "505000", CLOSE),
        ("3", "1", Magnitude.RELATIVE_CHANGE, Qualifier.LESS_THAN, "-1", INCOMPATIBLE),
        ("0.5", "0.1", Magnitude.RATIO, Qualifier.LESS_THAN, "0.3", COMPATIBLE),
        # «Más de»
        (
            "2000000",
            "1000000",
            Magnitude.ABSOLUTE_VALUE,
            Qualifier.MORE_THAN,
            "2600000",
            COMPATIBLE,
        ),
        ("2000000", "1000000", Magnitude.ABSOLUTE_VALUE, Qualifier.MORE_THAN, "1990000", CLOSE),
        ("2000000", "1000000", Magnitude.ABSOLUTE_VALUE, Qualifier.MORE_THAN, "1", INCOMPATIBLE),
        ("-10", "1", Magnitude.RELATIVE_CHANGE, Qualifier.MORE_THAN, "-12", COMPATIBLE),
        ("-10", "1", Magnitude.RELATIVE_CHANGE, Qualifier.MORE_THAN, "12", INCOMPATIBLE),
        # «Unos»: lo cercano vale
        ("66", "1", Magnitude.RELATIVE_CHANGE, Qualifier.ABOUT, "66.9", COMPATIBLE),
        ("66", "1", Magnitude.RELATIVE_CHANGE, Qualifier.ABOUT, "70", INCOMPATIBLE),
    ],
)
def test_classify_applies_the_qualifier(
    claimed, precision, magnitude, qualifier, official, expected
):
    assert classify(D(claimed), D(official), D(precision), magnitude, qualifier) is expected
