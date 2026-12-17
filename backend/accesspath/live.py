"""Live view of a running audit: the page the engine is driving (a Chromium screencast, not screenshots), where the
pointer goes, where keyboard focus lands, and what the engine does (navigations, waits, DOM reads, model calls).

Observation only: nothing here changes what the audit does or finds.

Cost model:
* Nobody watching (no subscriber): no instrumentation is installed, no CDP session exists, no screencast runs and no
  page is read. A browser context registers its page with the audit's hub (a dict insert) and unregisters it on close;
  the pipeline's phase and model-call notes are an attribute check. That is all.
* Someone watching: the Playwright call instrumentation shared with the profiler (profiling.set_observer) reports each
  call after it returns; the hub turns it into a feed item (coordinates come from the call's own arguments). ONE page
  is screencast at a time (the pinned one, else the most recently active), JPEG, max 960 px wide, at most ~6 frames a
  second: every frame is acknowledged, and acknowledgements are spaced so that Chromium captures no faster than that.
  On that page only, one small read after a key press (where focus went, its box) and after a pointer action (what is
  under the pointer), sent on the page's CDP session without the audit waiting for it, at most one at a time.
  When the last viewer leaves, the screencast stops, the CDP session is detached and the instrumentation is removed.

Privacy: typed text is never carried (a count of characters), a single character key is shown as "a character key",
query values in URLs are masked, page text (names) is capped and is only ever data for the client to render as text.
"""

from __future__ import annotations

import asyncio
import contextlib
import itertools
import time
import weakref
from collections import deque
from contextvars import ContextVar
from typing import Any, Callable
from urllib.parse import urlsplit

from accesspath import profiling

LIVE_HUB: ContextVar["LiveHub | None"] = ContextVar("accesspath_live_hub", default=None)
# The test run a browser belongs to: a task run's mouse and keyboard browsers share it, so a viewer can watch the two
# side by side (set by the orchestrator in each agent's task; unset elsewhere).
LIVE_PAIR: ContextVar[str | None] = ContextVar("accesspath_live_pair", default=None)

FPS = 6.0
PAIR_FPS = 3.0  # each of two side-by-side screencasts (a small server sends both)
MAX_WIDTH = 960
MAX_HEIGHT = 960
QUALITY = 50
SWITCH_MIN_S = 4.0  # auto-follow moves the screencast to another page at most this often (a calm view, not a jumpy one)
IDLE_SWITCH_S = 3.0  # ... and only away from a page that has been idle this long (or has closed)
RECENT_S = 3.0  # a page active this recently counts as active when choosing; keyboard pages are preferred among those
EVENT_BUFFER = 500  # feed items kept per viewer between two sends (older ones dropped and counted)
NAME_MAX = 80
URL_MAX = 200
MIN_WAIT_S = 0.05  # fixed waits shorter than this are not listed

# what a description of an element reads (never a field's value)
_DESCRIBE = r"""
const D = (e) => {
  if (!e || e.nodeType !== 1) return null;
  const tag = e.tagName.toLowerCase();
  const t = (s) => (s || '').replace(/\s+/g, ' ').trim().slice(0, 80);
  let name = t(e.getAttribute('aria-label'));
  if (!name && e.getAttribute('aria-labelledby')) {
    name = t(e.getAttribute('aria-labelledby').split(/\s+/).map((i) => { const x = document.getElementById(i); return x ? x.textContent : ''; }).join(' '));
  }
  if (!name && e.labels && e.labels.length) name = t(e.labels[0].textContent);
  if (!name) name = t(e.getAttribute('alt') || e.getAttribute('title') || e.getAttribute('placeholder'));
  if (!name && !['input', 'textarea', 'select', 'option', 'html', 'body'].includes(tag)) name = t(e.innerText || e.textContent);
  const r = e.getBoundingClientRect();
  return { tag, role: t(e.getAttribute('role')), type: tag === 'input' ? t(e.getAttribute('type') || 'text') : '', name,
           x: r.left, y: r.top, w: r.width, h: r.height };
};
"""
FOCUS_JS = "(() => {" + _DESCRIBE + r"""
  let e = document.activeElement;
  while (e && e.shadowRoot && e.shadowRoot.activeElement) e = e.shadowRoot.activeElement;
  if (!e || e === document.body || e === document.documentElement) return { none: true };
  return D(e);
})()"""
POINT_JS = "((x, y) => {" + _DESCRIBE + r"""
  let e = document.elementFromPoint(x, y);
  if (!e) return { none: true };
  const c = e.closest('a[href], button, input, select, textarea, summary, label, [role], [tabindex], [onclick]');
  return D(c || e);
})"""


