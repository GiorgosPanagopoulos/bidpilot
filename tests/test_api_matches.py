"""Matches come back with their tender, so the UI never has to look it up."""

from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock, patch

from app.models.match import EligibilityCheck, MatchResult
from app.models.tender import Tender
from app.repositories.matches import replace_matches
from app.repositories.tenders import upsert_tender
from tests.api_fixtures import bearer


def _match(tender_id: str, score: float = 0.5) -> MatchResult:
    return MatchResult(
        tender_id=tender_id,
        company_id="acme",
        score=score,
        semantic_score=score,
        rule_score=score,
        eligibility=EligibilityCheck(passed=True),
    )


async def _tender(tender_id: str, title: str) -> None:
    await upsert_tender(
        Tender(id=tender_id, source="TED", title=title, deadline=datetime(2026, 12, 1, tzinfo=UTC))
    )


async def test_list_matches_embeds_tender(api, make_user):
    _, token = await make_user("acme", "member")
    await _tender("t1", "Ανάπτυξη λογισμικού")
    await replace_matches("acme", [_match("t1"), _match("gone")])

    res = await api.get("/matches?company_id=acme", headers=bearer(token))

    assert res.status_code == 200
    by_id = {m["tender_id"]: m for m in res.json()}
    assert by_id["t1"]["tender"]["title"] == "Ανάπτυξη λογισμικού"
    assert by_id["gone"]["tender"] is None


async def test_run_matches_embeds_tender(api, make_user):
    _, token = await make_user("acme", "member")
    await _tender("t1", "Συντήρηση συστημάτων")

    with patch("app.api.routers.matches.run_matching", new=AsyncMock(return_value=[_match("t1")])):
        res = await api.post("/matches/run?company_id=acme", headers=bearer(token))

    assert res.status_code == 200
    assert res.json()[0]["tender"]["title"] == "Συντήρηση συστημάτων"
