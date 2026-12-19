"""Lo que debe cumplir cualquier ReportRepository, en memoria o en PostgreSQL."""

from uuid import uuid4

import pytest

from fact_checker.adapters.fixed_fact_checker import FixedFactChecker
from fact_checker.adapters.memory import InMemoryReportRepository
from fact_checker.adapters.postgres import PostgresReportRepository
from fact_checker.adapters.system_clock import SystemClock
from fact_checker.api.settings import load_settings
from fact_checker.application.ports import FactCheck


def postgres_repository() -> PostgresReportRepository:
    return PostgresReportRepository(load_settings().postgres_connection)


@pytest.fixture(
    params=[
        pytest.param(InMemoryReportRepository, id="memory"),
        pytest.param(postgres_repository, id="postgres", marks=pytest.mark.integration),
    ]
)
def repository(request):
    return request.param()


def test_returns_exactly_what_was_saved(repository):
    fact_check = FactCheck(id=uuid4(), reports=FixedFactChecker(SystemClock()).check("texto"))
    repository.save(fact_check)
    assert repository.get(fact_check.id) == fact_check


def test_returns_nothing_for_an_unknown_id(repository):
    assert repository.get(uuid4()) is None
