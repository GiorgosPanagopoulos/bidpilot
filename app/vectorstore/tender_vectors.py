"""Tender embeddings stored on the tender document, searched with Atlas Vector Search."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

from pymongo.errors import OperationFailure
from pymongo.operations import SearchIndexModel

from app.models.tender import Tender
from app.repositories.mongo import get_db
from app.repositories.tenders import COLLECTION
from app.vectorstore.embeddings import cosine, current_model, embed

logger = logging.getLogger(__name__)

VECTOR_FIELD = "embedding"
MODEL_FIELD = "embedding_model"
INDEX_NAME = "tender_embedding"


def tender_text(tender: Tender) -> str:
    # codes are matched by rules; numbers only add noise to the embedding
    return f"{tender.title}. {tender.description}".strip(". ")


async def vector_fields(tender: Tender) -> dict[str, Any]:
    vec = (await embed([tender_text(tender)]))[0]
    return {VECTOR_FIELD: vec, MODEL_FIELD: current_model()}


async def upsert_tender_embedding(tender: Tender) -> None:
    fields = await vector_fields(tender)
    await get_db()[COLLECTION].update_one({"_id": tender.id}, {"$set": fields})


def index_definition(dimensions: int) -> dict[str, Any]:
    return {
        "fields": [
            {
                "type": "vector",
                "path": VECTOR_FIELD,
                "numDimensions": dimensions,
                "similarity": "cosine",
            },
            {"type": "filter", "path": MODEL_FIELD},
            {"type": "filter", "path": "deadline_ts"},
        ]
    }


async def ensure_vector_index() -> str:
    """Create the vector index if missing, or update it when the dimensions changed."""
    dims = len((await embed(["dimension probe"]))[0])
    definition = index_definition(dims)
    col = get_db()[COLLECTION]
    existing = [ix async for ix in col.list_search_indexes(INDEX_NAME)]
    if not existing:
        await col.create_search_index(
            SearchIndexModel(definition=definition, name=INDEX_NAME, type="vectorSearch")
        )
        return "created"
    if existing[0].get("latestDefinition") != definition:
        await col.update_search_index(INDEX_NAME, definition)
        return "updated"
    return "unchanged"


def search_pipeline(query_vector: list[float], top_k: int) -> list[dict[str, Any]]:
    now_ts = int(datetime.now(UTC).timestamp())
    return [
        {
            "$vectorSearch": {
                "index": INDEX_NAME,
                "path": VECTOR_FIELD,
                "queryVector": query_vector,
                "numCandidates": min(top_k * 10, 10_000),
                "limit": top_k,
                # expired tenders never become candidates; other models' vectors never mix
                "filter": {MODEL_FIELD: current_model(), "deadline_ts": {"$gt": now_ts}},
            }
        },
        {"$project": {"_id": 1, "score": {"$meta": "vectorSearchScore"}}},
    ]


async def query_tenders(query_text: str, top_k: int = 20) -> list[dict[str, Any]]:
    """Semantic top-k open tenders. Empty when the backend has no vector search."""
    q = (await embed([query_text]))[0]
    col = get_db()[COLLECTION]
    try:
        return [
            {"id": doc["_id"], "score": doc["score"]}
            async for doc in col.aggregate(search_pipeline(q, top_k))
        ]
    except OperationFailure as exc:
        # plain mongod has no $vectorSearch; matching falls back to CPV candidates
        logger.error("vector search unavailable, semantic candidates skipped: %s", exc)
        return []


def _metadata(doc: dict[str, Any]) -> dict[str, Any]:
    """Flat view the matcher scores against (same keys as the old Chroma metadata)."""
    return {
        "title": doc.get("title", ""),
        "cpv": ",".join(doc.get("cpv_codes") or []),
        "nuts": ",".join(doc.get("nuts") or []),
        "budget": str(doc["budget"]) if doc.get("budget") else "",
        "deadline": doc.get("deadline", ""),
        "status": doc.get("status", "open"),
        "description": doc.get("description", ""),
        "exclusion_flags": ",".join(doc.get("exclusion_flags") or []),
    }


async def semantic_scores(
    query_text: str | None, tender_ids: list[str]
) -> dict[str, dict[str, Any]]:
    """Cosine similarity of the query to each given tender, plus its metadata.

    Tenders without a vector from the current model are left out. No query gives similarity 0.
    """
    if not tender_ids:
        return {}
    col = get_db()[COLLECTION]
    filt = {"_id": {"$in": tender_ids}, MODEL_FIELD: current_model()}
    docs = [doc async for doc in col.find(filt)]
    if not docs:
        return {}
    if query_text:
        q = (await embed([query_text]))[0]
        sims = cosine([d[VECTOR_FIELD] for d in docs], q).tolist()
    else:
        sims = [0.0] * len(docs)
    return {
        d["_id"]: {"metadata": _metadata(d), "similarity": float(s)} for d, s in zip(docs, sims)
    }