# ---------------------------------------------------------------------------------------------------------------------
# masking and labels


def clip(s: Any, n: int = NAME_MAX) -> str:
    s = " ".join(str(s or "").split())
    return s if len(s) <= n else s[: n - 1] + "…"


def mask_url(url: Any) -> str:
    """A URL with every query value and the fragment masked (a search the agent typed can end up in the address)."""
    u = str(url or "")
    try:
        p = urlsplit(u)
    except ValueError:
        return clip(u, URL_MAX)
    if not p.scheme or p.scheme in ("about", "data", "blob"):
        return clip(u.split(",", 1)[0] if p.scheme == "data" else u, URL_MAX)
    out = f"{p.scheme}://{p.netloc}{p.path}"
    names = [kv.split("=", 1)[0] for kv in p.query.split("&") if kv]
    names = [k for k in names if k != "run"]  # the benchmark's per-run token
    if names:
        out += "?" + "&".join(f"{clip(k, 30)}=…" for k in names)
    if p.fragment:
        out += "#…"
    return clip(out, URL_MAX)


_NAMED = {" ": "Space"}


def key_label(key: Any) -> str:
    """A key press as shown: named keys and combinations as they are, a single printable character masked."""
    k = str(key or "")
    if k in _NAMED:
        return _NAMED[k]
    parts = k.split("+") if len(k) > 1 else [k]
    last = parts[-1]
    if len(last) == 1 and last != " ":
        parts[-1] = "a character key"
    elif last == " ":
        parts[-1] = "Space"
    return clip("+".join(parts), 40)


def _field_of(cls_name: str, args: tuple[Any, ...]) -> str:
    """The field a form call targets: a selector (Page/Frame) or the locator's own description."""
    if cls_name in ("Page", "Frame") and len(args) > 1:
        return clip(args[1], 60)
    obj = args[0] if args else None
    if cls_name == "Locator":
        try:
            r = repr(obj)
            i = r.find("selector=")
            return clip(r[i + 10:-2] if i >= 0 else r, 60)
        except Exception:  # noqa: BLE001
            return "a field"
    return "the focused field" if cls_name == "Keyboard" else "a field"


# ---------------------------------------------------------------------------------------------------------------------
# throttling


class AckThrottle:
    """Spaces screencast acknowledgements `1 / fps` apart. Chromium captures the next frame only when fewer than a
    few frames are unacknowledged, so the spacing caps how often it captures and encodes; every frame is still
    acknowledged."""

    def __init__(self, fps: float = FPS) -> None:
        self.interval = 1.0 / fps
        self.next_at = 0.0

    def ack_delay(self, now: float) -> float:
        at = max(now, self.next_at)
        self.next_at = at + self.interval
        return at - now


# ---------------------------------------------------------------------------------------------------------------------
# hub


class PageEntry:
    __slots__ = ("id", "page", "context", "lane", "phase", "opened", "last_active", "pos", "closed", "hub", "pair",
                 "__weakref__")

    def __init__(self, pid: str, page: Any, context: Any, lane: str, phase: str, hub: "LiveHub | None" = None) -> None:
        self.hub = hub
        self.id = pid
        self.page = page
        self.context = context
        self.lane = lane
        self.phase = phase
        self.opened = time.monotonic()
        self.last_active = 0.0
        self.pos: tuple[float, float] | None = None
        self.closed = False
        self.pair = LIVE_PAIR.get()

    def url(self) -> str:
        try:
            return mask_url(self.page.url)  # a property: no browser round trip
        except Exception:  # noqa: BLE001
            return ""


