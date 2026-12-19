import os
from datetime import date
from pathlib import Path

import pytest
import yaml

from fact_checker.adapters.embeddings import OnnxEmbedder
from fact_checker.adapters.evidence_index import (
    EvidenceIndexer,
    OpenSearchClient,
    OpenSearchEvidenceSearcher,
    SearchMode,
)
from fact_checker.application.ports import SourceUnavailable
from fact_checker.domain.chunking import chunk
from fact_checker.domain.claim import Period
from fact_checker.domain.document import DocumentType, Section
from fact_checker.indexer.access import READER, WRITER, create_users
from tests.corpus import document, paragraph

pytestmark = pytest.mark.integration

ALIAS = "evidence-test"
FIXTURE = Path(__file__).parents[1] / "fixtures/corpus.yaml"


def period(text):
    start, end = text.split("/")
    return Period(date.fromisoformat(start), date.fromisoformat(end))


YEAR_2024 = period("2024-01-01/2024-12-31")


def load_documents():
    return [
        document(
            id=name,
            type=DocumentType(type_),
            title=name,
            reference_period=period(reference),
            published_at=published,
            sections=(Section(section, (paragraph(text),)),),
        )
        for name, type_, reference, published, section, text in yaml.safe_load(FIXTURE.read_text())
    ]


def connect(user, variable):
    return OpenSearchClient(user, os.environ[variable])


@pytest.fixture(scope="module")
def embedder():
    return OnnxEmbedder("multilingual-e5-small", Path("/models/embedder"))


@pytest.fixture(scope="module")
def writer():
    create_users(
        connect("admin", "OPENSEARCH_PASSWORD"),
        reader_password=os.environ["CORPUS_READER_PASSWORD"],
        writer_password=os.environ["CORPUS_WRITER_PASSWORD"],
    )
    return connect(WRITER, "CORPUS_WRITER_PASSWORD")


@pytest.fixture(scope="module")
def chunks():
    return [c for doc in load_documents() for c in chunk(doc)]


@pytest.fixture(scope="module")
def indexer(writer, embedder, chunks):
    indexer = EvidenceIndexer(writer, embedder, ALIAS)
    indexer.rebuild(chunks)
    yield indexer
    for name in writer.send("GET", f"/{ALIAS}-*/_alias/{ALIAS}"):
        writer.send("DELETE", f"/{name}")


@pytest.fixture(scope="module")
def reader(indexer):
    return connect(READER, "CORPUS_READER_PASSWORD")


@pytest.fixture(scope="module")
def search(reader, embedder):
    searcher = OpenSearchEvidenceSearcher(reader, embedder, ALIAS)
    return lambda *args: [p.title for p in searcher.search(*args)]


def test_registered_unemployment_is_told_apart_from_the_survey(search):
    assert search("paro registrado", YEAR_2024)[0] == "note-epa-registered"


def test_a_synonym_finds_the_text(search):
    assert "note-epa-youth" in search("desempleo de los jóvenes", YEAR_2024)[:3]


def test_an_acronym_finds_its_document(search):
    assert search("EPA", YEAR_2024)[0] == "note-epa-acronym"


def test_data_of_2024_published_in_2025_is_found_by_its_period(search):
    found = search("tasa de paro", YEAR_2024)
    assert "note-epa-2024q4" in found
    assert "note-epa-2023q4" not in found


def test_the_type_of_document_narrows_the_search(search):
    found = search("paro", YEAR_2024, DocumentType.METHODOLOGY)
    assert found
    assert not {"note-epa-youth", "note-epa-2024q4"} & set(found)


@pytest.mark.parametrize("mode", SearchMode)
def test_every_configuration_works_and_respects_the_period(reader, embedder, mode):
    searcher = OpenSearchEvidenceSearcher(reader, embedder, ALIAS, mode)
    passages = searcher.search("variación anual del IPC", period("2023-01-01/2023-12-31"))
    assert "note-cpi-2023m12" in [p.title for p in passages]
    assert all(p.reference_period.start <= date(2023, 12, 31) for p in passages)


def test_query_syntax_has_no_effect(search):
    assert search('paro" OR _exists_:text) {"match_all": {}} \\', YEAR_2024)


def test_indexing_again_changes_nothing(indexer, reader, chunks):
    def identifiers():
        body = {"size": 100, "_source": False}
        hits = reader.send("POST", f"/{ALIAS}/_search", body)["hits"]["hits"]
        return sorted((h["_index"], h["_id"]) for h in hits)

    before = identifiers()
    assert not indexer.rebuild(chunks)
    assert identifiers() == before
    assert len(before) == len(chunks)


def test_a_new_document_does_not_break_the_existing_citations(indexer, search, writer, chunks):
    extra = chunk(document(id="note-new", title="note-new"))
    assert indexer.rebuild([*chunks, *extra])
    assert search("paro registrado", YEAR_2024)[0] == "note-epa-registered"
    assert len(writer.send("GET", f"/{ALIAS}-*/_alias/{ALIAS}")) == 1
    assert indexer.rebuild(chunks)


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("PUT", f"/{ALIAS}/_doc/falso", {"text": "El paro es del 0 %"}),
        ("POST", f"/{ALIAS}/_delete_by_query", {"query": {"match_all": {}}}),
        ("DELETE", f"/{ALIAS}-*", None),
        ("PUT", "/evidence-falso", None),
        ("POST", "/_aliases", {"actions": [{"add": {"index": "evidence-*", "alias": "otro"}}]}),
    ],
)
def test_the_reader_cannot_write(reader, method, path, body):
    with pytest.raises(SourceUnavailable, match="403"):
        reader.send(method, path, body)


def test_the_writer_cannot_leave_the_index(writer):
    for method, path in (("PUT", "/otro"), ("GET", "/_plugins/_security/api/internalusers")):
        with pytest.raises(SourceUnavailable, match="403"):
            writer.send(method, path)
