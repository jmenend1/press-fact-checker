from fastapi import FastAPI

from fact_checker.adapters.fixed_fact_checker import FixedFactChecker
from fact_checker.adapters.postgres import PostgresReportRepository
from fact_checker.adapters.system_clock import SystemClock
from fact_checker.api.app import create_app
from fact_checker.api.settings import load_settings


def build_app() -> FastAPI:
    repository = PostgresReportRepository(load_settings().postgres_connection)
    return create_app(
        fact_checker=FixedFactChecker(SystemClock()),
        repository=repository,
        database_is_ready=repository.is_ready,
    )
