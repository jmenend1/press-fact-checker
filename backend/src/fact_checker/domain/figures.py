"""Lee cifras escritas en español: «2,6 millones», «casi un 10 %», «uno de cada cuatro»."""

import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum

from fact_checker.domain.claim import Qualifier

MAX_TEXT_LENGTH = 2000
MAX_NUMBER_LENGTH = 25


class FigureUnit(StrEnum):
    NONE = "none"
    PERCENT = "percent"
    POINTS = "points"
    RATIO = "ratio"


@dataclass(frozen=True, kw_only=True)
class Figure:
    value: Decimal
    # Unidad de la última cifra que dijo la persona
    precision: Decimal
    unit: FigureUnit = FigureUnit.NONE
    qualifier: Qualifier | None = None


@dataclass(frozen=True)
class Token:
    # En minúsculas y sin tildes; «text» conserva las tildes
    key: str
    text: str
    start: int


@dataclass(frozen=True)
class LocatedFigure:
    figure: Figure
    index: int


# Sin repeticiones anidadas ambiguas: el tiempo crece de forma lineal con el texto
_TOKEN = re.compile(
    r"\d{1,3}(?:[ \u00a0\u202f]\d{3})+(?!\d)(?:,\d+)?|\d+(?:[.,]\d+)*|[^\W\d_]+|[^\w\s]"
)
_SPANISH = re.compile(r"[1-9]\d{0,2}(?:\.\d{3})+(?:,\d+)?")
_ENGLISH = re.compile(r"[1-9]\d{0,2}(?:,\d{3})+\.\d+|[1-9]\d{0,2}(?:,\d{3}){2,}")
_PLAIN = re.compile(r"\d+(?:[.,]\d+)?")
_YEAR = re.compile(r"(?:19|20)\d{2}")

_WORDS = {
    word: number
    for number, words in {
        2: "dos",
        3: "tres",
        4: "cuatro",
        5: "cinco",
        6: "seis",
        7: "siete",
        8: "ocho",
        9: "nueve",
        10: "diez",
        11: "once",
        12: "doce",
        13: "trece",
        14: "catorce",
        15: "quince",
        16: "dieciseis",
        17: "diecisiete",
        18: "dieciocho",
        19: "diecinueve",
        20: "veinte",
        21: "veintiuno veintiun veintiuna",
        22: "veintidos",
        23: "veintitres",
        24: "veinticuatro",
        25: "veinticinco",
        26: "veintiseis",
        27: "veintisiete",
        28: "veintiocho",
        29: "veintinueve",
        30: "treinta",
        40: "cuarenta",
        50: "cincuenta",
        60: "sesenta",
        70: "setenta",
        80: "ochenta",
        90: "noventa",
        100: "cien ciento",
        200: "doscientos doscientas",
        300: "trescientos trescientas",
        400: "cuatrocientos cuatrocientas",
        500: "quinientos quinientas",
        600: "seiscientos seiscientas",
        700: "setecientos setecientas",
        800: "ochocientos ochocientas",
        900: "novecientos novecientas",
    }.items()
    for word in words.split()
}
_ONE = {"un", "uno", "una"}
_SCALES = {
    "mil": Decimal(10**3),
    "millon": Decimal(10**6),
    "millones": Decimal(10**6),
    "billon": Decimal(10**12),
    "billones": Decimal(10**12),
}
_HALF = {"medio", "media"}

_RATIO_WORDS = {
    "doble": ("2", "1"),
    "triple": ("3", "1"),
    "cuadruple": ("4", "1"),
    "mitad": ("0.5", "0.1"),
}
_RATIO_VERBS = {"duplic": "2", "triplic": "3", "cuadruplic": "4"}

_ARTICLES = {"un", "una", "el", "la", "los", "las"}
_YEAR_CONTEXT = {"en", "de", "desde", "hasta", "el", "a", "y", "ano", "durante", "entre"}
# Se busca justo delante de la cifra, sin contar el artículo
_QUALIFIERS = (
    (re.compile(r"(?:^| )(?:casi|cerca de|practicamente|roza\w*)$"), Qualifier.ALMOST),
    (
        re.compile(r"(?:^| )(?:mas de|por encima de|superior(?:es)? a|super(?:a|o)\w*|rebas\w+)$"),
        Qualifier.MORE_THAN,
    ),
    (re.compile(r"(?:^| )(?:menos de|por debajo de|inferior(?:es)? a)$"), Qualifier.LESS_THAN),
    (
        re.compile(r"(?:^| )(?:unos|unas|alrededor de|en torno a|aproximadamente)$"),
        Qualifier.ABOUT,
    ),
)


