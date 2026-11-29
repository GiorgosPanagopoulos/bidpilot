from unittest.mock import AsyncMock, patch

from app.ingestion.scheduler import rematch_companies
from app.models.company import CompanyProfile
from app.models.match import EligibilityCheck, MatchResult
from app.repositories.companies import list_company_ids, upsert_company
from app.repositories.matches import list_matches


def _m(tid: str, company: str) -> MatchResult:
    return MatchResult(
        tender_id=tid,
        company_id=company,
        score=0.5,
        semantic_score=0.0,
        rule_score=0.5,
        reasons=[],
        eligibility=EligibilityCheck(passed=True),
    )


async def test_list_company_ids(fake_db, sample_company: CompanyProfile):
    await upsert_company(sample_company)
    await upsert_company(sample_company.model_copy(update={"id": "comp-002"}))
    assert sorted(await list_company_ids()) == ["comp-001", "comp-002"]


async def test_one_failing_company_does_not_block_the_rest(fake_db, sample_company):
    await upsert_company(sample_company.model_copy(update={"id": "bad"}))
    await upsert_company(sample_company.model_copy(update={"id": "good"}))

    async def fake_run(profile: CompanyProfile) -> list[MatchResult]:
        if profile.id == "bad":
            raise RuntimeError("boom")
        return [_m("t1", profile.id), _m("t2", profile.id)]

    with patch("app.ingestion.scheduler.run_matching", AsyncMock(side_effect=fake_run)):
        counts, failed = await rematch_companies()

    assert counts == {"good": 2}
    assert failed == ["bad"]
    assert [m.tender_id for m in await list_matches("good")] == ["t1", "t2"]


async def test_no_companies_is_a_noop(fake_db):
    assert await rematch_companies() == ({}, [])
