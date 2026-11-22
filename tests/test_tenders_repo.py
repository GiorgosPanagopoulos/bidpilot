from datetime import UTC, datetime, timedelta

from app.models.tender import Tender, TenderStatus
from app.repositories.tenders import delete_superseded, find_open_tender_ids, upsert_tender


def _tender(tid: str, procedure: str = "", days: int = 20) -> Tender:
    return Tender(
        id=tid,
        source="TED",
        procedure_id=procedure,
        title=tid,
        deadline=datetime.now(UTC) + timedelta(days=days),
    )


async def test_delete_superseded_removes_older_notices_of_same_procedure(fake_db):
    for t in (_tender("old", "p1"), _tender("other", "p2"), _tender("new", "p1")):
        await upsert_tender(t)

    deleted = await delete_superseded(_tender("new", "p1"))

    assert deleted == ["old"]
    assert {d["_id"] for d in fake_db["tenders"].docs} == {"other", "new"}


async def test_delete_superseded_ignores_tenders_without_procedure(fake_db):
    await upsert_tender(_tender("a"))
    await upsert_tender(_tender("b"))

    assert await delete_superseded(_tender("b")) == []
    assert len(fake_db["tenders"].docs) == 2


async def test_open_ids_skip_expired_even_if_status_is_stale(fake_db):
    # status "open" was set at ingest; the deadline has passed since
    await upsert_tender(_tender("live"))
    await upsert_tender(
        _tender("expired", days=-1).model_copy(update={"status": TenderStatus.OPEN})
    )

    assert await find_open_tender_ids({}, limit=10) == ["live"]
