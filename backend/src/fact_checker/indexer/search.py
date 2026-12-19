"""Búsqueda desde la terminal, para probar el corpus a mano."""

from datetime import date

from fact_checker.domain.claim import Period
from fact_checker.domain.evidence import Passage

EVERY_YEAR = Period(date.min, date.max)


def year(text: str) -> Period:
    return Period(date(int(text), 1, 1), date(int(text), 12, 31))


def describe(position: int, passage: Passage) -> str:
    evidence = passage.evidence
    lines = [
        f"{position}. {passage.title}",
        f"   {passage.section}",
        "",
        *(f"   {line}" for line in passage.text.splitlines()),
        "",
        f"   {evidence.source}, {passage.license}: {evidence.url}",
        f"   Fragmento {evidence.evidence_id}",
    ]
    if passage.suspicions:
        lines.append(f"   AVISO: documento marcado ({', '.join(passage.suspicions)})")
    return "\n".join(lines)
