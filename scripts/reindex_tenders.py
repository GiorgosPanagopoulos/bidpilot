"""Rebuild the Chroma tender collection from MongoDB.

    python scripts/reindex_tenders.py

Run after changing the embedding model or the distance space (COLLECTION_NAME bump).
Drops the current and legacy tender collections first.
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.models.tender import Tender  # noqa: E402
from app.repositories.mongo import close_client, get_db  # noqa: E402
from app.repositories.tenders import COLLECTION  # noqa: E402
from app.vectorstore.chroma import COLLECTION_NAME, reset_collection, upsert_tender_embedding  # noqa: E402


async def main() -> int:
    # read Mongo first so a bad connection never leaves Chroma empty
    docs = [doc async for doc in get_db()[COLLECTION].find({})]
    await close_client()
    if not docs:
        print("no tenders in MongoDB, collection left untouched", file=sys.stderr)
        return 1

    reset_collection()
    count = failed = 0
    for doc in docs:
        doc["id"] = doc.pop("_id")
        try:
            upsert_tender_embedding(Tender(**doc))
            count += 1
        except Exception as exc:
            failed += 1
            print(f"skip {doc['id']}: {exc}", file=sys.stderr)
    print(f"{COLLECTION_NAME}: {count} tenders indexed, {failed} skipped")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
