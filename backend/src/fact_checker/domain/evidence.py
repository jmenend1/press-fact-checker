from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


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
