from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Protocol
from uuid import UUID

from fact_checker.domain.claim import Period
from fact_checker.domain.document import DocumentType
from fact_checker.domain.evidence import Evidence, Passage
from fact_checker.domain.indicator import Indicator
from fact_checker.domain.report import Report


@dataclass(frozen=True, kw_only=True)
class FactCheck:
    id: UUID
    reports: tuple[Report, ...]


@dataclass(frozen=True, kw_only=True)
class Observation:
    period: Period
    value: Decimal


@dataclass(frozen=True, kw_only=True)
class OfficialData:
    """Lo mismo venga de donde venga: el resto del sistema no distingue el organismo."""

    indicator_id: str
    territory: str
    unit: str
    observations: tuple[Observation, ...]
    evidence: Evidence
    # Las consultas exactas. «evidence.url» es la página que puede abrir el periodista
    request_urls: tuple[str, ...]


class SourceUnavailable(Exception):
    """El organismo no responde, o responde algo que no se puede usar."""


class OfficialDataSource(Protocol):
    def get_data(self, indicator_id: str, period: Period, territory: str) -> OfficialData | None:
        """Todos los datos del periodo, o None si el organismo no publica ninguno."""
        ...


class UnknownIndicator(LookupError):
    pass


class IndicatorCatalog(Protocol):
    def get(self, indicator_id: str) -> Indicator: ...


class EvidenceSearcher(Protocol):
    def search(
        self, query: str, period: Period, type: DocumentType | None = None
    ) -> tuple[Passage, ...]:
        """Los fragmentos que hablan del periodo, del más al menos relevante."""
        ...


class ReportRepository(Protocol):
    def save(self, fact_check: FactCheck) -> None: ...

    def get(self, fact_check_id: UUID) -> FactCheck | None: ...


class FactChecker(Protocol):
    def check(self, text: str) -> tuple[Report, ...]: ...


class Clock(Protocol):
    def now(self) -> datetime: ...
