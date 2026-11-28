from datetime import UTC, datetime

from app.models.tender import Tender, TenderStatus
from app.repositories.mongo import get_db

COLLECTION = "tenders"


async def get_tender(tender_id: str) -> Tender | None:
    doc = await get_db()[COLLECTION].find_one({"_id": tender_id})
    if doc is None:
        return None
    doc["id"] = doc.pop("_id")
    return Tender(**doc)


async def get_tenders_by_ids(tender_ids: list[str]) -> dict[str, Tender]:
    if not tender_ids:
        return {}
    cursor = get_db()[COLLECTION].find({"_id": {"$in": tender_ids}})
    found: dict[str, Tender] = {}
    async for doc in cursor:
        doc["id"] = doc.pop("_id")
        found[doc["id"]] = Tender(**doc)
    return found


async def upsert_tender(tender: Tender, vector: dict | None = None) -> Tender:
    """Replace the tender document. Pass `vector` (embedding fields) to keep it in the same write."""
    doc = tender.model_dump()
    doc["_id"] = doc.pop("id")
    if doc.get("budget") is not None:
        doc["budget"] = str(doc["budget"])
    if doc.get("deadline"):
        doc["deadline"] = tender.deadline.isoformat()
        # numeric copy for the vector search filter, which has no ISO-string range
        doc["deadline_ts"] = int(tender.deadline.timestamp())
    if vector:
        doc.update(vector)
    await get_db()[COLLECTION].replace_one({"_id": doc["_id"]}, doc, upsert=True)
    return tender


async def list_tenders(
    status: TenderStatus | None = None,
    cpv: str | None = None,
    limit: int = 100,
) -> list[Tender]:
    query: dict = {}
    if status:
        query["status"] = status.value
    if cpv:
        query["cpv_codes"] = cpv
    cursor = get_db()[COLLECTION].find(query).limit(limit)
    results = []
    async for doc in cursor:
        doc["id"] = doc.pop("_id")
        results.append(Tender(**doc))
    return results


async def delete_superseded(tender: Tender) -> list[str]:
    """Remove older notices of the same procedure. Returns the deleted ids."""
    if not tender.procedure_id:
        return []
    col = get_db()[COLLECTION]
    filt = {"procedure_id": tender.procedure_id, "_id": {"$ne": tender.id}}
    ids = [doc["_id"] async for doc in col.find(filt, {"_id": 1})]
    if ids:
        await col.delete_many({"_id": {"$in": ids}})
    return ids


async def find_open_tender_ids(filt: dict, limit: int) -> list[str]:
    # status is set at ingest time and goes stale; the deadline is the truth
    now = datetime.now(UTC).isoformat()
    query = {"$and": [{"status": TenderStatus.OPEN.value}, {"deadline": {"$gt": now}}, filt]}
    cursor = get_db()[COLLECTION].find(query, {"_id": 1}).limit(limit)
    return [doc["_id"] async for doc in cursor]
