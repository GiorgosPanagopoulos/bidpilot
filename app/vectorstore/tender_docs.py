"""Tender document chunks in MongoDB. Retrieval is scoped to one tender, so cosine runs in
numpy over that tender's chunks and needs no vector index."""

from __future__ import annotations

from typing import Any

from pymongo import ASCENDING

from app.repositories.mongo import get_db
from app.vectorstore.embeddings import cosine, current_model, embed

COLLECTION = "tender_chunks"


def _view(doc: dict[str, Any]) -> dict[str, Any]:
    return {"id": doc["_id"], "text": doc["text"], "metadata": dict(doc.get("metadata") or {})}


async def upsert_chunks(chunks: list[dict[str, Any]]) -> None:
    """Replace the stored chunks of every tender in `chunks` (re-ingest never duplicates)."""
    if not chunks:
        return
    vectors = await embed([c["text"] for c in chunks])
    model = current_model()
    docs = [
        {
            "_id": c["id"],
            "tender_id": c["metadata"]["tender_id"],
            "seq": i,
            "text": c["text"],
            "metadata": c["metadata"],
            "embedding": vec,
            "embedding_model": model,
        }
        for i, (c, vec) in enumerate(zip(chunks, vectors))
    ]
    col = get_db()[COLLECTION]
    tender_ids = sorted({d["tender_id"] for d in docs})
    await col.delete_many({"tender_id": {"$in": tender_ids}})
    await col.insert_many(docs)


async def ensure_chunk_index() -> None:
    await get_db()[COLLECTION].create_index([("tender_id", ASCENDING), ("seq", ASCENDING)])


async def get_all_tender_chunks(tender_id: str) -> list[dict[str, Any]]:
    cursor = get_db()[COLLECTION].find({"tender_id": tender_id}, {"embedding": 0}).sort("seq", 1)
    return [_view(doc) async for doc in cursor]


async def query_tender_docs(
    tender_id: str, query_text: str, top_k: int = 5
) -> list[dict[str, Any]]:
    filt = {"tender_id": tender_id, "embedding_model": current_model()}
    docs = [doc async for doc in get_db()[COLLECTION].find(filt)]
    if not docs:
        return []
    q = (await embed([query_text]))[0]
    sims = cosine([d["embedding"] for d in docs], q)
    ranked = sorted(zip(docs, sims.tolist()), key=lambda p: p[1], reverse=True)[:top_k]
    return [{**_view(d), "distance": 1.0 - s} for d, s in ranked]


async def has_tender_docs(tender_id: str) -> bool:
    return await get_db()[COLLECTION].find_one({"tender_id": tender_id}, {"_id": 1}) is not None