class Subscriber:
    def __init__(self) -> None:
        self.items: deque[dict[str, Any]] = deque(maxlen=EVENT_BUFFER)
        self.frame: dict[str, Any] | None = None
        self.frame2: dict[str, Any] | None = None  # the companion browser's latest frame (the other agent of the run)
        self.pages_dirty = True
        self.dropped = 0
        self.wake = asyncio.Event()

    def push(self, item: dict[str, Any]) -> None:
        if len(self.items) == self.items.maxlen:
            self.dropped += 1
        self.items.append(item)
        self.wake.set()


def _chan(obj: Any) -> int | None:
    """The page channel a Page, Mouse or Keyboard belongs to (Mouse and Keyboard send on their page's channel)."""
    try:
        return id(obj._impl_obj._channel)
    except Exception:  # noqa: BLE001
        return None


class Screencast:
    """One page's screencast over its own CDP session."""

    def __init__(self, hub: "LiveHub", entry: PageEntry, fps: float = FPS) -> None:
        self.hub = hub
        self.entry = entry
        self.session: Any = None
        self.throttle = AckThrottle(fps)
        self.stopped = False
        self.frames = 0
        self.acks = 0
        self._want: dict[str, Any] = {}  # "focus" / "point": the latest request (coalesced)
        self._busy: set[str] = set()

    async def start(self, new_session: Callable[..., Any] | None = None) -> None:
        if new_session is None:
            from playwright.async_api import BrowserContext

            orig = profiling.original(BrowserContext, "new_cdp_session")
            self.session = await orig(self.entry.context, self.entry.page)
        else:
            self.session = await new_session(self.entry)
        self.session.on("Page.screencastFrame", self._on_frame)
        await self.session.send("Page.startScreencast", {"format": "jpeg", "quality": QUALITY, "maxWidth": MAX_WIDTH,
                                                         "maxHeight": MAX_HEIGHT, "everyNthFrame": 1})

    def _on_frame(self, params: dict[str, Any]) -> None:
        sid = params.get("sessionId")
        self.frames += 1
        delay = self.throttle.ack_delay(time.monotonic())
        loop = asyncio.get_event_loop()
        if delay <= 0:
            self._ack(sid)
        else:
            loop.call_later(delay, self._ack, sid)
        if not self.stopped:
            self.hub._frame(self.entry, params)

    def _ack(self, sid: Any) -> None:
        if self.stopped or self.session is None:
            return
        self.acks += 1
        asyncio.ensure_future(self._send_quiet("Page.screencastFrameAck", {"sessionId": sid}))

    async def _send_quiet(self, method: str, params: dict[str, Any] | None = None, timeout: float = 2.0) -> Any:
        try:
            return await asyncio.wait_for(self.session.send(method, params or {}), timeout)
        except Exception:  # noqa: BLE001 - the page may be closing
            return None

    async def stop(self) -> None:
        if self.stopped:
            return
        self.stopped = True
        if self.session is None:
            return
        await self._send_quiet("Page.stopScreencast")
        try:
            await asyncio.wait_for(self.session.detach(), 2.0)
        except Exception:  # noqa: BLE001
            pass

    def read(self, what: str, of: int, expr: str) -> None:
        """Schedule a read on this page (focus after a key, the element under the pointer), coalesced: at most one in
        flight per kind; a newer request replaces one still waiting. The audit never waits for it."""
        if self.stopped:
            return
        self._want[what] = (of, expr)
        if what not in self._busy:
            self._busy.add(what)
            asyncio.ensure_future(self._reader(what))

    async def _reader(self, what: str) -> None:
        try:
            while not self.stopped and what in self._want:
                of, expr = self._want.pop(what)
                res = await self._send_quiet("Runtime.evaluate", {"expression": expr, "returnByValue": True,
                                                                  "silent": True}, timeout=1.0)
                val = ((res or {}).get("result") or {}).get("value") if isinstance(res, dict) else None
                if isinstance(val, dict) and not self.stopped:
                    try:
                        self.hub._described(self.entry, what, of, val)
                    except (TypeError, ValueError):  # page script can spoof what the read returns: skip it
                        pass
        finally:
            self._busy.discard(what)


