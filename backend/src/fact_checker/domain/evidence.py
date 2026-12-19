from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum

from fact_checker.domain.claim import Period
from fact_checker.domain.document import DocumentType, Reliability, Suspicion


class EvidenceKind(StrEnum):
    OFFICIAL_DATA = "official_data"
    TEXT_FRAGMENT = "text_fragment"


@dataclass(frozen=True, kw_only=True)
class Evidence:
    evidence_id: str
    kind: EvidenceKind
    source: str
    url: str
    retrieved_at: datetime
    # SHA-256 de la copia guardada. Permite volver a ella si el organismo cambia el dato
    fingerprint: str | None = None


@dataclass(frozen=True, kw_only=True)
class Passage:
    """Un fragmento del corpus. Da contexto a una cifra, pero la cifra nunca sale de aquí."""

    evidence: Evidence
    type: DocumentType
    title: str
    section: str
    text: str
    # Lo que va justo antes y después en el original
    before: str
    after: str
    language: str
    license: str
    reference_period: Period
    published_at: date | None
    suspicions: tuple[Suspicion, ...] = ()

    @property
    def reliability(self) -> Reliability:
        return self.type.reliability
