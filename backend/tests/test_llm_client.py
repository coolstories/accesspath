"""OpenRouter provider, cost ledger, cache and budget: all offline via a fake HTTP transport."""

from __future__ import annotations

import json
import logging
import os

import httpx
import pytest

from accesspath.llm.base import LLMError
from accesspath.llm.client import BudgetExceeded, CostLedger, LLMClient, ResponseCache, parse_json_object
from accesspath.llm.mock import MockProvider
from accesspath.llm.openrouter import OpenRouterProvider

FAKE_KEY = "sk-or-test-NOT-A-REAL-KEY-1234567890"


def _transport(status: int = 200, content: str = '{"ok": true}', cost: float | None = 0.00012, seen: list | None = None,
               finish: str = "stop"):
    def handler(request: httpx.Request) -> httpx.Response:
        if seen is not None:
            seen.append(request)
        if status != 200:
            return httpx.Response(status, json={"error": {"message": "nope"}})
        usage = {"prompt_tokens": 120, "completion_tokens": 30}
        if cost is not None:
            usage["cost"] = cost
        return httpx.Response(200, json={"model": "test/model", "choices": [{"message": {"content": content},
                                                                             "finish_reason": finish}], "usage": usage})
    return httpx.MockTransport(handler)


async def test_openrouter_parses_usage_and_cost_and_sends_json_mode() -> None:
    seen: list[httpx.Request] = []
    p = OpenRouterProvider("test/model", api_key=FAKE_KEY, transport=_transport(seen=seen))
    r = await p.complete("sys", "user", max_tokens=50, json_mode=True)
    assert r.text == '{"ok": true}' and r.input_tokens == 120 and r.output_tokens == 30 and r.cost_usd == 0.00012
    body = json.loads(seen[0].content)
    assert body["response_format"] == {"type": "json_object"} and body["usage"] == {"include": True}
    assert body["temperature"] == 0 and seen[0].headers["authorization"] == f"Bearer {FAKE_KEY}"
    assert FAKE_KEY not in repr(p) and FAKE_KEY not in str(vars(p).get("model"))


async def test_openrouter_errors_never_contain_the_key(caplog) -> None:
    caplog.set_level(logging.DEBUG)
    for status in (401, 402, 400):
        p = OpenRouterProvider("m", api_key=FAKE_KEY, transport=_transport(status=status))
        with pytest.raises(LLMError) as exc:
            await p.complete("s", "u")
        assert FAKE_KEY not in str(exc.value) and FAKE_KEY not in repr(exc.value)
    assert FAKE_KEY not in caplog.text


async def test_openrouter_requires_key(monkeypatch) -> None:
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    with pytest.raises(LLMError, match="OPENROUTER_API_KEY"):
        OpenRouterProvider("m")


async def test_truncation_noted() -> None:
    p = OpenRouterProvider("m", api_key=FAKE_KEY, transport=_transport(finish="length"))
    r = await p.complete("s", "u")
    assert "response truncated at max_tokens" in r.notes


async def test_client_cache_ledger_and_budget(tmp_path) -> None:
    provider = OpenRouterProvider("test/model", api_key=FAKE_KEY, transport=_transport(cost=0.01))
    cache = ResponseCache(tmp_path / "c.db")
    ledger = CostLedger(max_usd=0.025)  # each paid call also reserves its worst case (about $0.015) before it starts
    client = LLMClient(provider, ledger=ledger, cache=cache)
    data, r1 = await client.ask_json("discover", "s", "u1")
    assert data == {"ok": True} and not r1.cached
    data, r2 = await client.ask_json("discover", "s", "u1")  # identical prompt: served from cache, free
    assert r2.cached and r2.cost_usd == 0.0
    await client.ask_json("investigate", "s", "u2")  # second paid call -> spent 0.02; a third cannot fit its reservation
    with pytest.raises(BudgetExceeded):
        await client.ask_json("repair", "s", "u3")
    s = ledger.summary()
    assert s["calls"] == 3 and s["cached_calls"] == 1 and s["cost_usd"] == pytest.approx(0.02)
    assert s["by_purpose"]["discover"]["calls"] == 2 and s["input_tokens"] == 360


async def test_parent_ledger_receives_calls() -> None:
    parent = CostLedger()
    child = CostLedger(parent=parent)
    client = LLMClient(MockProvider(['{"a": 1}']), ledger=child)
    await client.ask_json("discover", "s", "u")
    assert parent.summary()["calls"] == 1 and child.summary()["calls"] == 1


def test_parse_json_object() -> None:
    assert parse_json_object('```json\n{"a": [1]}\n```') == {"a": [1]}
    assert parse_json_object("prefix {\"b\": 2} suffix") == {"b": 2}
    assert parse_json_object("no json") is None and parse_json_object("[1,2]") is None


def test_config_never_exposes_key() -> None:
    from accesspath.config import get_settings

    key = os.environ.get("OPENROUTER_API_KEY")
    text = repr(get_settings())
    assert "api_key" not in text.lower()
    if key:
        assert key not in text


@pytest.mark.live
async def test_live_openrouter_smoke() -> None:
    """Opt-in (-m live): one tiny real call to verify auth, JSON mode and real cost reporting."""
    if not os.environ.get("OPENROUTER_API_KEY"):
        pytest.skip("no key")
    from accesspath.config import DEFAULT_OPENROUTER_MODEL

    p = OpenRouterProvider(DEFAULT_OPENROUTER_MODEL)
    r = await p.complete("Return JSON only.", 'Return {"ok": true}', max_tokens=20, json_mode=True)
    assert parse_json_object(r.text) == {"ok": True}
    assert r.cost_usd is not None and r.cost_usd > 0


async def test_openrouter_rides_out_a_short_connection_outage(monkeypatch) -> None:
    monkeypatch.setattr(OpenRouterProvider, "RETRY_DELAYS", (0.0,) * 6)
    ok = _transport()
    calls = {"n": 0}

    def flaky(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] <= 2:
            raise httpx.ConnectError("network down", request=request)
        return ok.handler(request)

    p = OpenRouterProvider("m", api_key=FAKE_KEY, transport=httpx.MockTransport(flaky))
    res = await p.complete("s", "u")
    assert calls["n"] == 3 and "ok" in res.text

    def down(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        raise httpx.ConnectError("network down", request=request)

    calls["n"] = 0
    p = OpenRouterProvider("m", api_key=FAKE_KEY, transport=httpx.MockTransport(down))
    with pytest.raises(LLMError, match="after retries"):
        await p.complete("s", "u")
    assert calls["n"] == len(OpenRouterProvider.RETRY_DELAYS)
