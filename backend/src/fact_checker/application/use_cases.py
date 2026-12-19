from dataclasses import dataclass
from uuid import UUID, uuid4

from fact_checker.application.ports import FactCheck, FactChecker, ReportRepository


@dataclass(frozen=True)
class StartFactCheck:
    fact_checker: FactChecker
    repository: ReportRepository

    def execute(self, text: str) -> FactCheck:
        fact_check = FactCheck(id=uuid4(), reports=self.fact_checker.check(text))
        self.repository.save(fact_check)
        return fact_check


@dataclass(frozen=True)
class GetFactCheck:
    repository: ReportRepository

    def execute(self, fact_check_id: UUID) -> FactCheck | None:
        return self.repository.get(fact_check_id)
