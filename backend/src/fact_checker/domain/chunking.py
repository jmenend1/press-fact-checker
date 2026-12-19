"""Trocea un documento en fragmentos que se pueden citar."""

import hashlib
import re
from collections.abc import Iterator
from dataclasses import dataclass

from fact_checker.domain.document import Block, BlockKind, Document, Section

# Unos 300 tokens: una idea completa, y cabe de sobra en los modelos de vectores
MAX_CHARACTERS = 1200
_ID_LENGTH = 12
_SENTENCE_END = re.compile(r"(?<=[.!?;:])\s+")


@dataclass(frozen=True, kw_only=True)
class Chunk:
    id: str
    fingerprint: str
    document: Document
    section: str
    text: str
    # Los fragmentos vecinos de la misma sección: una cita suelta se puede malinterpretar
    before: str = ""
    after: str = ""


def _join(parts: list[str], separator: str) -> Iterator[str]:
    """Une las partes seguidas mientras quepan."""
    current = ""
    for part in parts:
        if current and len(current) + len(separator) + len(part) > MAX_CHARACTERS:
            yield current
            current = part
        else:
            current = f"{current}{separator}{part}" if current else part
    if current:
        yield current


def _split(paragraph: str) -> list[str]:
    if len(paragraph) <= MAX_CHARACTERS:
        return [paragraph]
    pieces: list[str] = []
    for sentence in _SENTENCE_END.split(paragraph):
        pieces += [sentence] if len(sentence) <= MAX_CHARACTERS else _join(sentence.split(), " ")
    return list(_join(pieces, " "))


def _texts(blocks: tuple[Block, ...]) -> Iterator[str]:
    paragraphs: list[str] = []
    for block in blocks:
        if block.kind is BlockKind.PARAGRAPH:
            paragraphs += _split(block.text)
            continue
        yield from _join(paragraphs, "\n")
        paragraphs = []
        yield block.text
    yield from _join(paragraphs, "\n")


def _chunk_section(document: Document, section: Section) -> Iterator[Chunk]:
    # Sin repetidos y en el mismo orden
    texts = [text for text in dict.fromkeys(_texts(section.blocks)) if text.strip()]
    for before, text, after in zip(["", *texts], texts, [*texts[1:], ""], strict=False):
        content = "\0".join((document.title, section.title, text))
        fingerprint = hashlib.sha256(content.encode()).hexdigest()
        yield Chunk(
            id=f"{document.id}-{fingerprint[:_ID_LENGTH]}",
            fingerprint=fingerprint,
            document=document,
            section=section.title,
            text=text,
            before=before,
            after=after,
        )


def chunk(document: Document) -> tuple[Chunk, ...]:
    chunks = (c for section in document.sections for c in _chunk_section(document, section))
    return tuple({c.id: c for c in chunks}.values())
