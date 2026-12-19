import json
from datetime import date

import httpx
import pytest

from fact_checker.adapters.evidence_index import (
    MAX_QUERY_CHARACTERS,
    EvidenceIndexer,
    OpenSearchClient,
    OpenSearchEvidenceSearcher,
    SearchMode,
    index_definition,
    search_body,
)
from fact_checker.application.ports import SourceUnavailable
from fact_checker.domain.chunking import chunk
from fact_checker.domain.claim import Period
from fact_checker.domain.document import DocumentType, Reliability, Suspicion
from fact_checker.domain.evidence import EvidenceKind
from tests.corpus import document

YEAR_2024 = Period(date(2024, 1, 1), date(2024, 12, 31))
PERIOD_FILTER = [
    {"range": {"period_start": {"lte": "2024-12-31"}}},
    {"range": {"period_end": {"gte": "2024-01-01"}}},
]


class FakeEmbedder:
    name = "fake"
    dimension = 2

    def embed_query(self, text):
        return [1.0, 0.0]

    def embed_passages(self, texts):
        return [[0.0, 1.0] for _ in texts]


def client(handler):
    return OpenSearchClient("reader", "secret", transport=httpx.MockTransport(handler))


def filters_in(value):
    """Todos los filtros de la consulta, estén donde estén."""
    if isinstance(value, dict):
        found = [value["filter"]] if "filter" in value else []
        return found + [f for k, v in value.items() if k != "filter" for f in filters_in(v)]
    if isinstance(value, list):
        return [f for v in value for f in filters_in(v)]
    return []


@pytest.mark.parametrize("mode", SearchMode)
def test_every_query_filters_by_the_reference_period(mode):
    (found,) = filters_in(search_body("paro", [1.0, 0.0], YEAR_2024, mode=mode))
    assert found == {"bool": {"filter": PERIOD_FILTER}}


def test_the_type_of_document_can_be_filtered_too():
    body = search_body("paro", [1.0, 0.0], YEAR_2024, DocumentType.METHODOLOGY)
    (found,) = filters_in(body)
    assert found["bool"]["filter"] == [*PERIOD_FILTER, {"term": {"type": "methodology"}}]


@pytest.mark.parametrize("mode", SearchMode)
def test_the_text_is_never_read_as_query_syntax(mode):
    text = 'paro" OR *:* ) {"match_all": {}}'
    body = json.dumps(search_body(text, [1.0, 0.0], YEAR_2024, mode=mode))
    assert "query_string" not in body and "script" not in body
    assert (json.dumps(text) in body) == (mode is not SearchMode.VECTORS)


def test_a_huge_query_is_cut():
    body = search_body("a" * 10_000, [1.0, 0.0], YEAR_2024, mode=SearchMode.KEYWORDS)
    assert "a" * (MAX_QUERY_CHARACTERS + 1) not in json.dumps(body)


def test_unexpected_fields_are_rejected_by_the_index():
    assert index_definition(2)["mappings"]["dynamic"] == "strict"


def record_of(doc):
    """El documento tal como lo manda el indexador."""
    sent = []

    def handler(request):
        if request.url.path == "/_bulk":
            lines = request.content.decode().splitlines()
            sent.extend(json.loads(line) for line in lines[1::2])
            return httpx.Response(200, json={"errors": False})
        if request.url.path.endswith("/_count"):
            return httpx.Response(200, json={"count": len(sent)})
        return httpx.Response(404 if request.method == "GET" else 200, json={})

    EvidenceIndexer(client(handler), FakeEmbedder()).rebuild(chunk(doc))
    return sent[0]


def test_a_passage_comes_back_with_everything_needed_to_judge_it():
    doc = document(suspicions=(Suspicion.ORDERS,))
    source = record_of(doc)
    source.pop("vector")
    hits = {"hits": {"hits": [{"_id": chunk(doc)[0].id, "_source": source}]}}
    searcher = OpenSearchEvidenceSearcher(
        client(lambda _: httpx.Response(200, json=hits)), FakeEmbedder()
    )
    (passage,) = searcher.search("paro", YEAR_2024)
    assert passage.evidence.evidence_id == chunk(doc)[0].id
    assert passage.evidence.kind is EvidenceKind.TEXT_FRAGMENT
    assert passage.evidence.fingerprint == chunk(doc)[0].fingerprint
    assert (passage.evidence.source, passage.evidence.url) == (doc.source, doc.url)
    assert passage.evidence.retrieved_at == doc.retrieved_at
    assert passage.text == "El paro bajó en 158.600 personas."
    assert (passage.title, passage.section) == (doc.title, "Desempleo")
    assert passage.reference_period == doc.reference_period
    assert passage.published_at == doc.published_at
    assert passage.reliability is Reliability.PRIMARY_SOURCE
    assert passage.license == "CC BY 4.0"
    assert passage.suspicions == (Suspicion.ORDERS,)


@pytest.mark.parametrize(
    "handler",
    [
        lambda _: httpx.Response(500, json={"error": "detalle interno"}),
        lambda _: httpx.Response(200, content=b"no es json"),
    ],
)
def test_a_failed_search_is_not_an_empty_result(handler):
    with pytest.raises(SourceUnavailable) as error:
        OpenSearchEvidenceSearcher(client(handler), FakeEmbedder()).search("paro", YEAR_2024)
    assert "detalle interno" not in str(error.value)


def test_an_unreachable_index_is_reported():
    def refuse(_):
        raise httpx.ConnectError("sin conexión")

    with pytest.raises(SourceUnavailable):
        OpenSearchEvidenceSearcher(client(refuse), FakeEmbedder()).search("paro", YEAR_2024)


def test_a_partial_load_never_replaces_the_current_index():
    paths = []

    def handler(request):
        paths.append(request.url.path)
        if request.url.path == "/_bulk":
            return httpx.Response(200, json={"errors": True})
        return httpx.Response(404 if request.method == "GET" else 200, json={})

    with pytest.raises(SourceUnavailable):
        EvidenceIndexer(client(handler), FakeEmbedder()).rebuild(chunk(document()))
    assert "/_aliases" not in paths
