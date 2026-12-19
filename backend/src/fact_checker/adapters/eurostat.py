import re
from collections.abc import Mapping
from decimal import Decimal
from typing import Annotated, Literal
from urllib.parse import urlencode

from pydantic import BaseModel, Field, ValidationError

from fact_checker.adapters.indicator_catalog import EurostatLocation
from fact_checker.adapters.official_http import OfficialHttpClient
from fact_checker.application.ports import (
    Clock,
    Observation,
    OfficialData,
    SourceUnavailable,
)
from fact_checker.domain.claim import Period
from fact_checker.domain.evidence import Evidence, EvidenceKind
from fact_checker.domain.indicator import Indicator
from fact_checker.domain.periods import Frequency, month, quarter, slot_containing, year

DATA_URL = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{dataset}?{query}"
PAGE_URL = "https://ec.europa.eu/eurostat/databrowser/view/{dataset}/default/table?lang=en"
MAX_OBSERVATIONS = 5000
_TIME = re.compile(r"(\d{4})(?:-(?:Q([1-4])|(0[1-9]|1[0-2])))?")


class _Category(BaseModel):
    index: dict[str, int]


class _Dimension(BaseModel):
    category: _Category


class _JsonStat(BaseModel):
    """JSON-stat 2.0. Las posiciones sin dato no aparecen en «value»."""

    version: Literal["2.0"]
    id: tuple[str, ...]
    size: tuple[int, ...]
    value: Annotated[dict[int, Decimal], Field(max_length=MAX_OBSERVATIONS)]
    dimension: dict[str, _Dimension]


def _parse_time(text: str) -> Period:
    match = _TIME.fullmatch(text)
    if match is None:
        raise SourceUnavailable(f"periodo de Eurostat desconocido: {text[:20]}")
    number, quarter_number, month_number = match.groups()
    if quarter_number:
        return quarter(int(number), int(quarter_number))
    if month_number:
        return month(int(number), int(month_number))
    return year(int(number))


def _format_time(slot: Period, frequency: Frequency) -> str:
    if frequency is Frequency.MONTHLY:
        return f"{slot.start:%Y-%m}"
    if frequency is Frequency.QUARTERLY:
        return f"{slot.start.year}-Q{(slot.start.month + 2) // 3}"
    return str(slot.start.year)


class EurostatAdapter:
    def __init__(
        self,
        http: OfficialHttpClient,
        clock: Clock,
        indicators: Mapping[str, Indicator],
        locations: Mapping[str, EurostatLocation],
    ) -> None:
        self._http = http
        self._clock = clock
        self._indicators = indicators
        self._locations = locations

    def get_data(self, indicator_id: str, period: Period, territory: str) -> OfficialData | None:
        location = self._locations[indicator_id]
        indicator = self._indicators[indicator_id]
        geo = location.territories.get(territory)
        if geo is None:
            return None
        frequency = indicator.frequency
        since, until = (slot_containing(d, frequency) for d in (period.start, period.end))
        query = {
            **location.filters,
            "geo": geo,
            "sinceTimePeriod": _format_time(since, frequency),
            "untilTimePeriod": _format_time(until, frequency),
        }
        url = DATA_URL.format(dataset=location.dataset, query=urlencode(query))
        observations = self._read(self._http.get(url))
        if not observations:
            return None
        return OfficialData(
            indicator_id=indicator_id,
            territory=territory,
            unit=indicator.unit,
            observations=observations,
            evidence=Evidence(
                evidence_id=f"{indicator_id}-{territory}",
                kind=EvidenceKind.OFFICIAL_DATA,
                source=f"Eurostat, {indicator.operation}. {indicator.name}",
                url=PAGE_URL.format(dataset=location.dataset),
                retrieved_at=self._clock.now(),
            ),
            request_urls=(url,),
        )

    def _read(self, content: bytes) -> tuple[Observation, ...]:
        try:
            answer = _JsonStat.model_validate_json(content)
        except ValidationError as error:
            raise SourceUnavailable("Eurostat responde con un formato inesperado") from error
        if not answer.value:
            return ()
        sizes = dict(zip(answer.id, answer.size, strict=False))
        # Si un filtro no fija una dimensión, los valores serían de varias series mezcladas
        if "time" not in answer.dimension or any(
            size != 1 for name, size in sizes.items() if name != "time"
        ):
            raise SourceUnavailable("Eurostat responde con más de una serie")
        times = answer.dimension["time"].category.index
        return tuple(
            Observation(period=_parse_time(label), value=answer.value[position])
            for label, position in sorted(times.items())
            if position in answer.value
        )
