from app.matching.cpv import (
    cpv_ancestors,
    cpv_candidate_filter,
    cpv_coverage,
    cpv_relation,
    cpv_root,
    nuts_related,
)


def test_cpv_root_strips_level_zeros_and_check_digit():
    assert cpv_root("72262000") == "72262"
    assert cpv_root("72000000-8") == "72"
    assert cpv_root("09000000") == "09"


def test_cpv_ancestors():
    assert cpv_ancestors("80533100") == ["80533000", "80530000", "80500000"]
    assert cpv_ancestors("72000000") == []
    assert cpv_ancestors("72200000") == []


def test_cpv_relation_descendant_full_ancestor_half_sibling_none():
    assert cpv_relation("72000000", "72262000") == 1.0
    assert cpv_relation("72262000", "72262000") == 1.0
    assert cpv_relation("72262000", "72200000") == 0.5
    assert cpv_relation("72262000", "72212000") == 0.0
    assert cpv_relation("48000000", "45000000") == 0.0


def test_division_is_too_broad_to_be_an_ancestor_hit():
    # office supplies supplier vs a "30000000 office machinery and computers" tender
    assert cpv_relation("30192000", "30000000") == 0.0
    assert cpv_relation("30192000", "30100000") == 0.5
    assert cpv_relation("30000000", "30192000") == 1.0


def test_cpv_coverage_is_share_of_tender_scope():
    hits, ratio = cpv_coverage(["72000000"], ["72212000", "79111000", "72267000", "30200000"])
    assert hits == 2
    assert ratio == 0.5


def test_cpv_coverage_takes_best_relation_per_tender_code():
    hits, ratio = cpv_coverage(["72262000", "72000000"], ["72200000"])
    assert (hits, ratio) == (1, 1.0)


def test_cpv_coverage_empty_tender():
    assert cpv_coverage(["72000000"], []) == (0, 0.0)


def test_cpv_candidate_filter():
    filt = cpv_candidate_filter(["72000000", "72262000", "80533100"])
    regex, anc = filt["$or"]
    assert regex == {"cpv_codes": {"$regex": "^(72|72262|805331)"}}
    assert "80500000" in anc["cpv_codes"]["$in"]
    assert "72200000" in anc["cpv_codes"]["$in"]


def test_cpv_candidate_filter_empty_profile_matches_nothing():
    assert cpv_candidate_filter([]) == {"_id": {"$exists": False}}


def test_nuts_related_is_hierarchical():
    assert nuts_related(["EL303"], ["EL30"])
    assert nuts_related(["EL30"], ["EL303"])
    assert nuts_related(["EL303"], ["EL"])
    assert not nuts_related(["EL303"], ["EL304"])
    assert not nuts_related(["EL303"], ["DE111"])
