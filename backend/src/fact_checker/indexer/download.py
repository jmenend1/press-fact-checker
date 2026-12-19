"""Descarga las páginas aprobadas y actualiza la copia del corpus."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Protocol

from fact_checker.adapters.corpus_files import CorpusFiles
from fact_checker.adapters.corpus_manifest import ApprovedPage
from fact_checker.adapters.official_pages import InvalidPage, read_page
from fact_checker.application.ports import Clock, SourceUnavailable


class Web(Protocol):
    def get(self, url: str) -> bytes: ...


@dataclass(frozen=True)
class Download:
    updated: tuple[str, ...]
    failures: Mapping[str, str]


def download(pages: Iterable[ApprovedPage], web: Web, clock: Clock, files: CorpusFiles) -> Download:
    """Si una página falla, se conserva su copia anterior y se sigue con las demás."""
    updated: list[str] = []
    failures: dict[str, str] = {}
    for page in pages:
        try:
            if files.save(read_page(page, web.get(page.url), clock.now())):
                updated.append(page.id)
        except (SourceUnavailable, InvalidPage) as error:
            failures[page.id] = str(error)
    return Download(tuple(updated), failures)
