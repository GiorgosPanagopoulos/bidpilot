from app.models.match import MatchResult
from app.repositories.mongo import get_db

COLLECTION = "matches"


async def upsert_match(match: MatchResult) -> MatchResult:
    key = {"tender_id": match.tender_id, "company_id": match.company_id}
    doc = match.model_dump()
    await get_db()[COLLECTION].replace_one(key, doc, upsert=True)
    return match


async def replace_matches(company_id: str, matches: list[MatchResult]) -> None:
    """Make the latest run the only stored result set for the company."""
    col = get_db()[COLLECTION]
    await col.delete_many({"company_id": company_id})
    for m in matches:
        await upsert_match(m)


async def list_matches(company_id: str) -> list[MatchResult]:
    cursor = get_db()[COLLECTION].find({"company_id": company_id})
    results = []
    async for doc in cursor:
        doc.pop("_id", None)
        results.append(MatchResult(**doc))
    # same order as /matches/run: eligible first, then by score
    results.sort(key=lambda r: (not r.eligibility.passed, -r.score))
    return results
