"""El índice de evidencias en OpenSearch: cómo se construye y cómo se busca en él."""

import hashlib
import json
from collections.abc import Iterable, Iterator, Mapping, Sequence
from datetime import date, datetime
from enum import StrEnum
from itertools import batched
from typing import Any, Protocol

import httpx

from fact_checker.application.ports import SourceUnavailable
from fact_checker.domain.chunking import Chunk
from fact_checker.domain.claim import Period
from fact_checker.domain.document import DocumentType, Suspicion
from fact_checker.domain.evidence import Evidence, EvidenceKind, Passage

URL = "https://opensearch:9200"
ALIAS = "evidence"
RESULTS = 5
# Cuántos candidatos aporta cada búsqueda antes de combinarlas
CANDIDATES = 50
MAX_QUERY_CHARACTERS = 500
BATCH = 100
TIMEOUT_SECONDS = 10.0


class SearchMode(StrEnum):
    """Las cuatro configuraciones que compara el hito 4. Se usa la última (ADR-005)."""

    KEYWORDS = "keywords"
    VECTORS = "vectors"
    RRF = "rrf"
    NORMALIZATION = "normalization"


class Embedder(Protocol):
    # Cambia con el modelo, porque sus vectores no se pueden mezclar con los de otro
    name: str
    dimension: int

    def embed_query(self, text: str) -> list[float]: ...

    def embed_passages(self, texts: Sequence[str]) -> list[list[float]]: ...


