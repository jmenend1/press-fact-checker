from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum

from fact_checker.domain.claim import Period

# Fin de lo que sigue vigente, como una definición que no ha cambiado
STILL_VALID = date.max


class Reliability(StrEnum):
    PRIMARY_SOURCE = "primary_source"
    EXTERNAL_CHECKER = "external_checker"
    PRESS = "press"


class DocumentType(StrEnum):
    METHODOLOGY = "methodology"
    PRESS_RELEASE = "press_release"
    FACT_CHECK = "fact_check"
    PRESS_ARCHIVE = "press_archive"

    @property
    def reliability(self) -> Reliability:
        return {
            DocumentType.FACT_CHECK: Reliability.EXTERNAL_CHECKER,
            DocumentType.PRESS_ARCHIVE: Reliability.PRESS,
        }.get(self, Reliability.PRIMARY_SOURCE)


class Suspicion(StrEnum):
    HIDDEN_TEXT = "hidden_text"
    ORDERS = "orders"


class BlockKind(StrEnum):
    PARAGRAPH = "paragraph"
    # Estos dos no se parten nunca
    DEFINITION = "definition"
    TABLE = "table"


@dataclass(frozen=True)
class Block:
    kind: BlockKind
    text: str


@dataclass(frozen=True)
class Section:
    title: str
    blocks: tuple[Block, ...]


@dataclass(frozen=True, kw_only=True)
class Document:
    id: str
    source: str
    type: DocumentType
    title: str
    url: str
    license: str
    language: str
    # De cuándo habla, que no es cuándo se publicó
    reference_period: Period
    # Algunas páginas no dicen cuándo se publicaron
    published_at: date | None
    retrieved_at: datetime
    sections: tuple[Section, ...]
    suspicions: tuple[Suspicion, ...] = ()

    def __post_init__(self) -> None:
        for name in ("id", "source", "title", "url", "license", "language"):
            if not getattr(self, name).strip():
                raise ValueError(f"el documento no tiene {name}")
        for name in ("reference_period", "sections"):
            if not getattr(self, name):
                raise ValueError(f"el documento no tiene {name}")
