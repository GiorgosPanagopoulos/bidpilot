from fastapi import APIRouter, Depends, Query

from app.api.deps import ensure_own_company, get_current_user, require_writer
from app.matching.eligibility import engine
from app.matching.matcher import run_matching
from app.models.match import MatchResult, MatchView
from app.models.user import User
from app.repositories.audit import fire_and_forget
from app.repositories.companies import get_company
from app.repositories.matches import list_matches, replace_matches
from app.repositories.tenders import get_tenders_by_ids
from app.services.demo_quota import consume_match_quota, refund_match_quota

router = APIRouter(prefix="/matches", tags=["matches"])


async def _with_tenders(results: list[MatchResult]) -> list[MatchView]:
    tenders = await get_tenders_by_ids(list({r.tender_id for r in results}))
    return [MatchView(**r.model_dump(), tender=tenders.get(r.tender_id)) for r in results]


@router.post("/run", response_model=list[MatchView])
async def compute_matches(
    company_id: str = Query(...),
    user: User = Depends(require_writer),
) -> list[MatchView]:
    ensure_own_company(company_id, user)
    profile = await get_company(company_id)
    charged_day = await consume_match_quota(user)
    try:
        results = await run_matching(profile)
    except Exception:
        if charged_day is not None:
            await refund_match_quota(user, charged_day)
        raise
    await replace_matches(company_id, results)
    fire_and_forget(
        "matches.run",
        {"company_id": company_id, "count": len(results), "rule_version": engine.rule_version},
    )
    return await _with_tenders(results)


@router.get("", response_model=list[MatchView])
async def get_matches(
    company_id: str = Query(...),
    user: User = Depends(get_current_user),
) -> list[MatchView]:
    ensure_own_company(company_id, user)
    return await _with_tenders(await list_matches(company_id))
