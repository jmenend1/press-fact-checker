from collections.abc import Mapping
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, Field, ValidationError

from fact_checker.adapters.indicator_catalog import IneLocation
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
from fact_checker.domain.periods import month, quarter, year

SERIES_URL = (
    "https://servicios.ine.es/wstempus/js/ES/DATOS_SERIE/{code}?date={start:%Y%m%d}:{end:%Y%m%d}"
)
PAGE_URL = "https://www.ine.es/jaxiT3/Tabla.htm?t={table}"
MAX_OBSERVATIONS = 5000


class _Datum(BaseModel):
    # La fecha falta en algunas series, así que el periodo se toma de estos dos campos
    period_code: Annotated[int, Field(alias="FK_Periodo")]
    year: Annotated[int, Field(alias="Anyo", ge=1900, le=2100)]
    value: Annotated[Decimal | None, Field(alias="Valor")] = None
    secret: Annotated[bool, Field(alias="Secreto")] = False

    def period(self) -> Period:
        """Códigos del INE: 1-12 son meses; 19-22, trimestres, y 28, el año."""
        if 1 <= self.period_code <= 12:
            return month(self.year, self.period_code)
        if 19 <= self.period_code <= 22:
            return quarter(self.year, self.period_code - 18)
        if self.period_code == 28:
            return year(self.year)
        raise SourceUnavailable(f"periodo del INE desconocido: {self.period_code}")


class _Series(BaseModel):
    code: Annotated[str, Field(alias="COD")]
    data: Annotated[tuple[_Datum, ...], Field(alias="Data", max_length=MAX_OBSERVATIONS)]


class INEAdapter:
    def __init__(
        self,
        http: OfficialHttpClient,
        clock: Clock,
        indicators: Mapping[str, Indicator],
        locations: Mapping[str, IneLocation],
    ) -> None:
        self._http = http
        self._clock = clock
        self._indicators = indicators
        self._locations = locations

    def _series(self, code: str, url: str) -> dict[Period, Decimal]:
        try:
            series = _Series.model_validate_json(self._http.get(url))
        except ValidationError as error:
            raise SourceUnavailable("el INE responde con un formato inesperado") from error
        if series.code != code:
            raise SourceUnavailable("el INE responde con otra serie")
        return {
            datum.period(): datum.value
            for datum in series.data
            if datum.value is not None and not datum.secret
        }

    def get_data(self, indicator_id: str, period: Period, territory: str) -> OfficialData | None:
        location = self._locations[indicator_id]
        indicator = self._indicators[indicator_id]
        codes = location.series.get(territory)
        if codes is None:
            return None
        urls = tuple(
            SERIES_URL.format(code=code, start=period.start, end=period.end) for code in codes
        )
        parts = [self._series(code, url) for code, url in zip(codes, urls, strict=True)]
        # Solo se suman los periodos que publican todas las series
        common = set.intersection(*(set(part) for part in parts))
        if not common:
            return None
        return OfficialData(
            indicator_id=indicator_id,
            territory=territory,
            unit=indicator.unit,
            observations=tuple(
                Observation(
                    period=slot,
                    value=sum((part[slot] for part in parts), Decimal(0)) * location.multiplier,
                )
                for slot in sorted(common, key=lambda slot: slot.start)
            ),
            evidence=Evidence(
                evidence_id=f"{indicator_id}-{territory}",
                kind=EvidenceKind.OFFICIAL_DATA,
                source=f"INE, {indicator.operation}. {indicator.name}",
                url=PAGE_URL.format(table=location.table),
                retrieved_at=self._clock.now(),
            ),
            request_urls=urls,
        )
