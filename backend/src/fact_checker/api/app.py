from collections.abc import Callable
from typing import Annotated
from uuid import UUID

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, StringConstraints

from fact_checker.application.ports import FactCheck, FactChecker, ReportRepository
from fact_checker.application.use_cases import GetFactCheck, StartFactCheck

MAX_TEXT_LENGTH = 20_000


class FactCheckRequest(BaseModel):
    text: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_TEXT_LENGTH)
    ]


class FactCheckCreated(BaseModel):
    id: UUID


def create_app(
    *,
    fact_checker: FactChecker,
    repository: ReportRepository,
    database_is_ready: Callable[[], bool],
) -> FastAPI:
    app = FastAPI(title="Fact checker")
    start_fact_check = StartFactCheck(fact_checker, repository)
    get_fact_check = GetFactCheck(repository)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/ready")
    def ready() -> dict[str, str]:
        if not database_is_ready():
            raise HTTPException(503, "La base de datos no responde")
        return {"status": "ready"}

    @app.post("/api/fact-checks", status_code=201)
    def start(request: FactCheckRequest) -> FactCheckCreated:
        return FactCheckCreated(id=start_fact_check.execute(request.text).id)

    @app.get("/api/fact-checks/{fact_check_id}")
    def get(fact_check_id: UUID) -> FactCheck:
        fact_check = get_fact_check.execute(fact_check_id)
        if fact_check is None:
            raise HTTPException(404, "La verificación no existe")
        return fact_check

    return app
