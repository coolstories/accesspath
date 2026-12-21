"""While a cloud audit runs, the server requests its own public health URL (Render spins down a free service after
15 minutes without inbound traffic); without RENDER_EXTERNAL_URL it does nothing."""

from __future__ import annotations

import asyncio

import httpx

from accesspath.api import app as app_mod


async def test_keep_awake_pings_only_the_render_health_url(monkeypatch) -> None:
    seen: list[str] = []

    async def fake_get(self, url, **kw):  # noqa: ANN001
        seen.append(url)
        return httpx.Response(200)

    monkeypatch.setattr(httpx.AsyncClient, "get", fake_get)
    monkeypatch.setattr(app_mod, "KEEP_AWAKE_S", 0.01)
    monkeypatch.delenv("RENDER_EXTERNAL_URL", raising=False)
    await asyncio.wait_for(app_mod._keep_awake(), 1)  # returns at once
    assert seen == []
    monkeypatch.setenv("RENDER_EXTERNAL_URL", "https://example.onrender.com/")
    t = asyncio.create_task(app_mod._keep_awake())
    await asyncio.sleep(0.1)
    t.cancel()
    assert seen and set(seen) == {"https://example.onrender.com/api/health"}
