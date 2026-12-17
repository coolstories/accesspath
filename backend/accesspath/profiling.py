"""Where an audit's wall-clock time goes (performance plan P-WS1).

A profile is opt-in (ExploreOptions.profile, or ACCESSPATH_PROFILE=1) and changes nothing the audit does: it only
times what already happens. Two kinds of span are recorded:

* operations (leaf, by category): every Playwright call on Page / Frame / Locator / ElementHandle / Keyboard / Mouse /
  BrowserContext / Browser / BrowserType (wrapped at runtime while a profile is active), every `asyncio.sleep`, the
  per-host pacer's waits, the crawler's settle, and every LLM call (cached or not). An operation started inside
  another operation of the same task belongs to the outer one (a settle that reads the DOM is a settle), so busy time
  is never counted twice within one task.
* activities (named, nestable): crawl probes, Tab sweeps, rehearsals, escalations, differential runs by kind,
  keyboard-equivalence re-runs, the AI keyboard second opinion, graph-verdict re-tests, fixes, repairs...

Attribution follows asyncio's own context: the recorder, the "inside an operation" flag and the activity stack are
ContextVars, so concurrent tasks (parallel crawl probes, the mouse and keyboard agents of one differential) attribute
to their own spans. Because work runs in parallel, each category reports both its summed busy time and its wall-clock
union, per phase and overall; "share" splits every instant of wall time between the operations running at that
instant (weighted by how many of each), so shares plus "other" (no operation running: Python work, event emission,
scheduling) add up exactly to the wall time.

Categories kept apart: navigation + page load (goto/reload/go_back, load-state and URL waits), rate-limit pacing,
DOM extraction, keyboard, pointer, form input, screenshots, fixed waits (wait_for_timeout, sleeps, the crawler's
settle; its slowdown multiplier is in the key), condition waits (selector/function/event), AI inference (cached
apart), browser setup/teardown, and other. Repeated state exploration is reported beside them (it is made of them):
re-observing a state already in the graph (same path and fingerprint), re-probing a control already probed (same
fingerprint, href and name, in any state), and restoring a state by reloading its URL and replaying its steps.

Print a stored profile: `python -m accesspath.profiling <result.json>` (or format_profile(res["profile"])).
"""

from __future__ import annotations

import asyncio
import functools
import hashlib
import json
import os
import re
import sys
import threading
from contextlib import contextmanager
from contextvars import ContextVar
from time import perf_counter
from typing import Any, Callable, Iterator

NAV = "navigation"
PACING = "rate_limit_pacing"
DOM = "dom_extraction"
KEYBOARD = "keyboard"
POINTER = "pointer"
FORM = "form_input"
SCREENSHOT = "screenshot"
SETTLE = "fixed_wait"
CONDITION = "condition_wait"
AI = "ai_inference"
AI_CACHED = "ai_inference_cached"
SETUP = "browser_setup"
OTHER = "other"

CATEGORIES = (NAV, PACING, DOM, KEYBOARD, POINTER, FORM, SCREENSHOT, SETTLE, CONDITION, AI, AI_CACHED, SETUP)
REPEATED = "repeated_state_exploration"  # a cross-cutting category: overlaps the operation categories it is made of
TITLES = {NAV: "navigation + page load", PACING: "rate-limit pacing", DOM: "DOM extraction", KEYBOARD: "keyboard",
          POINTER: "pointer actions", FORM: "form input (fill/select)", SCREENSHOT: "screenshots",
          SETTLE: "fixed waits (timeouts/settles/sleeps)", CONDITION: "condition waits (selector/function/event)",
          REPEATED: "repeated state exploration", AI: "AI inference", AI_CACHED: "AI inference (cached)",
          SETUP: "browser setup/teardown", OTHER: "other (no operation running)"}

_PROF: ContextVar["Profiler | None"] = ContextVar("accesspath_profiler", default=None)
_IN_OP: ContextVar[bool] = ContextVar("accesspath_profiler_in_op", default=False)
_ACT: ContextVar[tuple[str, ...]] = ContextVar("accesspath_profiler_activity", default=())
_HANDLE: ContextVar["_Act | None"] = ContextVar("accesspath_profiler_activity_handle", default=None)


def enabled_by_env() -> bool:
    return os.environ.get("ACCESSPATH_PROFILE", "").strip().lower() in ("1", "true", "yes", "on")


def current() -> "Profiler | None":
    return _PROF.get()


# ---------------------------------------------------------------------------------------------------------------------
# recording


