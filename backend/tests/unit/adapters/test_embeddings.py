import numpy as np
import pytest

from fact_checker.adapters.embeddings import MODELS, Pooling, pool

HIDDEN = np.array([[[3.0, 4.0], [0.0, 2.0], [9.0, 9.0]]], dtype=np.float32)
MASK = np.array([[1, 1, 0]])


@pytest.mark.parametrize(
    ("pooling", "expected"),
    [(Pooling.MEAN, [1.5, 3.0]), (Pooling.FIRST, [3.0, 4.0])],
)
def test_the_padding_is_ignored_and_the_vector_has_length_one(pooling, expected):
    (vector,) = pool(HIDDEN, MASK, pooling)
    assert vector == pytest.approx(np.array(expected) / np.linalg.norm(expected))


def test_e5_tells_questions_and_passages_apart():
    for name, model in MODELS.items():
        prefixes = (model.query_prefix, model.passage_prefix)
        assert prefixes == (("query: ", "passage: ") if "e5" in name else ("", ""))
