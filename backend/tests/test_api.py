"""HTTP API tests (in-process ASGI client, real browser runs against the local benchmark)."""

from __future__ import annotations

import asyncio
import json

import httpx
import pytest

from accesspath.api.app import create_app
from accesspath.config import get_settings
from accesspath.storage import Store

pytestmark = [pytest.mark.browser]


@pytest.fixture
async def client(bench_server, browser_manager, tmp_path):
    app = create_app(start_bench=False, store=Store(tmp_path / "api.db"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver",
                                 headers={"X-AccessPath-Token": app.state.api_token}) as c:
        c.app = app  # type: ignore[attr-defined]
        yield c


async def _wait(client: httpx.AsyncClient, run_id: str, timeout: float = 120) -> dict:
    loop = asyncio.get_running_loop()
    end = loop.time() + timeout
    while loop.time() < end:
        run = (await client.get(f"/api/runs/{run_id}")).json()
        if run["status"] not in {"queued", "running"}:
            return run
        await asyncio.sleep(0.5)
    raise AssertionError("run did not finish")


async def test_health_and_config_expose_no_secrets(client, monkeypatch) -> None:
    assert (await client.get("/api/health")).json()["ok"] is True
    cfg = (await client.get("/api/config")).json()
    text = json.dumps(cfg).lower()
    assert "api_key" not in text and "sk-" not in text
    assert "Tab" in cfg["policies"]["keyboard"]["allowed_keys"]


async def test_scenarios_do_not_leak_ground_truth(client) -> None:
    scenarios = (await client.get("/api/scenarios")).json()
    assert len(scenarios) >= 10
    text = json.dumps(scenarios)
    for leaked in ("keyboard_blocker", "culprit", "category", "heldout", "split"):
        assert leaked not in text


@pytest.mark.parametrize(
    "body,status",
    [
        ({"custom": {"start_url": "https://www.example.com/", "objective": "x", "instructions": 'click "Go"'}}, 400),
        ({"custom": {"start_url": "file:///etc/passwd", "objective": "x", "instructions": 'click "Go"'}}, 400),
        ({"custom": {"start_url": "http://169.254.169.254/", "objective": "x", "instructions": 'click "Go"'}}, 400),
        ({"scenario_id": "does-not-exist"}, 404),
        ({"scenario_id": "ok-native-registration", "variant": "broken"}, 400),
        ({"scenario_id": "ok-native-registration", "debug": True}, 422),
        ({}, 400),
    ],
)
async def test_run_request_validation(client, body, status) -> None:
    assert (await client.post("/api/runs", json=body)).status_code == status


async def test_custom_run_requires_parseable_steps(client) -> None:
    url = f"{get_settings().bench_origin}/sites/ok-native-registration/accessible"
    resp = await client.post("/api/runs", json={"custom": {"start_url": url, "objective": "x", "instructions": "do the thing"}})
    assert resp.status_code == 422


async def test_ai_planner_unavailable_without_provider(client) -> None:
    url = f"{get_settings().bench_origin}/sites/ok-native-registration/accessible"
    resp = await client.post("/api/plan", json={"start_url": url, "objective": "Create an account", "planner": "ai"})
    assert resp.status_code == 400 and "No LLM provider" in resp.json()["detail"]


async def test_artifact_paths_cannot_escape(client) -> None:
    for path in ("/api/artifacts/..%2F..%2Fetc/passwd", "/api/artifacts/20261205-120000-abcdef/..%2Faccesspath.db",
                 "/api/artifacts/20261205-120000-abcdef/keyboard-001.png", "/api/artifacts/x/keyboard-001.png"):
        assert (await client.get(path)).status_code == 404


async def test_run_lifecycle_sse_and_retest(client) -> None:
    rid = (await client.post("/api/runs", json={"scenario_id": "ctrl-div-button-registration", "variant": "broken"})).json()["run_id"]
    run = await _wait(client, rid)
    assert run["status"] == "finished" and run["verdict"] == "barrier_confirmed"
    report = run["report"]
    assert report["findings"][0]["kind"] == "unreachable"
    frame = report["keyboard"]["frames"][0]["file"]
    img = await client.get(f"/api/artifacts/{rid}/{frame}")
    assert img.status_code == 200 and img.headers["content-type"] == "image/png"

    # Event history is replayed to late subscribers.
    async with client.stream("GET", f"/api/runs/{rid}/events") as resp:
        body = (await resp.aread()).decode()
    kinds = {line.split(": ", 1)[1] for line in body.splitlines() if line.startswith("event: ")}
    assert {"run_started", "step_started", "action", "agent_finished", "run_finished", "status"} <= kinds

    assert (await client.post(f"/api/runs/{rid}/cancel")).status_code == 409

    rt = (await client.post(f"/api/runs/{rid}/retest")).json()["run_id"]
    retest = await _wait(client, rt, timeout=180)
    assert retest["kind"] == "retest" and retest["parent_id"] == rid and retest["variant"] == "fixed"
    comparison = (await client.get(f"/api/runs/{rt}/comparison")).json()
    assert comparison["verified_fix"] is True and comparison["barrier_reproduced"] is True

    listed = (await client.get("/api/runs")).json()
    assert {rid, rt} <= {r["id"] for r in listed}


async def test_custom_url_deterministic_run(client) -> None:
    """A free-form URL test: plan parsed from the mini-language, verified by visible success text only."""
    url = f"{get_settings().bench_origin}/sites/ctrl-span-checkbox-library/broken"
    plan = await client.post("/api/plan", json={"start_url": url, "objective": "Reserve a study room", "instructions":
        'fill "Name on reservation" with "Priya Nair"\nselect "Room B (8 people)" from "Room"\n'
        'check "I agree to the room use rules"\nclick "Reserve room"'})
    assert plan.status_code == 200, plan.text
    assert [s["action"] for s in plan.json()["steps"]] == ["fill", "select", "check", "activate"]
    rid = (await client.post("/api/runs", json={"custom": {"start_url": url, "objective": "Reserve a study room",
                                                            "steps": plan.json()["steps"], "text_present": "Room reserved"}})).json()["run_id"]
    run = await _wait(client, rid)
    assert run["execution_mode"] == "deterministic" and run["status"] == "finished"
    assert run["verdict"] == "barrier_confirmed", run["report"]["verdict_reason"]
    assert run["report"]["standard"]["verification"]["verified"] is True
