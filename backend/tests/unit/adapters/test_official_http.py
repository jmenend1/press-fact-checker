import httpx
import pytest

from fact_checker.adapters.official_http import (
    MAX_ATTEMPTS,
    MAX_RESPONSE_BYTES,
    OfficialHttpClient,
    build_client,
)
from fact_checker.application.ports import SourceUnavailable
from tests.official_sources import http_client, serving

URL = "https://servicios.ine.es/datos"


@pytest.mark.parametrize(
    "url",
    [
        "http://servicios.ine.es/datos",
        "https://example.com/datos",
        "https://servicios.ine.es.example.com/datos",
        "https://servicios.ine.es@example.com/datos",
        "https://servicios.ine.es:8443/datos",
        "https://169.254.169.254/latest/meta-data",
        "file:///etc/passwd",
    ],
)
def test_only_the_official_hosts_are_reached(url):
    def unreachable(_):
        pytest.fail("no debe salir ninguna petición")

    with pytest.raises(ValueError):
        http_client(unreachable).get(url)


def test_a_redirect_is_not_followed():
    requests = []

    def redirect(request):
        requests.append(request)
        return httpx.Response(302, headers={"location": "https://example.com"})

    with pytest.raises(SourceUnavailable):
        http_client(redirect).get(URL)
    assert len(requests) == 1


def test_a_temporary_failure_is_retried_with_a_growing_wait():
    answers = iter([httpx.Response(503), httpx.ConnectTimeout("lento"), httpx.Response(200)])
    waits = []

    def unstable(_):
        answer = next(answers)
        if isinstance(answer, Exception):
            raise answer
        return answer

    client = OfficialHttpClient(
        client=build_client(httpx.MockTransport(unstable)),
        sleep=waits.append,
        # El reloj avanza un minuto en cada consulta: no hay que esperar turno
        monotonic=iter(range(0, 600, 60)).__next__,
    )
    assert client.get(URL) == b""
    assert waits == [0.5, 1.0]


def test_gives_up_after_the_last_attempt():
    requests = []

    def down(request):
        requests.append(request)
        return httpx.Response(500)

    with pytest.raises(SourceUnavailable):
        http_client(down).get(URL)
    assert len(requests) == MAX_ATTEMPTS


def test_requests_are_spaced_out():
    waits = []
    client = OfficialHttpClient(
        client=build_client(httpx.MockTransport(lambda _: httpx.Response(200))),
        sleep=waits.append,
        monotonic=lambda: 100.0,
    )
    for _ in range(3):
        client.get(URL)
    assert waits == pytest.approx([0.2, 0.4])


def test_a_huge_response_is_cut():
    with pytest.raises(SourceUnavailable):
        serving(b"x" * (MAX_RESPONSE_BYTES + 1)).get(URL)


def test_the_allowed_hosts_can_be_narrowed():
    client = OfficialHttpClient(
        client=build_client(httpx.MockTransport(lambda _: httpx.Response(200, content=b"ok"))),
        allowed_hosts=frozenset({"www.ine.es"}),
    )
    assert client.get("https://www.ine.es/epa") == b"ok"
    with pytest.raises(ValueError):
        client.get(URL)


def test_a_download_that_never_ends_is_cut():
    clock = iter(range(0, 10_000, 20))

    def slow(_):
        return httpx.Response(200, content=(b"x" for _ in range(1000)))

    client = OfficialHttpClient(
        client=build_client(httpx.MockTransport(slow)),
        sleep=lambda _: None,
        monotonic=lambda: next(clock),
    )
    with pytest.raises(SourceUnavailable, match="tarda"):
        client.get(URL)