class Profiler:
    def __init__(self) -> None:
        self.t0 = perf_counter()
        self.t1: float | None = None
        # (start, end, category, action key, activity stack)
        self.ops: list[tuple[float, float, str, str, tuple[str, ...]]] = []
        # (start, end, activity kind)
        self.acts: list[tuple[float, float, str]] = []
        self.phases: list[tuple[str, float]] = []
        # repeated state exploration: (start, end, kind, equivalence key); visits per (kind, key)
        self.repeats: list[tuple[float, float, str, str]] = []
        self.visits: dict[tuple[str, str], int] = {}
        self.meta: dict[str, Any] = {}

    def phase(self, name: str) -> None:
        self.phases.append((name, perf_counter()))

    def stop(self) -> None:
        if self.t1 is None:
            self.t1 = perf_counter()

    def report(self, top: int = 15) -> dict[str, Any]:
        return build_report(self, top=top)


class _Op:
    """A mutable handle on an open operation span: the category or key may be settled before it closes (an LLM call
    is known to be cached only after the cache lookup)."""

    __slots__ = ("cat", "key")

    def __init__(self, cat: str, key: str) -> None:
        self.cat = cat
        self.key = key


@contextmanager
def op(cat: str, key: str = "") -> Iterator[_Op]:
    """Time one operation of `cat` (outermost operation in this task wins). No-op without an active profile."""
    handle = _Op(cat, key)
    prof = _PROF.get()
    if prof is None or _IN_OP.get():
        yield handle
        return
    tok = _IN_OP.set(True)
    t = perf_counter()
    try:
        yield handle
    finally:
        prof.ops.append((t, perf_counter(), handle.cat, handle.key, _ACT.get()))
        _IN_OP.reset(tok)


class _Act:
    __slots__ = ("repeat",)

    def __init__(self) -> None:
        self.repeat: tuple[str, str] | None = None


@contextmanager
def activity(kind: str) -> Iterator[None]:
    """Mark a span of named work (nestable). No-op without an active profile."""
    prof = _PROF.get()
    if prof is None:
        yield
        return
    handle = _Act()
    tok = _ACT.set(_ACT.get() + (kind,))
    htok = _HANDLE.set(handle)
    t = perf_counter()
    try:
        yield
    finally:
        t1 = perf_counter()
        prof.acts.append((t, t1, kind))
        if handle.repeat is not None:
            prof.repeats.append((t, t1) + handle.repeat)
        _HANDLE.reset(htok)
        _ACT.reset(tok)


def now() -> float | None:
    """The profiler's clock, or None without an active profile (callers then skip their bookkeeping)."""
    return perf_counter() if _PROF.get() is not None else None


def visit(kind: str, key: str, start: float | None = None) -> bool:
    """Repeated state exploration. Count one visit of the equivalence `key` (a state's path and fingerprint, a
    control's fingerprint + href + name, a recipe restored by reloading its URL). A visit after the first is repeated
    work: with `start` (from now()) the time since `start` is recorded as such; without it the innermost open activity
    (the whole probe or observation) is. Returns True for a repeat. No-op without an active profile."""
    prof = _PROF.get()
    if prof is None:
        return False
    k = (kind, key)
    n = prof.visits.get(k, 0)
    prof.visits[k] = n + 1
    if not n:
        return False
    if start is not None:
        prof.repeats.append((start, perf_counter(), kind, key))
    else:
        h = _HANDLE.get()
        if h is not None:
            h.repeat = (kind, key)
    return True


def note(name: str, value: Any) -> None:
    """A fact about the run worth keeping beside the timings (e.g. the crawler's slowdown multiplier)."""
    prof = _PROF.get()
    if prof is not None:
        prof.meta[name] = value


def timed(kind: str | Callable[..., str]) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Decorator: the async function's every call is an activity of `kind` (when a profile is active). `kind` may be
    a function of the call's arguments (same signature) returning the activity's name."""

    def deco(fn: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(fn)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            if _PROF.get() is None:
                return await fn(*args, **kwargs)
            name = kind
            if callable(kind):
                try:
                    name = kind(*args, **kwargs)
                except Exception:  # noqa: BLE001 - a name is only a label
                    name = getattr(fn, "__name__", "activity")
            with activity(str(name)):
                return await fn(*args, **kwargs)

        return wrapper

    return deco


def phase(name: str) -> None:
    prof = _PROF.get()
    if prof is not None:
        prof.phase(name)


def prompt_key(purpose: str, system: str, user: str) -> str:
    """An LLM call's repeat key: its purpose and a hash of the exact prompt."""
    h = hashlib.sha256((system + "\x00" + user).encode("utf-8", "replace")).hexdigest()[:10]
    return f"{purpose} #{h}"


