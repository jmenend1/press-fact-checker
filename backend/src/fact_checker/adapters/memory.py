from uuid import UUID

from fact_checker.application.ports import FactCheck


class InMemoryReportRepository:
    def __init__(self) -> None:
        self._fact_checks: dict[UUID, FactCheck] = {}

    def save(self, fact_check: FactCheck) -> None:
        self._fact_checks[fact_check.id] = fact_check

    def get(self, fact_check_id: UUID) -> FactCheck | None:
        return self._fact_checks.get(fact_check_id)
