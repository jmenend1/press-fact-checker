from datetime import date
from pathlib import Path

import pytest

from fact_checker.domain.chunking import chunk
from fact_checker.domain.claim import Period
from fact_checker.indexer.evaluation import Question, equivalent_answers, load_questions, measure
from tests.corpus import document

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


def test_the_same_text_in_another_document_is_also_right():
    (one,), (other,) = chunk(document(id="ine-epa-a")), chunk(document(id="ine-epa-b"))
    (extended,) = equivalent_answers([question("paro", one.id)], [one, other])
    assert extended.answers == {one.id, other.id}


def test_an_answer_that_left_the_corpus_is_reported():
    with pytest.raises(ValueError, match="ine-epa-vieja"):
        equivalent_answers([question("paro", "ine-epa-vieja")], chunk(document()))


@pytest.mark.skipif(not QUESTIONS.exists(), reason="la imagen de test no las incluye")
def test_there_are_forty_different_questions():
    questions = load_questions(QUESTIONS)
    assert len({q.text for q in questions}) == 40
    assert all(q.answers for q in questions)