def _without_accents(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text)
    return "".join(c for c in decomposed if unicodedata.category(c) != "Mn")


def tokenize(text: str) -> tuple[Token, ...]:
    if len(text) > MAX_TEXT_LENGTH:
        raise ValueError("el texto es demasiado largo")
    tokens: list[Token] = []
    for match in _TOKEN.finditer(text):
        word = match.group().lower()
        key = _without_accents(word)
        # «del» y «al» se separan para que «más del doble» se lea como «más de el doble»
        if key in ("del", "al"):
            tokens.append(Token(key[:-1] if key == "al" else "de", word, match.start()))
            tokens.append(Token("el", word, match.start()))
        else:
            tokens.append(Token(key, word, match.start()))
    return tuple(tokens)


@dataclass(frozen=True)
class _Number:
    value: Decimal
    # La posición de la última cifra escrita y la de la última distinta de cero
    literal: Decimal
    significant: Decimal
    end: int

    def scaled(self, scale: Decimal, end: int) -> "_Number":
        return _Number(self.value * scale, self.literal * scale, self.significant * scale, end)


def _significant(value: Decimal) -> Decimal:
    """Última cifra distinta de cero: «500.000» se dice con precisión de 100.000."""
    unit = Decimal(1)
    while value and value % (unit * 10) == 0:
        unit *= 10
    return unit


def _read_digits(text: str) -> tuple[Decimal, Decimal, Decimal] | None:
    text = re.sub(r"\s", "", text)
    if len(text) > MAX_NUMBER_LENGTH:
        return None
    if _SPANISH.fullmatch(text):
        text = text.replace(".", "").replace(",", ".")
    elif _ENGLISH.fullmatch(text):
        text = text.replace(",", "")
    elif _PLAIN.fullmatch(text):
        text = text.replace(",", ".")
    else:
        return None
    value = Decimal(text)
    decimals = len(text.partition(".")[2])
    if decimals:
        literal = Decimal(1).scaleb(-decimals)
        return value, literal, literal
    return value, Decimal(1), _significant(value)


