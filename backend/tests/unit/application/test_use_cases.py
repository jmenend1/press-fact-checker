from datetime import UTC, datetime
from uuid import uuid4

from fact_checker.adapters.fixed_fact_checker import FixedFactChecker
from fact_checker.adapters.memory import InMemoryReportRepository
from fact_checker.application.use_cases import GetFactCheck, StartFactCheck
from fact_checker.domain.verdict import Verdict

NOW = datetime(2026, 12, 19, 12, tzinfo=UTC)


class FixedClock:
    def now(self) -> datetime:
        return NOW


def test_started_fact_check_can_be_read_back():
    repository = InMemoryReportRepository()
    start = StartFactCheck(FixedFactChecker(FixedClock()), repository)

    started = start.execute("El paro juvenil bajó un 10 % en 2024")

    assert GetFactCheck(repository).execute(started.id) == started


def test_unknown_fact_check_is_not_found():
    assert GetFactCheck(InMemoryReportRepository()).execute(uuid4()) is None


def test_fixed_report_is_dated_by_the_clock_and_waits_for_a_decision():
    (report,) = FixedFactChecker(FixedClock()).check("cualquier texto")

    assert report.proposal.verdict is Verdict.MOSTLY_TRUE
    assert [e.retrieved_at for e in report.evidence] == [NOW]
    assert report.decision is None


def test_fixed_report_only_cites_its_own_evidence():
    (report,) = FixedFactChecker(FixedClock()).check("cualquier texto")
    assert set(report.proposal.citations) <= {e.evidence_id for e in report.evidence}
