"""The live view (accesspath/live.py): off and free when nobody watches, on while someone does, one throttled
screencast with every frame acknowledged, typed text never carried, and a real browser run that a viewer sees."""

from __future__ import annotations

import asyncio
import json
from typing import Any

import pytest

from accesspath import live, profiling


# ---------------------------------------------------------------------------------------------------------------------
# fakes


class FakeSession:
    """A CDP session double: records what is sent, lets the test fire screencast frames."""

    def __init__(self) -> None:
        self.sent: list[tuple[str, dict[str, Any]]] = []
        self.handlers: dict[str, Any] = {}
        self.detached = False

    def on(self, event: str, fn: Any) -> None:
        self.handlers[event] = fn

    async def send(self, method: str, params: dict[str, Any] | None = None) -> Any:
        self.sent.append((method, params or {}))
        if method == "Runtime.evaluate":
            return {"result": {"value": {"tag": "button", "role": "", "type": "", "name": "Save", "x": 10, "y": 20,
                                         "w": 30, "h": 40}}}
        return {}

    async def detach(self) -> None:
        self.detached = True

    def frame(self, sid: int) -> None:
        self.handlers["Page.screencastFrame"]({"sessionId": sid, "data": "AAAA",
                                               "metadata": {"deviceWidth": 1280, "deviceHeight": 800}})

    def methods(self, name: str) -> list[dict[str, Any]]:
        return [p for m, p in self.sent if m == name]


class FakePage:
    url = "http://127.0.0.1/sites/x/page?q=secret&run=abc#frag"


def _hub_with_fake(key: str) -> tuple[live.LiveHub, list[FakeSession]]:
    hub = live.open_hub(key)
    sessions: list[FakeSession] = []

    async def new_session(_entry: Any) -> FakeSession:
        s = FakeSession()
        sessions.append(s)
        return s

    hub.new_session = new_session
    return hub, sessions


async def _until(cond: Any, timeout: float = 3.0) -> None:
    t = asyncio.get_running_loop().time()
    while not cond():
        if asyncio.get_running_loop().time() - t > timeout:
            raise AssertionError("condition not met in time")
        await asyncio.sleep(0.02)


# ---------------------------------------------------------------------------------------------------------------------
# off when nobody watches


async def test_no_viewer_means_no_instrumentation_and_no_screencast() -> None:
    from playwright.async_api import Keyboard, Mouse, Page

    goto, press, move, sleep = Page.goto, Keyboard.press, Mouse.move, asyncio.sleep
    hub, sessions = _hub_with_fake("t-off")
    tok = live.LIVE_HUB.set(hub)
    try:
        entry = live.register(FakePage(), object(), "crawl: pointer copy")
        assert entry is not None and hub.pages
        live.note("phase", {"phase": "crawl"})
        live.note("llm", {"purpose": "x"})
        await asyncio.sleep(0.05)
        # nothing installed, nothing started, nothing read
        assert not live.watching() and not profiling.installed() and profiling.observer() is None
        assert Page.goto is goto and Keyboard.press is press and Mouse.move is move and asyncio.sleep is sleep
        assert hub.cast is None and not sessions and hub._loop_task is None
        assert hub.phase == "crawl"  # the phase is kept (an attribute), nothing else
        live.unregister(entry)
        assert not hub.pages
    finally:
        live.LIVE_HUB.reset(tok)
        live.close_hub("t-off")


async def test_viewer_switches_instrumentation_and_screencast_on_then_off() -> None:
    from playwright.async_api import Keyboard, Page

    goto, press, sleep = Page.goto, Keyboard.press, asyncio.sleep
    hub, sessions = _hub_with_fake("t-onoff")
    tok = live.LIVE_HUB.set(hub)
    try:
        entry = live.register(FakePage(), object(), "lane")
        sub = hub.subscribe()
        assert live.watching() and profiling.installed() and profiling.observer() is not None
        assert Page.goto is not goto and Keyboard.press is not press and asyncio.sleep is not sleep
        await _until(lambda: hub.cast is not None and sessions and sessions[0].methods("Page.startScreencast"))
        start = sessions[0].methods("Page.startScreencast")[0]
        assert start["format"] == "jpeg" and start["maxWidth"] <= 960 and start["quality"] <= 60
        # a second viewer shares the one screencast
        sub2 = hub.subscribe()
        await asyncio.sleep(0.1)
        assert len(sessions) == 1
        hub.unsubscribe(sub)
        assert live.watching() and hub.cast is not None
        hub.unsubscribe(sub2)
        await _until(lambda: sessions[0].detached)
        assert sessions[0].methods("Page.stopScreencast")
        assert not live.watching() and not profiling.installed() and profiling.observer() is None
        assert Page.goto is goto and Keyboard.press is press and asyncio.sleep is sleep
        assert hub.cast is None
        # watching again starts a new screencast; the page closing stops it at once
        sub3 = hub.subscribe()
        await _until(lambda: len(sessions) == 2 and hub.cast is not None)
        live.unregister(entry)
        assert hub.cast is None
        await _until(lambda: sessions[1].detached)
        hub.unsubscribe(sub3)
        assert not profiling.installed()
    finally:
        live.LIVE_HUB.reset(tok)
        live.close_hub("t-onoff")


