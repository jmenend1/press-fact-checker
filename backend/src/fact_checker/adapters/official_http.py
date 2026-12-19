"""Descargas de los organismos oficiales, con una lista cerrada de dominios."""

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from threading import Lock

import httpx

from fact_checker.application.ports import SourceUnavailable

ALLOWED_HOSTS = frozenset({"servicios.ine.es", "ec.europa.eu"})
TIMEOUT_SECONDS = 10.0
MAX_RESPONSE_BYTES = 2_000_000
MAX_ATTEMPTS = 3
FIRST_WAIT_SECONDS = 0.5
# Como mucho, cinco peticiones por segundo
MIN_INTERVAL_SECONDS = 0.2
RETRYABLE_STATUS = frozenset({429, 500, 502, 503, 504})


class _Retryable(Exception):
    pass


def build_client(transport: httpx.BaseTransport | None = None) -> httpx.Client:
    # Sin redirecciones: podrían salir de la lista de dominios
    return httpx.Client(timeout=TIMEOUT_SECONDS, follow_redirects=False, transport=transport)


@dataclass
class OfficialHttpClient:
    client: httpx.Client = field(default_factory=build_client)
    sleep: Callable[[float], None] = time.sleep
    monotonic: Callable[[], float] = time.monotonic
    _next_request: float = field(default=0.0, init=False)
    _lock: Lock = field(default_factory=Lock, init=False)

    def get(self, url: str) -> bytes:
        parsed = httpx.URL(url)
        if parsed.scheme != "https" or parsed.host not in ALLOWED_HOSTS or parsed.port:
            raise ValueError("dirección no permitida")
        for attempt in range(MAX_ATTEMPTS):
            if attempt:
                self.sleep(FIRST_WAIT_SECONDS * 2 ** (attempt - 1))
            self._wait_turn()
            try:
                return self._download(parsed)
            except (_Retryable, httpx.TransportError):
                continue
        raise SourceUnavailable(f"{parsed.host} no responde")

    def _wait_turn(self) -> None:
        with self._lock:
            now = self.monotonic()
            wait = self._next_request - now
            self._next_request = max(now, self._next_request) + MIN_INTERVAL_SECONDS
        if wait > 0:
            self.sleep(wait)

    def _download(self, url: httpx.URL) -> bytes:
        with self.client.stream("GET", url) as response:
            if response.status_code in RETRYABLE_STATUS:
                raise _Retryable
            if response.status_code != httpx.codes.OK:
                raise SourceUnavailable(f"{url.host} responde {response.status_code}")
            content = bytearray()
            for chunk in response.iter_bytes():
                content += chunk
                # Se corta durante la descarga: el tamaño anunciado puede ser falso
                if len(content) > MAX_RESPONSE_BYTES:
                    raise SourceUnavailable(f"la respuesta de {url.host} es demasiado grande")
            return bytes(content)