@contextmanager
def session(enabled: bool = True) -> Iterator["Profiler | None"]:
    """Profile everything awaited inside (this task and the tasks it starts). Yields None when not enabled."""
    if not enabled:
        yield None
        return
    prof = Profiler()
    _install()
    tok = _PROF.set(prof)
    try:
        yield prof
    finally:
        prof.stop()
        _PROF.reset(tok)
        _uninstall()


# ---------------------------------------------------------------------------------------------------------------------
# runtime instrumentation (installed while at least one profile is active, or a live viewer watches: set_observer)

_NAV = {"goto", "reload", "go_back", "go_forward", "wait_for_load_state", "wait_for_url", "set_content"}
_FIXED = {"wait_for_timeout"}
_COND = {"wait_for_function", "wait_for_selector", "wait_for_event", "wait_for_element_state", "wait_for"}
_KEYS = {"press", "type", "press_sequentially", "insert_text", "down", "up"}  # down/up: Keyboard only (Mouse below)
_POINTER = {"click", "dblclick", "tap", "hover", "drag_and_drop", "drag_to", "check", "uncheck", "set_checked", "move",
            "wheel"}
_FORM = {"fill", "clear", "select_option", "set_input_files", "select_text"}
_SHOT = {"screenshot", "pdf"}
_SETUP = {"launch", "launch_persistent_context", "connect", "connect_over_cdp", "new_context", "new_page", "close",
          "add_init_script", "route", "unroute", "unroute_all", "route_web_socket", "route_from_har", "expose_binding",
          "expose_function", "set_viewport_size", "emulate_media", "add_script_tag", "add_style_tag",
          "grant_permissions", "clear_permissions", "set_extra_http_headers", "storage_state", "cookies", "add_cookies",
          "clear_cookies", "set_geolocation", "set_offline", "new_cdp_session", "start_tracing", "stop_tracing",
          "bring_to_front"}
_SKIP = {"pause", "opener", "request_gc", "add_locator_handler", "remove_locator_handler", "requests",
         "console_messages", "page_errors"}


def _category(cls_name: str, name: str) -> str | None:
    if name in _SKIP:
        return None
    if cls_name == "Mouse":
        return POINTER
    if cls_name == "Keyboard":
        return KEYBOARD
    if name in _NAV:
        return NAV
    if name in _FIXED:
        return SETTLE
    if name in _COND:
        return CONDITION
    if name in _KEYS and name not in ("down", "up"):
        return KEYBOARD
    if name in _POINTER:
        return POINTER
    if name in _FORM:
        return FORM
    if name in _SHOT:
        return SCREENSHOT
    if name in _SETUP:
        return SETUP
    return DOM


_RUN_Q = re.compile(r"([?&])run=[^&#]*&?")
_SCRIPT_KEYS: dict[str, str] = {}


def url_key(url: Any) -> str:
    """A URL as a repeat key: the per-run token (?run=...) dropped, everything else kept."""
    return _url_detail(url)


def _url_detail(url: Any) -> str:
    u = str(url)
    if "run=" in u:
        u = _RUN_Q.sub(r"\1", u).rstrip("?&")
    return u[:160]


def _script_detail(script: Any) -> str:
    if not isinstance(script, str):
        return ""
    got = _SCRIPT_KEYS.get(script)
    if got is None:
        flat = " ".join(script.split())
        # head and tail: injected helpers share a long prefix; what the script does is usually at its end
        shown = flat if len(flat) <= 60 else f"{flat[:14]} ... {flat[-40:]}"
        got = f"{shown} #{hashlib.sha1(script.encode('utf-8', 'replace')).hexdigest()[:8]}"
        if len(_SCRIPT_KEYS) < 20000:
            _SCRIPT_KEYS[script] = got
    return got


def _detail_fn(cls_name: str, name: str) -> Callable[[tuple[Any, ...], dict[str, Any]], str] | None:
    if name in ("goto", "wait_for_url"):
        return lambda a, k: _url_detail(a[1] if len(a) > 1 else k.get("url", ""))
    if name in ("evaluate", "evaluate_handle", "evaluate_all", "wait_for_function"):
        return lambda a, k: _script_detail(a[1] if len(a) > 1 else k.get("expression", ""))
    if name in ("eval_on_selector", "eval_on_selector_all"):
        return lambda a, k: _script_detail(a[2] if len(a) > 2 else k.get("expression", ""))
    if name == "press" or (cls_name == "Keyboard" and name in ("down", "up")):
        i = 2 if cls_name in ("Page", "Frame") else 1  # Page/Frame.press(selector, key); others .press(key)
        return lambda a, k: str(a[i] if len(a) > i else k.get("key", ""))[:40]
    if name == "wait_for_timeout":
        return lambda a, k: f"{a[1] if len(a) > 1 else k.get('timeout', '')} ms"
    if name == "wait_for_load_state":
        return lambda a, k: str(a[1] if len(a) > 1 else k.get("state", "load"))
    return None