async def test_profiler_and_viewer_share_the_instrumentation() -> None:
    from playwright.async_api import Page

    goto = Page.goto
    hub, _s = _hub_with_fake("t-share")
    with profiling.session() as prof:
        assert prof is not None
        sub = hub.subscribe()
        hub.unsubscribe(sub)
        assert profiling.installed() and Page.goto is not goto  # still profiling
    assert not profiling.installed() and Page.goto is goto
    sub = hub.subscribe()
    with profiling.session():
        pass
    assert profiling.installed()  # still watched
    hub.unsubscribe(sub)
    assert not profiling.installed() and Page.goto is goto
    live.close_hub("t-share")


# ---------------------------------------------------------------------------------------------------------------------
# frames: throttled, always acknowledged


def test_ack_throttle_spaces_acknowledgements() -> None:
    th = live.AckThrottle(fps=5)
    assert th.ack_delay(10.0) == 0.0
    assert th.ack_delay(10.01) == pytest.approx(0.19)
    assert th.ack_delay(10.02) == pytest.approx(0.38)
    assert th.ack_delay(11.0) == 0.0  # idle long enough: at once again


async def test_every_frame_is_acked_and_forwarded_latest_only() -> None:
    hub, sessions = _hub_with_fake("t-ack")
    tok = live.LIVE_HUB.set(hub)
    try:
        live.register(FakePage(), object(), "lane")
        sub = hub.subscribe()
        await _until(lambda: hub.cast is not None and sessions and sessions[0].handlers)
        s = sessions[0]
        hub.cast.throttle = live.AckThrottle(fps=20)  # 50 ms apart, to keep the test short
        for sid in range(1, 6):
            s.frame(sid)
        # the first at once, then spaced: not all acknowledged immediately ...
        await asyncio.sleep(0.01)
        assert 1 <= len(s.methods("Page.screencastFrameAck")) < 5
        # ... but every one in the end, each exactly once
        await _until(lambda: len(s.methods("Page.screencastFrameAck")) == 5, 2.0)
        assert sorted(p["sessionId"] for p in s.methods("Page.screencastFrameAck")) == [1, 2, 3, 4, 5]
        out = dict(hub.drain(sub))
        assert out["frame"]["data"] == "AAAA" and out["frame"]["dw"] == 1280  # only the latest frame is kept
        assert "secret" not in json.dumps(out)  # the page address is masked
        hub.unsubscribe(sub)
    finally:
        live.LIVE_HUB.reset(tok)
        live.close_hub("t-ack")


# ---------------------------------------------------------------------------------------------------------------------
# masking


def test_typed_values_keys_and_urls_are_masked() -> None:
    assert live.key_label("Tab") == "Tab" and live.key_label("Shift+Tab") == "Shift+Tab"
    assert live.key_label(" ") == "Space" and live.key_label("ArrowDown") == "ArrowDown"
    assert live.key_label("x") == "a character key" and live.key_label("Control+a") == "Control+a character key"
    m = live.mask_url("https://example.test/search?q=hunter2&page=2&run=tok#token=abc")
    assert m == "https://example.test/search?q=…&page=…#…"
    assert "hunter2" not in m and "abc" not in m
    assert live.clip("x" * 500).__len__() <= live.NAME_MAX


