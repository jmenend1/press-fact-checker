"""Respuestas reales del INE y Eurostat, servidas desde ficheros y sin conexión."""

from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import httpx

from fact_checker.adapters.official_http import OfficialHttpClient, build_client

FIXTURES = Path(__file__).parent / "fixtures"
NOW = datetime(2026, 12, 19, 12, tzinfo=UTC)


class FixedClock:
    def now(self) -> datetime:
        return NOW


def fixture(name: str) -> bytes:
    return (FIXTURES / name).read_bytes()


def http_client(handler: Callable[[httpx.Request], httpx.Response]) -> OfficialHttpClient:
    return OfficialHttpClient(
        client=build_client(httpx.MockTransport(handler)), sleep=lambda _: None
    )


def serving(content: bytes) -> OfficialHttpClient:
    return http_client(lambda _: httpx.Response(200, content=content))


def ine_fixtures(request: httpx.Request) -> httpx.Response:
    code = request.url.path.rsplit("/", 1)[-1]
    path = FIXTURES / f"ine_{code}.json"
    return httpx.Response(200, content=path.read_bytes()) if path.exists() else httpx.Response(404)
