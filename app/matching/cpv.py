"""Hierarchical CPV matching.

A CPV code is 8 digits (plus an optional check digit); trailing zeros mark the
level, e.g. 72000000 is division 72 and 72262000 sits under 7226 and 722.
"""

from __future__ import annotations

# Tender code inside a profile category is a full hit; a tender broader than
# the profile code (profile is a niche of it) counts half.
ANCESTOR_WEIGHT = 0.5
# A division (30000000 "office machinery and computers") is too broad to say anything
# about a niche profile code (30192000 office supplies); ancestors start at group level.
MIN_ANCESTOR_DIGITS = 3


def cpv_root(code: str) -> str:
    digits = code.strip().split("-")[0][:8]
    root = digits.rstrip("0")
    # divisions like 03000000 / 09000000 keep two digits
    return root if len(root) >= 2 else digits[:2]


def cpv_ancestors(code: str) -> list[str]:
    """Full 8-digit codes of every broader level down to group, excluding the code itself."""
    root = cpv_root(code)
    return [root[:n].ljust(8, "0") for n in range(len(root) - 1, MIN_ANCESTOR_DIGITS - 1, -1)]


def cpv_relation(profile_code: str, tender_code: str) -> float:
    p, t = cpv_root(profile_code), cpv_root(tender_code)
    if t.startswith(p):
        return 1.0
    if p.startswith(t) and len(t) >= MIN_ANCESTOR_DIGITS:
        return ANCESTOR_WEIGHT
    return 0.0


def cpv_coverage(profile_cpvs: list[str], tender_cpvs: list[str]) -> tuple[int, float]:
    """(tender codes related to the profile, weighted share of the tender's codes covered)."""
    if not tender_cpvs:
        return 0, 0.0
    weights = [max((cpv_relation(p, t) for p in profile_cpvs), default=0.0) for t in tender_cpvs]
    hits = sum(1 for w in weights if w > 0)
    return hits, sum(weights) / len(tender_cpvs)


def cpv_candidate_filter(profile_cpvs: list[str]) -> dict:
    """Mongo filter on `cpv_codes` for tenders related to any profile code."""
    roots = sorted({cpv_root(c) for c in profile_cpvs if c.strip()})
    if not roots:
        return {"_id": {"$exists": False}}
    ancestors = sorted({a for c in profile_cpvs if c.strip() for a in cpv_ancestors(c)})
    clauses: list[dict] = [{"cpv_codes": {"$regex": "^(" + "|".join(roots) + ")"}}]
    if ancestors:
        clauses.append({"cpv_codes": {"$in": ancestors}})
    return {"$or": clauses}


def nuts_related(profile_regions: list[str], tender_nuts: list[str]) -> bool:
    """NUTS is hierarchical by prefix too (EL3 > EL30 > EL303)."""
    for p in profile_regions:
        for t in tender_nuts:
            p_, t_ = p.strip().upper(), t.strip().upper()
            if p_ and t_ and (p_.startswith(t_) or t_.startswith(p_)):
                return True
    return False
