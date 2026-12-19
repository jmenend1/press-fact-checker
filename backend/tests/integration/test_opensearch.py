import os

import httpx
import pytest

pytestmark = pytest.mark.integration


def get_cluster(auth: tuple[str, str] | None) -> httpx.Response:
    # Certificado autofirmado de la red interna
    return httpx.get("https://opensearch:9200/", auth=auth, verify=False)  # noqa: S501


def test_rejects_requests_without_credentials():
    assert get_cluster(auth=None).status_code == 401


def test_accepts_the_configured_user():
    auth = ("admin", os.environ["OPENSEARCH_PASSWORD"])
    assert get_cluster(auth).json()["version"]["number"].startswith("3.")
