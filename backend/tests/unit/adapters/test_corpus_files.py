from dataclasses import replace
from datetime import UTC, datetime

import pytest

from fact_checker.adapters.corpus_files import CorpusFiles, InvalidCorpus
from tests.corpus import document
from tests.unit.adapters.test_official_pages import page


@pytest.fixture
def files(tmp_path):
    return CorpusFiles(tmp_path)


def test_a_document_is_read_as_it_was_saved(files):
    files.save(document())
    assert files.load([page()]) == (document(),)


def test_an_unchanged_document_keeps_its_file(files):
    assert files.save(document())
    assert not files.save(document(retrieved_at=datetime(2027, 1, 1, tzinfo=UTC)))
    assert files.load([page()]) == (document(),)


def test_a_document_outside_the_approved_list_is_rejected(files):
    files.save(document(id="ine-epa-falso"))
    with pytest.raises(InvalidCorpus, match="ine-epa-falso"):
        files.load([])


@pytest.mark.parametrize("field", ["url", "license", "source", "reference_period"])
def test_a_document_must_match_its_approved_page(files, field):
    files.save(document())
    other = {
        "reference_period": replace(page().reference_period, start=page().reference_period.end)
    }
    with pytest.raises(InvalidCorpus, match=field):
        files.load([replace(page(), **{field: other.get(field, "otro")})])


def test_a_missing_document_is_reported(files):
    with pytest.raises(InvalidCorpus, match="ine-epa-4t2024"):
        files.load([page()])


def test_a_damaged_file_is_rejected(files, tmp_path):
    (tmp_path / "ine-epa-4t2024.json").write_text('{"id": "ine-epa-4t2024"}')
    with pytest.raises(InvalidCorpus):
        files.load([page()])
