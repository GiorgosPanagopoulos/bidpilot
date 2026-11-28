"""Multilingual embeddings via fastembed (ONNX, no torch)."""

from __future__ import annotations

import asyncio
import re
from collections.abc import Sequence
from typing import Any

import numpy as np

from app.core.settings import settings


class FastEmbedder:
    def __init__(self, model_name: str, cache_dir: str | None = None) -> None:
        self.model_name = model_name
        self.cache_dir = cache_dir
        self._model: Any = None

    def _load(self) -> Any:
        if self._model is None:
            from fastembed import TextEmbedding

            self._model = TextEmbedding(model_name=self.model_name, cache_dir=self.cache_dir)
        return self._model

    def __call__(self, texts: Sequence[str]) -> list[list[float]]:
        return [vec.astype("float32").tolist() for vec in self._load().embed(list(texts))]


_embedder: FastEmbedder | None = None


def get_embedder() -> FastEmbedder:
    global _embedder
    if _embedder is None:
        _embedder = FastEmbedder(settings.embedding_model, settings.embedding_cache_dir)
    return _embedder


async def embed(texts: Sequence[str]) -> list[list[float]]:
    # ONNX inference is CPU-bound; keep it off the event loop
    if not texts:
        return []
    return await asyncio.to_thread(get_embedder(), texts)


def model_slug(model_name: str) -> str:
    """Stored next to every vector so a model change never mixes vector spaces."""
    slug = re.sub(r"[^a-zA-Z0-9._-]", "-", model_name.split("/")[-1]).strip("-._")
    return slug.lower()[:60]


def current_model() -> str:
    return model_slug(settings.embedding_model)


def cosine(matrix: Sequence[Sequence[float]], query: Sequence[float]) -> np.ndarray:
    m = np.asarray(matrix, dtype=np.float32)
    q = np.asarray(query, dtype=np.float32)
    if m.size == 0:
        return np.zeros(0, dtype=np.float32)
    denom = np.linalg.norm(m, axis=1) * (np.linalg.norm(q) or 1.0)
    return (m @ q) / np.where(denom == 0, 1.0, denom)
