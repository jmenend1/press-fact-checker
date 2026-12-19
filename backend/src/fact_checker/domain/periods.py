"""Periodos: los que dice el texto y los que publica cada serie."""

import re
from calendar import monthrange
from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum

from fact_checker.domain.claim import Period
from fact_checker.domain.figures import tokenize


class Frequency(StrEnum):
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    YEARLY = "yearly"

    @property
    def months(self) -> int:
        return {Frequency.MONTHLY: 1, Frequency.QUARTERLY: 3, Frequency.YEARLY: 12}[self]


def _slot(number: int, months: int) -> Period:
    """El periodo n.º «number» desde el año 0, contando de «months» en «months»."""
    first = number * months
    last = first + months - 1
    end_year, end_month = last // 12, last % 12 + 1
    return Period(
        date(first // 12, first % 12 + 1, 1),
        date(end_year, end_month, monthrange(end_year, end_month)[1]),
    )


def _slot_number(day: date, months: int) -> int:
    return (day.year * 12 + day.month - 1) // months


def year(number: int) -> Period:
    return _slot(number, 12)


def quarter(year_number: int, number: int) -> Period:
    return _slot(year_number * 4 + number - 1, 3)


def month(year_number: int, number: int) -> Period:
    return _slot(year_number * 12 + number - 1, 1)


def slot_containing(day: date, frequency: Frequency) -> Period:
    return _slot(_slot_number(day, frequency.months), frequency.months)


def previous_slot(slot: Period, frequency: Frequency) -> Period:
    return slot_containing(slot.start - timedelta(days=1), frequency)


def slots_within(period: Period, frequency: Frequency) -> tuple[Period, ...]:
    """Los periodos completos de la serie que caben en «period»."""
    months = frequency.months
    numbers = range(_slot_number(period.start, months), _slot_number(period.end, months) + 1)
    slots = (_slot(n, months) for n in numbers)
    return tuple(s for s in slots if s.start >= period.start and s.end <= period.end)


def shift_years(period: Period, years: int) -> Period:
    """Mueve el periodo. El final se calcula desde el día siguiente para respetar febrero."""

    def moved(day: date) -> date:
        # El 29 de febrero pasa a 1 de marzo si el año no es bisiesto
        try:
            return day.replace(year=day.year + years)
        except ValueError:
            return date(day.year + years, 3, 1)

    one_day = timedelta(days=1)
    return Period(moved(period.start), moved(period.end + one_day) - one_day)


@dataclass(frozen=True)
class ResolvedPeriod:
    # None si el texto solo dice desde cuándo
    period: Period | None
    baseline_period: Period | None
    # Admite varias formas: «en 2024» puede ser el último dato o la media del año
    ambiguous: bool


_MONTHS = [
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
]
_QUARTERS = {
    **dict.fromkeys(("primer", "primero", "1", "1er", "i"), 1),
    **dict.fromkeys(("segundo", "2", "2o", "ii"), 2),
    **dict.fromkeys(("tercer", "tercero", "3", "3er", "iii"), 3),
    **dict.fromkeys(("cuarto", "4", "4o", "ultimo", "iv"), 4),
}
_MONTH = "|".join(_MONTHS)
_QUARTER = "|".join(_QUARTERS)
_YEAR = r"(?P<year>(?:19|20)\d\d)(?! %)"
_THIS_YEAR = r"(?P<this>este ano)(?: (?P<year2>(?:19|20)\d\d))?"
_OF_YEAR = rf"(?: de(?: el)?(?: ano)? {_YEAR}| de {_THIS_YEAR})"

_QUARTER_RE = re.compile(rf"\b(?P<quarter>{_QUARTER})(?: [oº])? trimestre{_OF_YEAR}?(?! \d)")
_MONTH_RE = re.compile(rf"\b(?P<month>{_MONTH}){_OF_YEAR}?(?! \d)")
_YEAR_RE = re.compile(rf"\b(?:en|durante|de|desde|ano|el) {_YEAR}\b")
_LAST_YEAR_RE = re.compile(r"\bultimo ano\b|\bultimos (?:12|doce) meses\b")

_SEASON = rf"(?:(?:mes de )?(?:{_MONTH})|(?:{_QUARTER}) trimestre)"
_SAME_SEASON_RE = re.compile(rf"\b(?:en un|de un|(?:mejor|peor|mayor|menor)) {_SEASON}\b")


def _normalized(text: str) -> str:
    """Palabras sin tildes separadas por un espacio. «2.024» sigue junto y no parece un año."""
    return " ".join(token.key for token in tokenize(text) if token.key != ".")


def same_season_only(text: str) -> bool:
    """«El más bajo en un mes de agosto» solo se compara con otros agostos."""
    return _SAME_SEASON_RE.search(_normalized(text)) is not None


def _explicit_year(match: re.Match[str], text_date: date | None) -> int | None:
    number = match["year"] or match["year2"]
    if number:
        return int(number)
    return text_date.year if match["this"] and text_date else None


def _latest(slot: Period, text_date: date) -> Period:
    """El más reciente que ya había terminado en la fecha del texto."""
    return slot if slot.end <= text_date else shift_years(slot, -1)


def _parse_point(text: str, text_date: date | None) -> ResolvedPeriod | None:
    """Trimestre, mes o año, sin contar «desde»."""
    if match := _QUARTER_RE.search(text):
        number = _QUARTERS[match["quarter"]]
        if (explicit := _explicit_year(match, text_date)) is not None:
            return ResolvedPeriod(quarter(explicit, number), None, False)
        if text_date is None:
            return None
        if match["quarter"] == "ultimo":
            current = slot_containing(text_date, Frequency.QUARTERLY)
            return ResolvedPeriod(previous_slot(current, Frequency.QUARTERLY), None, False)
        return ResolvedPeriod(_latest(quarter(text_date.year, number), text_date), None, False)
    if match := _MONTH_RE.search(text):
        number = _MONTHS.index(match["month"]) + 1
        if (explicit := _explicit_year(match, text_date)) is not None:
            return ResolvedPeriod(month(explicit, number), None, False)
        if text_date is None:
            return None
        return ResolvedPeriod(_latest(month(text_date.year, number), text_date), None, False)
    if match := _YEAR_RE.search(text):
        number = int(match["year"])
        return ResolvedPeriod(year(number), year(number - 1), True)
    return _parse_relative(text, text_date) if text_date else None


def _parse_relative(text: str, text_date: date) -> ResolvedPeriod | None:
    if _LAST_YEAR_RE.search(text):
        start = shift_years(
            Period(text_date + timedelta(days=1), text_date + timedelta(days=1)), -1
        )
        last_year = Period(start.start, text_date)
        return ResolvedPeriod(last_year, shift_years(last_year, -1), True)
    if re.search(r"\bultimo mes\b|\bmes pasado\b", text):
        current = slot_containing(text_date, Frequency.MONTHLY)
        return ResolvedPeriod(previous_slot(current, Frequency.MONTHLY), None, False)
    if re.search(r"\bano pasado\b", text):
        return ResolvedPeriod(year(text_date.year - 1), year(text_date.year - 2), True)
    if re.search(r"\beste ano\b", text):
        this_year = Period(date(text_date.year, 1, 1), text_date)
        return ResolvedPeriod(this_year, year(text_date.year - 1), True)
    return None


def parse_period(text: str, text_date: date | None) -> ResolvedPeriod | None:
    """Las expresiones relativas se resuelven con la fecha del texto, nunca con la de hoy."""
    before, since, after = _normalized(text).partition("desde ")
    baseline = _parse_point(f"desde {after}", text_date) if since else None
    if baseline is None or baseline.period is None:
        return _parse_point(_normalized(text), text_date)
    point = _parse_point(before, text_date)
    if point is None:
        return ResolvedPeriod(None, baseline.period, True)
    return ResolvedPeriod(point.period, baseline.period, point.ambiguous)
