from __future__ import annotations

import logging
from datetime import UTC, datetime
from decimal import Decimal

from app.core.exceptions import MatchingError
from app.core.settings import settings
from app.matching.cpv import cpv_candidate_filter, cpv_coverage, nuts_related
from app.matching.eligibility import engine
from app.models.company import CompanyProfile
from app.models.match import EligibilityCheck, MatchResult
from app.models.tender import Tender, TenderStatus
from app.repositories.tenders import find_open_tender_ids
from app.vectorstore.chroma import query_tenders, semantic_scores

NO_CPV_OVERLAP = "καμία επικάλυψη CPV"
LOW_CPV_COVERAGE = "μικρή επικάλυψη CPV"
LOW_RELEVANCE = "χαμηλή συνάφεια με τις δυνατότητες"
DEADLINE_PASSED = "η προθεσμία έχει λήξει"
NOT_OPEN = "ο διαγωνισμός δεν είναι ανοιχτός"

logger = logging.getLogger(__name__)


def _build_query(profile: CompanyProfile) -> str | None:
    """Free-text capabilities only; codes are handled by the rules. None = no semantic signal."""
    tags = [t.strip() for t in profile.capacity_tags if t.strip()]
    return ", ".join(tags) if tags else None


def _split(csv: str) -> list[str]:
    return [c.strip() for c in csv.split(",") if c.strip()]


def _cpv_overlap(profile_cpvs: list[str], tender_cpv_str: str) -> int:
    return cpv_coverage(profile_cpvs, _split(tender_cpv_str))[0]


def _nuts_match(profile_regions: list[str], tender_nuts_str: str) -> bool:
    return nuts_related(profile_regions, _split(tender_nuts_str))


def _budget_feasible(budget_str: str, turnover: Decimal, factor: float) -> bool:
    if not budget_str:
        return True
    try:
        budget = Decimal(budget_str)
        return budget <= turnover * Decimal(str(factor))
    except Exception:
        return True


def _deadline_future(deadline_str: str) -> bool:
    try:
        dl = datetime.fromisoformat(deadline_str)
        if dl.tzinfo is None:
            dl = dl.replace(tzinfo=UTC)
        return dl > datetime.now(UTC)
    except Exception:
        return False


def _rule_score_and_reasons(
    profile: CompanyProfile,
    meta: dict,
) -> tuple[float, list[str], EligibilityCheck]:
    reasons: list[str] = []
    failed: list[str] = []
    warnings: list[str] = []

    # hard criteria
    if not _deadline_future(meta.get("deadline", "")):
        failed.append(DEADLINE_PASSED)
    elif meta.get("status", "open") != "open":
        failed.append(NOT_OPEN)
    overlap, cpv_ratio = cpv_coverage(profile.cpv_codes, _split(meta.get("cpv", "")))
    if overlap == 0:
        failed.append(NO_CPV_OVERLAP)
    elif cpv_ratio < settings.min_cpv_coverage:
        failed.append(f"{LOW_CPV_COVERAGE} ({cpv_ratio:.0%} του αντικειμένου)")

    passed = len(failed) == 0

    # soft criteria
    score = 0.0

    score += 0.5 * cpv_ratio
    if cpv_ratio > 0:
        codes = "κοινός κωδικός" if overlap == 1 else "κοινοί κωδικοί"
        reasons.append(f"{overlap} {codes} CPV ({cpv_ratio:.0%} του αντικειμένου)")

    nuts_hit = _nuts_match(profile.regions, meta.get("nuts", ""))
    score += 0.3 * (1.0 if nuts_hit else 0.0)
    if nuts_hit:
        reasons.append("ίδια περιφέρεια (NUTS)")
    else:
        warnings.append("εκτός περιφερειών δραστηριότητας")

    feasible = _budget_feasible(
        meta.get("budget", ""),
        profile.annual_turnover,
        settings.budget_feasibility_factor,
    )
    score += 0.2 * (1.0 if feasible else 0.0)
    if feasible:
        reasons.append("προϋπολογισμός εντός δυνατοτήτων")
    else:
        warnings.append("ο προϋπολογισμός ίσως ξεπερνά τις δυνατότητες")

    eligibility = EligibilityCheck(passed=passed, failed_criteria=failed, warnings=warnings)
    return score, reasons, eligibility


