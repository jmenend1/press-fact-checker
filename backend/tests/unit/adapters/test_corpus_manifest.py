from collections import Counter
from datetime import date

import pytest
from pydantic import ValidationError

from fact_checker.adapters.corpus_manifest import load_manifest, parse_manifest
from fact_checker.domain.claim import Period
from fact_checker.domain.document import STILL_VALID, DocumentType

SERIES = {
    "operation": "epa",
    "title": "EPA",
    "file": "EPA{quarter}T{year}",
    "frequency": "quarterly",
    "first": "2024-10-01",
    "last": "2025-01-01",
}
METHOD = {
    "id": "ine-epa-report",
    "title": "EPA. Informe",
    "format": "ine_report",
    "url": "https://www.ine.es/dynt3/metadatos/es/RespuestaDatos.html?oe=30308",
    "valid_from": "2002-01-01",
}


def manifest(**changes):
    return parse_manifest({"press_releases": [SERIES], "methodology": [METHOD]} | changes)


def test_a_series_gives_one_page_per_period():
    first, second, _ = manifest()
    assert (first.id, first.url) == (
        "ine-epa-4t2024",
        "https://www.ine.es/dyngs/Prensa/EPA4T24.htm",
    )
    assert first.reference_period == Period(date(2024, 10, 1), date(2024, 12, 31))
    assert second.id == "ine-epa-1t2025"


def test_a_definition_is_valid_until_it_changes():
    report = manifest()[-1]
    assert report.type is DocumentType.METHODOLOGY
    assert report.reference_period == Period(date(2002, 1, 1), STILL_VALID)


@pytest.mark.parametrize(
    "changes",
    [
        {"url": "https://example.com/epa"},
        {"url": "http://www.ine.es/epa"},
        {"url": "https://www.ine.es@example.com/epa"},
        {"valid_from": None},
        {"title": ""},
        {"license": "desconocida"},
    ],
)
def test_an_incomplete_or_foreign_source_is_rejected(changes):
    with pytest.raises(ValidationError):
        manifest(methodology=[METHOD | changes])


def test_repeated_identifiers_are_rejected():
    with pytest.raises(ValueError, match="repetid"):
        manifest(methodology=[METHOD, METHOD])


def test_the_approved_corpus_has_the_planned_size():
    pages = load_manifest()
    assert 100 <= len(pages) <= 300
    assert {p.license for p in pages} == {"CC BY 4.0"}
    assert Counter(p.type for p in pages)[DocumentType.METHODOLOGY] >= 20
