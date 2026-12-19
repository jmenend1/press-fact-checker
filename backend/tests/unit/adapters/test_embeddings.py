import os
import subprocess
import sys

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


def test_the_telemetry_of_the_runtime_is_off_before_it_loads():
    script = """
import builtins, os
real = builtins.__import__
def spy(name, *args, **kwargs):
    if name == "onnxruntime":
        print(os.environ.get("ORT_DISABLE_TELEMETRY"))
        raise SystemExit
    return real(name, *args, **kwargs)
builtins.__import__ = spy
import fact_checker.adapters.embeddings
"""
    environment = {k: v for k, v in os.environ.items() if k != "ORT_DISABLE_TELEMETRY"}
    run = subprocess.run(  # noqa: S603
        [sys.executable, "-c", script], env=environment, capture_output=True, text=True, check=True
    )
    assert run.stdout.strip() == "1"
