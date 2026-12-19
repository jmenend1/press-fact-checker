"""Mide si la búsqueda encuentra el fragmento correcto (hito 4, punto 4.6)."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path

import yaml

from fact_checker.domain.chunking import Chunk
from fact_checker.domain.claim import Period

TOP = 5


@dataclass(frozen=True, kw_only=True)
class Question:
    text: str
    period: Period
    answers: frozenset[str]


@dataclass(frozen=True, kw_only=True)
class Score:
    recall_at_5: float
    mrr: float
    missed: tuple[str, ...]


def load_questions(path: Path) -> tuple[Question, ...]:
    def parse(entry: dict[str, str | list[str]]) -> Question:
        start, end = str(entry["period"]).split("/")
        return Question(
            text=str(entry["question"]),
            period=Period(date.fromisoformat(start), date.fromisoformat(end)),
            answers=frozenset(entry["answers"]),
        )

    return tuple(parse(entry) for entry in yaml.safe_load(path.read_text("utf-8")))


def equivalent_answers(
    questions: Sequence[Question], chunks: Sequence[Chunk]
) -> tuple[Question, ...]:
    """Añade los fragmentos con el mismo texto que una respuesta: valen igual."""
    by_id = {chunk.id: chunk.text for chunk in chunks}
    by_text: dict[str, set[str]] = {}
    for chunk in chunks:
        by_text.setdefault(chunk.text, set()).add(chunk.id)

    def extend(question: Question) -> Question:
        if unknown := question.answers - by_id.keys():
            raise ValueError(f"respuestas que no están en el corpus: {', '.join(sorted(unknown))}")
        same = (by_text[by_id[answer]] for answer in question.answers)
        return replace(question, answers=frozenset().union(*same))

    return tuple(extend(q) for q in questions)


def measure(questions: Sequence[Question], search: Callable[[Question], Sequence[str]]) -> Score:
    """«recall@5» es la parte de preguntas con alguna respuesta válida entre las cinco primeras."""
    positions: dict[str, int | None] = {}
    for question in questions:
        found = search(question)
        positions[question.text] = next(
            (n for n, identifier in enumerate(found, 1) if identifier in question.answers), None
        )
    return Score(
        recall_at_5=sum(p is not None and p <= TOP for p in positions.values()) / len(positions),
        mrr=sum(1 / p for p in positions.values() if p) / len(positions),
        missed=tuple(text for text, p in positions.items() if p is None or p > TOP),
    )