def _site(depth: int) -> str:
    """Where a wait was called from (file:function:line), so that a fixed wait can be traced to its code."""
    try:
        f = sys._getframe(depth + 1)
        parts = f.f_code.co_filename.replace("\\", "/").rsplit("/", 2)
        return f" @ {'/'.join(parts[-2:])}:{f.f_code.co_name}:{f.f_lineno}"
    except Exception:  # noqa: BLE001 - a key is only a label
        return ""


# An observer of every instrumented call (the live view, accesspath/live.py): called after each call returns or
# raises, as observer(class name, method name, args, kwargs, start, end, error). Set only while someone watches; the
# wrappers read it once per call and it never changes what the call does.
Observer = Callable[[str, str, tuple[Any, ...], dict[str, Any], float, float, "BaseException | None"], None]
_observer: Observer | None = None


def _notify(obs: Observer, cls_name: str, name: str, args: tuple[Any, ...], kwargs: dict[str, Any], t: float,
            err: BaseException | None) -> None:
    try:
        obs(cls_name, name, args, kwargs, t, perf_counter(), err)
    except Exception:  # noqa: BLE001 - observation never disturbs the audit
        pass


async def _observed(obs: Observer, orig: Callable[..., Any], cls_name: str, name: str, args: tuple[Any, ...],
                    kwargs: dict[str, Any]) -> Any:
    t = perf_counter()
    try:
        res = await orig(*args, **kwargs)
    except BaseException as exc:
        _notify(obs, cls_name, name, args, kwargs, t, exc)
        raise
    _notify(obs, cls_name, name, args, kwargs, t, None)
    return res


def set_observer(fn: Observer | None) -> None:
    """Install (fn) or remove (None) the call observer. It shares the profiler's runtime instrumentation: installed
    while a profile is active or an observer is set, removed when neither is."""
    global _observer
    if fn is not None:
        had = _observer is not None
        _observer = fn
        if not had:
            _install()
    elif _observer is not None:
        _observer = None
        _uninstall()


def observer() -> Observer | None:
    return _observer


def _wrap(orig: Callable[..., Any], cat: str, label: str,
          detail: Callable[[tuple[Any, ...], dict[str, Any]], str] | None, site: bool = False,
          cls_name: str = "", name: str = "") -> Callable[..., Any]:
    @functools.wraps(orig)
    async def wrapper(*args: Any, **kwargs: Any) -> Any:
        obs = _observer
        prof = _PROF.get()
        if prof is None or _IN_OP.get():
            if obs is None:
                return await orig(*args, **kwargs)
            return await _observed(obs, orig, cls_name, name, args, kwargs)
        tok = _IN_OP.set(True)
        where = _site(1) if site else ""
        t = perf_counter()
        try:
            if obs is None:
                return await orig(*args, **kwargs)
            return await _observed(obs, orig, cls_name, name, args, kwargs)
        finally:
            t1 = perf_counter()
            key = label
            if detail is not None:
                try:
                    key = f"{label} {detail(args, kwargs)}"
                except Exception:  # noqa: BLE001 - a key is only a label
                    pass
            prof.ops.append((t, t1, cat, key + where, _ACT.get()))
            _IN_OP.reset(tok)

    wrapper.__accesspath_profiled__ = orig  # type: ignore[attr-defined]
    return wrapper


_orig_sleep = asyncio.sleep


async def _sleep(delay: float, result: Any = None) -> Any:
    obs = _observer
    if obs is not None and delay and delay > 0:
        t = perf_counter()
        try:
            return await _sleep_profiled(delay, result)
        finally:
            _notify(obs, "asyncio", "sleep", (delay,), {}, t, None)
    return await _sleep_profiled(delay, result)


async def _sleep_profiled(delay: float, result: Any = None) -> Any:
    prof = _PROF.get()
    if prof is None or _IN_OP.get() or not delay or delay <= 0:
        return await _orig_sleep(delay, result)
    tok = _IN_OP.set(True)
    where = _site(2)  # the caller of asyncio.sleep (through _sleep)
    t = perf_counter()
    try:
        return await _orig_sleep(delay, result)
    finally:
        prof.ops.append((t, perf_counter(), SETTLE, f"asyncio.sleep {round(float(delay), 3)} s{where}", _ACT.get()))
        _IN_OP.reset(tok)


