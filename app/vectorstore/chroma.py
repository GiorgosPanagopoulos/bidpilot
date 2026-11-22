from __future__ import annotations

import logging
from typing import Any

import chromadb
import numpy as np
from chromadb import Collection, Documents, EmbeddingFunction
from chromadb.api import ClientAPI

from app.core.settings import settings
from app.models.tender import Tender
from app.vectorstore.embeddings import collection_suffix, default_embedding_function

logger = logging.getLogger(__name__)

# One collection per embedding model; scripts/reindex_tenders.py rebuilds it from Mongo.
COLLECTION_PREFIX = "tenders"
COLLECTION_NAME = f"{COLLECTION_PREFIX}_{collection_suffix(settings.embedding_model)}"

_client: ClientAPI | None = None
_collection: Collection | None = None
_embedding_fn: EmbeddingFunction[Documents] | None = None


def _get_embedding_fn() -> EmbeddingFunction[Documents]:
    global _embedding_fn
    if _embedding_fn is None:
        _embedding_fn = default_embedding_function()
    return _embedding_fn


def _get_client() -> ClientAPI:
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(path=settings.chroma_path)
    return _client


def _get_collection() -> Collection:
    global _collection
    if _collection is None:
        _collection = _get_client().get_or_create_collection(
            COLLECTION_NAME,
            embedding_function=_get_embedding_fn(),  # type: ignore[arg-type]
            configuration={"hnsw": {"space": "cosine"}},
        )
    return _collection


def reset_collection() -> Collection:
    """Drop every tender collection (any model, legacy included) and create the current one."""
    global _collection
    client = _get_client()
    for col in client.list_collections():
        if col.name == COLLECTION_PREFIX or col.name.startswith(f"{COLLECTION_PREFIX}_"):
            client.delete_collection(col.name)
    _collection = None
    return _get_collection()


def _tender_text(tender: Tender) -> str:
    # codes are matched by rules; numbers only add noise to the embedding
    return f"{tender.title}. {tender.description}".strip(". ")


def upsert_tender_embedding(tender: Tender) -> None:
    col = _get_collection()
    text = _tender_text(tender)
    meta: dict[str, Any] = {
        "title": tender.title,
        "cpv": ",".join(tender.cpv_codes),
        "nuts": ",".join(tender.nuts),
        "budget": str(tender.budget) if tender.budget else "",
        "deadline": tender.deadline.isoformat(),
        # numeric copy: Chroma `where` compares numbers only
        "deadline_ts": int(tender.deadline.timestamp()),
        "status": tender.status.value,
        "description": tender.description,
        "exclusion_flags": ",".join(tender.exclusion_flags),
    }
    col.upsert(ids=[tender.id], metadatas=[meta], documents=[text])


def delete_tender_embeddings(tender_ids: list[str]) -> None:
    if tender_ids:
        _get_collection().delete(ids=tender_ids)


def query_tenders(
    query_text: str,
    top_k: int = 20,
    where: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    col = _get_collection()
    kwargs: dict[str, Any] = {
        "query_texts": [query_text],
        "n_results": top_k,
        "include": ["metadatas", "distances"],
    }
    if where:
        kwargs["where"] = where
    result = col.query(**kwargs)
    raw_ids = result["ids"]
    raw_metadatas = result["metadatas"]
    raw_distances = result["distances"]
    if raw_ids is None or raw_metadatas is None or raw_distances is None:
        return []
    ids = raw_ids[0]
    metadatas = raw_metadatas[0]
    distances = raw_distances[0]
    return [
        {"id": tid, "metadata": meta, "distance": dist}
        for tid, meta, dist in zip(ids, metadatas, distances)
    ]


def semantic_scores(query_text: str | None, tender_ids: list[str]) -> dict[str, dict[str, Any]]:
    """Cosine similarity of the query to each given tender, plus its metadata.

    Ids missing from the collection are left out. No query gives similarity 0.
    """
    if not tender_ids:
        return {}
    col = _get_collection()
    got = col.get(ids=tender_ids, include=["metadatas", "embeddings"])
    embeddings = got["embeddings"]
    metadatas = got["metadatas"]
    if embeddings is None or metadatas is None or len(got["ids"]) == 0:
        return {}
    m = np.asarray(embeddings, dtype=np.float32)
    if query_text:
        q = np.asarray(_get_embedding_fn()([query_text])[0], dtype=np.float32)
        denom = np.linalg.norm(m, axis=1) * (np.linalg.norm(q) or 1.0)
        sims = (m @ q) / np.where(denom == 0, 1.0, denom)
    else:
        sims = np.zeros(len(m), dtype=np.float32)
    return {
        tid: {"metadata": meta, "similarity": float(sim)}
        for tid, meta, sim in zip(got["ids"], metadatas, sims)
    }