class OpenSearchClient:
    def __init__(
        self,
        user: str,
        password: str,
        url: str = URL,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._client = httpx.Client(
            base_url=url,
            auth=(user, password),
            timeout=TIMEOUT_SECONDS,
            transport=transport,
            # Certificado autofirmado, en una red interna sin salida
            verify=False,  # noqa: S501
        )

    def send(self, method: str, path: str, body: Any = None) -> dict[str, Any] | None:
        """La respuesta, o None si no existe lo que se pide."""
        content = None
        if body is not None:
            is_bulk = isinstance(body, str)
            content = (body if is_bulk else json.dumps(body)).encode()
        try:
            response = self._client.request(
                method, path, content=content, headers={"content-type": "application/json"}
            )
            if response.status_code == httpx.codes.NOT_FOUND:
                return None
            if response.is_error:
                # El detalle puede incluir la consulta o la estructura del índice
                raise SourceUnavailable(f"el índice responde {response.status_code}")
            answer = response.json()
        except (httpx.TransportError, ValueError) as error:
            raise SourceUnavailable("el índice no responde") from error
        if not isinstance(answer, dict):
            raise SourceUnavailable("el índice responde algo inesperado")
        return answer


def index_definition(dimension: int) -> dict[str, Any]:
    keyword = {"type": "keyword"}
    stored = {"type": "keyword", "index": False, "doc_values": False}
    text = {
        "type": "text",
        "analyzer": "spanish_stems",
        # Sin raíces: siglas, nombres y cifras
        "fields": {"exact": {"type": "text", "analyzer": "exact_words"}},
    }
    return {
        "settings": {
            "index": {"knn": True, "number_of_shards": 1, "number_of_replicas": 0},
            "analysis": {
                "filter": {
                    "spanish_stop": {"type": "stop", "stopwords": "_spanish_"},
                    "spanish_stemmer": {"type": "stemmer", "language": "light_spanish"},
                },
                "analyzer": {
                    "spanish_stems": {
                        "tokenizer": "standard",
                        "filter": ["lowercase", "spanish_stop", "spanish_stemmer", "asciifolding"],
                    },
                    "exact_words": {
                        "tokenizer": "standard",
                        "filter": ["lowercase", "asciifolding"],
                    },
                },
            },
        },
        "mappings": {
            "dynamic": "strict",
            "properties": {
                "title": text,
                "section": text,
                "text": text,
                "vector": {
                    "type": "knn_vector",
                    "dimension": dimension,
                    "space_type": "innerproduct",
                    "method": {"name": "hnsw", "engine": "lucene"},
                },
                "before": stored,
                "after": stored,
                "source": keyword,
                "type": keyword,
                "reliability": keyword,
                "language": keyword,
                "license": keyword,
                "url": keyword,
                "content_hash": keyword,
                "suspicions": keyword,
                "period_start": {"type": "date", "format": "strict_date"},
                "period_end": {"type": "date", "format": "strict_date"},
                "published_at": {"type": "date", "format": "strict_date"},
                "retrieved_at": {"type": "date"},
            },
        },
    }


def _record(chunk: Chunk) -> dict[str, Any]:
    document = chunk.document
    return {
        "title": document.title,
        "section": chunk.section,
        "text": chunk.text,
        "before": chunk.before,
        "after": chunk.after,
        "source": document.source,
        "type": document.type,
        "reliability": document.type.reliability,
        "language": document.language,
        "license": document.license,
        "url": document.url,
        "content_hash": chunk.fingerprint,
        "suspicions": document.suspicions,
        "period_start": document.reference_period.start.isoformat(),
        "period_end": document.reference_period.end.isoformat(),
        "published_at": document.published_at and document.published_at.isoformat(),
        "retrieved_at": document.retrieved_at.isoformat(),
    }


def _passage(identifier: str, record: Mapping[str, Any]) -> Passage:
    published_at = record["published_at"]
    return Passage(
        evidence=Evidence(
            evidence_id=identifier,
            kind=EvidenceKind.TEXT_FRAGMENT,
            source=record["source"],
            url=record["url"],
            retrieved_at=datetime.fromisoformat(record["retrieved_at"]),
            fingerprint=record["content_hash"],
        ),
        type=DocumentType(record["type"]),
        title=record["title"],
        section=record["section"],
        text=record["text"],
        before=record["before"],
        after=record["after"],
        language=record["language"],
        license=record["license"],
        reference_period=Period(
            date.fromisoformat(record["period_start"]), date.fromisoformat(record["period_end"])
        ),
        published_at=date.fromisoformat(published_at) if published_at else None,
        suspicions=tuple(Suspicion(s) for s in record["suspicions"]),
    )


def search_body(
    query: str,
    vector: list[float],
    period: Period,
    type: DocumentType | None = None,
    mode: SearchMode = SearchMode.NORMALIZATION,
) -> dict[str, Any]:
    # Por el periodo del que habla el texto, no por la fecha en que se publicó
    conditions: list[dict[str, Any]] = [
        {"range": {"period_start": {"lte": period.end.isoformat()}}},
        {"range": {"period_end": {"gte": period.start.isoformat()}}},
    ]
    if type is not None:
        conditions.append({"term": {"type": type.value}})
    allowed = {"bool": {"filter": conditions}}
    # El texto va siempre como valor. «multi_match» no interpreta operadores
    words = {
        "multi_match": {
            "query": query[:MAX_QUERY_CHARACTERS],
            "type": "most_fields",
            "fields": ["text", "text.exact", "title", "title.exact", "section"],
        }
    }
    meaning: dict[str, Any] = {"vector": {"vector": vector, "k": CANDIDATES}}

    body: dict[str, Any] = {"size": RESULTS, "_source": {"excludes": ["vector"]}}
    if mode is SearchMode.KEYWORDS:
        return body | {"query": {"bool": {"must": [words], "filter": allowed}}}
    if mode is SearchMode.VECTORS:
        meaning["vector"]["filter"] = allowed
        return body | {"query": {"knn": meaning}}
    if mode is SearchMode.RRF:
        fusion: dict[str, Any] = {"score-ranker-processor": {"combination": {"technique": "rrf"}}}
    else:
        fusion = {
            "normalization-processor": {
                "normalization": {"technique": "min_max"},
                "combination": {"technique": "arithmetic_mean"},
            }
        }
    return body | {
        "query": {
            "hybrid": {
                "queries": [words, {"knn": meaning}],
                "filter": allowed,
                "pagination_depth": CANDIDATES,
            }
        },
        "search_pipeline": {"phase_results_processors": [fusion]},
    }


class OpenSearchEvidenceSearcher:
    def __init__(
        self,
        client: OpenSearchClient,
        embedder: Embedder,
        alias: str = ALIAS,
        mode: SearchMode = SearchMode.NORMALIZATION,
    ) -> None:
        self._client = client
        self._embedder = embedder
        self._path = f"/{alias}/_search"
        self._mode = mode

    def search(
        self, query: str, period: Period, type: DocumentType | None = None
    ) -> tuple[Passage, ...]:
        vector = self._embedder.embed_query(query[:MAX_QUERY_CHARACTERS])
        body = search_body(query, vector, period, type, self._mode)
        answer = self._client.send("POST", self._path, body)
        if answer is None:
            raise SourceUnavailable("el corpus no está indexado")
        return tuple(_passage(hit["_id"], hit["_source"]) for hit in answer["hits"]["hits"])


class EvidenceIndexer:
    def __init__(self, client: OpenSearchClient, embedder: Embedder, alias: str = ALIAS) -> None:
        self._client = client
        self._embedder = embedder
        self._alias = alias

    def rebuild(self, chunks: Iterable[Chunk]) -> bool:
        """Crea un índice nuevo y lo pone en servicio al final. False si no hay cambios."""
        records = {chunk.id: _record(chunk) for chunk in chunks}
        definition = index_definition(self._embedder.dimension)
        content = json.dumps([self._embedder.name, definition, records], sort_keys=True)
        name = f"{self._alias}-{hashlib.sha256(content.encode()).hexdigest()[:16]}"

        current = self._client.send("GET", f"/{self._alias}-*/_alias/{self._alias}") or {}
        if name in current:
            return False
        # Los restos de una carga que se cortó
        self._client.send("DELETE", f"/{name}")
        self._client.send("PUT", f"/{name}", definition)
        for batch in batched(records.items(), BATCH, strict=False):
            self._load(name, dict(batch))
        self._client.send("POST", f"/{name}/_refresh")
        count = self._client.send("GET", f"/{name}/_count")
        if count is None or count["count"] != len(records):
            raise SourceUnavailable("la carga está incompleta y no se pone en servicio")
        # Todo a la vez: quien busca no ve nunca un índice vacío
        actions = [{"add": {"index": name, "alias": self._alias}}]
        actions += [{"remove_index": {"index": old}} for old in current]
        self._client.send("POST", "/_aliases", {"actions": actions})
        return True

    def _load(self, name: str, records: Mapping[str, dict[str, Any]]) -> None:
        texts = [f"{r['title']}\n{r['section']}\n{r['text']}" for r in records.values()]
        vectors = self._embedder.embed_passages(texts)

        def lines() -> Iterator[str]:
            for (identifier, record), vector in zip(records.items(), vectors, strict=True):
                yield json.dumps({"index": {"_index": name, "_id": identifier}})
                yield json.dumps(record | {"vector": vector})

        answer = self._client.send("POST", "/_bulk", "\n".join(lines()) + "\n")
        if answer is None or answer["errors"]:
            raise SourceUnavailable("el índice ha rechazado algún fragmento")
