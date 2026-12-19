"""Une las fuentes oficiales y guarda una copia fechada de cada consulta."""

import hashlib
import os
import re
from collections.abc import Iterable, Mapping
from dataclasses import replace
from pathlib import Path
from typing import Protocol

from pydantic import TypeAdapter

from fact_checker.adapters.eurostat import EurostatAdapter
from fact_checker.adapters.indicator_catalog import (
    EurostatLocation,
    IneLocation,
    YamlIndicatorCatalog,
)
from fact_checker.adapters.ine import INEAdapter
from fact_checker.adapters.official_http import OfficialHttpClient
from fact_checker.application.ports import (
    Clock,
    Observation,
    OfficialData,
    OfficialDataSource,
    UnknownIndicator,
)
from fact_checker.domain.claim import Period

_official_data = TypeAdapter(OfficialData)
# Basta para citar sin confusiones, y un modelo la copia sin errores
SHORT_FINGERPRINT = 8
_FINGERPRINT = re.compile(r"[0-9a-f]{64}")


class InMemorySource:
    """Datos ya cargados, para los tests y las demostraciones sin conexión."""

    def __init__(self, data: Iterable[OfficialData] = ()) -> None:
        self._data = {(d.indicator_id, d.territory): d for d in data}

    def get_data(self, indicator_id: str, period: Period, territory: str) -> OfficialData | None:
        data = self._data.get((indicator_id, territory))
        if data is None:
            return None

        def is_inside(observation: Observation) -> bool:
            slot = observation.period
            return slot.end >= period.start and slot.start <= period.end

        observations = tuple(o for o in data.observations if is_inside(o))
        return replace(data, observations=observations) if observations else None


class RoutingSource:
    """Pide cada indicador al organismo que dice el catálogo."""

    def __init__(self, sources: Mapping[str, OfficialDataSource]) -> None:
        self._sources = sources

    def get_data(self, indicator_id: str, period: Period, territory: str) -> OfficialData | None:
        source = self._sources.get(indicator_id)
        if source is None:
            raise UnknownIndicator("el indicador no está en el catálogo")
        return source.get_data(indicator_id, period, territory)


class CorruptSnapshot(Exception):
    pass


class SnapshotStore(Protocol):
    def save(self, data: OfficialData) -> str:
        """Devuelve la huella, que sirve para volver a leer la copia."""
        ...

    def load(self, fingerprint: str) -> OfficialData | None: ...


class FileSnapshotStore:
    """Un fichero por consulta, con su huella SHA-256 como nombre. Nunca se sobrescribe."""

    def __init__(self, directory: Path) -> None:
        self._directory = directory

    def _path(self, fingerprint: str) -> Path:
        # La huella acaba en una ruta: no puede llevar barras ni puntos
        if not _FINGERPRINT.fullmatch(fingerprint):
            raise ValueError("huella no válida")
        return self._directory / f"{fingerprint}.json"

    def save(self, data: OfficialData) -> str:
        content = _official_data.dump_json(data, indent=2)
        fingerprint = hashlib.sha256(content).hexdigest()
        path = self._path(fingerprint)
        self._directory.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            # Se escribe aparte y se renombra: un corte no deja una copia a medias
            temporary = path.with_suffix(f".{os.getpid()}.tmp")
            temporary.write_bytes(content)
            temporary.replace(path)
        return fingerprint

    def load(self, fingerprint: str) -> OfficialData | None:
        try:
            content = self._path(fingerprint).read_bytes()
        except FileNotFoundError:
            return None
        if hashlib.sha256(content).hexdigest() != fingerprint:
            raise CorruptSnapshot("la copia no coincide con su huella")
        return _official_data.validate_json(content)


class SnapshotSource:
    """Envuelve otra fuente y añade a la evidencia la huella de su copia."""

    def __init__(self, source: OfficialDataSource, store: SnapshotStore) -> None:
        self._source = source
        self._store = store

    def get_data(self, indicator_id: str, period: Period, territory: str) -> OfficialData | None:
        data = self._source.get_data(indicator_id, period, territory)
        if data is None:
            return None
        fingerprint = self._store.save(data)
        evidence = replace(
            data.evidence,
            evidence_id=f"{data.evidence.evidence_id}-{fingerprint[:SHORT_FINGERPRINT]}",
            fingerprint=fingerprint,
        )
        return replace(data, evidence=evidence)


def build_official_source(
    catalog: YamlIndicatorCatalog, http: OfficialHttpClient, clock: Clock, store: SnapshotStore
) -> SnapshotSource:
    indicators = {indicator.id: indicator for indicator in catalog.all()}
    ine: dict[str, IneLocation] = {}
    eurostat: dict[str, EurostatLocation] = {}
    for indicator_id, location in catalog.locations().items():
        if isinstance(location, IneLocation):
            ine[indicator_id] = location
        else:
            eurostat[indicator_id] = location
    sources: dict[str, OfficialDataSource] = {
        **dict.fromkeys(ine, INEAdapter(http, clock, indicators, ine)),
        **dict.fromkeys(eurostat, EurostatAdapter(http, clock, indicators, eurostat)),
    }
    return SnapshotSource(RoutingSource(sources), store)