_lock = threading.Lock()
_installed = 0
_patched: list[tuple[Any, str, Any]] = []


def _classes() -> list[Any]:
    from playwright.async_api import (Browser, BrowserContext, BrowserType, ElementHandle, Frame, JSHandle, Keyboard,
                                      Locator, Mouse, Page)

    return [Page, Frame, Locator, ElementHandle, JSHandle, Keyboard, Mouse, BrowserContext, Browser, BrowserType]


def _install() -> None:
    global _installed
    with _lock:
        _installed += 1
        if _installed > 1:
            return
        import inspect

        try:
            classes = _classes()
        except Exception:  # noqa: BLE001 - no Playwright: only sleeps, LLM calls and explicit spans are timed
            classes = []
        for cls in classes:
            for name, fn in list(vars(cls).items()):
                if name.startswith("_") or not inspect.iscoroutinefunction(fn):
                    continue
                cat = _category(cls.__name__, name)
                if cat is None:
                    continue
                site = name in ("wait_for_timeout", "wait_for_load_state")  # waits: keyed by where they are called
                setattr(cls, name, _wrap(fn, cat, f"{cls.__name__}.{name}", _detail_fn(cls.__name__, name), site,
                                         cls.__name__, name))
                _patched.append((cls, name, fn))
        asyncio.sleep = _sleep  # type: ignore[assignment]


def _uninstall() -> None:
    global _installed
    with _lock:
        _installed = max(0, _installed - 1)
        if _installed:
            return
        while _patched:
            cls, name, fn = _patched.pop()
            setattr(cls, name, fn)
        asyncio.sleep = _orig_sleep  # type: ignore[assignment]


def installed() -> bool:
    return _installed > 0


def original(cls: Any, name: str) -> Callable[..., Any]:
    """A Playwright method as it is without instrumentation (the live view's own calls are not audit work)."""
    fn = getattr(cls, name)
    return getattr(fn, "__accesspath_profiled__", fn)


# ---------------------------------------------------------------------------------------------------------------------
# report


def _union(ivs: list[tuple[float, float]]) -> float:
    if not ivs:
        return 0.0
    ivs = sorted(ivs)
    total = 0.0
    a, b = ivs[0]
    for s, e in ivs[1:]:
        if s > b:
            total += b - a
            a, b = s, e
        elif e > b:
            b = e
    return total + (b - a)


def _window(prof: Profiler, a: float, b: float) -> dict[str, Any]:
    """Per-category count, busy (summed), union and share inside [a, b]; plus other."""
    clipped: list[tuple[float, float, str]] = []
    count: dict[str, int] = {}
    for s, e, cat, _k, _a in prof.ops:
        if a <= s < b:
            count[cat] = count.get(cat, 0) + 1
        if e <= a or s >= b:
            continue
        clipped.append((max(s, a), min(e, b), cat))
    busy: dict[str, float] = {}
    by_cat: dict[str, list[tuple[float, float]]] = {}
    for s, e, cat in clipped:
        busy[cat] = busy.get(cat, 0.0) + (e - s)
        by_cat.setdefault(cat, []).append((s, e))
    union = {cat: _union(iv) for cat, iv in by_cat.items()}
    covered = _union([(s, e) for s, e, _c in clipped])
    # share: sweep; each instant is split between the operations running then
    events: list[tuple[float, int, str]] = []
    for s, e, cat in clipped:
        if e > s:
            events.append((s, 1, cat))
            events.append((e, -1, cat))
    events.sort(key=lambda x: (x[0], x[1]))
    share: dict[str, float] = {}
    active: dict[str, int] = {}
    n = 0
    last = a
    for t, d, cat in events:
        if n > 0 and t > last:
            seg = t - last
            for c, k in active.items():
                if k:
                    share[c] = share.get(c, 0.0) + seg * k / n
        last = t
        active[cat] = active.get(cat, 0) + d
        n += d
    wall = b - a
    cats: dict[str, dict[str, Any]] = {}
    for cat in CATEGORIES:
        cats[cat] = {"count": count.get(cat, 0), "busy_s": round(busy.get(cat, 0.0), 3),
                     "union_s": round(union.get(cat, 0.0), 3), "share_s": round(share.get(cat, 0.0), 3),
                     "share_pct": round(100.0 * share.get(cat, 0.0) / wall, 1) if wall > 0 else 0.0}
    other = max(0.0, wall - covered)
    cats[OTHER] = {"count": 0, "busy_s": None, "union_s": round(other, 3), "share_s": round(other, 3),
                   "share_pct": round(100.0 * other / wall, 1) if wall > 0 else 0.0}
    return {"wall_s": round(wall, 3), "covered_s": round(covered, 3), "other_s": round(other, 3), "categories": cats}


