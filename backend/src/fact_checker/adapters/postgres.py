from collections.abc import Mapping
from uuid import UUID

import psycopg
from psycopg.conninfo import make_conninfo
from pydantic import TypeAdapter

from fact_checker.application.ports import FactCheck
from fact_checker.domain.report import Report

CONNECT_TIMEOUT_SECONDS = 3

_reports = TypeAdapter(tuple[Report, ...])


class PostgresReportRepository:
    def __init__(self, connection: Mapping[str, str | int]) -> None:
        self._conninfo = make_conninfo(
            "", connect_timeout=CONNECT_TIMEOUT_SECONDS, **dict(connection)
        )

    def _connect(self) -> psycopg.Connection:
        return psycopg.connect(self._conninfo)

    def is_ready(self) -> bool:
        try:
            with self._connect() as connection:
                connection.execute("SELECT 1")
        except psycopg.OperationalError:
            return False
        return True

    def save(self, fact_check: FactCheck) -> None:
        reports = _reports.dump_json(fact_check.reports).decode()
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO fact_check (id, reports) VALUES (%s, %s)", (fact_check.id, reports)
            )

    def get(self, fact_check_id: UUID) -> FactCheck | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT reports::text FROM fact_check WHERE id = %s", (fact_check_id,)
            ).fetchone()
        if row is None:
            return None
        return FactCheck(id=fact_check_id, reports=_reports.validate_json(row[0]))
