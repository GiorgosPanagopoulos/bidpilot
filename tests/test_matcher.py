from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.matching.matcher import (
    DEADLINE_PASSED,
    LOW_CPV_COVERAGE,
    NO_CPV_OVERLAP,
    _budget_feasible,
    _cpv_overlap,
    _deadline_future,
    _nuts_match,
    _rule_score_and_reasons,
)


def test_cpv_overlap_partial():
    assert _cpv_overlap(["45000000", "72000000"], "45000000,99000000") == 1


def test_cpv_overlap_none():
    assert _cpv_overlap(["45000000"], "72000000") == 0


def test_cpv_overlap_full():
    assert _cpv_overlap(["45000000", "72000000"], "45000000,72000000") == 2


def test_nuts_match_hit():
    assert _nuts_match(["EL30", "EL41"], "EL30,DE111") is True


def test_nuts_match_miss():
    assert _nuts_match(["EL30"], "DE111") is False


def test_budget_feasible_within():
    assert _budget_feasible("2000000", Decimal("5000000"), 2.0) is True


def test_budget_feasible_over():
    assert _budget_feasible("15000000", Decimal("5000000"), 2.0) is False


def test_budget_feasible_empty():
    assert _budget_feasible("", Decimal("5000000"), 2.0) is True


def test_deadline_future():
    future = (datetime.now(UTC) + timedelta(days=10)).isoformat()
    assert _deadline_future(future) is True


def test_deadline_past():
    past = (datetime.now(UTC) - timedelta(days=1)).isoformat()
    assert _deadline_future(past) is False


def test_rule_score_open_tender(sample_company, open_tender_meta):
    rule_score, reasons, eligibility = _rule_score_and_reasons(sample_company, open_tender_meta)
    assert eligibility.passed is True
    assert rule_score > 0.0
    assert any("CPV" in r for r in reasons)


def test_rule_score_deadline_failed(sample_company, closed_tender_meta):
    _, _, eligibility = _rule_score_and_reasons(sample_company, closed_tender_meta)
    assert eligibility.passed is False
    assert DEADLINE_PASSED in eligibility.failed_criteria


def test_rule_score_no_cpv(sample_company, open_tender_meta):
    meta = {**open_tender_meta, "cpv": "99999999"}
    _, _, eligibility = _rule_score_and_reasons(sample_company, meta)
    assert eligibility.passed is False
    assert NO_CPV_OVERLAP in eligibility.failed_criteria


def test_rule_score_low_cpv_coverage_fails(sample_company, open_tender_meta):
    # one related code among ten (food supply with a stray stationery line)
    meta = {**open_tender_meta, "cpv": ",".join(["72000000"] + [f"1500000{i}" for i in range(9)])}
    _, _, eligibility = _rule_score_and_reasons(sample_company, meta)
    assert eligibility.passed is False
    assert any(c.startswith(LOW_CPV_COVERAGE) for c in eligibility.failed_criteria)
    assert NO_CPV_OVERLAP not in eligibility.failed_criteria


def test_rule_score_coverage_at_threshold_passes(sample_company, open_tender_meta):
    meta = {**open_tender_meta, "cpv": "72000000,15000000,15100000,15200000,15300000"}
    _, _, eligibility = _rule_score_and_reasons(sample_company, meta)
    assert eligibility.passed is True