def _bookkeeping_cost() -> float:
    """Seconds of profiler bookkeeping per timed operation (measured here, on this machine)."""
    var: ContextVar[bool] = ContextVar("accesspath_profiler_calibration", default=False)
    sink: list[Any] = []
    n = 5000
    t = perf_counter()
    for _ in range(n):
        _PROF.get()
        var.get()
        tok = var.set(True)
        t0 = perf_counter()
        sink.append((t0, perf_counter(), DOM, "Page.evaluate", ()))
        var.reset(tok)
    return (perf_counter() - t) / n


def _repeated_state_exploration(prof: Profiler, phases: list[dict[str, Any]], marks: list[tuple[str, float, float]],
                                 top: int) -> dict[str, Any]:
    """Category (e): time spent re-observing or re-probing what is equivalent to something already explored. Its
    spans overlap the operation categories (a repeated probe loads, reads the DOM, presses keys), so it is reported
    beside them, never added to them."""
    by_kind: dict[str, dict[str, Any]] = {}
    by_key: dict[tuple[str, str], list[float]] = {}
    for s, e, kind, key in prof.repeats:
        k = by_kind.setdefault(kind, {"revisits": 0, "busy_s": 0.0, "union_s": 0.0, "keys": 0, "_iv": []})
        k["revisits"] += 1
        k["busy_s"] += e - s
        k["_iv"].append((s, e))
        r = by_key.setdefault((kind, key), [0, 0.0])
        r[0] += 1
        r[1] += e - s
    for kind, k in by_kind.items():
        k["union_s"] = round(_union(k.pop("_iv")), 3)
        k["busy_s"] = round(k["busy_s"], 3)
        k["keys"] = len({key for (kd, key) in by_key if kd == kind})
        k["visits"] = sum(n for (kd, _key), n in prof.visits.items() if kd == kind)
    ivs = [(s, e) for s, e, _k, _key in prof.repeats]
    per_phase = []
    for (name, a, b), ph in zip(marks, phases):
        u = _union([(max(s, a), min(e, b)) for s, e in ivs if e > a and s < b])
        per_phase.append({"phase": name, "union_s": round(u, 3),
                          "pct_of_phase": round(100.0 * u / ph["wall_s"], 1) if ph["wall_s"] > 0 else 0.0})
    tops = sorted(by_key.items(), key=lambda kv: -kv[1][1])[:top]
    return {"revisits": len(prof.repeats), "busy_s": round(sum(e - s for s, e in ivs), 3), "union_s": round(_union(ivs), 3),
            "by_kind": by_kind, "phases": per_phase,
            "top": [{"kind": kind, "key": key, "visits": prof.visits.get((kind, key), n + 1), "revisits": n,
                     "total_s": round(t, 3)} for (kind, key), (n, t) in tops]}


# the families of repeated work shown side by side: (name, test on (category, action key))
_FAMILIES: tuple[tuple[str, Callable[[str, str], bool]], ...] = (
    ("url_loads", lambda c, k: c == NAV and (k.startswith("Page.goto ") or k.startswith("Frame.goto "))),
    ("load_waits", lambda c, k: c == NAV and ".wait_for_" in k),
    ("evaluate_scripts", lambda c, k: c in (DOM, CONDITION) and ".eval" in k),
    ("llm_prompts", lambda c, k: c in (AI, AI_CACHED) and "#" in k),
    ("key_presses", lambda c, k: c == KEYBOARD and ".press " in k),
    ("fixed_waits", lambda c, k: c == SETTLE),
)


