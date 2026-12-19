from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from fact_checker.adapters.fixed_fact_checker import FixedFactChecker
from fact_checker.adapters.memory import InMemoryReportRepository
from fact_checker.adapters.system_clock import SystemClock
from fact_checker.api.app import MAX_TEXT_LENGTH, create_app


def client(database_is_ready: bool = True) -> TestClient:
    return TestClient(
        create_app(
            fact_checker=FixedFactChecker(SystemClock()),
            repository=InMemoryReportRepository(),
            database_is_ready=lambda: database_is_ready,
        )
    )


def test_health_does_not_depend_on_the_database():
    assert client(database_is_ready=False).get("/health").status_code == 200


def test_ready_when_the_database_answers():
    assert client().get("/ready").status_code == 200


def test_not_ready_when_the_database_does_not_answer():
    assert client(database_is_ready=False).get("/ready").status_code == 503


def test_report_travels_from_the_request_to_the_response():
    api = client()

    created = api.post("/api/fact-checks", json={"text": "El paro juvenil bajó un 10 % en 2024"})
    assert created.status_code == 201

    (report,) = api.get(f"/api/fact-checks/{created.json()['id']}").json()["reports"]
    assert report["claim"]["claimed_value"] == "-10"
    assert report["proposal"]["verdict"] == "MOSTLY_TRUE"
    assert report["decision"] is None


def test_unknown_fact_check_returns_404():
    assert client().get(f"/api/fact-checks/{uuid4()}").status_code == 404


@pytest.mark.parametrize("text", ["", "   ", "a" * (MAX_TEXT_LENGTH + 1)])
def test_empty_or_too_long_text_is_rejected(text):
    assert client().post("/api/fact-checks", json={"text": text}).status_code == 422