async def test_typed_text_is_counted_never_carried() -> None:
    hub, _s = _hub_with_fake("t-mask")
    sub = hub.subscribe()
    try:
        page = FakePage()
        entry = hub.register(page, object(), "lane")

        class Kb:
            pass

        kb = Kb()
        hub._by_chan[id(kb)] = entry  # what _chan(page.keyboard) gives for a real page
        import accesspath.live as lv

        orig_chan = lv._chan
        lv._chan = lambda o: id(o)
        try:
            hub.on_call("Keyboard", "type", (kb, "s3cret-value"), {}, 0.0, 0.01, None)
            hub.on_call("Keyboard", "insert_text", (kb, "another-secret"), {}, 0.0, 0.01, None)
            hub.on_call("Keyboard", "press", (kb, "q"), {}, 0.0, 0.01, None)
            hub.on_call("Page", "fill", (page, "#pw", "p4ssw0rd"), {}, 0.0, 0.01, None)
            hub.on_call("Page", "type", (page, "#pw", "typed-in"), {}, 0.0, 0.01, None)
        finally:
            lv._chan = orig_chan
        got = hub.drain(sub)
        out = json.dumps(got)
        for secret in ("s3cret-value", "another-secret", "p4ssw0rd", "typed-in", '"q"'):
            assert secret not in out
        items = [i for k, d in got if k == "events" for i in d["items"]]
        kinds = [(i["kind"], i.get("chars")) for i in items if i["kind"] in ("type", "form")]
        assert ("type", 12) in kinds and ("type", 14) in kinds and ("form", 8) in kinds and ("type", 8) in kinds
        assert any(i["kind"] == "key" and i["key"] == "a character key" for i in items)
    finally:
        hub.unsubscribe(sub)
        live.close_hub("t-mask")


# ---------------------------------------------------------------------------------------------------------------------
# end to end on a benchmark fixture


@pytest.mark.browser
async def test_viewer_sees_frames_pointer_and_focus_on_a_fixture(bench_server, browser_manager) -> None:
    from accesspath.browser.session import authorized_origins
    from accesspath.config import get_settings

    hub = live.open_hub("t-e2e")
    tok = live.LIVE_HUB.set(hub)
    sub = hub.subscribe()
    got: list[tuple[str, dict[str, Any]]] = []
    try:
        async with browser_manager.isolated_context(authorized_origins(), "/sites/", lane="test lane") as (_c, page, _l):
            await page.goto(get_settings().bench_origin + "/sites/ok-native-registration/accessible", wait_until="load")
            await _until(lambda: hub.cast is not None and hub.cast.entry.page is page and hub.cast.frames > 0, 10.0)
            box = await page.locator("#fullname").bounding_box()
            assert box
            x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
            await page.mouse.move(x, y)
            await page.mouse.click(x, y)
            await page.keyboard.type("Ada Lovelace")
            await page.keyboard.press("Tab")
            await asyncio.sleep(0.6)
            await page.keyboard.press("Tab")
            await asyncio.sleep(0.8)
            got += hub.drain(sub)
        assert hub.cast is None  # the page closed: its screencast stopped
    finally:
        hub.unsubscribe(sub)
        live.LIVE_HUB.reset(tok)
        live.close_hub("t-e2e")
    assert not profiling.installed() and not live.watching()
    frames = [d for k, d in got if k == "frame"]
    items = [i for k, d in got if k == "events" for i in d["items"]]
    raw = json.dumps(got)
    assert frames and frames[-1]["data"] and frames[-1]["dw"] == 1280
    assert "Ada Lovelace" not in raw
    clicks = [i for i in items if i["kind"] == "pointer" and i["action"] == "click"]
    assert clicks and clicks[0]["x"] == round(x, 1) and clicks[0]["lane"] == "test lane"
    targets = [i for i in items if i["kind"] == "target" and not i.get("none")]
    assert targets and targets[-1]["tag"] == "input" and len(targets[-1]["box"]) == 4
    keys = [i for i in items if i["kind"] == "key" and i["key"] == "Tab"]
    assert len(keys) == 2
    focus = [i for i in items if i["kind"] == "focus" and not i.get("none")]
    assert focus and focus[-1]["of"] in {k["seq"] for k in keys} and focus[-1]["box"][2] > 0
    assert focus[-1]["tag"] == "input"
    typed = [i for i in items if i["kind"] == "type"]
    assert typed and typed[0]["chars"] == len("Ada Lovelace")
    assert any(i["kind"] == "nav" and "ok-native-registration" in i["url"] for i in items)


# ---------------------------------------------------------------------------------------------------------------------
# the API route