def build_report(prof: Profiler, top: int = 15) -> dict[str, Any]:
    end = prof.t1 if prof.t1 is not None else perf_counter()
    overall = _window(prof, prof.t0, end)
    # phases: each from its start to the next phase's start (the last to the end of the profile)
    marks = list(prof.phases)
    if not marks or marks[0][1] > prof.t0 + 1e-6:
        marks = [("start", prof.t0)] + marks
    phases: list[dict[str, Any]] = []
    windows: list[tuple[str, float, float]] = []
    for i, (name, start) in enumerate(marks):
        stop = marks[i + 1][1] if i + 1 < len(marks) else end
        if stop < start:
            continue
        if name == "done" and stop - start < 1e-3:
            continue
        w = _window(prof, start, stop)
        phases.append({"phase": name, "start_s": round(start - prof.t0, 3), **w})
        windows.append((name, start, stop))
    # activities by kind, with the operations inside them
    acts: dict[str, dict[str, Any]] = {}
    spans: dict[str, list[tuple[float, float]]] = {}
    for s, e, kind in prof.acts:
        a = acts.setdefault(kind, {"count": 0, "busy_s": 0.0, "union_s": 0.0, "ops": {}})
        a["count"] += 1
        a["busy_s"] += e - s
        spans.setdefault(kind, []).append((s, e))
    for s, e, cat, _k, stack in prof.ops:
        for kind in set(stack):
            a = acts.get(kind)
            if a is not None:
                a["ops"][cat] = a["ops"].get(cat, 0.0) + (e - s)
    for kind, a in acts.items():
        a["union_s"] = round(_union(spans[kind]), 3)
        a["busy_s"] = round(a["busy_s"], 3)
        a["ops"] = {c: round(v, 3) for c, v in sorted(a["ops"].items(), key=lambda kv: -kv[1])}
    acts = dict(sorted(acts.items(), key=lambda kv: -kv[1]["union_s"]))
    # repeated actions: the same call (same URL, same script, same prompt) made more than once
    rep: dict[tuple[str, str], list[float]] = {}
    for s, e, cat, key, _a in prof.ops:
        r = rep.setdefault((cat, key), [0, 0.0])
        r[0] += 1
        r[1] += e - s
    multi = sorted(((c, k, n, t) for (c, k), (n, t) in rep.items() if n > 1), key=lambda x: -x[3])

    def rows(items: list[tuple[str, str, int, float]], n: int) -> list[dict[str, Any]]:
        return [{"category": c, "action": k, "count": cnt, "total_s": round(t, 3), "mean_s": round(t / cnt, 4)}
                for c, k, cnt, t in items[:n]]

    families = {name: rows([x for x in multi if test(x[0], x[1])], 10) for name, test in _FAMILIES}
    per_op = _bookkeeping_cost()
    n_ops = len(prof.ops)
    est = per_op * (n_ops + len(prof.acts))
    wall = end - prof.t0
    return {
        "version": 1,
        "wall_s": round(wall, 3),
        "operations": n_ops,
        "activities_recorded": len(prof.acts),
        "categories": overall["categories"],
        "covered_s": overall["covered_s"],
        "other_s": overall["other_s"],
        "phases": phases,
        "activities": acts,
        REPEATED: _repeated_state_exploration(prof, phases, windows, 10),
        "top_repeated": rows(multi, top),
        "top_repeated_by_family": families,
        "meta": dict(prof.meta),
        "reconcile": {"wall_s": round(wall, 3),
                      "phase_wall_sum_s": round(sum(p["wall_s"] for p in phases), 3),
                      "share_sum_s": round(sum(v["share_s"] for v in overall["categories"].values()), 3)},
        "overhead": {"bookkeeping_per_op_us": round(per_op * 1e6, 2), "estimated_s": round(est, 4),
                     "estimated_pct": round(100.0 * est / wall, 3) if wall > 0 else 0.0},
    }


# ---------------------------------------------------------------------------------------------------------------------
# printing


def _f(v: Any, w: int, nd: int = 1) -> str:
    if v is None:
        return " " * (w - 1) + "-"
    if isinstance(v, float):
        return f"{v:{w}.{nd}f}"
    return f"{v:>{w}}"


def _clip(text: str, n: int) -> str:
    """A key fitted to `n` characters: scheme dropped, the middle elided (the ends tell keys apart)."""
    text = re.sub(r"https?://", "", text)
    return text if len(text) <= n else f"{text[:n // 2 - 2]} .. {text[-(n - n // 2 - 2):]}"


def _short(cat: str) -> str:
    return TITLES.get(cat, cat).split(" (")[0].split(" +")[0]


