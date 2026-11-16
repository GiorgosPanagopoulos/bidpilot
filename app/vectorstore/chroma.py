from __future__ import annotations

import logging
from typing import Any

import chromadb
import numpy as np
from chromadb import Collection
from chromadb.api import ClientAPI
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction

from app.core.settings import settings
from app.models.tender import Tender

logger = logging.getLogger(__name__)

# Bump the suffix whenever the embedding model or distance space changes;
# scripts/reindex_tenders.py rebuilds it from Mongo.
COLLECTION_NAME = "tenders_v2"
LEGACY_COLLECTIONS = ("tenders",)

_client: ClientAPI | None = None
_collection: Collection | None = None
_embedding_fn = DefaultEmbeddingFunction()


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
            embedding_function=_embedding_fn,  # type: ignore[arg-type]
            configuration={"hnsw": {"space": "cosine"}},
        )
    return _collection


def reset_collection() -> Collection:
    """Drop the tender collection (and legacy ones) and create it empty."""
    global _collection
    client = _get_client()
    existing = {c.name for c in client.list_collections()}
    for name in (COLLECTION_NAME, *LEGACY_COLLECTIONS):
        if name in existing:
            client.delete_collection(name)
    _collection = None
    return _get_collection()


def _tender_text(tender: Tender) -> str:
    cpv_str = " ".join(tender.cpv_codes)
    nuts_str = " ".join(tender.nuts)
    return f"{tender.title} {tender.description} CPV:{cpv_str} NUTS:{nuts_str}"


def upsert_tender_embedding(tender: Tender) -> None:
    col = _get_collection()
    text = _tender_text(tender)
    meta: dict[str, Any] = {
        "title": tender.title,
        "cpv": ",".join(tender.cpv_codes),
        "nuts": ",".join(tender.nuts),
        "budget": str(tender.budget) if tender.budget else "",
        "deadline": tender.deadline.isoformat(),
        "status": tender.status.value,
        "description": tender.description,
        "exclusion_flags": ",".join(tender.exclusion_flags),
    }
    col.upsert(ids=[tender.id], metadatas=[meta], documents=[text])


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


def semantic_scores(query_text: str, tender_ids: list[str]) -> dict[str, dict[str, Any]]:
    """Cosine similarity of the query to each given tender, plus its metadata.

    Ids missing from the collection are left out of the result.
    """
    if not tender_ids:
        return {}
    col = _get_collection()
    got = col.get(ids=tender_ids, include=["metadatas", "embeddings"])
    embeddings = got["embeddings"]
    metadatas = got["metadatas"]
    if embeddings is None or metadatas is None or len(got["ids"]) == 0:
        return {}
    q = np.asarray(_embedding_fn([query_text])[0], dtype=np.float32)
    m = np.asarray(embeddings, dtype=np.float32)
    denom = np.linalg.norm(m, axis=1) * (np.linalg.norm(q) or 1.0)
    sims = (m @ q) / np.where(denom == 0, 1.0, denom)
    return {
        tid: {"metadata": meta, "similarity": float(sim)}
        for tid, meta, sim in zip(got["ids"], metadatas, sims)
    }
