from datetime import date
from pathlib import Path

import pytest

from fact_checker.domain.claim import Period
from fact_checker.indexer.evaluation import Question, load_questions, measure

PERIOD = Period(date(2024, 1, 1), date(2024, 12, 31))
QUESTIONS = Path(__file__).parents[4] / "evaluation/data/retrieval-questions.yaml"


def question(text, *answers):
    return Question(text=text, period=PERIOD, answers=frozenset(answers))


def test_recall_and_mrr_use_the_first_right_answer():
    results = {
        "primera": ["a", "x", "b"],
        "tercera": ["x", "y", "a"],
        "sexta": ["1", "2", "3", "4", "5", "a"],
        "ninguna": ["x"],
    }
    questions = [question(text, "a", "b") for text in results]
    score = measure(questions, lambda q: results[q.text])
    assert score.recall_at_5 == pytest.approx(2 / 4)
    assert score.mrr == pytest.approx((1 + 1 / 3 + 1 / 6) / 4)
    assert score.missed == ("sexta", "ninguna")


@pytest.mark.skipif(not QUESTIONS.exists(), reason="la imagen de test no las incluye")
def test_there_are_forty_different_questions():
    questions = load_questions(QUESTIONS)
    assert len({q.text for q in questions}) == 40
    assert all(q.answers for q in questions)
