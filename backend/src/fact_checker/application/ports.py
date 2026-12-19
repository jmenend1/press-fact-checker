from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Protocol
from uuid import UUID

from fact_checker.domain.claim import Period
from fact_checker.domain.evidence import Evidence
from fact_checker.domain.report import Report


@dataclass(frozen=True, kw_only=True)
class FactCheck:
    id: UUID
    reports: tuple[Report, ...]


@dataclass(frozen=True, kw_only=True)
class OfficialData:
    value: Decimal
    unit: str
    evidence: Evidence


class OfficialDataSource(Protocol):
    def get_data(self, indicator_id: str, period: Period, territory: str) -> OfficialData | None:
        """Devuelve None si el organismo no publica ese dato."""
        ...


class EvidenceSearcher(Protocol):
    def search(self, query: str, period: Period) -> tuple[Evidence, ...]: ...


class ReportRepository(Protocol):
    def save(self, fact_check: FactCheck) -> None: ...

    def get(self, fact_check_id: UUID) -> FactCheck | None: ...


class FactChecker(Protocol):
    def check(self, text: str) -> tuple[Report, ...]: ...


class Clock(Protocol):
    def now(self) -> datetime: ...
