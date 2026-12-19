"""Documentos de prueba para los tests del corpus."""

from datetime import UTC, date, datetime
from typing import Any

from fact_checker.domain.claim import Period
from fact_checker.domain.document import Block, BlockKind, Document, DocumentType, Section

LAST_QUARTER_2024 = Period(date(2024, 10, 1), date(2024, 12, 31))


def paragraph(text: str) -> Block:
    return Block(BlockKind.PARAGRAPH, text)


def document(**changes: Any) -> Document:
    values: dict[str, Any] = {
        "id": "ine-epa-4t2024",
        "source": "INE",
        "type": DocumentType.PRESS_RELEASE,
        "title": "Encuesta de Población Activa (EPA)",
        "url": "https://www.ine.es/dyngs/Prensa/EPA4T24.htm",
        "license": "CC BY 4.0",
        "language": "es",
        "reference_period": LAST_QUARTER_2024,
        "published_at": date(2025, 1, 28),
        "retrieved_at": datetime(2026, 12, 19, tzinfo=UTC),
        "sections": (Section("Desempleo", (paragraph("El paro bajó en 158.600 personas."),)),),
    }
    return Document(**values | changes)