class LiveHub:
    """One audit's live view: the pages its browser contexts opened, its viewers, and the screencast."""

    def __init__(self, key: str) -> None:
        self.key = key
        self.t0 = time.monotonic()
        self.pages: dict[str, PageEntry] = {}
        self._by_chan: dict[int, PageEntry] = {}
        self._by_page: dict[int, PageEntry] = {}
        self._subs: set[Subscriber] = set()
        self._seq = itertools.count(1)
        self._pid = itertools.count(1)
        self.phase = ""
        self.pinned: str | None = None
        self.cast: Screencast | None = None
        self.cast2: Screencast | None = None  # the other agent of the same task run, shown beside the first
        self.closed = False
        self._loop_task: asyncio.Task[Any] | None = None
        self._kick: asyncio.Event | None = None
        self._switched = 0.0
        self._task_page: "weakref.WeakKeyDictionary[Any, PageEntry]" = weakref.WeakKeyDictionary()
        self._dom: list[Any] = [0, 0.0, None, None]  # count, seconds, last script, last page id (since last flush)
        self.new_session: Callable[..., Any] | None = None  # tests: a fake CDP session factory

    # -- registration (always; trivially cheap) --

    @property
    def watched(self) -> bool:
        return bool(self._subs)

    def register(self, page: Any, context: Any, lane: str = "") -> PageEntry:
        e = PageEntry(f"p{next(self._pid)}", page, context, lane or "browser", self.phase, self)
        self.pages[e.id] = e
        self._by_page[id(page)] = e
        c = _chan(page)
        if c is not None:
            self._by_chan[c] = e
        if self._subs:
            self._emit(e, {"kind": "open"})
            self._changed()
        return e

    def unregister(self, e: PageEntry | None) -> None:
        if e is None:
            return
        e.closed = True
        self.pages.pop(e.id, None)
        self._by_page.pop(id(e.page), None)
        c = _chan(e.page)
        if c is not None and self._by_chan.get(c) is e:
            self._by_chan.pop(c, None)
        if self.cast is not None and self.cast.entry is e:
            cast, self.cast = self.cast, None
            asyncio.ensure_future(cast.stop())  # the context is closing anyway: never wait for it
        if self.cast2 is not None and self.cast2.entry is e:
            cast2, self.cast2 = self.cast2, None
            asyncio.ensure_future(cast2.stop())
        if self.pinned == e.id:
            self.pinned = None
        if self._subs:
            self._emit(e, {"kind": "close"})
            self._changed()

    # -- viewers --

    def subscribe(self) -> Subscriber:
        s = Subscriber()
        first = not self._subs
        self._subs.add(s)
        if first:
            _watch(self, True)
            self._kick = asyncio.Event()
            self._loop_task = asyncio.ensure_future(self._run())
        return s

    def unsubscribe(self, s: Subscriber) -> None:
        if s not in self._subs:
            return
        self._subs.discard(s)
        if not self._subs:
            _watch(self, False)
            task, self._loop_task = self._loop_task, None
            if task is not None and not task.done():
                task.cancel()
            for cast in (self.cast, self.cast2):
                if cast is not None:
                    asyncio.ensure_future(cast.stop())
            self.cast = self.cast2 = None
            self.pinned = None

    def pin(self, pid: str | None) -> bool:
        if pid is not None and pid not in self.pages:
            return False
        self.pinned = pid
        self._changed()
        return True

    def close(self) -> None:
        self.closed = True
        for s in list(self._subs):
            s.wake.set()

    def hello(self) -> dict[str, Any]:
        return {"fps": FPS, "max_width": MAX_WIDTH, **self.pages_snapshot()}

    def pages_snapshot(self) -> dict[str, Any]:
        now = time.monotonic()
        cast = self.cast.entry.id if self.cast is not None else None
        cast2 = self.cast2.entry.id if self.cast2 is not None else None
        return {"phase": self.phase, "pinned": self.pinned, "cast": cast, "cast2": cast2, "pages": [
            {"id": e.id, "lane": e.lane, "phase": e.phase, "url": e.url(),
             "idle_s": round(now - e.last_active, 1) if e.last_active else None, "cast": e.id in (cast, cast2)}
            for e in self.pages.values()]}

    def drain(self, s: Subscriber) -> list[tuple[str, dict[str, Any]]]:
        """What a viewer is sent next: the page list if it changed, the feed items, then the latest frame."""
        out: list[tuple[str, dict[str, Any]]] = []
        if s.pages_dirty:
            s.pages_dirty = False
            out.append(("pages", self.pages_snapshot()))
        if s.items or s.dropped:
            out.append(("events", {"items": list(s.items), "dropped": s.dropped}))
            s.items.clear()
            s.dropped = 0
        if s.frame is not None:
            out.append(("frame", s.frame))
            s.frame = None
        if s.frame2 is not None:
            out.append(("frame", s.frame2))
            s.frame2 = None
        return out

    # -- notes from the pipeline --

    def note(self, kind: str, data: dict[str, Any]) -> None:
        if kind == "phase":
            self.phase = str(data.get("phase") or "")
        if self._subs:
            self._emit(None, {"kind": kind, **data})
            if kind == "phase":
                self._changed()

    # -- instrumentation callbacks (only while watched) --

    def _entry_of(self, cls_name: str, obj: Any) -> PageEntry | None:
        if cls_name in ("Mouse", "Keyboard"):
            c = _chan(obj)
            return self._by_chan.get(c) if c is not None else None
        if cls_name == "Page":
            return self._by_page.get(id(obj))
        if cls_name in ("Frame", "Locator"):
            try:
                return self._by_page.get(id(obj.page))
            except Exception:  # noqa: BLE001
                return None
        return None

    def on_call(self, cls_name: str, name: str, args: tuple[Any, ...], kwargs: dict[str, Any], t0: float, t1: float,
                err: BaseException | None) -> None:
        cat = _cat(cls_name, name)
        if cat is None:
            return
        task = asyncio.current_task()
        entry = self._entry_of(cls_name, args[0]) if args and cls_name != "asyncio" else None
        if entry is not None:
            if task is not None:
                self._task_page[task] = entry
        elif task is not None:
            entry = self._task_page.get(task)
        ms = round((t1 - t0) * 1000)
        if cat == profiling.DOM:
            d = self._dom
            d[0] += 1
            d[1] += t1 - t0
            i = 2 if name.startswith("eval_on") else 1
            if name.startswith("eval"):
                d[2] = args[i] if len(args) > i else kwargs.get("expression")
            else:
                d[2] = f"{cls_name}.{name}"
            d[3] = entry.id if entry is not None else d[3]
            return
        item: dict[str, Any] | None = None
        cast = next((c for c in (self.cast, self.cast2) if c is not None and entry is not None and c.entry is entry), None)
        if cat == profiling.KEYBOARD:
            i = 2 if cls_name in ("Page", "Frame") else 1
            if name in ("press", "down", "up"):
                key = args[i] if len(args) > i else kwargs.get("key", "")
                item = {"kind": "key", "key": key_label(key), "action": name}
                if cast is not None and name == "press":
                    item["seq"] = next(self._seq)
                    cast.read("focus", item["seq"], FOCUS_JS)
            else:  # type / insert_text / press_sequentially: a count, never the text
                text = args[i] if len(args) > i else kwargs.get("text", "")
                item = {"kind": "type", "chars": len(str(text or "")), "field": _field_of(cls_name, args)}
                if cast is not None:
                    item["seq"] = next(self._seq)
                    cast.read("focus", item["seq"], FOCUS_JS)
        elif cat == profiling.POINTER:
            item = {"kind": "pointer", "action": name}
            if cls_name == "Mouse":
                if name in ("move", "click", "dblclick") and len(args) >= 3:
                    x, y = float(args[1]), float(args[2])
                    if entry is not None:
                        entry.pos = (x, y)
                    item.update(x=round(x, 1), y=round(y, 1))
                elif name == "wheel":
                    item.update(dx=args[1] if len(args) > 1 else kwargs.get("delta_x"),
                                dy=args[2] if len(args) > 2 else kwargs.get("delta_y"))
                elif entry is not None and entry.pos is not None:
                    item.update(x=round(entry.pos[0], 1), y=round(entry.pos[1], 1))
                if cast is not None and "x" in item and name != "up":
                    item["seq"] = next(self._seq)
                    cast.read("point", item["seq"], f"{POINT_JS}({item['x']}, {item['y']})")
            else:
                item["target"] = _field_of(cls_name, args)
        elif cat == profiling.FORM:
            item = {"kind": "form", "action": name, "field": _field_of(cls_name, args)}
            if name == "fill":
                i = 2 if cls_name in ("Page", "Frame") else 1
                item["chars"] = len(str((args[i] if len(args) > i else kwargs.get("value", "")) or ""))
        elif cat == profiling.NAV:
            if name in ("goto", "wait_for_url"):
                item = {"kind": "nav", "action": name, "url": mask_url(args[1] if len(args) > 1 else kwargs.get("url"))}
            elif name == "wait_for_load_state":
                item = {"kind": "wait", "what": f"page load ({args[1] if len(args) > 1 else kwargs.get('state', 'load')})"}
            else:
                item = {"kind": "nav", "action": name, "url": entry.url() if entry is not None else ""}
        elif cat == profiling.SETTLE:
            if name == "sleep":
                s = float(args[0]) if args else 0.0
            else:
                v = args[1] if len(args) > 1 else kwargs.get("timeout", 0)
                s = float(v or 0) / 1000.0
            if s < MIN_WAIT_S:
                return
            item = {"kind": "sleep", "s": round(s, 3)}
        elif cat == profiling.CONDITION:
            item = {"kind": "wait", "what": name.replace("_", " ")}
        elif cat == profiling.SCREENSHOT:
            item = {"kind": "shot"}
        if item is None:
            return
        item["ms"] = ms
        if err is not None:
            item["error"] = clip(err.__class__.__name__, 40)
        if entry is not None and item["kind"] in ("key", "type", "pointer", "form", "nav"):
            entry.last_active = time.monotonic()
            if (self.cast is None or self.cast.entry is not entry) and (self.cast2 is None or self.cast2.entry is not entry):
                kick = self._kick
                if kick is not None:
                    kick.set()
        self._emit(entry, item)

    # -- output --

    def _emit(self, entry: PageEntry | None, item: dict[str, Any]) -> None:
        item.setdefault("seq", next(self._seq))
        item["t"] = round(time.monotonic() - self.t0, 3)
        if entry is not None:
            item["page"] = entry.id
            item["lane"] = entry.lane
        for s in self._subs:
            s.push(item)

    def _changed(self) -> None:
        for s in self._subs:
            s.pages_dirty = True
            s.wake.set()
        if self._kick is not None:
            self._kick.set()

    def _frame(self, entry: PageEntry, params: dict[str, Any]) -> None:
        meta = params.get("metadata") or {}
        payload = {"page": entry.id, "lane": entry.lane, "url": entry.url(), "t": round(time.monotonic() - self.t0, 3),
                   "data": params.get("data") or "", "dw": meta.get("deviceWidth"), "dh": meta.get("deviceHeight"),
                   "top": meta.get("offsetTop", 0)}
        second = self.cast2 is not None and self.cast2.entry is entry
        for s in self._subs:
            if second:
                s.frame2 = payload
            else:
                s.frame = payload
            s.wake.set()

    def _described(self, entry: PageEntry, what: str, of: int, val: dict[str, Any]) -> None:
        if not self._subs:
            return
        item: dict[str, Any] = {"kind": "focus" if what == "focus" else "target", "of": of}
        if val.get("none"):
            item["none"] = True
        else:
            item.update(tag=clip(val.get("tag"), 20), role=clip(val.get("role"), 30), type=clip(val.get("type"), 20),
                        name=clip(val.get("name")),
                        box=[round(float(val.get(k) or 0), 1) for k in ("x", "y", "w", "h")])
        self._emit(entry, item)

    def _flush_dom(self) -> None:
        d = self._dom
        if not d[0]:
            return
        script = d[2]
        label = profiling._script_detail(script) if isinstance(script, str) else str(script or "")
        item = {"kind": "dom", "n": d[0], "ms": round(d[1] * 1000), "last": clip(label.split(" #")[0], 70)}
        entry = self.pages.get(d[3]) if d[3] else None
        self._dom = [0, 0.0, None, None]
        self._emit(entry, item)

    # -- the hub's own task while watched: picks the page to screencast, aggregates DOM reads --

    def _choose(self) -> PageEntry | None:
        if self.pinned and self.pinned in self.pages:
            return self.pages[self.pinned]
        alive = [e for e in self.pages.values() if not e.closed]
        if not alive:
            return None
        now = time.monotonic()
        # Prefer a keyboard browser that is active (what a keyboard user would meet), then the most recently active.
        best = max(alive, key=lambda e: (bool(e.last_active) and now - e.last_active < RECENT_S and "keyboard" in e.lane,
                                         e.last_active, e.opened))
        cur = self.cast.entry if self.cast is not None else None
        if cur is not None and cur in alive and (now - cur.last_active < IDLE_SWITCH_S or best is cur):
            return cur
        return best

    def _companion(self, primary: PageEntry | None) -> PageEntry | None:
        """The other agent's browser of the same task run, if it is open (mouse beside keyboard)."""
        if primary is None or not primary.pair:
            return None
        others = [e for e in self.pages.values() if not e.closed and e is not primary and e.pair == primary.pair]
        return max(others, key=lambda e: e.opened) if others else None

    async def _start_cast(self, target: PageEntry, fps: float) -> Screencast | None:
        cast = Screencast(self, target, fps)
        try:
            await asyncio.wait_for(cast.start(self.new_session), 5.0)
        except Exception:  # noqa: BLE001 - a page closing as it is picked
            await cast.stop()
            return None
        if target.closed:
            await cast.stop()
            return None
        return cast

    async def _retarget_companion(self) -> None:
        want = self._companion(self.cast.entry if self.cast is not None else None)
        cur = self.cast2.entry if self.cast2 is not None else None
        if want is cur:
            return
        old, self.cast2 = self.cast2, None
        if old is not None:
            await old.stop()
        if want is not None and self._subs:
            cast2 = await self._start_cast(want, PAIR_FPS)
            if cast2 is not None:
                if self.cast2 is None and not want.closed:
                    self.cast2 = cast2
                else:
                    await cast2.stop()
        self._changed()

    async def _retarget(self) -> None:
        target = self._choose()
        if self.cast2 is not None and target is self.cast2.entry and self.cast is not None:
            target = self.cast.entry  # its companion is already shown beside it: no swap
        cur = self.cast.entry if self.cast is not None else None
        if target is cur:
            await self._retarget_companion()
            return
        now = time.monotonic()
        if cur is not None and not (self.pinned and target is not None and target.id == self.pinned) and \
                now - self._switched < SWITCH_MIN_S:
            return
        old, self.cast = self.cast, None
        if old is not None:
            await old.stop()
        self._switched = now
        if target is not None and not target.closed and self._subs:
            cast = Screencast(self, target)
            self.cast = cast
            try:
                await asyncio.wait_for(cast.start(self.new_session), 5.0)
            except Exception:  # noqa: BLE001 - a page closing as it is picked: the next pass picks another
                if self.cast is cast:
                    self.cast = None
                await cast.stop()
            if self.cast is cast and target.closed:  # closed while starting
                self.cast = None
                await cast.stop()
        self._changed()
        await self._retarget_companion()

    async def _run(self) -> None:
        last_dom = time.monotonic()
        while self._subs and not self.closed:
            kick = self._kick
            if kick is not None:
                try:
                    await asyncio.wait_for(kick.wait(), 0.3)
                except asyncio.TimeoutError:
                    pass
                kick.clear()
            try:
                await self._retarget()
            except Exception:  # noqa: BLE001 - observation never ends the audit
                pass
            if time.monotonic() - last_dom >= 1.0:
                last_dom = time.monotonic()
                self._flush_dom()


