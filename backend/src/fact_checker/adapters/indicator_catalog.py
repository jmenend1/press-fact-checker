from collections.abc import Mapping
from importlib.resources import files
from typing import Annotated, Literal, Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, TypeAdapter, model_validator

from fact_checker.application.ports import UnknownIndicator
from fact_checker.domain.claim import Magnitude
from fact_checker.domain.indicator import Aggregation, Indicator, Topic
from fact_checker.domain.periods import Frequency

Text = Annotated[str, StringConstraints(min_length=1, max_length=300, strip_whitespace=True)]
Identifier = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{2,60}$")]
Territory = Annotated[str, StringConstraints(pattern=r"^(ES|EU|ES-[A-Z]{2})$")]
# Estos valores acaban en una URL: ni barras, ni signos de consulta
IneCode = Annotated[str, StringConstraints(pattern=r"^[A-Z]{2,6}\d{1,8}$")]
EurostatCode = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{1,30}$")]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class IneLocation(_Strict):
    source: Literal["INE"]
    table: Annotated[int, Field(gt=0)]
    # Si hay varias series, se suman
    series: Annotated[
        dict[Territory, Annotated[tuple[IneCode, ...], Field(min_length=1)]], Field(min_length=1)
    ]
    # La EPA publica en miles de personas
    multiplier: Annotated[int, Field(gt=0)] = 1

    @property
    def covered(self) -> frozenset[str]:
        return frozenset(self.series)


class EurostatLocation(_Strict):
    source: Literal["Eurostat"]
    dataset: EurostatCode
    filters: dict[EurostatCode, EurostatCode]
    territories: Annotated[dict[Territory, EurostatCode], Field(min_length=1)]

    @property
    def covered(self) -> frozenset[str]:
        return frozenset(self.territories)


class _Entry(_Strict):
    id: Identifier
    name: Text
    topic: Topic
    synonyms: Annotated[tuple[Text, ...], Field(min_length=1)]
    operation: Text
    magnitude: Magnitude
    unit: Text
    frequency: Frequency
    aggregation: Aggregation = Aggregation.MEAN
    population: Text | None = None
    location: Annotated[IneLocation | EurostatLocation, Field(discriminator="source")]
    alternative_readings: tuple[Identifier, ...] = ()
    warnings: tuple[Text, ...] = ()

    @model_validator(mode="after")
    def _check_magnitude(self) -> Self:
        if self.magnitude in (Magnitude.POINT_DIFFERENCE, Magnitude.RATIO):
            raise ValueError("una serie publica valores, tasas o variaciones")
        if self.aggregation is Aggregation.SUM and self.magnitude is not Magnitude.ABSOLUTE_VALUE:
            raise ValueError("los porcentajes no se suman")
        return self

    def to_indicator(self) -> Indicator:
        location = self.location
        return Indicator(
            **self.model_dump(exclude={"location"}),
            source=location.source,
            territories=location.covered,
            summed=isinstance(location, IneLocation)
            and any(len(codes) > 1 for codes in location.series.values()),
        )


_entries = TypeAdapter(Annotated[tuple[_Entry, ...], Field(min_length=1)])


class YamlIndicatorCatalog:
    def __init__(self, content: str) -> None:
        # safe_load no ejecuta nada de lo que haya en el fichero
        entries = _entries.validate_python(yaml.safe_load(content))
        self._indicators = {entry.id: entry.to_indicator() for entry in entries}
        self._locations = {entry.id: entry.location for entry in entries}
        if len(self._indicators) != len(entries):
            raise ValueError("hay indicadores repetidos en el catálogo")
        for entry in entries:
            unknown = set(entry.alternative_readings) - self._indicators.keys()
            if unknown or entry.id in entry.alternative_readings:
                raise ValueError(f"lecturas alternativas no válidas en {entry.id}")

    @classmethod
    def default(cls) -> Self:
        resource = files("fact_checker.adapters").joinpath("indicators.yaml")
        return cls(resource.read_text("utf-8"))

    def all(self) -> tuple[Indicator, ...]:
        return tuple(self._indicators.values())

    def get(self, indicator_id: str) -> Indicator:
        try:
            return self._indicators[indicator_id]
        except KeyError:
            raise UnknownIndicator("el indicador no está en el catálogo") from None

    def locations(self) -> Mapping[str, IneLocation | EurostatLocation]:
        return self._locations