class _Reader:
    def __init__(self, tokens: Sequence[Token]) -> None:
        self._tokens = tokens

    def key(self, index: int) -> str:
        return self._tokens[index].key if 0 <= index < len(self._tokens) else ""

    def _below_thousand(self, index: int) -> tuple[int, int]:
        """Suma «ciento treinta y cinco» mientras cada palabra encaje detrás de la anterior."""
        total = 0
        while True:
            at = index + 1 if total and self.key(index) == "y" else index
            number = 1 if total and self.key(at) in _ONE else _WORDS.get(self.key(at))
            if number is None or (total and total % 10 ** len(str(number)) != 0):
                return total, index
            total, index = total + number, at + 1

    def _words(self, index: int) -> _Number | None:
        hundreds, end = self._below_thousand(index)
        if self.key(end) == "mil":
            rest, end = self._below_thousand(end + 1)
            total = (hundreds or 1) * 1000 + rest
        else:
            total = hundreds
        if not total:
            return None
        value = Decimal(total)
        return _Number(value, Decimal(1), _significant(value), end)

    def _is_one_a_number(self, index: int) -> bool:
        """«Un» suele ser un artículo: solo cuenta en «un millón», «un punto» o «uno de cada»."""
        following = self.key(index + 1)
        return (
            following in _SCALES
            or following in ("punto", "coma")
            or (following == "por" and self.key(index + 2) in ("ciento", "cien"))
            or (following == "de" and self.key(index + 2) == "cada")
        )

    def _simple(self, index: int) -> _Number | None:
        key = self.key(index)
        if key[:1].isdecimal():
            digits = _read_digits(key)
            return _Number(*digits, index + 1) if digits else None
        if key in _ONE:
            if not self._is_one_a_number(index):
                return None
            return _Number(Decimal(1), Decimal(1), Decimal(1), index + 1)
        if key in _HALF and self.key(index + 1) in (*_SCALES, "punto"):
            half = Decimal("0.5")
            return _Number(half, half, half, index + 1)
        return self._words(index)

    def number(self, index: int) -> _Number | None:
        number = self._simple(index)
        if number is None:
            return None
        if self.key(number.end) == "coma":
            decimals = self._words(number.end + 1)
            if decimals:
                unit = Decimal(1).scaleb(-len(str(decimals.value)))
                number = _Number(number.value + decimals.value * unit, unit, unit, decimals.end)
        scale = _SCALES.get(self.key(number.end), Decimal(1))
        if scale != 1:
            number = number.scaled(scale, number.end + 1)
        if self.key(number.end) == "y" and self.key(number.end + 1) in _HALF:
            half = scale / 2
            return _Number(number.value + half, half, half, number.end + 2)
        if scale >= 10**6:
            rest = self._words(number.end)
            if rest and rest.value < scale:
                return _Number(number.value + rest.value, rest.literal, rest.significant, rest.end)
        return number

    def _unit(self, index: int) -> tuple[FigureUnit, Decimal, int] | None:
        key, following = self.key(index), self.key(index + 1)
        if key == "%":
            return FigureUnit.PERCENT, Decimal(1), index + 1
        if key == "por" and following in ("ciento", "cien"):
            return FigureUnit.PERCENT, Decimal(1), index + 2
        if key in ("punto", "puntos"):
            factor = Decimal("0.01") if following in ("basico", "basicos") else Decimal(1)
            return FigureUnit.POINTS, factor, index + 1
        if key == "pp":
            return FigureUnit.POINTS, Decimal(1), index + 1
        if key in ("vez", "veces"):
            return FigureUnit.RATIO, Decimal(1), index + 1
        return None

    def _is_multiplier(self, index: int, end: int) -> bool:
        """«Multiplicado por ocho», o «por ocho» al final de la frase."""
        if self.key(index - 1) != "por":
            return False
        before = (self.key(i) for i in range(max(0, index - 7), index - 1))
        return any(k.startswith("multiplic") for k in before) or not self.key(end).isalnum()

    def _qualifier(self, index: int) -> Qualifier | None:
        end = index
        while self.key(end - 1) in _ARTICLES:
            end -= 1
        before = " ".join(self.key(i) for i in range(max(0, end - 3), end))
        return next((q for pattern, q in _QUALIFIERS if pattern.search(before)), None)

    def _is_negative(self, index: int) -> bool:
        if self.key(index - 1) not in ("-", "−", "–"):
            return False
        sign = self._tokens[index - 1]
        glued = sign.start + 1 == self._tokens[index].start
        previous = self._tokens[index - 2] if index >= 2 else None
        detached = (
            previous is None
            or previous.key == "("
            or previous.start + len(previous.text) < sign.start
        )
        return glued and detached

    def _fraction(self, number: _Number) -> tuple[Decimal, int] | None:
        """«Uno de cada cuatro» es el 25 %."""
        if (self.key(number.end), self.key(number.end + 1)) != ("de", "cada"):
            return None
        total = self.number(number.end + 2)
        if total is None or total.value == 0:
            return None
        share = number.value / total.value * 100
        return round(share, 1).normalize(), total.end

    def figure(self, index: int) -> tuple[Figure, int] | None:
        ratio = _RATIO_WORDS.get(self.key(index))
        if ratio is None:
            ratio = next(
                ((v, "1") for verb, v in _RATIO_VERBS.items() if self.key(index).startswith(verb)),
                None,
            )
        if ratio:
            value, precision = map(Decimal, ratio)
            return self._build(index, value, precision, FigureUnit.RATIO), index + 1

        number = self.number(index)
        if number is None:
            return None
        fraction = self._fraction(number)
        if fraction:
            value, end = fraction
            return self._build(index, value, Decimal(1), FigureUnit.PERCENT), end

        unit = self._unit(number.end)
        if unit is None and self._is_multiplier(index, number.end):
            unit = FigureUnit.RATIO, Decimal(1), number.end
        if unit:
            kind, factor, end = unit
            value = number.value * factor
            return self._build(index, value, number.literal * factor, kind), end
        if self._is_year(index, number):
            return None
        return self._build(index, number.value, number.significant, FigureUnit.NONE), number.end

    def _is_year(self, index: int, number: _Number) -> bool:
        return (
            number.end == index + 1
            and _YEAR.fullmatch(self.key(index)) is not None
            and self.key(index - 1) in _YEAR_CONTEXT
            and self._qualifier(index) is None
        )

    def _build(self, index: int, value: Decimal, precision: Decimal, unit: FigureUnit) -> Figure:
        if self._is_negative(index):
            value = -value
        return Figure(value=value, precision=precision, unit=unit, qualifier=self._qualifier(index))


def locate_figures(tokens: Sequence[Token]) -> tuple[LocatedFigure, ...]:
    reader = _Reader(tokens)
    found: list[LocatedFigure] = []
    index = 0
    while index < len(tokens):
        result = reader.figure(index)
        if result is None:
            index += 1
        else:
            figure, end = result
            found.append(LocatedFigure(figure, index))
            index = end
    return tuple(found)


def parse_figures(text: str) -> tuple[Figure, ...]:
    return tuple(located.figure for located in locate_figures(tokenize(text)))
