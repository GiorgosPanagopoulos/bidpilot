import json
from datetime import UTC, datetime

import httpx
import pytest

from app.ingestion import ted
from app.ingestion.ted import TEDSource, latest_per_procedure


def _notice(number: str, procedure: str = "", date: str = "2026-11-01+01:00") -> dict:
    return {
        "publication-number": number,
        "procedure-identifier": procedure,
        "publication-date": date,
    }


def test_latest_per_procedure_keeps_newest_republication():
    old = _notice("754313-2026", "p1", "2026-10-30+01:00")
    new = _notice("760215-2026", "p1", "2026-11-02+01:00")
    other = _notice("700000-2026", "p2")

    kept = latest_per_procedure([new, other, old])

    assert {n["publication-number"] for n in kept} == {"760215-2026", "700000-2026"}


def test_latest_per_procedure_same_day_uses_publication_number():
    a = _notice("100-2026", "p1")
    b = _notice("200-2026", "p1")

    assert latest_per_procedure([b, a]) == [b]


def test_notices_without_procedure_are_kept_apart():
    kept = latest_per_procedure([_notice("1-2026"), _notice("2-2026")])

    assert len(kept) == 2


def test_normalize_keeps_procedure_id(ted_notice_payload):
    raw = ted.RawTender(source=ted.TenderSource.TED, payload=ted_notice_payload)

    assert TEDSource().normalize(raw).procedure_id == "0a1b2c3d-0000-4000-8000-000000000001"


@pytest.fixture()
def paged_ted(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    """TED stub with 5 notices served 2 per page; records the pages asked for."""
    monkeypatch.setattr(ted, "_PAGE_LIMIT", 2)
    pages: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        page = json.loads(request.content)["page"]
        pages.append(page)
        numbers = [f"{i}-2026" for i in range(1, 6)][(page - 1) * 2 : page * 2]
        notices = [_notice(n, f"p{n}") for n in numbers]
        return httpx.Response(200, json={"notices": notices, "totalNoticeCount": 5})

    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        ted.httpx,
        "AsyncClient",
        lambda **kw: real_client(transport=httpx.MockTransport(handler), **kw),
    )
    return pages


async def test_fetch_walks_all_pages(paged_ted):
    raws = await TEDSource(base_url="http://ted.test").fetch(datetime(2026, 11, 1, tzinfo=UTC))

    assert paged_ted == [1, 2, 3]
    assert len(raws) == 5


async def test_fetch_stops_at_page_cap(paged_ted, monkeypatch):
    monkeypatch.setattr(ted, "_MAX_PAGES", 2)

    raws = await TEDSource(base_url="http://ted.test").fetch(datetime(2026, 11, 1, tzinfo=UTC))

    assert paged_ted == [1, 2]
    assert len(raws) == 4
