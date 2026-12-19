"""Órdenes manuales para preparar el corpus. Nada de esto se puede hacer desde la API."""

import argparse
import sys
from functools import partial
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from fact_checker.adapters.corpus_files import CorpusFiles
from fact_checker.adapters.corpus_manifest import CORPUS_HOSTS, load_manifest
from fact_checker.adapters.embeddings import MODELS, OnnxEmbedder
from fact_checker.adapters.evidence_index import (
    URL,
    EvidenceIndexer,
    OpenSearchClient,
    OpenSearchEvidenceSearcher,
    SearchMode,
)
from fact_checker.adapters.official_http import OfficialHttpClient
from fact_checker.adapters.system_clock import SystemClock
from fact_checker.domain.chunking import Chunk, chunk
from fact_checker.indexer.access import READER, WRITER, create_users
from fact_checker.indexer.download import download
from fact_checker.indexer.evaluation import (
    Question,
    equivalent_answers,
    load_questions,
    measure,
)
from fact_checker.indexer.search import EVERY_YEAR, describe, year


class AdminSettings(BaseSettings):
    model_config = SettingsConfigDict(env_ignore_empty=True)

    opensearch_password: SecretStr
    corpus_reader_password: SecretStr
    corpus_writer_password: SecretStr


class WriterSettings(BaseSettings):
    model_config = SettingsConfigDict(env_ignore_empty=True)

    corpus_writer_password: SecretStr


class ReaderSettings(BaseSettings):
    model_config = SettingsConfigDict(env_ignore_empty=True)

    corpus_reader_password: SecretStr


def _chunks(corpus: Path) -> list[Chunk]:
    return [c for document in CorpusFiles(corpus).load(load_manifest()) for c in chunk(document)]


def _download(options: argparse.Namespace) -> int:
    web = OfficialHttpClient(allowed_hosts=CORPUS_HOSTS)
    result = download(load_manifest(), web, SystemClock(), CorpusFiles(options.corpus))
    print(f"Documentos nuevos o cambiados: {len(result.updated)}")
    for name in result.updated:
        print(f"  {name}")
    for name, reason in result.failures.items():
        print(f"FALLO en {name}: {reason}", file=sys.stderr)
    return 1 if result.failures else 0


def _users(options: argparse.Namespace) -> int:
    settings = AdminSettings()  # type: ignore[call-arg]  # los valores vienen del entorno
    create_users(
        OpenSearchClient("admin", settings.opensearch_password.get_secret_value(), options.url),
        reader_password=settings.corpus_reader_password.get_secret_value(),
        writer_password=settings.corpus_writer_password.get_secret_value(),
    )
    return 0


def _index(options: argparse.Namespace) -> int:
    password = WriterSettings().corpus_writer_password  # type: ignore[call-arg]
    client = OpenSearchClient(WRITER, password.get_secret_value(), options.url)
    chunks = _chunks(options.corpus)
    changed = EvidenceIndexer(client, OnnxEmbedder(options.model, options.model_dir)).rebuild(
        chunks
    )
    print(f"{len(chunks)} fragmentos indexados" if changed else "El índice ya estaba al día")
    return 0


def _found(searcher: OpenSearchEvidenceSearcher, question: Question) -> list[str]:
    return [p.evidence.evidence_id for p in searcher.search(question.text, question.period)]


def _evaluate(options: argparse.Namespace) -> int:
    password = ReaderSettings().corpus_reader_password  # type: ignore[call-arg]
    client = OpenSearchClient(READER, password.get_secret_value(), options.url)
    embedder = OnnxEmbedder(options.model, options.model_dir)
    questions = equivalent_answers(load_questions(options.questions), _chunks(options.corpus))
    print("| Configuración | recall@5 | MRR |\n|---|---|---|")
    for mode in SearchMode:
        searcher = OpenSearchEvidenceSearcher(client, embedder, mode=mode)
        score = measure(questions, partial(_found, searcher))
        print(f"| {mode} | {score.recall_at_5:.3f} | {score.mrr:.3f} |")
        for text in score.missed:
            print(f"  no encontrada con {mode}: {text}", file=sys.stderr)
    return 0


def _search(options: argparse.Namespace) -> int:
    password = ReaderSettings().corpus_reader_password  # type: ignore[call-arg]
    client = OpenSearchClient(READER, password.get_secret_value(), options.url)
    searcher = OpenSearchEvidenceSearcher(client, OnnxEmbedder(options.model, options.model_dir))
    passages = searcher.search(options.query, options.year)
    print("\n\n".join(describe(n, p) for n, p in enumerate(passages, 1)) or "Sin resultados")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m fact_checker.indexer")
    parser.add_argument("--url", default=URL)
    parser.add_argument("--corpus", type=Path, default=Path("corpus"))
    parser.add_argument("--model", choices=MODELS, default="multilingual-e5-small")
    parser.add_argument("--model-dir", type=Path, default=Path("/models/embedder"))
    commands = parser.add_subparsers(required=True)
    for name, command in {"download": _download, "users": _users, "index": _index}.items():
        commands.add_parser(name).set_defaults(run=command)
    evaluate = commands.add_parser("evaluate")
    evaluate.add_argument("questions", type=Path)
    evaluate.set_defaults(run=_evaluate)
    search = commands.add_parser("search")
    search.add_argument("query")
    search.add_argument("--year", type=year, default=EVERY_YEAR)
    search.set_defaults(run=_search)
    options = parser.parse_args()
    run: int = options.run(options)
    return run


if __name__ == "__main__":
    sys.exit(main())