def format_profile(p: dict[str, Any], top: int = 10) -> str:
    """A readable table of a profile (res["profile"])."""
    out: list[str] = []
    out.append(f"AccessPath profile: wall {p['wall_s']:.1f} s, {p['operations']:,} timed operations, "
               f"est. overhead {p['overhead']['estimated_s']:.3f} s ({p['overhead']['estimated_pct']:.2f} %)")
    if p.get("meta"):
        out.append("  " + ", ".join(f"{k}: {v}" for k, v in p["meta"].items()))
    out.append("")
    out.append(f"{'category':<44}{'calls':>7}{'busy s':>10}{'union s':>10}{'share s':>10}{'share %':>9}")
    for cat in CATEGORIES + (OTHER,):
        v = p["categories"][cat]
        if cat != OTHER and not v["count"] and not v["busy_s"]:
            continue
        out.append(f"{TITLES[cat]:<44}{_f(v['count'] if cat != OTHER else None, 7)}{_f(v['busy_s'], 10)}"
                   f"{_f(v['union_s'], 10)}{_f(v['share_s'], 10)}{_f(v['share_pct'], 9)}")
    out.append(f"{'total (= wall time)':<44}{'':>7}{'':>10}{'':>10}{_f(p['reconcile']['share_sum_s'], 10)}{_f(100.0, 9)}")
    r = p.get(REPEATED) or {}
    if r:
        pct = 100.0 * r["union_s"] / p["wall_s"] if p["wall_s"] else 0.0
        out.append(f"{'repeated state exploration (overlaps above)':<44}{r['revisits']:>7}{r['busy_s']:10.1f}"
                   f"{r['union_s']:10.1f}{'':>10}{pct:9.1f}")
    out.append("")
    out.append("per phase (share of the phase's wall time; union s in brackets):")
    rep_by_phase = {x["phase"]: x for x in r.get("phases") or []}
    for ph in p["phases"]:
        parts = []
        for cat in CATEGORIES + (OTHER,):
            v = ph["categories"][cat]
            if v["share_s"] >= 0.05 or (cat == OTHER and ph["wall_s"] > 0):
                parts.append((v["share_s"], f"{_short(cat)} {v['share_pct']:.0f} % ({v['union_s']:.1f})"))
        parts.sort(key=lambda x: -x[0])
        line = f"  {ph['phase']:<16}{ph['wall_s']:8.1f} s  " + "; ".join(s for _w, s in parts)
        rp = rep_by_phase.get(ph["phase"])
        if rp and rp["union_s"] > 0:
            line += f" | repeated state exploration {rp['pct_of_phase']:.0f} % ({rp['union_s']:.1f})"
        out.append(line)
    if p["activities"]:
        out.append("")
        out.append(f"{'activity':<40}{'n':>5}{'busy s':>10}{'union s':>10}  operations inside (busy s)")
        for kind, a in p["activities"].items():
            ops = ", ".join(f"{_short(c)} {v:.1f}" for c, v in list(a["ops"].items())[:4])
            out.append(f"{kind[:39]:<40}{a['count']:>5}{a['busy_s']:10.1f}{a['union_s']:10.1f}  {ops}")
    if r and r.get("by_kind"):
        out.append("")
        out.append(f"{'repeated state exploration, by kind':<44}{'visits':>7}{'repeats':>8}{'keys':>6}{'busy s':>9}{'union s':>9}")
        for kind, k in sorted(r["by_kind"].items(), key=lambda kv: -kv[1]["union_s"]):
            out.append(f"  {kind[:42]:<42}{k['visits']:>7}{k['revisits']:>8}{k['keys']:>6}{k['busy_s']:9.1f}{k['union_s']:9.1f}")
        out.append(f"  top {top} repeated states/controls {'':<62}{'visits':>7}{'total s':>9}")
        for x in r["top"][:top]:
            out.append(f"    {_clip(x['kind'] + ': ' + x['key'], 96):<96}{x['visits']:>7}{x['total_s']:9.2f}")
    fam = p.get("top_repeated_by_family") or {}
    titles = {"url_loads": "URL loads", "load_waits": "load waits", "evaluate_scripts": "evaluate scripts", "llm_prompts": "LLM purpose + prompt hash",
              "key_presses": "key presses", "fixed_waits": "fixed waits"}
    for name, items in fam.items():
        if not items:
            continue
        out.append("")
        out.append(f"top {top} repeated {titles.get(name, name):<80}{'n':>6}{'total s':>9}{'mean s':>8}")
        for x in items[:top]:
            out.append(f"    {_clip(x['action'], 92):<92}{x['count']:>6}{x['total_s']:9.2f}{x['mean_s']:8.3f}")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    """`python -m accesspath.profiling result.json`: print the profile stored in an exploration result."""
    args = sys.argv[1:] if argv is None else argv
    if not args:
        print("usage: python -m accesspath.profiling <exploration result .json>", file=sys.stderr)
        return 2
    with open(args[0], encoding="utf-8") as fh:
        data = json.load(fh)
    prof = data.get("profile") or (data.get("result_json") or {}).get("profile")
    if not prof:
        print("no profile in this result (run with ExploreOptions(profile=True) or ACCESSPATH_PROFILE=1)", file=sys.stderr)
        return 1
    print(format_profile(prof))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
