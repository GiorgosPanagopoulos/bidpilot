"""Multilingual tender embeddings via fastembed (ONNX, no torch)."""

from __future__ import annotations

import re
from typing import Any

from chromadb import Documents, EmbeddingFunction, Embeddings

from app.core.settings import settings


class FastEmbedFunction(EmbeddingFunction[Documents]):
    def __init__(self, model_name: str, cache_dir: str | None = None) -> None:
        self.model_name = model_name
        self.cache_dir = cache_dir
        self._model: Any = None

    def _load(self) -> Any:
        if self._model is None:
            from fastembed import TextEmbedding

            self._model = TextEmbedding(model_name=self.model_name, cache_dir=self.cache_dir)
        return self._model

    def __call__(self, input: Documents) -> Embeddings:
        return [vec.astype("float32") for vec in self._load().embed(list(input))]

    @staticmethod
    def name() -> str:
        return "bidpilot-fastembed"

    def get_config(self) -> dict[str, Any]:
        return {"model_name": self.model_name}

    @staticmethod
    def build_from_config(config: dict[str, Any]) -> FastEmbedFunction:
        return FastEmbedFunction(config["model_name"], settings.embedding_cache_dir)


def default_embedding_function() -> FastEmbedFunction:
    return FastEmbedFunction(settings.embedding_model, settings.embedding_cache_dir)


def collection_suffix(model_name: str) -> str:
    """Chroma-safe slug of the model, so a model change never mixes vector spaces."""
    slug = re.sub(r"[^a-zA-Z0-9._-]", "-", model_name.split("/")[-1]).strip("-._")
    return slug.lower()[:60]
