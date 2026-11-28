from __future__ import annotations

import logging
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation

import httpx

from app.core.exceptions import AwardIngestionError, SourceUnavailableError
from app.models.award import UNKNOWN_SUPPLIER, Award, AwardSource, RawAward

logger = logging.getLogger(__name__)

# ΔΙΑΥΓΕΙΑ opendata API, verified against live responses 28 Nov 2026.
_BASE_URL = "https://diavgeia.gov.gr/opendata"
_SEARCH_PATH = "/search.json"
_ORG_PATH = "/organizations/{uid}.json"

# Δ.1 = ΑΝΑΘΕΣΗ ΕΡΓΩΝ / ΠΡΟΜΗΘΕΙΩΝ / ΥΠΗΡΕΣΙΩΝ / ΜΕΛΕΤΩΝ, Δ.2.2 = ΚΑΤΑΚΥΡΩΣΗ
_AWARD_TYPES = ["Δ.1", "Δ.2.2"]
_PAGE_SIZE = 500
# Δ.1 runs ~1.500/day; 60 days stays well under this.
_MAX_PAGES = 400


def cpv_division(code: str) -> str:
    return code[:2]


def _clean_cpv(code: object) -> str | None:
    # "50112100-4" -> "50112100" (drop the check digit)
    s = str(code).strip().split("-")[0]
    return s if len(s) == 8 and s.isdigit() else None


def _cpvs(payload: dict) -> list[str]:
    raw = (payload.get("extraFieldValues") or {}).get("cpv") or []
    if isinstance(raw, str):
        raw = [raw]
    return [c for c in (_clean_cpv(x) for x in raw) if c]


class DiavgeiaSource:
    def __init__(
        self,
        base_url: str | None = None,
        timeout: float = 30,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._base = (base_url or _BASE_URL).rstrip("/")
        self._timeout = timeout
        self._transport = transport

    async def _get(self, client: httpx.AsyncClient, path: str, params: dict | None = None) -> dict:
        try:
            resp = await client.get(f"{self._base}{path}", params=params)
            resp.raise_for_status()
            data: dict = resp.json()
            return data
        except httpx.HTTPStatusError as exc:
            raise SourceUnavailableError(f"ΔΙΑΥΓΕΙΑ API error {exc.response.status_code}") from exc
        except httpx.RequestError as exc:
            raise SourceUnavailableError(f"ΔΙΑΥΓΕΙΑ network error: {exc}") from exc

    async def fetch(self, since: datetime, divisions: set[str] | None = None) -> list[RawAward]:
        """Published award decisions since `since`. With `divisions`, only those whose CPV
        codes fall in one of those 2-digit divisions; decisions without CPV are dropped."""
        since_str = since.strftime("%Y-%m-%d")
        kept: list[dict] = []
        async with httpx.AsyncClient(timeout=self._timeout, transport=self._transport) as client:
            for decision_type in _AWARD_TYPES:
                for page in range(_MAX_PAGES):
                    params = {
                        "type": decision_type,
                        "from_date": since_str,
                        "page": page,
                        "size": _PAGE_SIZE,
                    }
                    try:
                        data = await self._get(client, _SEARCH_PATH, params)
                    except SourceUnavailableError:
                        raise
                    except Exception as exc:
                        raise AwardIngestionError(str(exc)) from exc
                    records = data.get("decisions") or []
                    for r in records:
                        if r.get("status", "PUBLISHED") != "PUBLISHED":
                            continue
                        if divisions is not None:
                            codes = _cpvs(r)
                            if not codes or not {cpv_division(c) for c in codes} & divisions:
                                continue
                        kept.append(r)
                    if len(records) < _PAGE_SIZE:
                        break
                else:
                    logger.warning("diavgeia %s: stopped at %d pages", decision_type, _MAX_PAGES)
            labels = await self._org_labels(client, {str(r.get("organizationId")) for r in kept})
        for r in kept:
            r["organizationLabel"] = labels.get(str(r.get("organizationId")))
        return [RawAward(source=AwardSource.DIAVGEIA, payload=r) for r in kept]

    async def _org_labels(self, client: httpx.AsyncClient, uids: set[str]) -> dict[str, str]:
        labels: dict[str, str] = {}
        for uid in uids:
            if not uid or uid == "None":
                continue
            try:
                data = await self._get(client, _ORG_PATH.format(uid=uid))
            except SourceUnavailableError as exc:
                logger.warning("diavgeia org %s: %s", uid, exc)
                continue
            if data.get("label"):
                labels[uid] = str(data["label"])
        return labels

    def normalize(self, raw: RawAward) -> Award:
        p = raw.payload
        ada = str(p.get("ada") or "")
        if not ada:
            raise AwardIngestionError("decision without ada")
        extra: dict = p.get("extraFieldValues") or {}
        amount = extra.get("awardAmount") or {}
        value = _parse_decimal(amount.get("amount")) if isinstance(amount, dict) else None
        if value is None:
            raise AwardIngestionError(f"decision {ada} has no award amount")
        persons = extra.get("person") or []
        first = persons[0] if isinstance(persons, list) and persons else {}
        supplier_name = str(first.get("name") or "").strip() or UNKNOWN_SUPPLIER
        supplier_vat = _coerce_str(first.get("afm"))
        authority = p.get("organizationLabel") or f"Φορέας {p.get('organizationId', '?')}"
        doc_url = _coerce_str(p.get("documentUrl") or p.get("url"))
        return Award(
            id=f"diavgeia-{ada}",
            source="DIAVGEIA",
            cpv_codes=_cpvs(p),
            contracting_authority=str(authority),
            supplier_name=supplier_name,
            supplier_vat=supplier_vat,
            award_value=value,
            currency=str(amount.get("currency") or "EUR"),
            award_date=_parse_date(p.get("issueDate")),
            nuts=[],
            tender_ref=ada,
            raw_doc_uri=doc_url,
        )


class KimdisSource:
    """Placeholder connector for ΚΙΜΔΙΣ procurement portal. Not yet implemented."""

    async def fetch(self, since: datetime) -> list[RawAward]:
        raise SourceUnavailableError("ΚΙΜΔΙΣ source is not yet implemented")

    def normalize(self, raw: RawAward) -> Award:
        raise SourceUnavailableError("ΚΙΜΔΙΣ source is not yet implemented")


def _coerce_str(value: object) -> str | None:
    if value is None:
        return None
    s = str(value).strip()
    return s if s else None


def _parse_date(value: object) -> datetime:
    if isinstance(value, str):
        for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d", "%Y%m%d"):
            try:
                return datetime.strptime(value, fmt).replace(tzinfo=UTC)
            except ValueError:
                continue
        # epoch milliseconds string
        try:
            return datetime.fromtimestamp(int(value) / 1000, tz=UTC)
        except (ValueError, OSError):
            pass
    if isinstance(value, (int, float)):
        try:
            return datetime.fromtimestamp(value / 1000, tz=UTC)
        except (ValueError, OSError):
            pass
    return datetime.now(UTC)


def _parse_decimal(value: object) -> Decimal | None:
    if value is None:
        return None
    try:
        return Decimal(str(value))
    except InvalidOperation:
        return None