def _meta_to_tender(tid: str, meta: dict) -> Tender:
    cpv_codes = [c.strip() for c in meta.get("cpv", "").split(",") if c.strip()]
    nuts = [n.strip() for n in meta.get("nuts", "").split(",") if n.strip()]
    exclusion_flags = [f.strip() for f in meta.get("exclusion_flags", "").split(",") if f.strip()]

    budget_str = meta.get("budget", "")
    budget = Decimal(budget_str) if budget_str else None

    deadline_str = meta.get("deadline", "")
    try:
        deadline = datetime.fromisoformat(deadline_str)
        if deadline.tzinfo is None:
            deadline = deadline.replace(tzinfo=UTC)
    except (ValueError, TypeError):
        deadline = datetime.now(UTC)

    status_str = meta.get("status", "open")
    try:
        status = TenderStatus(status_str)
    except ValueError:
        status = TenderStatus.OPEN

    return Tender(
        id=tid,
        source="TED",
        title=meta.get("title", ""),
        cpv_codes=cpv_codes,
        nuts=nuts,
        budget=budget,
        deadline=deadline,
        description=meta.get("description", ""),
        exclusion_flags=exclusion_flags,
        status=status,
    )


async def _candidate_ids(profile: CompanyProfile, query: str | None) -> list[str]:
    """CPV-related open tenders (by prefix) plus the semantic top-k."""
    by_cpv = await find_open_tender_ids(
        cpv_candidate_filter(profile.cpv_codes), limit=settings.match_max_candidates
    )
    open_only = {"deadline_ts": {"$gt": int(datetime.now(UTC).timestamp())}}
    by_text = (
        [c["id"] for c in query_tenders(query, top_k=settings.match_top_k, where=open_only)]
        if query
        else []
    )
    return list(dict.fromkeys([*by_cpv, *by_text]))


async def run_matching(profile: CompanyProfile) -> list[MatchResult]:
    query = _build_query(profile)
    try:
        ids = await _candidate_ids(profile, query)
        scored = semantic_scores(query, ids)
    except Exception as exc:
        raise MatchingError(f"candidate retrieval failed: {exc}") from exc

    missing = len(ids) - len(scored)
    if missing:
        logger.warning("%d candidate tender(s) have no embedding; reindex needed", missing)

    results: list[MatchResult] = []
    for tid, candidate in scored.items():
        meta = candidate["metadata"]
        semantic_score = max(0.0, candidate["similarity"]) if query else 0.0

        rule_score, reasons, base_eligibility = _rule_score_and_reasons(profile, meta)

        tender = _meta_to_tender(tid, meta)
        engine_eligibility = engine.check(profile, tender)

        warnings = base_eligibility.warnings + engine_eligibility.warnings
        # semantic similarity already measures capability fit, synonyms included
        if query and semantic_score < settings.semantic_warn_below:
            warnings.append(LOW_RELEVANCE)

        # Merge phase-1 checks with the declarative engine result
        merged_passed = base_eligibility.passed and engine_eligibility.passed
        merged = EligibilityCheck(
            passed=merged_passed,
            failed_criteria=base_eligibility.failed_criteria + engine_eligibility.failed_criteria,
            warnings=warnings,
            rule_version=engine_eligibility.rule_version,
        )

        if query:
            final_score = (
                settings.weight_semantic * semantic_score + settings.weight_rule * rule_score
            )
        else:
            final_score = rule_score
        results.append(
            MatchResult(
                tender_id=tid,
                company_id=profile.id,
                score=final_score,
                semantic_score=semantic_score,
                rule_score=rule_score,
                reasons=reasons,
                eligibility=merged,
            )
        )

    # Passed candidates first (by score desc), disqualified sorted to bottom
    results.sort(key=lambda r: (not r.eligibility.passed, -r.score))
    return results
