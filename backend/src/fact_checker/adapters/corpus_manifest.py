"""La lista cerrada de páginas que pueden entrar en el corpus."""

from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum
from importlib.resources import files
from typing import Annotated, Any, Literal

import httpx
import yaml
from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from fact_checker.domain.claim import Period
from fact_checker.domain.document import STILL_VALID, DocumentType
from fact_checker.domain.periods import Frequency, slots_within

CORPUS_HOSTS = frozenset({"www.ine.es", "ec.europa.eu"})
PRESS_URL = "https://www.ine.es/dyngs/Prensa/{file}.htm"

Text = Annotated[str, StringConstraints(min_length=1, max_length=300, strip_whitespace=True)]
Identifier = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9-]{1,80}$")]


class PageFormat(StrEnum):
    INE_PRESS = "ine_press"
    INE_REPORT = "ine_report"
    INE_FAQ = "ine_faq"
    EUROSTAT_METADATA = "eurostat_metadata"
    EUROSTAT_GLOSSARY = "eurostat_glossary"

    @property
    def is_eurostat(self) -> bool:
        return self in (PageFormat.EUROSTAT_METADATA, PageFormat.EUROSTAT_GLOSSARY)


@dataclass(frozen=True, kw_only=True)
class ApprovedPage:
    id: str
    source: str
    type: DocumentType
    format: PageFormat
    title: str
    url: str
    license: str
    language: str
    reference_period: Period
    # Solo si no hay otro documento que explique el método
    keep_method_note: bool = False


def _official(url: str) -> str:
    parsed = httpx.URL(url)
    if parsed.scheme != "https" or parsed.host not in CORPUS_HOSTS or parsed.userinfo:
        raise ValueError("la dirección no es de una fuente aprobada")
    return url


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    # Las dos fuentes publican sus textos con esta licencia
    license: Literal["CC BY 4.0"] = "CC BY 4.0"


class _PressSeries(_Strict):
    operation: Identifier
    title: Text
    file: Annotated[str, StringConstraints(pattern=r"^[A-Z]+[A-Z{}_a-z]+$")]
    frequency: Frequency
    first: date
    last: date
    # La población es la del día siguiente al trimestre
    includes_next_day: bool = False
    keep_method_note: bool = False

    def pages(self) -> Iterator[ApprovedPage]:
        months = self.frequency.months
        whole = Period(self.first, self.last + timedelta(days=31 * months))
        for slot in slots_within(whole, self.frequency):
            if slot.start > self.last:
                break
            year = slot.start.year
            number = (slot.start.month - 1) // months + 1
            label = {
                Frequency.MONTHLY: f"{year}-{number:02}",
                Frequency.QUARTERLY: f"{number}t{year}",
                Frequency.YEARLY: f"{year}",
            }[self.frequency]
            file = self.file.format(
                month=f"{number:02}", quarter=number, year=year % 100, full_year=year
            )
            extra = timedelta(days=1 if self.includes_next_day else 0)
            yield ApprovedPage(
                id=f"ine-{self.operation}-{label}",
                source="INE",
                type=DocumentType.PRESS_RELEASE,
                format=PageFormat.INE_PRESS,
                title=self.title,
                url=PRESS_URL.format(file=file),
                license=self.license,
                language="es",
                reference_period=Period(slot.start, slot.end + extra),
                keep_method_note=self.keep_method_note,
            )


class _Methodology(_Strict):
    id: Identifier
    title: Text
    format: PageFormat
    url: Annotated[str, AfterValidator(_official)]
    # Desde cuándo valen las definiciones
    valid_from: date

    def page(self) -> ApprovedPage:
        return ApprovedPage(
            id=self.id,
            source="Eurostat" if self.format.is_eurostat else "INE",
            type=DocumentType.METHODOLOGY,
            format=self.format,
            title=self.title,
            url=self.url,
            license=self.license,
            language="en" if self.format.is_eurostat else "es",
            reference_period=Period(self.valid_from, STILL_VALID),
        )


class _Manifest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    press_releases: Annotated[tuple[_PressSeries, ...], Field(min_length=1)]
    methodology: Annotated[tuple[_Methodology, ...], Field(min_length=1)]


def parse_manifest(content: dict[str, Any]) -> tuple[ApprovedPage, ...]:
    manifest = _Manifest.model_validate(content)
    pages = [page for series in manifest.press_releases for page in series.pages()]
    pages += [entry.page() for entry in manifest.methodology]
    if repeated := [name for name, n in Counter(p.id for p in pages).items() if n > 1]:
        raise ValueError(f"hay identificadores repetidos: {', '.join(repeated)}")
    return tuple(pages)


def load_manifest() -> tuple[ApprovedPage, ...]:
    content = files("fact_checker.adapters").joinpath("corpus_sources.yaml").read_text("utf-8")
    return parse_manifest(yaml.safe_load(content))
