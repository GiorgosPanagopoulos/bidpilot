from datetime import UTC, datetime, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock, patch

import chromadb
import pytest
from chromadb import Documents, EmbeddingFunction, Embeddings

from app.matching import matcher
from app.models.company import CompanyProfile
from app.models.tender import Tender
from app.vectorstore import chroma


class _KeywordEF(EmbeddingFunction[Documents]):
    """Deterministic 3-d embedding: counts of software / road / training words."""

    VOCAB = (("λογισμικ", "software"), ("οδο", "road"), ("κατάρτισ", "training"))

    def __init__(self) -> None:
        pass

    def __call__(self, input: Documents) -> Embeddings:
        out = []
        for text in input:
            t = text.lower()
            out.append([float(sum(t.count(w) for w in ws)) + 0.01 for ws in self.VOCAB])
        return out  # type: ignore[return-value]

    @staticmethod
    def name() -> str:
        return "keyword-test"


@pytest.fixture()
def mem_chroma(monkeypatch):
    client = chromadb.EphemeralClient()
    for c in client.list_collections():
        client.delete_collection(c.name)
    monkeypatch.setattr(chroma, "_client", client)
    monkeypatch.setattr(chroma, "_collection", None)
    monkeypatch.setattr(chroma, "_embedding_fn", _KeywordEF())
    yield client
    monkeypatch.setattr(chroma, "_collection", None)


def _tender(tid: str, title: str, cpvs: list[str]) -> Tender:
    return Tender(
        id=tid,
        source="TED",
        title=title,
        cpv_codes=cpvs,
        nuts=["EL30"],
        budget=Decimal("100000"),
        deadline=datetime.now(UTC) + timedelta(days=20),
        description="",
    )


def test_collection_uses_cosine_space(mem_chroma):
    col = chroma.reset_collection()
    assert col.configuration["hnsw"]["space"] == "cosine"


def test_reset_drops_other_tender_collections_only(mem_chroma):
    for name in ("tenders", "tenders_v2", "tender_docs"):
        mem_chroma.create_collection(name)
    chroma.reset_collection()
    names = {c.name for c in mem_chroma.list_collections()}
    assert names == {chroma.COLLECTION_NAME, "tender_docs"}


def test_semantic_scores_are_cosine_similarities(mem_chroma):
    chroma.reset_collection()
    chroma.upsert_tender_embedding(_tender("a", "Ανάπτυξη λογισμικού", ["72262000"]))
    chroma.upsert_tender_embedding(_tender("b", "Συντήρηση οδοστρώματος", ["45233000"]))
    scores = chroma.semantic_scores("software λογισμικό", ["a", "b", "missing"])
    assert set(scores) == {"a", "b"}
    assert scores["a"]["similarity"] > 0.9
    assert scores["a"]["similarity"] > scores["b"]["similarity"]
    assert scores["a"]["metadata"]["cpv"] == "72262000"


def _profile(tags: list[str]) -> CompanyProfile:
    return CompanyProfile(
        id="c1",
        name="Demo",
        cpv_codes=["72000000"],
        regions=["EL303"],
        annual_turnover=Decimal("1000000"),
        capacity_tags=tags,
    )


def test_build_query_uses_tags_only():
    assert matcher._build_query(_profile(["software", " ", "ERP"])) == "software, ERP"
    assert matcher._build_query(_profile([])) is None


async def test_run_matching_without_tags_is_rule_only(mem_chroma):
    chroma.reset_collection()
    chroma.upsert_tender_embedding(_tender("it", "Υπηρεσίες ανάπτυξης λογισμικού", ["72262000"]))
    query = patch.object(matcher, "query_tenders")
    with (
        patch.object(matcher, "find_open_tender_ids", AsyncMock(return_value=["it"])),
        query as query_mock,
    ):
        results = await matcher.run_matching(_profile([]))

    query_mock.assert_not_called()
    assert [r.tender_id for r in results] == ["it"]
    assert results[0].semantic_score == 0.0
    assert results[0].score == results[0].rule_score


async def test_run_matching_includes_cpv_candidates_outside_semantic_top_k(mem_chroma):
    chroma.reset_collection()
    chroma.upsert_tender_embedding(_tender("it", "Υπηρεσίες ανάπτυξης λογισμικού", ["72262000"]))
    chroma.upsert_tender_embedding(_tender("road", "Συντήρηση οδών", ["45233000"]))
    profile = _profile(["software"])
    # CPV query finds the IT tender; the semantic top-k (k=1) is mocked to miss it
    with (
        patch.object(matcher, "find_open_tender_ids", AsyncMock(return_value=["it"])),
        patch.object(
            matcher, "query_tenders", return_value=[{"id": "road", "metadata": {}, "distance": 0}]
        ),
    ):
        results = await matcher.run_matching(profile)

    by_id = {r.tender_id: r for r in results}
    assert set(by_id) == {"it", "road"}
    assert results[0].tender_id == "it"
    it = by_id["it"]
    assert it.eligibility.passed
    assert it.semantic_score > 0.5
    assert it.rule_score == pytest.approx(1.0)
    assert matcher.NO_CPV_OVERLAP in by_id["road"].eligibility.failed_criteria


async def test_low_semantic_score_adds_relevance_warning(mem_chroma, monkeypatch):
    # the keyword test embedding scores unrelated text ~0.6, so pin the cut-off
    monkeypatch.setattr(matcher.settings, "semantic_warn_below", 0.9)
    chroma.reset_collection()
    chroma.upsert_tender_embedding(_tender("it", "Υπηρεσίες ανάπτυξης λογισμικού", ["72262000"]))
    chroma.upsert_tender_embedding(_tender("road", "Συντήρηση οδών", ["45233000"]))

    with (
        patch.object(matcher, "find_open_tender_ids", AsyncMock(return_value=["it", "road"])),
        patch.object(matcher, "query_tenders", return_value=[]),
    ):
        results = await matcher.run_matching(_profile(["software"]))

    by_id = {r.tender_id: r for r in results}
    assert matcher.LOW_RELEVANCE not in by_id["it"].eligibility.warnings
    assert matcher.LOW_RELEVANCE in by_id["road"].eligibility.warnings


async def test_semantic_candidates_skip_expired_tenders(mem_chroma):
    chroma.reset_collection()
    chroma.upsert_tender_embedding(_tender("live", "Ανάπτυξη λογισμικού", ["72262000"]))
    expired = _tender("expired", "Ανάπτυξη λογισμικού", ["72262000"]).model_copy(
        update={"deadline": datetime.now(UTC) - timedelta(days=1)}
    )
    chroma.upsert_tender_embedding(expired)

    with patch.object(matcher, "find_open_tender_ids", AsyncMock(return_value=[])):
        results = await matcher.run_matching(_profile(["software"]))

    assert [r.tender_id for r in results] == ["live"]
