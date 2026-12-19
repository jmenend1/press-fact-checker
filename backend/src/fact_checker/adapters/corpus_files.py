"""La copia revisada del corpus: un fichero de texto por documento."""

from collections.abc import Iterable
from dataclasses import replace
from pathlib import Path

from pydantic import TypeAdapter, ValidationError

from fact_checker.adapters.corpus_manifest import ApprovedPage
from fact_checker.domain.document import Document

_document = TypeAdapter(Document)


class InvalidCorpus(Exception):
    pass


class CorpusFiles:
    def __init__(self, directory: Path) -> None:
        self._directory = directory

    def save(self, document: Document) -> bool:
        """Guarda el documento si ha cambiado algo más que la fecha de consulta."""
        path = self._directory / f"{document.id}.json"
        if path.exists():
            saved = self._read(path)
            if replace(document, retrieved_at=saved.retrieved_at) == saved:
                return False
        self._directory.mkdir(parents=True, exist_ok=True)
        path.write_bytes(_document.dump_json(document, indent=1) + b"\n")
        return True

    def load(self, pages: Iterable[ApprovedPage]) -> tuple[Document, ...]:
        """Todos los documentos aprobados, y ninguno más."""
        approved = {page.id: page for page in pages}
        documents = {path.stem: self._read(path) for path in self._directory.glob("*.json")}
        if unknown := documents.keys() - approved.keys():
            raise InvalidCorpus(f"documentos sin aprobar: {', '.join(sorted(unknown))}")
        if missing := approved.keys() - documents.keys():
            raise InvalidCorpus(f"faltan documentos: {', '.join(sorted(missing))}")
        for name, page in approved.items():
            for field in ("id", "source", "type", "url", "license", "reference_period"):
                if getattr(documents[name], field) != getattr(page, field):
                    raise InvalidCorpus(f"{name}: {field} no es el de la lista aprobada")
        return tuple(documents[name] for name in approved)

    def _read(self, path: Path) -> Document:
        try:
            return _document.validate_json(path.read_bytes())
        except (ValidationError, ValueError) as error:
            raise InvalidCorpus(f"{path.name} no es válido: {error}") from error
