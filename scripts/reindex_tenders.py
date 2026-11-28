"""Re-embed every tender in MongoDB and make sure the Atlas vector index exists.

    python scripts/reindex_tenders.py

Run after changing EMBEDDING_MODEL, and once on a new Atlas database.
Also strips the country prefix from TED titles stored before clean_title existed.
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pymongo.errors import OperationFailure  # noqa: E402

from app.ingestion.ted import clean_title  # noqa: E402
from app.models.tender import Tender  # noqa: E402
from app.repositories.mongo import close_client, get_db  # noqa: E402
from app.repositories.tenders import COLLECTION  # noqa: E402
from app.vectorstore.embeddings import current_model  # noqa: E402
from app.vectorstore.tender_vectors import (  # noqa: E402
    INDEX_NAME,
    ensure_vector_index,
    vector_fields,
)


async def main() -> int:
    col = get_db()[COLLECTION]
    docs = [doc async for doc in col.find({}, {"embedding": 0})]
    if not docs:
        print("no tenders in MongoDB", file=sys.stderr)
        await close_client()
        return 1

    count = failed = renamed = 0
    for doc in docs:
        update: dict = {}
        title = clean_title(doc.get("title", ""))
        if title != doc.get("title"):
            update["title"] = doc["title"] = title
            renamed += 1
        doc["id"] = doc.pop("_id")
        try:
            tender = Tender(**doc)
            update["deadline_ts"] = int(tender.deadline.timestamp())
            update |= await vector_fields(tender)
            await col.update_one({"_id": tender.id}, {"$set": update})
            count += 1
        except Exception as exc:
            failed += 1
            print(f"skip {doc['id']}: {exc}", file=sys.stderr)

    try:
        index_state = await ensure_vector_index()
    except OperationFailure as exc:
        index_state = f"not available ({exc.code}); plain mongod has no vector search"
    await close_client()
    print(
        f"{current_model()}: {count} tenders embedded, {failed} skipped, {renamed} titles cleaned; "
        f"index {INDEX_NAME}: {index_state}"
    )
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
