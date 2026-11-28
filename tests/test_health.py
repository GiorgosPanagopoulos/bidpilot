from __future__ import annotations

from unittest.mock import AsyncMock, patch

from httpx import AsyncClient


async def test_health(api: AsyncClient) -> None:
    r = await api.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


async def test_ready_ok(api: AsyncClient) -> None:
    client = AsyncMock()
    client.admin.command = AsyncMock(return_value={"ok": 1})
    with patch("app.main.get_client", return_value=client):
        r = await api.get("/health/ready")
    assert r.status_code == 200
    assert r.json()["mongo"] == "ok"


async def test_ready_mongo_down(api: AsyncClient) -> None:
    client = AsyncMock()
    client.admin.command = AsyncMock(side_effect=RuntimeError("no primary"))
    with patch("app.main.get_client", return_value=client):
        r = await api.get("/health/ready")
    assert r.status_code == 503
    assert r.json()["mongo"] == "error"
