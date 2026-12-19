import asyncio

from starlette.testclient import TestClient

from fact_checker.mcp_server.server import create_app, server


def test_health():
    assert TestClient(create_app()).get("/health").status_code == 200


def test_there_are_no_tools_until_they_are_reviewed():
    # El hito 5 define el catálogo cerrado, siempre de solo lectura
    assert asyncio.run(server.list_tools()) == []
