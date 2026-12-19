from decimal import Decimal as D

import pytest
from hypothesis import given
from hypothesis import strategies as st

from fact_checker.domain.claim import Qualifier
from fact_checker.domain.figures import MAX_TEXT_LENGTH, Figure, FigureUnit, parse_figures
from fact_checker.domain.formatting import format_number

NONE = FigureUnit.NONE
PERCENT = FigureUnit.PERCENT
POINTS = FigureUnit.POINTS
RATIO = FigureUnit.RATIO


@pytest.mark.parametrize(
    "text,value,precision,unit",
    [
        # Separadores en español y en inglés
        ("1.234,5", "1234.5", "0.1", NONE),
        ("1,234.5", "1234.5", "0.1", NONE),
        ("1,234,567", "1234567", "1", NONE),
        ("2.355.918 parados", "2355918", "1", NONE),
        ("231 500 personas", "231500", "100", NONE),
        ("1234 viviendas", "1234", "1", NONE),
        ("0.250 puntos", "0.250", "0.001", POINTS),
        ("3.6 puntos", "3.6", "0.1", POINTS),
        # Escalas
        ("2,6 millones", "2600000", "100000", NONE),
        ("7.000 millones de euros", "7000000000", "1000000000", NONE),
        ("500 mil parados", "500000", "100000", NONE),
        ("38.000 parados más", "38000", "1000", NONE),
        # Unidades: los ceros de un porcentaje sí son significativos
        ("un 10 %", "10", "1", PERCENT),
        ("10,0%", "10.0", "0.1", PERCENT),
        ("el diez por ciento", "10", "1", PERCENT),
        ("uno por ciento", "1", "1", PERCENT),
        ("3,6 puntos", "3.6", "0.1", POINTS),
        ("20 puntos porcentuales", "20", "1", POINTS),
        ("2 pp", "2", "1", POINTS),
        ("25 puntos básicos", "0.25", "0.01", POINTS),
        # Con letras
        ("dos millones", "2000000", "1000000", NONE),
        ("medio millón", "500000", "500000", NONE),
        ("cuatro millones y medio", "4500000", "500000", NONE),
        ("treinta y cinco mil", "35000", "1000", NONE),
        ("ciento veintitrés", "123", "1", NONE),
        ("dos millones quinientos mil", "2500000", "100000", NONE),
        ("mil viviendas", "1000", "1000", NONE),
        ("tres coma seis puntos", "3.6", "0.1", POINTS),
        ("dos y medio por ciento", "2.5", "0.5", PERCENT),
        # Fracciones
        ("uno de cada cuatro", "25", "1", PERCENT),
        ("tres de cada 10", "30", "1", PERCENT),
        ("uno de cada tres", "33.3", "1", PERCENT),
        # Veces
        ("por ocho", "8", "1", RATIO),
        ("hemos multiplicado por ocho los presupuestos", "8", "1", RATIO),
        ("ocho veces más", "8", "1", RATIO),
        ("2,5 veces", "2.5", "0.1", RATIO),
        ("el doble", "2", "1", RATIO),
        ("el triple", "3", "1", RATIO),
        ("la mitad", "0.5", "0.1", RATIO),
        ("ha duplicado la pobreza", "2", "1", RATIO),
    ],
)
def test_reads_one_figure(text, value, precision, unit):
    assert parse_figures(text) == (Figure(value=D(value), precision=D(precision), unit=unit),)


@pytest.mark.parametrize(
    "text,qualifier",
    [
        ("casi 500.000", Qualifier.ALMOST),
        ("cerca de medio millón", Qualifier.ALMOST),
        ("más de 2 millones", Qualifier.MORE_THAN),
        ("por encima del doble", Qualifier.MORE_THAN),
        ("superamos los 22,5 millones", Qualifier.MORE_THAN),
        ("ha superado el 4 %", Qualifier.MORE_THAN),
        ("menos de un 3 %", Qualifier.LESS_THAN),
        ("por debajo del 10%", Qualifier.LESS_THAN),
        ("unos 300.000", Qualifier.ABOUT),
        ("en torno a un 66 %", Qualifier.ABOUT),
        ("300.000", None),
        # El matiz de después no es de la cifra
        ("un 30 % por debajo de la media", None),
    ],
)
def test_reads_the_qualifier(text, qualifier):
    (figure,) = parse_figures(text)
    assert figure.qualifier is qualifier


def test_reads_every_figure_with_its_own_qualifier():
    two_years, two_millions = parse_figures("En menos de dos años, hemos sumado dos millones")
    assert (two_years.value, two_years.qualifier) == (2, Qualifier.LESS_THAN)
    assert (two_millions.value, two_millions.qualifier) == (2_000_000, None)


@pytest.mark.parametrize("text", ["(-2,91%)", "un -2,91 %", "−2,91 %"])
def test_reads_an_explicit_negative_sign(text):
    (figure,) = parse_figures(text)
    assert (figure.value, figure.precision) == (D("-2.91"), D("0.01"))


def test_a_hyphen_between_figures_is_not_a_sign():
    assert [f.value for f in parse_figures("entre 5-10 casos")] == [5, 10]


@pytest.mark.parametrize(
    "text",
    ["", "el paro bajó", "en 2024", "desde 2008 no hay una cifra", "un dato", "1.23.4", "9" * 40],
)
def test_text_without_a_figure(text):
    assert parse_figures(text) == ()


def test_a_four_digit_figure_with_a_qualifier_is_not_a_year():
    (figure,) = parse_figures("más de 2000 viviendas")
    assert figure.value == 2000


def test_rejects_a_text_that_is_too_long():
    with pytest.raises(ValueError):
        parse_figures("1" * (MAX_TEXT_LENGTH + 1))


@given(st.text(alphabet="0123456789.,- %", max_size=MAX_TEXT_LENGTH))
def test_any_mix_of_digits_is_read_without_failing(text):
    parse_figures(text)


@given(
    st.decimals(
        min_value=-(10**12), max_value=10**12, allow_nan=False, allow_infinity=False, places=3
    ),
)
def test_formatting_and_reading_returns_the_same_figure(value):
    (figure,) = parse_figures(f"{format_number(value)} %")
    assert figure.value == value


@pytest.mark.parametrize(
    "value,decimals,expected",
    [
        ("434400", None, "434.400"),
        ("-9.688", 1, "−9,7"),
        ("1234567.5", None, "1.234.567,5"),
        ("10", 1, "10,0"),
        ("-0.04", 1, "0,0"),
        ("0.5", 0, "1"),
    ],
)
def test_numbers_are_formatted_in_spanish(value, decimals, expected):
    assert format_number(D(value), decimals) == expected