_CATS: dict[tuple[str, str], str | None] = {}


def _cat(cls_name: str, name: str) -> str | None:
    key = (cls_name, name)
    if key not in _CATS:
        if cls_name == "asyncio":
            _CATS[key] = profiling.SETTLE
        else:
            c = profiling._category(cls_name, name)
            _CATS[key] = None if c in (None, profiling.SETUP) or cls_name in ("Browser", "BrowserType", "BrowserContext",
                                                                                "JSHandle") else c
    return _CATS[key]


# ---------------------------------------------------------------------------------------------------------------------
# process-wide: hubs by audit, and the observer installed while any hub is watched

_hubs: dict[str, LiveHub] = {}
_watched: set[int] = set()


def _observe(cls_name: str, name: str, args: tuple[Any, ...], kwargs: dict[str, Any], t0: float, t1: float,
             err: BaseException | None) -> None:
    hub = LIVE_HUB.get()
    if hub is None or not hub._subs:
        return
    hub.on_call(cls_name, name, args, kwargs, t0, t1, err)


def _watch(hub: LiveHub, on: bool) -> None:
    if on:
        if not _watched:
            profiling.set_observer(_observe)
        _watched.add(id(hub))
    else:
        _watched.discard(id(hub))
        if not _watched:
            profiling.set_observer(None)