@pytest.mark.browser
async def test_live_route_streams_a_running_audit_and_needs_the_token(bench_server, browser_manager, tmp_path,
                                                                     monkeypatch) -> None:
    import httpx

    import accesspath.llm.client as client_mod
    from accesspath.api.app import create_app
    from accesspath.config import get_settings
    from accesspath.llm.client import CostLedger, LLMClient
    from accesspath.llm.mock import MockProvider
    from accesspath.storage import Store

    monkeypatch.setattr(client_mod, "make_client",
                        lambda max_usd=None, **_: LLMClient(MockProvider(lambda s, u: "{}"), ledger=CostLedger(max_usd)))
    app = create_app(start_bench=False, store=Store(tmp_path / "api.db"))
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver",
                                 headers={"X-AccessPath-Token": app.state.api_token}) as c, \
            httpx.AsyncClient(transport=transport, base_url="http://testserver") as anon:
        start = get_settings().bench_origin + "/sites/portal-library/home"
        eid = (await c.post("/api/explorations", json={"start_url": start, "mode": "quick", "depth": "quick"})).json()[
            "exploration_id"]
        assert (await anon.get(f"/api/explorations/{eid}/live")).status_code == 401
        assert (await anon.post(f"/api/explorations/{eid}/live/pin", json={"page": None})).status_code == 401
        loop = asyncio.get_running_loop()
        end = loop.time() + 30
        while loop.time() < end and (await c.get(f"/api/explorations/{eid}")).json()["status"] != "running":
            await asyncio.sleep(0.1)
        assert not live.watching()
        async with c.stream("GET", f"/api/explorations/{eid}/live") as s:  # ends when the audit does
            text = (await s.aread()).decode()
        assert (await c.get(f"/api/explorations/{eid}")).json()["status"] == "finished"
        assert not live.watching() and not profiling.installed()
        assert "event: hello" in text and "event: frame" in text and "event: events" in text and "event: end" in text
        items = []
        for block in text.split("\r\n\r\n") if "\r\n\r\n" in text else text.split("\n\n"):
            lines = block.replace("\r\n", "\n").split("\n")
            if "event: events" in lines:
                items += json.loads(next(ln[6:] for ln in lines if ln.startswith("data: ")))["items"]
        kinds = {i["kind"] for i in items}
        assert {"pointer", "key", "nav", "phase"} <= kinds, kinds
        assert any(i["kind"] == "pointer" and "x" in i for i in items)
        assert any(i.get("lane", "").startswith("crawl:") for i in items)
        # finished: nothing to watch, nothing to pin
        async with c.stream("GET", f"/api/explorations/{eid}/live") as s:
            assert "event: end" in (await s.aread()).decode()
        assert (await c.post(f"/api/explorations/{eid}/live/pin", json={"page": "p1"})).status_code == 409


# ---------------------------------------------------------------------------------------------------------------------
# a task run's two agents, side by side


async def test_the_other_agent_of_the_same_run_is_shown_beside_the_first() -> None:
    from accesspath import live

    hub = live.LiveHub("pair-test")
    sessions: list[FakeSession] = []

    async def new_session(entry):
        fs = FakeSession()
        sessions.append(fs)
        return fs

    hub.new_session = new_session
    tok = live.LIVE_PAIR.set("run-1")
    try:
        mouse = hub.register(FakePage(), object(), "task run: mouse agent")
        kb = hub.register(FakePage(), object(), "task run: keyboard agent")
    finally:
        live.LIVE_PAIR.reset(tok)
    other = hub.register(FakePage(), object(), "task run: mouse agent")  # another run: no pair
    assert mouse.pair == kb.pair == "run-1" and other.pair is None
    sub = hub.subscribe()
    try:
        hub.pin(kb.id)
        await hub._retarget()
        assert hub.cast is not None and hub.cast.entry is kb
        assert hub.cast2 is not None and hub.cast2.entry is mouse  # its pair, not the unrelated mouse browser
        snap = hub.pages_snapshot()
        assert snap["cast"] == kb.id and snap["cast2"] == mouse.id
        # Frames of each go to the viewer, labelled with their page.
        hub._frame(kb, {"data": "AAAA", "metadata": {"deviceWidth": 1280, "deviceHeight": 800}})
        hub._frame(mouse, {"data": "BBBB", "metadata": {"deviceWidth": 1280, "deviceHeight": 800}})
        frames = [d for k, d in hub.drain(sub) if k == "frame"]
        assert {f["page"] for f in frames} == {kb.id, mouse.id}
        # The companion closes: its screencast stops; the first stays.
        hub.unregister(mouse)
        await asyncio.sleep(0)
        assert hub.cast2 is None and hub.cast is not None
    finally:
        hub.unsubscribe(sub)
        await asyncio.sleep(0)
    assert hub.cast is None and hub.cast2 is None
