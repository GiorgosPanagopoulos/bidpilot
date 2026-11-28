from datetime import UTC, datetime, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock, patch

import pytest

from app.matching import matcher
from app.models.company import CompanyProfile
from app.models.tender import Tender
from app.repositories.tenders import upsert_tender
from app.vectorstore import embeddings, tender_vectors


class _KeywordEmbedder:
    """Deterministic 3-d embedding: counts of software / road / training words."""

    VOCAB = (("λογισμικ", "software"), ("οδο", "road"), ("κατάρτισ", "training"))

    def __call__(self, texts):
        out = []
        for text in texts:
            t = text.lower()
            out.append([float(sum(t.count(w) for w in ws)) + 0.01 for ws in self.VOCAB])
        return out


@pytest.fixture()
def store(fake_db, monkeypatch):
    monkeypatch.setattr(embeddings, "_embedder", _KeywordEmbedder())
    return fake_db


async def _index(tender: Tender) -> None:
    await upsert_tender(tender, vector=await tender_vectors.vector_fields(tender))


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


async def test_upsert_keeps_vector_and_numeric_deadline(store):
    t = _tender("a", "Ανάπτυξη λογισμικού", ["72262000"])
    await _index(t)
    doc = store["tenders"].docs[0]
    assert doc["embedding_model"] == embeddings.current_model()
    assert len(doc["embedding"]) == 3
    assert doc["deadline_ts"] == int(t.deadline.timestamp())


async def test_semantic_scores_are_cosine_similarities(store):
    await _index(_tender("a", "Ανάπτυξη λογισμικού", ["72262000"]))
    await _index(_tender("b", "Συντήρηση οδοστρώματος", ["45233000"]))
    scores = await tender_vectors.semantic_scores("software λογισμικό", ["a", "b", "missing"])
    assert set(scores) == {"a", "b"}
    assert scores["a"]["similarity"] > 0.9
    assert scores["a"]["similarity"] > scores["b"]["similarity"]
    assert scores["a"]["metadata"]["cpv"] == "72262000"
    assert scores["a"]["metadata"]["budget"] == "100000"


async def test_semantic_scores_skip_vectors_of_another_model(store):
    await _index(_tender("a", "Ανάπτυξη λογισμικού", ["72262000"]))
    store["tenders"].docs[0]["embedding_model"] = "old-model"
    assert await tender_vectors.semantic_scores("software", ["a"]) == {}


def test_search_pipeline_filters_model_and_open_tenders():
    before = int(datetime.now(UTC).timestamp())
    stage = tender_vectors.search_pipeline([0.1, 0.2], top_k=20)[0]["$vectorSearch"]
    assert stage["index"] == tender_vectors.INDEX_NAME
    assert stage["limit"] == 20
    assert stage["numCandidates"] == 200
    assert stage["filter"]["embedding_model"] == embeddings.current_model()
    assert stage["filter"]["deadline_ts"]["$gt"] >= before


def test_index_definition_declares_filter_fields():
    fields = tender_vectors.index_definition(384)["fields"]
    assert fields[0] == {
        "type": "vector",
        "path": "embedding",
        "numDimensions": 384,
        "similarity": "cosine",
    }
    assert {f["path"] for f in fields[1:]} == {"embedding_model", "deadline_ts"}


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


async def test_run_matching_without_tags_is_rule_only(store):
    await _index(_tender("it", "Υπηρεσίες ανάπτυξης λογισμικού", ["72262000"]))
    with (
        patch.object(matcher, "find_open_tender_ids", AsyncMock(return_value=["it"])),
        patch.object(matcher, "query_tenders", AsyncMock()) as query_mock,
    ):
        results = await matcher.run_matching(_profile([]))

    query_mock.assert_not_called()
    assert [r.tender_id for r in results] == ["it"]
    assert results[0].semantic_score == 0.0
    assert results[0].score == results[0].rule_score


async def test_run_matching_includes_cpv_candidates_outside_semantic_top_k(store):
    await _index(_tender("it", "Υπηρεσίες ανάπτυξης λογισμικού", ["72262000"]))
    await _index(_tender("road", "Συντήρηση οδών", ["45233000"]))
    # CPV query finds the IT tender; the semantic top-k (k=1) is mocked to miss it
    with (
        patch.object(matcher, "find_open_tender_ids", AsyncMock(return_value=["it"])),
        patch.object(
            matcher, "query_tenders", AsyncMock(return_value=[{"id": "road", "score": 0.9}])
        ),
    ):
        results = await matcher.run_matching(_profile(["software"]))

    by_id = {r.tender_id: r for r in results}
    assert set(by_id) == {"it", "road"}
    assert results[0].tender_id == "it"
    it = by_id["it"]
    assert it.eligibility.passed
    assert it.semantic_score > 0.5
    assert it.rule_score == pytest.approx(1.0)
    assert matcher.NO_CPV_OVERLAP in by_id["road"].eligibility.failed_criteria


async def test_low_semantic_score_adds_relevance_warning(store, monkeypatch):
    # the keyword test embedding scores unrelated text ~0.6, so pin the cut-off
    monkeypatch.setattr(matcher.settings, "semantic_warn_below", 0.9)
    await _index(_tender("it", "Υπηρεσίες ανάπτυξης λογισμικού", ["72262000"]))
    await _index(_tender("road", "Συντήρηση οδών", ["45233000"]))

    with (
        patch.object(matcher, "find_open_tender_ids", AsyncMock(return_value=["it", "road"])),
        patch.object(matcher, "query_tenders", AsyncMock(return_value=[])),
    ):
        results = await matcher.run_matching(_profile(["software"]))

    by_id = {r.tender_id: r for r in results}
    assert matcher.LOW_RELEVANCE not in by_id["it"].eligibility.warnings
    assert matcher.LOW_RELEVANCE in by_id["road"].eligibility.warnings


async def test_query_tenders_without_vector_search_returns_empty(store, monkeypatch):
    from pymongo.errors import OperationFailure

    def _aggregate(_pipeline):
        raise OperationFailure("$vectorSearch stage is only allowed on MongoDB Atlas", 6047401)

    monkeypatch.setattr(store["tenders"], "aggregate", _aggregate, raising=False)
    assert await tender_vectors.query_tenders("software") == []