def watching() -> bool:
    """True while some audit's live view has a viewer (the instrumentation is installed only then)."""
    return bool(_watched)


def open_hub(key: str) -> LiveHub:
    hub = _hubs.get(key)
    if hub is None or hub.closed:
        hub = _hubs[key] = LiveHub(key)
    return hub


def get_hub(key: str) -> LiveHub | None:
    return _hubs.get(key)


def close_hub(key: str) -> None:
    hub = _hubs.pop(key, None)
    if hub is not None:
        hub.close()


@contextlib.asynccontextmanager
async def paired(key: str, cm: Any) -> Any:
    """Enter `cm` (a browser context) with its page tagged as part of the test run `key`, so the live view can show the
    run's two agents side by side. The tag applies only while `cm` registers its page."""
    async with contextlib.AsyncExitStack() as stack:
        tok = LIVE_PAIR.set(key)
        try:
            val = await stack.enter_async_context(cm)
        finally:
            LIVE_PAIR.reset(tok)
        yield val


def register(page: Any, context: Any, lane: str = "") -> PageEntry | None:
    """A browser context's page, for the audit running in this task (None outside an audit)."""
    hub = LIVE_HUB.get()
    if hub is None:
        return None
    return hub.register(page, context, lane)


def unregister(entry: PageEntry | None) -> None:
    if entry is not None and entry.hub is not None:
        entry.hub.unregister(entry)


def note(kind: str, data: dict[str, Any]) -> None:
    hub = LIVE_HUB.get()
    if hub is not None and (hub._subs or kind == "phase"):
        hub.note(kind, data)
