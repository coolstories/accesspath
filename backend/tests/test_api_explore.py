"""Exploration API: AI is required, URLs are checked, the key never leaks, full lifecycle with a mock model."""

from __future__ import annotations

import asyncio
import json

import httpx
import pytest

from accesspath.api.app import create_app
from accesspath.config import Settings, get_settings, set_settings
from accesspath.llm.client import CostLedger, LLMClient
from accesspath.llm.mock import MockProvider
from accesspath.storage import Store

from test_explore_pipeline import respond  # noqa: E402  (tests dir is on sys.path)

pytestmark = [pytest.mark.browser]

FAKE_KEY = "sk-or-v1-FAKE-KEY-FOR-TESTS-0000000000"


@pytest.fixture
async def client(bench_server, browser_manager, tmp_path):
    app = create_app(start_bench=False, store=Store(tmp_path / "api.db"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver",
                                 headers={"X-AccessPath-Token": app.state.api_token}) as c:
        yield c


async def test_exploration_requires_ai_provider(client) -> None:
    resp = await client.post("/api/explorations", json={"start_url": get_settings().bench_origin + "/sites/portal-school/home"})
    assert resp.status_code == 400 and "requires an LLM provider" in resp.json()["detail"]


@pytest.mark.parametrize("url", ["http://169.254.169.254/latest/meta-data", "file:///etc/passwd", "https://example.com/"])
async def test_exploration_rejects_unauthorised_urls(client, url) -> None:
    resp = await client.post("/api/explorations", json={"start_url": url})
    assert resp.status_code == 400


async def test_config_reports_ai_without_exposing_key(client, monkeypatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", FAKE_KEY)
    old = get_settings()
    set_settings(Settings(llm_provider="openrouter"))
    try:
        cfg = await client.get("/api/config")
        usage = await client.get("/api/llm/usage")
    finally:
        set_settings(old)
    body = cfg.text + usage.text
    assert FAKE_KEY not in body and "sk-or" not in body
    llm = cfg.json()["llm"]
    assert llm["provider"] == "openrouter" and llm["ai_ready"] is True and llm["model"]


async def test_exploration_lifecycle_with_mock_model(client, monkeypatch) -> None:
    import accesspath.llm.client as client_mod

    monkeypatch.setattr(client_mod, "make_client", lambda max_usd=None, **_: LLMClient(MockProvider(respond), ledger=CostLedger(max_usd)))
    start = get_settings().bench_origin + "/sites/portal-school/home"
    resp = await client.post("/api/explorations", json={"start_url": start, "max_workflows": 4})
    assert resp.status_code == 201
    eid = resp.json()["exploration_id"]
    loop = asyncio.get_running_loop()
    end = loop.time() + 300
    while loop.time() < end:
        exp = (await client.get(f"/api/explorations/{eid}")).json()
        if exp["status"] not in {"queued", "running"}:
            break
        await asyncio.sleep(1)
    assert exp["status"] == "finished", exp.get("error")
    res = exp["result"]
    # One task barrier (the trap), one page keyboard users cannot reach (navigation task), and closing the click-only
    # "More links" panel again (Phase 8e close-again task).
    assert res["summary"]["barriers_confirmed"] == 3 and res["summary"]["repairs_verified"] >= 1
    assert any(n["status"] == "blocked" and n["kind"] == "page" for n in res["journey"]["nodes"])
    assert res["graph"]["states"] and res["graph"]["workflows"]
    # Every differential run of the exploration is stored and viewable as an ordinary run.
    assert len(exp["runs"]) >= 5 and all(r["kind"] == "workflow" for r in exp["runs"])
    run = (await client.get(f"/api/runs/{exp['runs'][0]['id']}")).json()
    assert run["report"]["execution_mode"] == "ai"
    # Regression test download.
    test = next(w["regression_test"] for w in res["workflows"] if w.get("regression_test"))
    dl = await client.get(f"/api/explorations/{eid}/regression-tests/{test['filename']}")
    assert dl.status_code == 200 and "def test_" in dl.text
    assert (await client.get(f"/api/explorations/{eid}/regression-tests/..%2Fsecrets.py")).status_code == 404
    # The finished event stream replays history and terminates.
    async with client.stream("GET", f"/api/explorations/{eid}/events") as s:
        text = (await s.aread()).decode()
    assert "event: phase" in text and "event: status" in text
    listed = (await client.get("/api/explorations")).json()
    # 3 AI tasks + the "More links" toggle, its close and its link (Phase 9 graph verdicts; was the close task alone)
    assert listed[0]["id"] == eid and listed[0]["summary"]["workflows"] == 6
    assert (await client.post(f"/api/explorations/{eid}/cancel")).status_code == 409
    assert json.dumps(res).count("sk-or") == 0


async def test_a_queued_exploration_can_be_removed_at_once(client, monkeypatch) -> None:
    # One audit runs at a time; Stop on one still waiting for its turn must end it immediately (it has opened no browser
    # and made no model call), leave the running audit alone, and never start it later.
    import accesspath.llm.client as client_mod

    monkeypatch.setattr(client_mod, "make_client", lambda max_usd=None, **_: LLMClient(MockProvider(respond), ledger=CostLedger(max_usd)))
    start = get_settings().bench_origin + "/sites/portal-school/home"
    first = (await client.post("/api/explorations", json={"start_url": start, "mode": "quick", "depth": "quick"})).json()["exploration_id"]
    second = (await client.post("/api/explorations", json={"start_url": start, "mode": "quick", "depth": "quick"})).json()["exploration_id"]
    loop = asyncio.get_running_loop()
    end = loop.time() + 30
    while loop.time() < end and (await client.get(f"/api/explorations/{first}")).json()["status"] != "running":
        await asyncio.sleep(0.2)
    assert (await client.get(f"/api/explorations/{second}")).json()["status"] == "queued"

    assert (await client.post(f"/api/explorations/{second}/cancel")).status_code == 200
    exp2 = (await client.get(f"/api/explorations/{second}")).json()
    assert exp2["status"] == "cancelled" and exp2["finished_at"]
    assert (await client.get(f"/api/explorations/{first}")).json()["status"] == "running"
    listed = {r["id"]: r for r in (await client.get("/api/explorations")).json()}
    assert listed[second]["status"] == "cancelled" and listed[second]["depth"] == "quick" and listed[second]["provider"] == "local"
    assert "options" not in listed[second] and "repo" not in listed[second]
    # A second Stop is refused: it is no longer active.
    assert (await client.post(f"/api/explorations/{second}/cancel")).status_code == 409

    assert (await client.post(f"/api/explorations/{first}/cancel")).status_code == 200
    end = loop.time() + 120
    while loop.time() < end and (await client.get(f"/api/explorations/{first}")).json()["status"] in {"queued", "running"}:
        await asyncio.sleep(0.5)
    # Stop on the running audit ends it as cancelled, not as an error (a browser step raises RunCancelled when stopped).
    exp1 = (await client.get(f"/api/explorations/{first}")).json()
    assert exp1["status"] == "cancelled" and not exp1["error"], exp1.get("error")
    await asyncio.sleep(1)  # the freed slot must not start the removed audit
    exp2 = (await client.get(f"/api/explorations/{second}")).json()
    assert exp2["status"] == "cancelled" and not exp2["result"]
