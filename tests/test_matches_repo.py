from app.models.match import EligibilityCheck, MatchResult
from app.repositories.matches import list_matches, replace_matches, upsert_match


def _m(tid: str, score: float, passed: bool, company: str = "c1") -> MatchResult:
    return MatchResult(
        tender_id=tid,
        company_id=company,
        score=score,
        semantic_score=0.0,
        rule_score=score,
        reasons=[],
        eligibility=EligibilityCheck(passed=passed),
    )


async def test_replace_drops_stale_matches_of_that_company_only(fake_db):
    await upsert_match(_m("old", 0.9, True))
    await upsert_match(_m("other-co", 0.5, True, company="c2"))
    await replace_matches("c1", [_m("new", 0.4, True)])

    assert [m.tender_id for m in await list_matches("c1")] == ["new"]
    assert [m.tender_id for m in await list_matches("c2")] == ["other-co"]


async def test_list_puts_eligible_first_then_score(fake_db):
    await replace_matches(
        "c1", [_m("failed-high", 0.9, False), _m("ok-low", 0.3, True), _m("ok-high", 0.6, True)]
    )
    assert [m.tender_id for m in await list_matches("c1")] == ["ok-high", "ok-low", "failed-high"]
