"""Diavgeia connector against payloads shaped like the live opendata API (checked 28 Nov 2026)."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import httpx
import pytest

from app.core.exceptions import AwardIngestionError
from app.ingestion.diavgeia import DiavgeiaSource
from app.models.award import AwardSource, RawAward


def _decision(ada: str, cpv: list[str] | None, amount: float | None = 9510.8, **extra) -> dict:
    return {
        "ada": ada,
        "decisionTypeId": "Δ.1",
        "organizationId": "100054489",
        "issueDate": 1795816800000,  # 2026-11-27 22:00 UTC
        "status": "PUBLISHED",
        "documentUrl": f"https://diavgeia.gov.gr/doc/{ada}",
        "extraFieldValues": {
            "person": [{"afm": "105734386", "afmType": "EL", "name": "ΣΤΑΥΡΙΔΗΣ ΑΠΟΣΤΟΛΟΣ"}],
            "awardAmount": None if amount is None else {"amount": amount, "currency": "EUR"},
            "assignmentType": "Υπηρεσίες",
            "cpv": cpv,
            **extra,
        },
    }


def test_normalize_live_shape():
    raw = RawAward(
        source=AwardSource.DIAVGEIA,
        payload={**_decision("ΕΟΨΦ46ΜΤΛΒ-2Ρ4", ["72212000-4"]), "organizationLabel": "ΥΠΟΥΡΓΕΙΟ Χ"},
    )
    award = DiavgeiaSource().normalize(raw)

    assert award.id == "diavgeia-ΕΟΨΦ46ΜΤΛΒ-2Ρ4"
    assert award.contracting_authority == "ΥΠΟΥΡΓΕΙΟ Χ"
    assert award.supplier_name == "ΣΤΑΥΡΙΔΗΣ ΑΠΟΣΤΟΛΟΣ"
    assert award.supplier_vat == "105734386"
    assert award.award_value == Decimal("9510.8")
    assert award.currency == "EUR"
    assert award.award_date == datetime(2026, 11, 27, 22, 0, tzinfo=UTC)
    assert award.cpv_codes == ["72212000"]
    assert award.raw_doc_uri == "https://diavgeia.gov.gr/doc/ΕΟΨΦ46ΜΤΛΒ-2Ρ4"


def test_normalize_without_org_label_or_person():
    payload = _decision("A-1", ["72000000-5"])
    payload["extraFieldValues"]["person"] = None
    award = DiavgeiaSource().normalize(RawAward(source=AwardSource.DIAVGEIA, payload=payload))
    assert award.contracting_authority == "Φορέας 100054489"
    assert award.supplier_name == "Άγνωστος ανάδοχος"
    assert award.supplier_vat is None


def test_normalize_without_amount_is_rejected():
    payload = _decision("A-2", ["72000000-5"], amount=None)
    with pytest.raises(AwardIngestionError):
        DiavgeiaSource().normalize(RawAward(source=AwardSource.DIAVGEIA, payload=payload))


def _transport(pages: dict[str, list[list[dict]]], seen: list[dict]) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.startswith("/organizations/"):
            return httpx.Response(200, json={"uid": "100054489", "label": "ΥΠΟΥΡΓΕΙΟ Χ"})
        params = dict(request.url.params)
        seen.append(params)
        type_pages = pages.get(params["type"], [])
        page = int(params["page"])
        records = type_pages[page] if page < len(type_pages) else []
        return httpx.Response(200, json={"decisions": records, "info": {}})

    return httpx.MockTransport(handler)


async def test_fetch_filters_by_division_and_labels_orgs():
    seen: list[dict] = []
    pages = {
        "Δ.1": [
            [
                _decision("IT-1", ["72212000-4"]),
                _decision("FOOD-1", ["15800000-6"]),
                _decision("NOCPV-1", None),
            ]
        ],
        "Δ.2.2": [[_decision("SW-1", ["48000000-8", "30200000-1"])]],
    }
    source = DiavgeiaSource(base_url="http://diavgeia.test", transport=_transport(pages, seen))
    raws = await source.fetch(datetime(2026, 11, 20, tzinfo=UTC), divisions={"72", "48"})

    assert [r.payload["ada"] for r in raws] == ["IT-1", "SW-1"]
    assert all(r.payload["organizationLabel"] == "ΥΠΟΥΡΓΕΙΟ Χ" for r in raws)
    assert {p["type"] for p in seen} == {"Δ.1", "Δ.2.2"}
    assert seen[0]["from_date"] == "2026-11-20"


async def test_fetch_pages_until_short_page(monkeypatch):
    monkeypatch.setattr("app.ingestion.diavgeia._PAGE_SIZE", 2)
    seen: list[dict] = []
    full = [_decision(f"P-{i}", ["72000000-5"]) for i in range(2)]
    pages = {"Δ.1": [full, full, [_decision("P-last", ["72000000-5"])]]}
    source = DiavgeiaSource(base_url="http://diavgeia.test", transport=_transport(pages, seen))
    raws = await source.fetch(datetime(2026, 11, 20, tzinfo=UTC), divisions={"72"})

    assert len(raws) == 5
    assert [int(p["page"]) for p in seen if p["type"] == "Δ.1"] == [0, 1, 2]
