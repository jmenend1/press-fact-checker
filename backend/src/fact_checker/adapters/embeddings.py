"""Vectores calculados en local con modelos abiertos. Ningún texto sale de la máquina."""

import os
from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum, auto
from itertools import batched
from pathlib import Path
from typing import Any

# ONNX Runtime envía datos de uso a Microsoft salvo que se le diga esto antes de cargarlo
os.environ["ORT_DISABLE_TELEMETRY"] = "1"

import numpy as np
import onnxruntime  # type: ignore[import-untyped]
from numpy.typing import NDArray
from tokenizers import Tokenizer, Truncation

MAX_TOKENS = 512
BATCH = 16
# Los tres modelos comparten el vocabulario de XLM-RoBERTa
PADDING_ID = 1


class Pooling(Enum):
    """Cómo se resume el texto en un solo vector. Depende de cómo se entrenó el modelo."""

    MEAN = auto()
    FIRST = auto()


@dataclass(frozen=True, kw_only=True)
class Model:
    dimension: int
    pooling: Pooling
    query_prefix: str = ""
    passage_prefix: str = ""


def _e5(dimension: int) -> Model:
    return Model(
        dimension=dimension,
        pooling=Pooling.MEAN,
        query_prefix="query: ",
        passage_prefix="passage: ",
    )


MODELS = {
    "multilingual-e5-small": _e5(384),
    "multilingual-e5-base": _e5(768),
    "bge-m3": Model(dimension=1024, pooling=Pooling.FIRST),
}


def pool(hidden: NDArray[Any], mask: NDArray[Any], pooling: Pooling) -> list[list[float]]:
    if pooling is Pooling.FIRST:
        vectors = hidden[:, 0]
    else:
        vectors = (hidden * mask[..., None]).sum(axis=1) / mask.sum(axis=1, keepdims=True)
    unit: list[list[float]] = (vectors / np.linalg.norm(vectors, axis=1, keepdims=True)).tolist()
    return unit


class OnnxEmbedder:
    def __init__(self, name: str, directory: Path) -> None:
        self.name = name
        self._model = MODELS[name]
        self.dimension = self._model.dimension
        self._tokenizer = Tokenizer.from_file(str(directory / "tokenizer.json")).compile()
        self._session = onnxruntime.InferenceSession(
            directory / "model.onnx", providers=["CPUExecutionProvider"]
        )
        self._inputs = {i.name for i in self._session.get_inputs()}

    def embed_query(self, text: str) -> list[float]:
        return self._embed([self._model.query_prefix + text])[0]

    def embed_passages(self, texts: Sequence[str]) -> list[list[float]]:
        # De menor a mayor, para no rellenar los textos cortos hasta el largo de los largos
        order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
        vectors: dict[int, list[float]] = {}
        for batch in batched(order, BATCH, strict=False):
            prefixed = [self._model.passage_prefix + texts[i] for i in batch]
            vectors.update(zip(batch, self._embed(prefixed), strict=True))
        return [vectors[i] for i in range(len(texts))]

    def _embed(self, texts: list[str]) -> list[list[float]]:
        encodings = self._tokenizer.encode_batch(
            texts, truncation=Truncation(max_length=MAX_TOKENS), padding=None
        )
        lengths = [len(e.ids) for e in encodings]
        ids = np.full((len(texts), max(lengths)), PADDING_ID, dtype=np.int64)
        mask = np.zeros_like(ids)
        for row, encoding in enumerate(encodings):
            ids[row, : lengths[row]] = encoding.ids
            mask[row, : lengths[row]] = 1
        values = {
            "input_ids": ids,
            "attention_mask": mask,
            "token_type_ids": np.zeros_like(ids),
        }
        inputs = {name: value for name, value in values.items() if name in self._inputs}
        return pool(self._session.run(None, inputs)[0], mask, self._model.pooling)
