from datetime import UTC, date, datetime

import pytest

from fact_checker.domain.claim import Period
from fact_checker.domain.document import DocumentType, Suspicion
from fact_checker.domain.evidence import Evidence, EvidenceKind, Passage
from fact_checker.indexer.search import describe, year
from tests.corpus import LAST_QUARTER_2024


def passage(**changes):
    values = {
        "evidence": Evidence(
            evidence_id="ine-epa-4t2024-0123456789ab",
            kind=EvidenceKind.TEXT_FRAGMENT,
            source="INE",
            url="https://www.ine.es/dyngs/Prensa/EPA4T24.htm",
            retrieved_at=datetime(2026, 12, 19, tzinfo=UTC),
        ),
        "type": DocumentType.PRESS_RELEASE,
        "title": "Encuesta de Población Activa (EPA)",
        "section": "Desempleo",
        "text": "El paro bajó en 158.600 personas.",
        "before": "",
        "after": "",
        "language": "es",
        "license": "CC BY 4.0",
        "reference_period": LAST_QUARTER_2024,
        "published_at": date(2025, 1, 28),
    }
    return Passage(**values | changes)


def test_a_year_narrows_the_search_to_that_year():
    assert year("2024") == Period(date(2024, 1, 1), date(2024, 12, 31))


@pytest.mark.parametrize("text", ["99999", "0", "el año pasado"])
def test_an_impossible_year_is_rejected(text):
    with pytest.raises(ValueError):
        year(text)


def test_a_result_shows_its_text_with_its_origin():
    shown = describe(1, passage())

    for expected in (
        "1. Encuesta de Población Activa (EPA)",
        "Desempleo",
        "El paro bajó en 158.600 personas.",
        "INE",
        "https://www.ine.es/dyngs/Prensa/EPA4T24.htm",
        "CC BY 4.0",
        "ine-epa-4t2024-0123456789ab",
    ):
        assert expected in shown


def test_a_suspicious_document_is_marked():
    assert "hidden_text" in describe(1, passage(suspicions=(Suspicion.HIDDEN_TEXT,)))
    assert "AVISO" not in describe(1, passage())
