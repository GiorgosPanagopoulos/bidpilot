import pytest

from app.vectorstore import embeddings, tender_docs
from tests.test_matching_pipeline import _KeywordEmbedder


@pytest.fixture()
def store(fake_db, monkeypatch):
    monkeypatch.setattr(embeddings, "_embedder", _KeywordEmbedder())
    return fake_db


def _chunk(cid: str, text: str, tender_id: str = "t1") -> dict:
    return {"id": cid, "text": text, "metadata": {"tender_id": tender_id, "locator": cid}}


async def test_reingest_replaces_chunks_and_keeps_order(store):
    await tender_docs.upsert_chunks([_chunk("a", "old"), _chunk("b", "old")])
    await tender_docs.upsert_chunks(
        [_chunk("c", "Ανάπτυξη λογισμικού"), _chunk("d", "Συντήρηση οδών")]
    )
    await tender_docs.upsert_chunks([_chunk("x", "other tender", tender_id="t2")])

    chunks = await tender_docs.get_all_tender_chunks("t1")
    assert [c["id"] for c in chunks] == ["c", "d"]
    assert chunks[0]["metadata"] == {"tender_id": "t1", "locator": "c"}
    assert await tender_docs.has_tender_docs("t2")
    assert not await tender_docs.has_tender_docs("t3")


async def test_query_ranks_by_similarity_within_one_tender(store):
    await tender_docs.upsert_chunks(
        [_chunk("road", "Συντήρηση οδών"), _chunk("sw", "Ανάπτυξη λογισμικού")]
    )
    await tender_docs.upsert_chunks([_chunk("other", "λογισμικό λογισμικό", tender_id="t2")])

    hits = await tender_docs.query_tender_docs("t1", "software", top_k=1)
    assert [h["id"] for h in hits] == ["sw"]
    assert hits[0]["distance"] < 0.1
    assert await tender_docs.query_tender_docs("none", "software") == []
