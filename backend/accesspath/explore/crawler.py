"""Deterministic, bounded crawler that builds the accessibility graph.

Safety: every probe runs in a fresh read-only context (state-changing requests are aborted at
the network layer, and URLs matching the deny list are never requested with any method), on
authorised origins only, inside the allowed path prefix. All input goes through the same
ActionExecutor and policies as the agents: pointer probes use the standard policy, keyboard
probes the keyboard-only policy (Tab to reach, Enter/Space to activate).

Per page state the crawler records a compact observation, a forward Tab sweep (which controls
receive keyboard focus), and for a bounded set of candidate controls:
* pointer probes: click (or hover, for controls with hover evidence) and observe what changed:
  a navigation, newly visible controls (a revealed state: menu, dialog, popover), or only page
  content (an *effect*, e.g. a custom option being selected). A candidate counts as verified
  interactive only when such an effect is observed; cursor or listener evidence alone does not.
* keyboard probes: whether Tab reaches the same control and Enter/Space (or focus, for hover
  triggers) reproduces the same transition.
Revealed states can themselves reveal further states (nested dialogs/menus) up to
`max_reveal_depth`. States are deduplicated by fingerprint (URL + visible-control set), so
cycles terminate. Everything not explored is recorded with a reason.
"""

from __future__ import annotations

import asyncio
import contextvars
import functools
import hashlib
import re
import time
from contextlib import asynccontextmanager, contextmanager
from dataclasses import dataclass, field
from typing import Any, AsyncIterator, Awaitable, Callable, Iterable, Iterator
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from accesspath.deadline import Stalled, bounded
from accesspath.verify.verifier import event_condition
from accesspath.browser.executor import ActionExecutor, CancelToken, LoopDetected
from accesspath.browser.policy import KEYBOARD_ONLY_POLICY, STANDARD_POLICY
from accesspath.browser.scripts import LOOK_DIFF, LOOK_MARK, POPUP_OPTIONS, RELOCATE, SIGNATURE, wrap
from accesspath.browser.session import get_browser_manager, origin_of
from accesspath.config import get_settings
from accesspath.explore.graph import AccessibilityGraph, Edge, GraphControl, StateNode
from accesspath.explore.snapshot import (
    CENTER_JS,
    FOCUS_FP_JS,
    FOCUS_MATCH_JS,
    BLOCKS_PAGE_JS,
    TAB_POSITION_JS,
    PageSnapshot,
    TITLE_TIPS_JS,
    SCROLL_CENTER_JS,
    SnapControl,
    UNDER_POINTER_JS,
    compact_observation,
    take_snapshot,
)
from accesspath.models import AgentMode, MouseClick, MouseMove, PressKey, RunTrace
from accesspath.browser.pacing import paced_goto
from accesspath.profiling import CONDITION, SETTLE, now as _prof_now, op as _prof_op, timed as _timed, url_key as _url_key, \
    visit as _prof_visit

Emit = Callable[[str, dict[str, Any]], Awaitable[None]]

# Controls whose label suggests committing an action are not probed (unless they are plain links).
COMMIT_WORDS = re.compile(
    r"\b(submit|pay|purchase|buy|order|checkout|place|confirm|delete|remove|send|register|create|sign ?up|"
    r"subscribe|save|donate|log ?out|sign ?out|apply|enrol|enroll|reserve|book|rent|transfer|cancel)\b", re.I)
# Phase 9: labels never probed, even on a suspect (ends the session, destroys data, moves money).
SESSION_WORDS = re.compile(r"\b(delete|remove|log ?out|sign ?out|cancel|transfer|pay|purchase|unsubscribe)\b", re.I)
NAV_ROLES = {"link", "button", "tab", "menuitem", "menuitemradio", "menuitemcheckbox", "treeitem", "summary"}
# Form fields are operated by workflows, not followed as navigation.
FIELD_ROLES = {"textbox", "searchbox", "combobox", "checkbox", "radio", "switch", "slider", "spinbutton", "listbox",
               "option", "gridcell", "radiogroup", "grid", "tree", "menu", "tablist"}
SPACE_ROLES = {"button", "tab", "menuitem", "checkbox", "switch", "option", "summary"}
CONTAINMENT_JS = wrap("""
  const [stops, fps] = arg;
  const q = (s) => __AP.byFp(s);
  const stopEls = stops.map(q).filter(Boolean);
  return fps.map((fp) => { const t = q(fp); return !!t && stopEls.some((a) => a === t || t.contains(a) || a.contains(t)); });
""")
# Fingerprints of the visible controls (semantic or with pointer evidence): what a user could operate now.
# Whether focus is in the same radio group as `arg` (same name in the same form, or the same radiogroup), and whether
# `arg` is checked.
RADIO_FOCUS_JS = wrap("""
  const el = __AP.byFp(arg);
  const a = __AP.deepActive();
  if (!el) return { member: false, checked: false };
  const checked = el.checked === true || el.getAttribute('aria-checked') === 'true';
  if (!a) return { member: false, checked };
  const same = a === el || (a.type === 'radio' && el.type === 'radio' && !!a.name && a.name === el.name && a.form === el.form)
    || (!!el.closest('[role=radiogroup]') && a.closest('[role=radiogroup]') === el.closest('[role=radiogroup]'));
  return { member: !!same, checked };
""")
VISIBLE_CONTROLS_JS = wrap(r"""
  const out = [];
  for (const el of (document.body ? __AP.deepAll(document.body) : [])) {
    if (out.length >= 400) break;
    if (!__AP.isVisible(el)) continue;
    if (__AP.isInteractive(el)) { out.push(__AP.fp(el)); continue; }
    const ev = __AP.pointerEvidence(el);
    if (ev.hover.length && __AP.textOf(el).length <= 80) out.push(__AP.fp(el));
  }
  return out;
""")
# A point in the window over nothing a person could operate (no control, no listener, no hover rule up its first
# ancestors): where an input that targets nothing goes. None when every candidate point is over something.
NEUTRAL_POINT_JS = wrap(r"""
  const W = window.innerWidth, H = window.innerHeight;
  const pts = [[W - 3, H - 3], [3, H - 3], [W / 2, H - 3], [W - 3, H / 2], [3, H / 2], [W - 3, 3], [3, 3]];
  for (const [x, y] of pts) {
    const el = document.elementFromPoint(x, y);
    if (!el) return { x, y };
    let ok = true;
    for (let n = el, d = 0; n && n !== document.body && n !== document.documentElement && d < 6; n = n.parentElement, d++) {
      const ev = __AP.pointerEvidence(n);
      if (__AP.isInteractive(n) || ev.hover.length || ev.activate.length) { ok = false; break; }
    }
    if (ok) return { x, y };
  }
  return null;
""")
# Watches the document while the page is woken (see Crawler._wake): how many changes, how many script, style or
# frame elements came in, and how long ago the last change was. Kept on a non-enumerable window property, removed after.
WAKE_WATCH_JS = r"""() => {
  try { if (window.__apWake && window.__apWake.obs) window.__apWake.obs.disconnect(); } catch (e) {}
  const w = { n: 0, scripts: 0, last: performance.now(), obs: null };
  w.obs = new MutationObserver((recs) => {
    for (const r of recs) {
      w.n++;
      if (r.type === 'childList') for (const x of r.addedNodes) if (/^(SCRIPT|LINK|STYLE|IFRAME)$/.test(x.nodeName)) w.scripts++;
    }
    w.last = performance.now();
  });
  w.obs.observe(document.documentElement, { subtree: true, childList: true, attributes: true, characterData: true });
  Object.defineProperty(window, '__apWake', { value: w, configurable: true, enumerable: false, writable: true });
  return true;
}"""
WAKE_READ_JS = "() => { const w = window.__apWake; return w ? { n: w.n, scripts: w.scripts, quiet: performance.now() - w.last } : null; }"
WAKE_STOP_JS = "() => { const w = window.__apWake; try { if (w && w.obs) w.obs.disconnect(); delete window.__apWake; } catch (e) {} return true; }"
WAKE_LOOK_S = 0.15  # how long the page is watched for any answer to the first input (scripts run in that input's handler)
WAKE_BASELINE_S = 0.15  # once per address: how long the page is watched with no input (does it change by itself?)
WAKE_CAP_S = 3.0  # at most, for what the first input started (scripts fetched and run) to finish
WAKE_QUIET_S = 0.25  # the document unchanged this long: what the first input started has finished
WAKE_OTHER_SITE_S = 1.0  # at most, for scripts, styles or frames from another site that the first input started
# Requests that can change what the page does or shows: its scripts, styles, frames and data calls. The rest (images,
# fonts, media, beacons, pings, sockets) are not waited for: a tracker's beacon that answers late changes nothing.
_WAKE_KINDS = frozenset({"document", "script", "stylesheet", "xhr", "fetch"})
_WAKE_OTHER_SITE_KINDS = frozenset({"document", "script", "stylesheet"})


def wake_weight(resource_type: str, url: str, site: str) -> str | None:
    """How a request the first input started is waited for: "site" (a script, style, frame or data call of the page's
    own site, the registrable domain: waited for up to WAKE_CAP_S), "other" (a script, style or frame from another site,
    a library from a CDN or a tracker's tag: waited for up to WAKE_OTHER_SITE_S), or None (not waited for: images,
    fonts, media, beacons and pings anywhere, and another site's data calls, which are analytics and ad traffic).
    Live bito.ai (20261215-002139-e9176c): one Shift press started ~98 requests; trackers kept some in flight for
    seconds after the menus were ready, and each wake took 1.9 s on average."""
    from accesspath.browser.session import site_of

    kind = (resource_type or "").lower()
    if kind not in _WAKE_KINDS:
        return None
    try:
        same = site_of(urlsplit(url).hostname or "") == site
    except Exception:
        same = False
    if same:
        return "site"
    return "other" if kind in _WAKE_OTHER_SITE_KINDS else None


PROBE_DEADLINE_S = 120.0  # one control's probe (pointer action, keyboard check, idle control) at most
TAB_CAP = 400  # Tab presses toward a control whose place in the Tab order is known, at most
LATE_LAYER_WAIT_S = 3.0  # wait before a probe made again because a layer appeared over the page during the action
TEMPLATE_SAMPLE = 8  # copies of one control template probed in a state's first pass
DEFER_NOTE = "deferred to a second pass after every state's first pass (a copy of a repeated control)"
REPERTOIRE_TEMPLATE_FAILS = 3  # the key repertoire is not repeated for a template's controls after this many failures
ARROW_FOCUS_WAIT_S = 0.4  # an arrow key's focus move is waited for this long at most (Crawler._await_focus)
ATTEMPT_DEADLINE_S = 45.0  # one key-repertoire attempt (fresh context, Tab to a handle, keys) at most
NEUTRAL_DEADLINE_S = 45.0  # the neutral-input control of one pointer outcome (fresh context, one input, watch) at most


SMALL_SET = 4  # sets of at most this many siblings are probed in full


@dataclass
class CrawlLimits:
    # Phase 9b: a click whose only result is a changed look is checked against the same page with no click.
    counterfactual: bool = True
    scroll_through: bool = True  # Phase 9b: content that shows as it is scrolled to is read scrolled through
    max_states: int = 18
    max_depth: int = 5
    max_actions_per_state: int = 14
    concurrency: int = 4
    time_budget_s: float = 180.0
    tab_limit: int = 60
    max_reveal_depth: int = 2
    same_set_probes: int = 2  # pointer-only siblings of one set probed individually; the rest are inferred
    prove_links: bool = True  # Phase 9: native links in the Tab order are not probed (kfg.PROVEN)
    suspects_per_set: int = 16  # Phase 9: suspects of one set probed individually (each may show its own content)
    max_suspects_per_state: int = 40  # Phase 9: a bound on suspects probed per state (the rest recorded as skipped)
    repertoire: bool = True  # Phase 9: the key repertoire is tried when Tab + Enter/Space fails
    set_followups: int = 12  # inferred siblings probed after all, per state, when a probed member is a pointer-only barrier
    hover: bool = True        # hover probes (dynamic exploration)
    in_form_reveals: bool = True  # non-submit, non-commit buttons inside forms
    pointer_evidence: bool = True  # listener/cursor/SVG candidates (off = semantic accessibility tree only)
    radio_reveals: bool = True  # probe unchecked radios for the panels they show
    radios_per_group: int = 6
    radios_per_state: int = 8


# Phase 8h: destinations loaded per page to check link titles (each is a page load).
MAX_LINK_TITLE_CHECKS = 4


@dataclass
class Recipe:
    """How to reproduce a state from a fresh context: load `url`, then perform `steps` in order."""

    url: str
    steps: list[tuple[str, str, str]] = field(default_factory=list)  # (how: click|hover, fp, role)

    @property
    def reveal_fp(self) -> str | None:
        return self.steps[-1][1] if self.steps else None

    # Controls the state shows that its parent did not: a replay that shows none of them did not reach the state (a
    # keyboard "replay" of a pointer-only opener presses Enter on it and nothing opens; live Deque "Edit").
    expect: list[str] = field(default_factory=list)

    def then(self, how: str, fp: str, role: str, expect: list[str] | None = None) -> "Recipe":
        return Recipe(url=self.url, steps=self.steps + [(how, fp, role)], expect=list(expect or [])[:8])


_NATIVE_TAGS = {"a", "button", "input", "select", "textarea", "summary", "option"}  # as kfg.NATIVE_TAGS
_CONTROL_ROLES = {"button", "link", "tab", "menuitem", "menuitemcheckbox", "menuitemradio", "option", "checkbox", "radio",
                  "switch", "combobox", "slider", "treeitem", "gridcell"}


# Language codes (ISO 639-1, and the 3-letter ones sites use in paths) for language_variant_of.
_LANG_CODES = frozenset("""af am ar az be bg bn bs ca cs cy da de el en eo es et eu fa fi fil fr ga gl gu ha haw he hi hmn
hr ht hu hy id ig is it ja jv ka kk km kn ko ku ky la lb lo lt lv mg mi mk ml mn mr ms mt my ne nl no ny pa pl ps pt ro ru
rw sd si sk sl sm sn so sq sr st su sv sw ta te tg th tk tl tr tt ug uk ur uz vi xh yi yo yue zh zu""".split())
LANGUAGE_VARIANTS = 1  # translated copies of one page crawled as states of their own (the rest: their links only)


def _locale_segment(seg: str) -> bool:
    """A path segment that names a locale: "es", "fr-ca", "pt-br", "zh-hans", "us-es", "en_US" (every part at most four
    letters, one of them a language code). "bus", "map" or "faq" are not."""
    parts = re.split(r"[-_]", seg.lower())
    return 1 <= len(parts) <= 3 and all(p.isalpha() and len(p) <= 4 for p in parts) and any(p in _LANG_CODES for p in parts)


def language_variant_of(url: str, known: Iterable[str]) -> str | None:
    """The known page `url` is a translation of: the same address but for one locale segment of its path, added or
    changed ("/ridertools/line/..." -> "/ridertools/us-es/line/...", "/en/help" -> "/fr/help"). None when there is
    no such page. The query and fragment must match too."""
    u = urlsplit(url)
    segs = [x for x in u.path.split("/") if x]
    for k in known:
        v = urlsplit(k)
        if (v.scheme, v.netloc.lower(), v.query) != (u.scheme, u.netloc.lower(), u.query) or k == url:
            continue
        ks = [x for x in v.path.split("/") if x]
        if len(segs) == len(ks) + 1:
            for i, seg in enumerate(segs):
                if _locale_segment(seg) and segs[:i] + segs[i + 1:] == ks:
                    return k
        elif len(segs) == len(ks):
            diff = [i for i, (a, b) in enumerate(zip(segs, ks)) if a != b]
            if len(diff) == 1 and _locale_segment(segs[diff[0]]) and _locale_segment(ks[diff[0]]):
                return k
    return None


def normalize_url(url: str) -> str:
    parts = urlsplit(url)
    q = [(k, v) for k, v in parse_qsl(parts.query) if k != "run"]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(q), ""))


_ID_WITH_DIGITS = re.compile(r"#((?:\\.|[^\s>.:\[#])*\d(?:\\.|[^\s>.:\[#])*)")
_ESCAPED_DIGIT = re.compile(r"\\3([0-9]) ?")


def _plain_digits(fp: str) -> str:
    """A fingerprint with CSS-escaped digits written plainly: an id that starts with a digit is escaped ("10" is written
    "\\31 0"), so the ids of a numbered set did not read as one template (Phase 9b, it15 bstackdemo: product ids 1 to 25,
    each card's button taken as its own kind). For comparing only; never used as a selector."""
    return _ESCAPED_DIGIT.sub(r"\1", fp)


def _fp_shape(fp: str) -> str:
    """A fingerprint with the numbers in its ids blanked. Phase 9 (live: Deque's recipe editor gives each ingredient row an
    id with a number drawn at each page load, x_20_6703 then x_20_74): the same control has another fingerprint in a
    fresh context, and the keyboard's outcome looked different from the pointer's."""
    return _ID_WITH_DIGITS.sub(lambda m: "#" + re.sub(r"\d+", "0", m.group(1)), _plain_digits(fp))


def _shown_in(new_fps: list[str], after: set[str] | list[str], before: set[str] | list[str], need_all: bool = False,
              strict: bool = False) -> bool:
    """Whether the controls one action showed are shown again (any of them; all for a hover). A control whose id carries
    a number may come back under another number, so it also counts when a control new since `before` has its shape:
    only newly shown controls, so a row that was there all along does not stand in for it.

    `strict` (the keyboard's side of a probe, Phase 9b): each control must be newly shown since `before` (one that was
    on screen before any key, a skip link shown by focus, does not stand in for a menu), and at least half of them
    (all for a hover) must be (live10 tpgarcdemo: "More" was credited to the keyboard on one such control)."""
    after = set(after)
    old = set(before)
    fresh: set[str] | None = None

    def one(f: str) -> bool:
        nonlocal fresh
        if f in after and not (strict and f in old):
            return True
        shape = _fp_shape(f)
        if shape == f:
            return False
        if fresh is None:
            fresh = {_fp_shape(g) for g in after if g not in old}
        return shape in fresh

    if not new_fps:
        return False
    if need_all:
        return all(one(f) for f in new_fps)
    if strict:
        return 2 * sum(one(f) for f in new_fps) >= len(new_fps)
    return any(one(f) for f in new_fps)


# Phase 9b: whether a click at (x, y) lands on the control, the control's pointer-events, and whether the point now
# reaches only the page root (html/body). Read-only.
# The control a probe is testing, per asyncio task (probes run in parallel): [fp, tag, name] for RELOCATE.
# Set only for the duration of one probe call (`_tracking`): a value left in the caller's context outlived the probe.
# (fixes.verify runs a probe in the exploration's own task; the control it tracked stayed set there, and the next
# exploration run in that task treated every page without that control as "not reproduced": a second audit in one
# process crawled 2 states instead of 8.)
_TRACKED: contextvars.ContextVar[tuple[tuple[str, str, str], ...]] = contextvars.ContextVar("ap_tracked", default=())

# Perf P4: what belongs to one confirming repeat while others run beside it (kfg.graph_verdicts): its wait factor
# (Crawler.slow), its "an interruption is being dismissed" flag and the skip records it makes, per asyncio task
# (Crawler.isolated). Everywhere else (the crawl, the route search) the crawler's own attributes are used, as before.
_LOCAL: contextvars.ContextVar[dict[str, Any] | None] = contextvars.ContextVar("ap_crawler_local", default=None)

# Perf P4: how often focus is looked at after a key press, while waiting for it to arrive (see Crawler._await_focus).
FOCUS_POLL_S = 0.05
# Where focus is before a key press (deepActive; null on the page itself), and whether it has since moved to another
# element and stayed there between two looks. Read-only apart from the two marks on `window`.
FOCUS_MARK_JS = wrap("window.__apFocusPrev = __AP.deepActive(); window.__apFocusLast = undefined; return true;")
FOCUS_SETTLED_JS = wrap("""
  if (!('__apFocusPrev' in window)) return false;
  const a = __AP.deepActive();
  const last = window.__apFocusLast;
  window.__apFocusLast = a;
  return !!a && a !== window.__apFocusPrev && a === last;
""")


def _track(c: Any) -> contextvars.Token[tuple[tuple[str, str, str], ...]]:
    name = (getattr(c, "name", None) or getattr(c, "text", None) or "").strip()
    return _TRACKED.set(((c.fp, (c.tag or "").lower(), name),) if name and c.tag else ())


def _tracking(fn: Callable[..., Awaitable[Any]]) -> Callable[..., Awaitable[Any]]:
    """Decorator for a probe method (self, state, how, c, ...): `c` is the tracked control while the call runs, and
    the caller's value is restored when it returns, whichever task or context the call runs in."""

    @functools.wraps(fn)
    async def wrapper(self: Any, state: Any, how: str, c: Any, *args: Any, **kwargs: Any) -> Any:
        token = _track(c)
        try:
            return await fn(self, state, how, c, *args, **kwargs)
        finally:
            _TRACKED.reset(token)

    return wrapper


PE_STATE_JS = wrap("""
  const el = __AP.byFp(arg.fp);
  if (!el) return null;
  const at = document.elementFromPoint(arg.x, arg.y);
  // A style rule that takes the pointer away under the pointer (":hover { pointer-events: none }") and applies to the
  // control or what holds it: the page, not a cover or a disabled control, stops the click.
  let hoverRule = false;
  const visit = (rules) => {
    for (const r of Array.from(rules || [])) {
      if (hoverRule) return;
      if (r.cssRules && !r.selectorText) { visit(r.cssRules); continue; }
      if (!r.selectorText || !r.style || r.style.getPropertyValue('pointer-events') !== 'none') continue;
      for (const part of r.selectorText.split(',')) {
        if (part.indexOf(':hover') < 0) continue;
        const base = part.replace(/:hover/g, '').trim() || '*';
        try { for (let x = el; x; x = x.parentElement) if (x.matches(base)) { hoverRule = true; break; } } catch (e) {}
        if (hoverRule) return;
      }
    }
  };
  for (const sh of Array.from(document.styleSheets)) { try { visit(sh.cssRules); } catch (e) {} }
  return {hit: !!at && (at === el || el.contains(at)), pe: getComputedStyle(el).pointerEvents, hoverRule,
          root: !at || at === document.documentElement || at === document.body};
""")
# Phase 9b (live10 innorater: portfolio filters that fade in when scrolled to were invisible to the snapshot, and nav
# links that scrolled to them were taken for revealing them): a page whose content shows as it is scrolled to is read
# as a person reads it, scrolled through once, top to bottom and back. Only when something below the fold is
# transparent (opacity 0) as loaded. Returns whether it scrolled.
SCROLL_THROUGH_JS = """async () => {
  const H = innerHeight, start = document.documentElement.scrollHeight;
  let hidden = 0, n = 0;
  for (const el of document.body ? document.body.querySelectorAll('*') : []) {
    if (++n > 4000 || hidden) break;
    const r = el.getBoundingClientRect();
    if (r.top < H || r.width < 2 || r.height < 2) continue;
    const st = getComputedStyle(el);
    if (st.opacity === '0' && st.visibility !== 'hidden' && st.display !== 'none') hidden++;
  }
  if (!hidden) return false;
  const sleep = (ms) => new Promise((res) => setTimeout(res, ms));
  for (let y = 0, i = 0; y < start && i < 30; y += Math.max(200, Math.floor(H * 0.8)), i++) {
    window.scrollTo({top: y, behavior: 'instant'});
    await sleep(120);
  }
  window.scrollTo({top: start, behavior: 'instant'});
  await sleep(200);
  window.scrollTo({top: 0, behavior: 'instant'});
  await sleep(400);
  return true;
}"""

# The control's own click handler, run on it (only when the page keeps the pointer from it: see Crawler._click).
DOM_CLICK_JS = wrap("const el = __AP.byFp(arg); if (!el) return false; el.click(); return true;")
# The share of the window an element covers (a backdrop covers most of it; a close icon a corner).
AREA_SHARE_JS = wrap("""
  const el = __AP.byFp(arg); if (!el) return 0;
  const r = el.getBoundingClientRect();
  const w = Math.max(0, Math.min(r.right, innerWidth) - Math.max(r.left, 0));
  const h = Math.max(0, Math.min(r.bottom, innerHeight) - Math.max(r.top, 0));
  return (w * h) / Math.max(1, innerWidth * innerHeight);
""")

# How many visible controls an element holds (links, buttons, fields, focusable or control-role elements): a region of
# the page, not a control, when it holds several.
HELD_CONTROLS_JS = wrap("""
  const el = __AP.byFp(arg); if (!el) return 0;
  const sel = 'a[href],button,input,select,textarea,summary,[tabindex]:not([tabindex="-1"]),[role=button],[role=link],[role=tab],[role=menuitem]';
  let n = 0;
  for (const x of el.querySelectorAll(sel)) { const r = x.getBoundingClientRect(); if (r.width > 0 && r.height > 0) n++; }
  return n;
""")

# Whether a finite animation or transition is still running (an endless one, a spinner, never finishes and is ignored).
ANIMATING_JS = """() => {
  try {
    return document.getAnimations().some(a => {
      if (a.playState !== 'running') return false;
      const t = a.effect && a.effect.getComputedTiming ? a.effect.getComputedTiming() : null;
      return !!t && isFinite(t.endTime);
    });
  } catch (e) { return false; }
}"""

COUNTERFACTUAL_S = 7  # seconds the no-click page is watched (longer than a probe's own watch)


def _common(a: str, b: str) -> int:
    """How many leading path steps two full element paths share (the depth of their closest common ancestor)."""
    n = 0
    for x, y in zip(a.split(" > "), b.split(" > ")):
        if x != y:
            break
        n += 1
    return n


def own_changes(changed: dict[str, Any], ctl: str, by_itself: dict[str, set[Any]]) -> list[str]:
    """The elements a click changed that the page does not change by itself. `changed`: path -> what the element
    shows after the click; `by_itself`: path -> what it showed while the same page was watched with the pointer on the
    control and no click. An element is the page's own doing when it showed the same there, or when something that
    changed by itself is at least two levels closer to it than the control is (a slide next to the slide that turned;
    the arrows of a slideshow are part of it and still count)."""
    out = []
    for p, v in changed.items():
        if v in by_itself.get(p, ()):
            continue
        mine = _common(p, ctl)
        if any(n != p and _common(p, n) >= mine + 2 for n in by_itself):
            continue
        if p.startswith(ctl + " > ") and any(n != p and n.startswith(ctl + " > ") and _common(p, n) > len(ctl.split(" > "))
                                             for n in by_itself):
            # A click on a container (a slider) whose own parts change by themselves (its autoplay): what changed
            # inside it is that motion, not the click (an arrow beside the slides is not their container).
            continue
        out.append(p)
    return out


def look_tokens(v: str | None) -> set[str]:
    """The parts of an element's look (scripts lookPaths: "classes#style#states#own text") as a set: each class, then
    the style, the states and the text whole."""
    if v is None:
        return {"<absent>"}
    cls, _, rest = v.partition("#")
    style, _, rest = rest.partition("#")
    states, _, text = rest.partition("#")
    return {f"c:{x}" for x in cls.split()} | {f"s:{style}", f"a:{states}", f"t:{text}"}


def same_change(ptr: dict[str, tuple[Any, Any]], kb_changed: list[list[Any]]) -> bool:
    """Whether the keys changed one of the elements the pointer changed by itself in the same way: everything the press
    added to its look is added, everything it took away is gone (a class "current" put on the chosen amount). What the
    pointer's presence gave it (a hover class) was already there when the pointer's change was measured."""
    now = {row[0]: (row[1], row[2] if len(row) > 2 else None) for row in kb_changed}
    for p, (after, before) in ptr.items():
        if p not in now:
            continue
        add, gone = look_tokens(after) - look_tokens(before), look_tokens(before) - look_tokens(after)
        k_after, k_before = now[p]
        k_add, k_gone = look_tokens(k_after) - look_tokens(k_before), look_tokens(k_before) - look_tokens(k_after)
        if any(not x.startswith("s:") for x in add | gone):
            # Classes, states or words changed: those decide (an inline style mid-transition differs by a pixel).
            add = {x for x in add if not x.startswith("s:")}
            gone = {x for x in gone if not x.startswith("s:")}
        if (add or gone) and add <= k_add and gone <= k_gone:
            return True
        if (add or gone) and add <= k_gone and gone <= k_add:
            # The same toggle from the other side (dev mass-gov: the pointer's hover had opened the menu, so its click
            # closed it; Enter on the focused button opened it): the keys move those elements between the same looks.
            return True
    return False


def effect_is_own(how: str, effect_text: str | None, effect_gone: str | None, state_changed: bool,
                  own_looks: list[str] | None, motion: dict[str, Any]) -> bool:
    """Whether part of what an action changed is its own doing, judged against what the same page does with no action
    (`motion`, Crawler._page_motion). A line shown that the page never shows by itself, a line removed that the page
    shows the whole time, a state attribute changed while the page changes none by itself; for a click, also an
    element whose look changed in a way the page's own motion does not explain (`own_looks`, None = cannot tell). A
    hover is never credited with a look alone (a zoom, a highlight): it must show words or a state."""
    if effect_text and effect_text not in motion["lines"]:
        return True
    if effect_gone and effect_gone in motion["always"]:
        return True
    if state_changed and not motion["state_changed"]:
        return True
    if how == "hover":
        return False
    return own_looks is None or bool(own_looks)


def _changed(a: dict[str, Any], b: dict[str, Any]) -> bool:
    # look_hash (classes and inline styles, light and shadow DOM): a click whose only visible result is styling, such
    # as a selected tile, is an effect too. Used only to verify probe effects, not by the agents.
    return any(a.get(k) != b.get(k) for k in ("text_hash", "state_hash", "dialogs", "nodes", "look_hash"))


def effect_line(before: list[str], after: list[str]) -> tuple[str | None, bool, int]:
    """The visible text line a pointer action showed: the first new line (at least 4 characters, with a letter), else
    the first line now shown more often than before (a row added). Returns (line, more, count before)."""
    from collections import Counter

    was, now = Counter(before), Counter(after)
    fresh = [ln for ln in after if ln not in was and len(ln) >= 4 and any(ch.isalpha() for ch in ln)]
    if fresh:
        return fresh[0], False, 0
    more = [ln for ln in after if now[ln] > was[ln] and len(ln) >= 4 and any(ch.isalpha() for ch in ln)]
    if more:
        return more[0], True, was[more[0]]
    return None, False, 0


CHURN_WATCH_S = 6.0  # how long a page is watched, untouched, for regions that change by themselves


def _item_container(fp: str) -> str:
    """The list an element is an item of: the path above its deepest numbered step (a carousel's ul for a slide's link)."""
    parts = fp.split(" > ")
    for i in range(len(parts) - 1, 0, -1):
        if ":nth-of-type(" in parts[i]:
            return " > ".join(parts[:i])
    return " > ".join(parts[:-1])


def gone_line(before: list[str], after: list[str]) -> str | None:
    """The first visible text line an action took away (at least 4 characters, with a letter): a lightbox closed, a
    section collapsed (Phase 8e)."""
    now = set(after)
    gone = [ln for ln in before if ln not in now and len(ln) >= 4 and any(ch.isalpha() for ch in ln)]
    return gone[0] if gone else None


def _recipe_key(recipe: Recipe) -> str:
    """A recipe's identity for the profile: its URL and the steps replayed to reach the state."""
    steps = " > ".join(f"{how} {fp[-40:]}" for how, fp, _r in recipe.steps)
    return _url_key(recipe.url) + (f" > {steps}" if steps else "")


def _state_key(node: Any) -> str:
    """A state's identity for the profile: page path plus fingerprint (the reveal is part of the fingerprint)."""
    return f"{node.id} {node.path}" + (f" via {node.reveal_label!r}" if node.reveal_label else "") + f" fp {node.fingerprint}"


def _fingerprint(url: str, visible: list[str]) -> str:
    return hashlib.sha1((normalize_url(url) + "|" + "|".join(sorted(set(visible)))).encode()).hexdigest()[:16]


class Crawler:
    def __init__(self, start_url: str, allowed_origins: set[str], path_prefix: str | None,
                 limits: CrawlLimits | None = None, emit: Emit | None = None, cancel: CancelToken | None = None) -> None:
        self.start_url = normalize_url(start_url)
        self.allowed = allowed_origins
        self.prefix = path_prefix
        self.limits = limits or CrawlLimits()
        self.emit = emit
        self.cancel = cancel or CancelToken()
        # Called when the start page is refused (a bot check): async (url, reason) -> True once a person cleared it.
        self.on_blocked: Any = None
        self.shots_dir: Any = None  # Path: one JPEG per state (the product UI's previews), or None
        self.focus: Any = None  # explore/focus.py FocusAudit: visible-focus records ride on each Tab sweep (None = off)
        self.graph = AccessibilityGraph(start_url=self.start_url, limits=vars(self.limits).copy())
        self.snapshots: dict[str, PageSnapshot] = {}
        self.recipes: dict[str, Recipe] = {}
        # parent state id -> [(how, trigger label, newly visible controls)]: controls a workflow can use on that
        # page after performing the trigger (merged into the parent's observation and validation set).
        self.revealed: dict[str, list[tuple[str, str, list[SnapControl]]]] = {}
        # Reveals already explored: (how, trigger label, revealed fps) -> (page state, links only, revealed state).
        self._menus: dict[tuple[str, str, frozenset[str]], tuple[str, bool, StateNode | None]] = {}
        self._fingerprints: dict[str, str] = {}
        # Visual labels from screenshot analysis (element fingerprint -> label), see explore/vision.py.
        self.visual_labels: dict[str, str] = {}
        self._sem = asyncio.Semaphore(self.limits.concurrency)
        self._t0 = time.monotonic()
        self._edge_n = 0
        self._radio_states = 0  # radio-revealed panel states recorded beyond max_states
        self._variants: dict[str, int] = {}  # known page URL -> translated copies of it the crawl reached
        self._focus_reveals: set[str] = set()  # controls whose revealed content shows on keyboard focus alone
        # Phase 9: what each state shows (for goal reachability) and each control's class (kfg.classify).
        self.state_lines: dict[str, list[str]] = {}
        self._handles: dict[tuple[str, str], list[dict[str, Any]]] = {}
        self._churn: dict[str, set[str]] = {}  # page address -> regions whose controls change with no action
        self._motion: dict[str, dict[str, Any] | None] = {}  # state -> what its page does with no action (Phase 9b)
        self.stops: dict[str, list[str]] = {}  # state -> the elements its Tab sweep focused
        self._dom_clicked: set[str] = set()  # controls the page keeps the pointer from (clicked through their handler)
        # (state, control) -> the elements the pointer action changed by itself, path -> what each showed (Phase 9b)
        self._own_looks: dict[tuple[str, str], dict[str, Any]] = {}
        self._churn_locks: dict[str, asyncio.Lock] = {}
        self._kb_setup_memo: dict[str, bool] = {}  # state recipe -> the keyboard cannot rebuild it (pointer setup)
        # Key-repertoire results per control template (state, element path with numbers as "#", label shape, action):
        # [failed, succeeded]. Controls made from one template (a product grid's "Add to cart") answer keys alike.
        self._rep_memo: dict[tuple[str, ...], list[int]] = {}
        # Phase 9: a factor on every wait. The confirming repeat runs slow (one probe at a time, long settles), so a
        # barrier is never a page that was merely given too little time under load.
        self._slow = 1.0
        self._probe_slot = asyncio.Semaphore(self.limits.concurrency)
        self.classes: dict[tuple[str, str], tuple[str, str]] = {}
        # Interruptions cleared before probing (a consent modal over the page): label -> how each mode fared.
        self.interruptions: dict[str, dict[str, Any]] = {}
        self._clearing_flag = False  # an interruption is being dismissed (no nested search for late layers)
        # Phase 9 fairness: copies of one control template beyond TEMPLATE_SAMPLE on a page are probed in a second pass,
        # after every state's first pass (live bstackdemo: 25 product cards used the whole budget before the cart, the
        # sign-in page and the offers page were probed).
        self._deferred: dict[str, list[tuple[str, SnapControl]]] = {}
        self._second: set[str] = set()
        self._covered: set[str] = set()  # controls a pointer click could not reach (covered at their centre)
        # Members of a set recorded as represented by probed siblings, and the set each probed member stands for.
        self._inferred: dict[str, dict[tuple[str, str, str], list[SnapControl]]] = {}
        self._set_of: dict[tuple[str, str], tuple[str, str, str]] = {}
        # Controls put in the Tab order by the page's static rules (STATIC_TAB_JS) after the sweep stopped at its limit,
        # not reached by a Tab press: a "proven" link among them rests on an inference (Edge.kb_evidence "inferred").
        self._tab_inferred: set[tuple[str, str]] = set()
        # Page address -> (the page answers its first input: scripts held back until then ran, the page changes by
        # itself). See _wake.
        self._wake_memo: dict[str, tuple[bool, bool]] = {}
        # State -> controls an input that targets nothing shows there (not any control's outcome; _neutral_control).
        self.any_input: dict[str, set[str]] = {}
        # State -> controls a probe saw shown on a copy of the state without its action (_idle_control): not that
        # control's outcome, nor any other's there (kfg.merge_same_outcome leaves them out when comparing outcomes).
        self.shown_anyway: dict[str, set[str]] = {}
        deny = get_settings().crawl_deny
        self._deny = re.compile(deny) if deny else None

    # ------------------------------------------------------------------ helpers

    def _local(self) -> dict[str, Any] | None:
        loc = _LOCAL.get()
        return loc if loc is not None and loc["owner"] is self else None

    @property
    def slow(self) -> float:
        loc = self._local()
        return loc["slow"] if loc is not None else self._slow

    @slow.setter
    def slow(self, value: float) -> None:
        loc = self._local()
        if loc is not None:
            loc["slow"] = value
        else:
            self._slow = value

    @property
    def _clearing(self) -> bool:
        loc = self._local()
        return loc["clearing"] if loc is not None else self._clearing_flag

    @_clearing.setter
    def _clearing(self, value: bool) -> None:
        loc = self._local()
        if loc is not None:
            loc["clearing"] = value
        else:
            self._clearing_flag = value

    @contextmanager
    def isolated(self, slow: float = 1.0) -> Iterator[dict[str, Any]]:
        """Perf P4: for the current asyncio task only, a wait factor and an interruption flag of its own; its skip
        records ("skips") and the controls it clicked through their own handler ("dom") are held back in the yielded
        dict instead of added to the graph and the crawler, so that runs side by side neither slow nor shield one
        another, and what they found can be added in a fixed order (kfg.graph_verdicts). Use inside a task of its own."""
        loc: dict[str, Any] = {"owner": self, "slow": slow, "clearing": False, "skips": [], "dom": set()}
        token = _LOCAL.set(loc)
        try:
            yield loc
        finally:
            _LOCAL.reset(token)

    async def _await_focus(self, page: Any, target_js: str, fp: str, max_s: float) -> bool:
        """Perf P4: after a key press (focus marked before it with FOCUS_MARK_JS), wait for focus to arrive, at most
        `max_s` (the fixed wait this replaces). True as soon as focus is on `fp` (by `target_js`); False once focus has
        left the element it was on before the press for another element and stayed there for one further look (it has
        arrived, elsewhere), or at `max_s`. Focus that has not moved yet (a widget that moves it ~100 ms after the key,
        WET tabs) or that is on the page itself is waited for, as before. Errors of `target_js` propagate."""
        loop = asyncio.get_running_loop()
        end = loop.time() + max_s
        while True:
            await asyncio.sleep(max(0.0, min(FOCUS_POLL_S, end - loop.time())))
            if await page.evaluate(target_js, fp):
                return True
            if loop.time() >= end - 0.005:
                return False
            try:
                if await page.evaluate(FOCUS_SETTLED_JS):
                    return False
            except Exception:  # noqa: BLE001 - unknown: keep waiting, up to max_s
                pass

    async def _mark_focus(self, page: Any) -> None:
        try:
            await page.evaluate(FOCUS_MARK_JS)
        except Exception:  # noqa: BLE001 - without the mark focus never counts as moved: the full wait applies
            pass

    def _over_budget(self) -> bool:
        return self.cancel.cancelled or time.monotonic() - self._t0 > self.limits.time_budget_s

    def _in_scope(self, url: str) -> bool:
        try:
            if origin_of(url) not in self.allowed:
                return False
        except Exception:
            return False
        return not self.prefix or urlsplit(url).path.startswith(self.prefix)

    def _denied(self, url: str) -> bool:
        if self._deny is None:
            return False
        parts = urlsplit(url)
        return bool(self._deny.search(parts.path + ("?" + parts.query if parts.query else "")))

    async def _emit(self, kind: str, data: dict[str, Any]) -> None:
        if self.emit is not None:
            await self.emit(kind, data)

    def _skip(self, state: StateNode, c: SnapControl | None, reason: str, label: str | None = None) -> None:
        rec = {"state": state.id, "control_fp": c.fp if c else None, "label": (label or (c.label() if c else ""))[:80],
               "reason": reason}
        loc = self._local()
        (loc["skips"] if loc is not None else self.graph.unexplored).append(rec)

    def _unskip(self, state: StateNode, c: SnapControl) -> None:
        """A control recorded as unexplored is probed after all: its skip record is withdrawn."""
        self.graph.unexplored = [u for u in self.graph.unexplored
                                 if not (u.get("state") == state.id and u.get("control_fp") == c.fp)]

    async def _needs_pointer_setup(self, recipe: Recipe) -> bool:
        """Whether the keyboard cannot rebuild `recipe`'s state (its opener is pointer-only): checked once per state."""
        if not recipe.steps:
            return False
        key = recipe.url + "|" + "|".join(f"{h}:{fp}" for h, fp, _r in recipe.steps)
        if key not in self._kb_setup_memo:
            async with self._open(recipe, keyboard=True) as (_page, _ex, ok):
                self._kb_setup_memo[key] = not ok
        return self._kb_setup_memo[key]

    @asynccontextmanager
    async def _open(self, recipe: Recipe, keyboard: bool,
                    pointer_setup: bool = False, init_scripts: list[str] | None = None,
                    ) -> AsyncIterator[tuple[Any, ActionExecutor, bool]]:
        """Fresh read-only context at `recipe`. Yields (page, executor, recipe_reproduced). With `pointer_setup` (a
        keyboard context for a state the keyboard cannot open) the steps are replayed with the pointer, then the
        executor is switched to the keyboard-only policy before anything is tested: the control is judged by the
        keyboard alone, from inside the state."""
        if pointer_setup and keyboard:
            keyboard = False
        else:
            pointer_setup = False
        manager = get_browser_manager()
        async with self._sem:
            t_open = _prof_now()  # profile only: a recipe opened again is a reload + replay to restore its state
            lane = "crawl: keyboard copy" if keyboard else "crawl: pointer setup, then keyboard" if pointer_setup \
                else "crawl: pointer copy"
            async with manager.isolated_context(self.allowed, self.prefix, read_only=True, lane=lane,
                                                init_scripts=init_scripts) as (_ctx, page, _log):
                mode = AgentMode.KEYBOARD if keyboard else AgentMode.STANDARD
                trace = RunTrace(run_id="crawl", mode=mode, task_id="crawl", start_url=recipe.url)
                async def focus_probe() -> tuple[str | None, str | None]:
                    # Where focus is after each action: without it every Tab looks like the same action, and the loop
                    # guard stopped Tab sweeps after 40 presses, dropping the probe of any control deeper in the page
                    # (Phase 8: the evidence for UW's slide dots and Deque's add buttons was lost this way).
                    try:
                        return await page.evaluate(FOCUS_FP_JS), None
                    except Exception:
                        return None, None

                ex = ActionExecutor(page, KEYBOARD_ONLY_POLICY if keyboard else STANDARD_POLICY, trace, cancel=self.cancel,
                                    on_input=_log.mark_input, focus_probe=focus_probe)  # the live guard holds any write
                ex.guard_log = _log  # type: ignore[attr-defined]  # windows and dialogs the page opened (effects)
                ok = await self._goto(page, recipe.url)
                if not ok and not recipe.steps and getattr(page, "_ap_refused", None):
                    self._start_refused = "refused by the site: " + page._ap_refused
                if not ok and not recipe.steps and not getattr(page, "_ap_refused", None):
                    # Phase 8i (live9): why a page was refused, when the guard refused it (robots.txt, scope).
                    reasons = sorted({b.split(":", 1)[0] for b in (getattr(_log, "blocked", None) or [])
                                      if isinstance(b, str) and b.split(":", 1)[1:2] and recipe.url.split("#")[0] in b})
                    if reasons:
                        self._start_refused = "refused by the network guard: " + ", ".join(reasons) + (
                            " (the site's robots.txt disallows automated browsing of this page)" if "robots.txt" in reasons else "")
                if ok:
                    # The page as a person finds it once they act at all: scripts held back until the first input have
                    # run (in every copy, pointer and keyboard alike), before anything is measured.
                    await self._wake(page, recipe.url)
                    await self._clear_interruptions(page, ex, keyboard)
                    if self.limits.scroll_through:
                        try:
                            await page.evaluate(SCROLL_THROUGH_JS)
                        except Exception:
                            pass
                vis_last: list[str] = []
                for i, (how, fp, role) in enumerate(recipe.steps):
                    if not ok:
                        break
                    if recipe.expect and i == len(recipe.steps) - 1:
                        vis_last = await self._visible(page)  # what the last step's controls are new against
                    if keyboard:
                        ok = await self._tab_to(page, ex, fp) is not None
                        if ok and how == "click" and fp not in self._focus_reveals:
                            ok = await self._kb_activate(page, ex, role)
                    elif how == "hover":
                        ok = await self._hover(page, ex, fp)
                    else:
                        ok = await self._click(page, ex, fp)
                    if self.slow > 1:
                        await asyncio.sleep(0.5 * self.slow)  # a dialog's opening animation and focus trap
                if ok and recipe.steps and recipe.expect:
                    # The state is reached only if something it shows is there (a key pressed on a pointer-only
                    # opener "succeeds" and opens nothing): otherwise everything inside would look unreachable.
                    for _ in range(3):
                        shown = set(await self._visible(page))
                        if 2 * sum(_shown_in([f], shown, vis_last) for f in recipe.expect) >= len(recipe.expect):  # half
                            break
                        await asyncio.sleep(0.5 * self.slow)
                    else:
                        ok = False
                tracked = _TRACKED.get()
                if ok and tracked:
                    # Phase 9b: the control under test, found again by its tag and name if this load moved it.
                    try:
                        rel = await page.evaluate(RELOCATE, [list(x) for x in tracked]) or {}
                    except Exception:
                        rel = {}
                    if rel.get("lost") and len(tracked) == 1:
                        ok = False  # the control is not on this load of the page: untested, not failed
                if pointer_setup:
                    ex.policy = KEYBOARD_ONLY_POLICY  # from here on: keyboard only
                    try:
                        await page.evaluate("() => { const a = document.activeElement; if (a && a.blur) a.blur(); }")
                    except Exception:
                        pass
                if t_open is not None:
                    _prof_visit("state restore (reload + replay)", _recipe_key(recipe), t_open)
                yield page, ex, ok

    @asynccontextmanager
    async def open_for_focus(self, recipe: Recipe, init_scripts: list[str] | None = None,
                             ) -> AsyncIterator[tuple[Any, ActionExecutor, bool]]:
        """A fresh copy of a state opened exactly as the Tab sweep opens it (the recipe replayed with the pointer), with
        a keyboard-only executor for the Tab presses: the independent repeat of a focus check (explore/focus.py), and
        the same with a repair overlay (init_scripts) to verify a focus repair."""
        async with self._open(recipe, keyboard=False, init_scripts=init_scripts) as (page, ex, ok):
            trace = RunTrace(run_id="focus", mode=AgentMode.KEYBOARD, task_id="focus", start_url=recipe.url)
            kb_ex = ActionExecutor(page, KEYBOARD_ONLY_POLICY, trace, cancel=self.cancel, on_input=ex._on_input,
                                   focus_probe=ex._focus_probe)
            yield page, kb_ex, ok

    async def _clear_interruptions(self, page: Any, ex: ActionExecutor, keyboard: bool) -> int:
        """Dismiss what stands between a person and the page (a consent modal, a promotion over the content), as a
        person does before using the page, and as the agents do: with the pointer in a pointer context, with Tab and
        Enter in a keyboard context. A probe made under such a layer measures the layer, not the control (Phase 8f:
        on live6's UIC pages every click on a hint icon landed on the cookie modal). The outcome of each mode is
        recorded; an interruption the keyboard cannot dismiss stays, and what it hides fails for the keyboard."""
        from accesspath.agents.base import dismiss_controls
        from accesspath.browser.observer import Observer

        await self._clear_frame_layers(page, ex, keyboard)
        obs = Observer(page)
        acted = 0  # layers acted on this time (a layer met on an earlier load counts again: it came back)
        for _ in range(2):
            try:
                dialogs = await obs.dialogs()
            except Exception:
                return acted
            layer = None
            for d in dialogs:
                if len(d.get("controls") or []) > 25 or not dismiss_controls(d):
                    continue  # a page laid out in a fixed shell is not an interruption
                # A modal dialog is one even where it does not cover the middle of the window (Phase 8g, live7
                # Acquia: a cookie banner along the bottom, aria-modal, holding keyboard focus inside itself).
                try:
                    if d.get("modal") or await page.evaluate(BLOCKS_PAGE_JS, d.get("fp")):
                        layer = d
                        break
                except Exception:
                    continue
            if layer is None:
                return acted
            acted += 1
            ctl = dismiss_controls(layer)[0]
            name = (ctl.name or ctl.text or ctl.title or "")[:60]
            rec = self.interruptions.setdefault(name, {"layer": (layer.get("name") or layer.get("text") or "")[:80]})
            if keyboard:
                done = await self._tab_to(page, ex, ctl.fp) is not None
                if done:
                    await ex.execute(PressKey(key="Enter"))
                    await self._settle(page)
                else:
                    await ex.execute(PressKey(key="Escape"))
                    await self._settle(page)
            else:
                done = await self._click(page, ex, ctl.fp)
            try:
                still = await page.evaluate(BLOCKS_PAGE_JS, layer.get("fp"))
                if not still and layer.get("modal"):
                    still = any(d.get("fp") == layer.get("fp") for d in await obs.dialogs())
            except Exception:
                still = False
            rec["keyboard" if keyboard else "pointer"] = not still
            if still:
                return acted
        return acted

    async def _clear_frame_layers(self, page: Any, ex: ActionExecutor, keyboard: bool) -> None:
        """Phase 8g: the same for a layer in a frame fixed over the page (a consent message from another origin: live7
        Guardian). Pointer: a click on its dismissal control. Keyboard: Tab (then Shift+Tab) until focus inside the
        frame is on that control, then Enter."""
        from accesspath.agents.base import frame_dismissal
        from accesspath.browser.frames import blocks, focused_name, frame_layers
        from accesspath.targeting import label_norm

        for layer in await frame_layers(page):
            ctl = frame_dismissal(layer.controls)
            if ctl is None:
                continue
            rec = self.interruptions.setdefault(ctl["name"][:60], {"layer": (layer.title or "frame")[:80]})
            if keyboard:
                want = label_norm(ctl["name"])
                done = False
                for key in ("Tab", "Shift+Tab"):
                    for _ in range(80):
                        await ex.execute(PressKey(key=key))
                        if label_norm(await focused_name(layer) or "") == want:
                            await ex.execute(PressKey(key="Enter"))
                            done = True
                            break
                    if done:
                        break
            else:
                x, y = layer.point(ctl)
                await ex.execute(MouseMove(x=max(0.0, x), y=max(0.0, y), steps=1))
                await ex.execute(MouseClick(x=max(0.0, x), y=max(0.0, y)))
            await asyncio.sleep(0.4)
            await self._settle(page)
            rec["keyboard" if keyboard else "pointer"] = not await blocks(page, layer.fp)

    async def _check_link_titles(self, tips: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[tuple[str, str]]]:
        """Phase 8h (live8 IRS): the title of a link often names where it goes ("Online payment agreement application" on
        "About payment plans"), and a keyboard user who follows the link reads those words there. A link's title is kept
        as hover-only words only when its destination, loaded like any page in scope, does not show them. A destination
        out of scope is not loaded, so its title stays untested (recorded, no task). Returns (kept, skipped)."""
        from accesspath.browser.observer import Observer
        from accesspath.targeting import norm

        kept: list[dict[str, Any]] = []
        skipped: list[tuple[str, str]] = []
        checked = 0
        for t in tips:
            href = str(t.get("href") or "")
            label = str(t.get("label") or "")[:80]
            if not href:
                kept.append(t)
                continue
            if checked >= MAX_LINK_TITLE_CHECKS:
                skipped.append((label, "title of a link not checked against its destination (limit per page: untested)"))
                continue
            checked += 1
            if not href.startswith(("http://", "https://")) or not self._in_scope(href) or self._denied(href):
                skipped.append((label, "title of a link to a page out of scope: its words were not looked for on that "
                                       "page (untested)"))
                continue
            shown: bool | None = None
            async with self._open(Recipe(url=href.split("#")[0]), keyboard=False) as (page, _ex, ok):
                if ok:
                    try:
                        text = await Observer(page).visible_text(20000)
                        shown = norm(str(t.get("title") or "")) in norm(text)
                    except Exception:
                        shown = None
            if shown is False:
                kept.append(t)
            else:
                skipped.append((label, "title of a link whose destination shows the same words: following the link "
                                       "shows them" if shown else "title of a link whose destination could not be read "
                                       "(untested)"))
        return kept, skipped

    async def _center(self, page: Any, fp: str) -> dict[str, float] | None:
        try:
            return await page.evaluate(CENTER_JS, fp)
        except Exception:
            return None

    async def _click(self, page: Any, ex: ActionExecutor, fp: str) -> bool:
        center = await self._center(page, fp)
        if not center:
            return False
        try:  # before the pointer arrives: is the control itself what a click there lands on?
            hit_before = await page.evaluate(PE_STATE_JS, {"fp": fp, "x": center["x"], "y": center["y"]})
        except Exception:
            hit_before = None
        # Move onto it first, then click where it is now (moving can change a hover-dependent layout).
        await ex.execute(MouseMove(x=max(0.0, center["x"]), y=max(0.0, center["y"]), steps=1))
        await asyncio.sleep(0.08)
        center = await self._center(page, fp) or center
        # A click lands on whatever is on top at that point. If something else covers the control there (a sticky bar,
        # a layer), bring the control to the middle of the window and look again; if it is still covered, the control
        # is not clicked: what the click would do belongs to the cover, never to the control (Phase 8f).
        for attempt in range(2):
            try:
                over = await page.evaluate(UNDER_POINTER_JS, {"fp": fp, "x": center["x"], "y": center["y"]})
            except Exception:
                over = True
            if over:
                break
            if attempt == 1:
                # Its centre is under something, but part of it shows: a person clicks the part they see.
                from accesspath.explore.kfg import VISIBLE_POINT_JS

                try:
                    pt = await page.evaluate(VISIBLE_POINT_JS, fp)
                except Exception:
                    pt = None
                if pt:
                    center = {"x": pt["x"], "y": pt["y"]}
                    await ex.execute(MouseMove(x=max(0.0, center["x"]), y=max(0.0, center["y"]), steps=1))
                    await asyncio.sleep(0.08)
                    break
                # A layer that arrived after the page opened (a late consent modal): dismissed with the pointer, as a
                # person would, then the control is looked at once more.
                if not self._clearing and await self._late_layer(page, ex, keyboard=False):
                    center = await self._center(page, fp)
                    pt = None
                    if center:
                        try:
                            if await page.evaluate(UNDER_POINTER_JS, {"fp": fp, "x": center["x"], "y": center["y"]}):
                                pt = center
                            else:
                                pt = await page.evaluate(VISIBLE_POINT_JS, fp)
                        except Exception:
                            pt = None
                    if pt:
                        center = {"x": pt["x"], "y": pt["y"]}
                        await ex.execute(MouseMove(x=max(0.0, center["x"]), y=max(0.0, center["y"]), steps=1))
                        await asyncio.sleep(0.08)
                        break
                if hit_before and (hit_before.get("hoverRule") or (hit_before.get("hit") and hit_before.get("pe") != "none")):
                    # Phase 9b (live10 overlaysdontwork): nothing covers the control; the page itself stops the pointer
                    # from reaching it (pointer-events: none set under the pointer, the click lands on the page root).
                    # A mouse user is stopped too. What the control does is then shown by its own click handler, run
                    # directly on it; every verdict that rests on this says so.
                    try:
                        now = await page.evaluate(PE_STATE_JS, {"fp": fp, "x": center["x"], "y": center["y"]})
                    except Exception:
                        now = None
                    if now and now.get("pe") == "none" and now.get("root") and (now.get("hoverRule") or hit_before.get("hit")):
                        try:
                            await page.evaluate(DOM_CLICK_JS, fp)
                        except Exception:
                            return False
                        loc = self._local()  # a repeat beside others: added in its turn (kfg.graph_verdicts)
                        (loc["dom"] if loc is not None else self._dom_clicked).add(fp)
                        await self._settle(page)
                        return True
                self._covered.add(fp)
                return False
            try:
                await page.evaluate(SCROLL_CENTER_JS, fp)
            except Exception:
                pass
            await asyncio.sleep(0.15)
            center = await self._center(page, fp)
            if not center:
                return False
            await ex.execute(MouseMove(x=max(0.0, center["x"]), y=max(0.0, center["y"]), steps=1))
            await asyncio.sleep(0.08)
        await ex.execute(MouseClick(x=max(0.0, center["x"]), y=max(0.0, center["y"])))
        await self._settle(page)
        return True

    async def _hover(self, page: Any, ex: ActionExecutor, fp: str) -> bool:
        center = await self._center(page, fp)
        if not center:
            return False
        await ex.execute(MouseMove(x=max(0.0, center["x"]), y=max(0.0, center["y"])))
        await asyncio.sleep(0.3)
        # What the hover opened may have moved the control from under the pointer (a menu in the page's flow pushing
        # the next one down; the pointer then rests in the first menu): a person moves the pointer onto it again
        # (Phase 8e).
        for _ in range(3):
            try:
                over = await page.evaluate(UNDER_POINTER_JS, {"fp": fp, "x": center["x"], "y": center["y"]})
            except Exception:
                break
            if over:
                break
            center = await self._center(page, fp)
            if not center:
                return False
            await ex.execute(MouseMove(x=max(0.0, center["x"]), y=max(0.0, center["y"]), steps=1))
            await asyncio.sleep(0.3)
        return True

    async def _settle(self, page: Any) -> None:
        with _prof_op(SETTLE, f"crawler._settle x{self.slow:g}"):
            await asyncio.sleep(0.35 * self.slow)
            try:
                await page.wait_for_load_state("load", timeout=5000)
            except Exception:
                pass

    async def _neutral_input(self, page: Any, click: bool = False) -> None:
        """One input that targets nothing: the pointer onto an empty point of the window (if there is one), and Shift
        pressed and released (a key no control acts on). With `click`, a click on that empty point too. Sent to the page
        directly (not through the executor): it operates nothing, in either mode's context."""
        try:
            pt = await page.evaluate(NEUTRAL_POINT_JS)
        except Exception:
            pt = None
        try:
            if pt:
                await page.mouse.move(max(0.0, float(pt["x"])), max(0.0, float(pt["y"])))
                if click:
                    await page.mouse.click(max(0.0, float(pt["x"])), max(0.0, float(pt["y"])))
            await page.keyboard.press("Shift")
        except Exception:
            pass

    async def _wake(self, page: Any, url: str) -> bool:
        """A page that holds its scripts back until the first input of any kind (a "delay JavaScript" optimiser: the
        scripts run on the first keydown, mousemove, touch or wheel) is woken before anything is measured, with one
        input that targets nothing (_neutral_input), on every fresh copy. Otherwise whatever the first measured action
        is (a hover on a decorative icon, the first Tab press) takes the credit for everything those scripts do (an
        accordion opening its first item at the foot of the page), and the pointer and keyboard copies of the state
        differ. What the input started (scripts fetched and run) is waited for: no request it started still running
        and the document unchanged for WAKE_QUIET_S, at most WAKE_CAP_S. Only requests that can change what the page does
        or shows are waited for (wake_weight): another site's beacons and pixels are not. A page seen not to answer the
        first input is only given the input on its later copies (no wait). Returns whether the page answered."""
        key = normalize_url(url)
        memo = self._wake_memo.get(key)
        if memo is not None and not memo[0]:
            await self._neutral_input(page)
            return False
        from accesspath.browser.session import site_of

        try:
            site = site_of(urlsplit(url).hostname or "")
        except Exception:
            site = ""
        started = [0]
        inflight: dict[int, str] = {}  # requests the input started that are waited for, still running -> weight

        def on_req(r: Any) -> None:
            try:
                weight = wake_weight(r.resource_type, r.url, site)
            except Exception:
                weight = "site"
            if weight is not None:
                started[0] += 1
                inflight[id(r)] = weight

        def on_done(r: Any) -> None:
            inflight.pop(id(r), None)

        try:
            await page.evaluate(WAKE_WATCH_JS)
        except Exception:
            await self._neutral_input(page)
            return False
        moving = bool(memo and memo[1])
        if memo is None:
            # Once per address: does the page change with no input at all (a carousel, an animation)? Then only
            # scripts and requests, not any change, show that the input woke it.
            await asyncio.sleep(WAKE_BASELINE_S)
            try:
                moving = bool(((await page.evaluate(WAKE_READ_JS)) or {}).get("n"))
                await page.evaluate(WAKE_WATCH_JS)  # counts from zero for the input
            except Exception:
                moving = False
        for ev, fn in (("request", on_req), ("requestfinished", on_done), ("requestfailed", on_done)):
            page.on(ev, fn)
        answered = False
        try:
            await self._neutral_input(page)
            with _prof_op(CONDITION, "crawler._wake (what the first input started)"):
                t0 = time.monotonic()
                cap = WAKE_CAP_S * max(1.0, self.slow)
                while True:
                    await asyncio.sleep(0.05)
                    st = (await page.evaluate(WAKE_READ_JS)) or {}
                    answered = answered or bool(started[0] or st.get("scripts") or (st.get("n") and not moving))
                    took = time.monotonic() - t0
                    if not answered and took >= WAKE_LOOK_S:
                        break
                    busy = any(w == "site" or took < WAKE_OTHER_SITE_S * max(1.0, self.slow) for w in inflight.values())
                    if answered and not busy and (moving or float(st.get("quiet") or 0) >= WAKE_QUIET_S * 1000):
                        if not moving or took >= WAKE_QUIET_S:
                            break
                    if took >= cap:
                        break
        except Exception:
            pass
        finally:
            for ev, fn in (("request", on_req), ("requestfinished", on_done), ("requestfailed", on_done)):
                try:
                    page.remove_listener(ev, fn)
                except Exception:
                    pass
            try:
                await page.evaluate(WAKE_STOP_JS)
            except Exception:
                pass
        if memo is None or answered:
            self._wake_memo[key] = (answered or bool(memo and memo[0]), moving)
        return answered

    async def _focus_fp(self, page: Any) -> str:
        try:
            return await page.evaluate(FOCUS_FP_JS)
        except Exception:
            return "BODY"

    async def _lines(self, page: Any, within: set[str] | None = None) -> list[str]:
        """The page's text lines; with `within`, only those inside the elements these selectors name."""
        try:
            if within is None:
                text = await page.evaluate("() => document.body ? document.body.innerText : ''") or ""
            else:
                text = await page.evaluate(
                    "(sels) => { const out = []; for (const s of sels) { try { for (const el of document.querySelectorAll(s))"
                    " out.push(el.innerText || ''); } catch (e) {} } return out.join('\\n'); }", sorted(within)) or ""
        except Exception:
            return []
        # A long line (a lightbox's paragraph) is kept by its first 120 characters, cut at a word: still a piece of the
        # page's text for the verifier, and the only trace of content that has no shorter line (Phase 8e).
        out = []
        for ln in (" ".join(x.split()) for x in text.split("\n")):
            if len(ln) > 120:
                ln = ln[:120].rsplit(" ", 1)[0]
            if 2 <= len(ln):
                out.append(ln)
        return out

    async def _idle_control(self, page: Any, edge: Edge, vis0: list[str], reached: bool) -> set[str]:
        """The keyboard check failed on a fresh copy of the state (no pointer action on it). What is on this page anyway
        is not evidence of what the control does:
        - the line the pointer action showed, if it is shown here too (shown by itself while the keys were pressed: a
          carousel, a timer; or by focus), is dropped as its effect;
        - of the controls the action showed (edge.shown_fps), those already shown on this copy before any key was
          pressed (`vis0`), and, when Tab never reached the control (`reached` False: nothing done here involved it),
          those shown now. They appeared without the action: content a page's late scripts show some seconds after
          load, which a probe's pointer copy may measure before and after (live bito.ai: the first FAQ item's icon,
          opened by the site's delayed scripts, was kept among what a logo's click showed, so that click and the same
          logo's hover showed different controls and were reported as two findings).
        Dropped from edge.shown_fps and returned (the caller drops them from its own list), unless they would be all the
        action showed: the edge then keeps its record as before (the neutral-input control judges such outcomes)."""
        if edge.effect_text:
            lines = await self._lines(page)
            n = lines.count(edge.effect_text)
            if (not edge.effect_more and n > 0) or (edge.effect_more and n > edge.effect_base):
                edge.note += f"; '{edge.effect_text[:40]}' also appeared without the action (not kept as its effect)"
                edge.effect_text, edge.effect_more = None, False
        shown = list(dict.fromkeys(edge.shown_fps or []))
        if edge.kind != "reveal" or len(shown) < 2:
            return set()
        here = set(vis0 or [])
        if not reached:
            here |= set(await self._visible(page))
        idle = {f for f in shown if f in here}
        if not idle or len(idle) >= len(shown):
            return set()
        edge.shown_fps = [f for f in (edge.shown_fps or []) if f not in idle]
        edge.note += (f"; {len(idle)} of the controls it showed are shown on a copy of the page without the action "
                      "(not counted as its outcome)")
        self.shown_anyway.setdefault(edge.source, set()).update(idle)
        return idle

    @_timed("crawl neutral-input control")
    async def _neutral_control(self, state: StateNode, how: str, c: SnapControl, edge: Edge,
                               new_fps: list[str]) -> tuple[str | None, set[str]]:
        """The keyboard failed on a pointer outcome. Is that outcome the control's at all? A fresh copy of the state,
        measured as the probe measured it, is given one input that targets nothing (the pointer onto an empty point,
        a click there, Shift). When everything the pointer showed (every control it revealed and every line it added,
        not only the first) appears after that input too, the outcome belongs to any input (a page that runs its
        scripts on the first click, a layer shown on the first touch of the page), not to this control. Returns
        (the reason, or None when the outcome is the control's or there is no content to compare; the revealed
        controls that the input targeting nothing showed as well, which are not the control's either)."""
        lines_need = [ln for ln in dict.fromkeys(([edge.effect_text] if edge.effect_text else [])
                                                 + list(edge.effect_lines or [])) if ln]
        fps_need = list(new_fps or []) if edge.kind == "reveal" else []
        if lines_need:
            # Words the page shows by itself (a slideshow's next slide) appear after any wait: they say nothing here.
            motion = await self._page_motion(state)
            if motion is not None:
                lines_need = [ln for ln in lines_need if ln not in motion["lines"]]
        if not fps_need and not lines_need:
            return None, set()  # an outcome of looks, check boxes or events only: other controls judge those
        recipe = self.recipes[state.id]
        from accesspath.explore.kfg import SCROLL_TO_JS

        also: set[str] = set()
        async with self._open(recipe, keyboard=False) as (page, ex, ok):
            if not ok:
                return None, set()
            try:
                if await page.evaluate(SCROLL_TO_JS, c.fp):  # the same view as the probe's
                    await asyncio.sleep(0.4 * self.slow)
            except Exception:
                pass
            await self._late_layer(page, ex, keyboard=False)
            vis_before = await self._visible(page)
            lines_before = await self._lines(page)
            await self._neutral_input(page, click=True)
            # As long as the probe gave its own action (a click is watched up to two seconds more), then a little more.
            for _ in range(int(8 * self.slow)):
                await asyncio.sleep(0.35)
                vis = await self._visible(page)
                also |= {f for f in fps_need if _shown_in([f], vis, vis_before, strict=True)}
                if fps_need and len(also) < len(set(fps_need)):
                    continue
                lines = await self._lines(page)
                if all(lines.count(ln) > lines_before.count(ln) for ln in lines_need):
                    what = (f"{len(fps_need)} control(s)" if fps_need else "") + (" and " if fps_need and lines_need else "") \
                        + (f"'{lines_need[0][:40]}'" + (f" (+{len(lines_need) - 1} line(s))" if len(lines_need) > 1 else "")
                           if lines_need else "")
                    return (f"what the {how} showed ({what}) also appears after an input that targets nothing (the "
                            "pointer on an empty point, a click there, Shift) on a fresh copy of the page: not the "
                            "control's effect (the page answers any first input)"), also
        return None, also

    @_timed("crawl churn watch")
    async def _watch_churn(self, page: Any, url: str, ex: ActionExecutor | None = None) -> None:
        """Once per page address, before its first probe: the page is watched, untouched, and the lists that turn by
        themselves meanwhile (a carousel, a news ticker: within one list, some items go while others come) are kept as
        regions that change on their own. A layer that arrives meanwhile (a consent modal) hides the page behind it, not
        a turn: it is dismissed and the page is watched again."""
        if url in self._churn:
            return
        lock = self._churn_locks.setdefault(url, asyncio.Lock())
        async with lock:
            if url in self._churn:
                return
            regions: set[str] = set()
            for attempt in range(2):
                layers = await self._blocking_layers(page)
                came: dict[str, int] = {}
                went: dict[str, int] = {}
                # Sampled every second (two looks six seconds apart miss a carousel of six one-second slides).
                prev = set(await self._visible(page))
                for _ in range(int(CHURN_WATCH_S)):
                    await asyncio.sleep(1.0)
                    now = set(await self._visible(page))
                    for f in now - prev:
                        r = _item_container(f)
                        came[r] = came.get(r, 0) + 1
                    for f in prev - now:
                        r = _item_container(f)
                        went[r] = went.get(r, 0) + 1
                    prev = now
                if attempt == 0 and ex is not None and (await self._blocking_layers(page)) - layers:
                    await self._late_layer(page, ex, keyboard=False)
                    continue
                regions = {r for r in came if r in went and r and r != "BODY"}
                break
            self._churn[url] = regions

    async def _visible(self, page: Any) -> list[str]:
        try:
            return await page.evaluate(VISIBLE_CONTROLS_JS) or []
        except Exception:
            return []

    @_timed("crawl Tab to control")
    async def _tab_to(self, page: Any, ex: ActionExecutor, fp: str) -> int | None:
        """Press Tab until focus is on (or inside) `fp`. Returns presses, or None if never reached. A layer that arrived
        after the page opened (a consent modal shown a second late, live6 UIC) is dismissed with the keyboard, as a
        person would, and the control is sought once more: the late layer, not the control, stopped focus."""
        got = await self._tab_to_once(page, ex, fp)
        if got is None and not self._clearing:
            if await self._late_layer(page, ex, keyboard=True):
                got = await self._tab_to_once(page, ex, fp)
        return got

    async def _late_layer(self, page: Any, ex: ActionExecutor, keyboard: bool) -> bool:
        """Clears an interruption that is on the page now (the same rules as when the page opened). True when one was
        found (dismissed or not: the caller tries once more either way)."""
        before = dict(self.interruptions)
        n_before = sum(len(v) for v in before.values())
        self._clearing = True
        try:
            acted = await self._clear_interruptions(page, ex, keyboard)
        except Exception:
            return False
        finally:
            self._clearing = False
        # Phase 9b (it14 uic-keyboard): a consent modal already met on an earlier load that arrives late on this one is
        # acted on again; the caller then looks at the control once more.
        return bool(acted) or sum(len(v) for v in self.interruptions.values()) != n_before or self.interruptions.keys() != before.keys()

    async def _tab_to_once(self, page: Any, ex: ActionExecutor, fp: str) -> int | None:
        try:
            if await page.evaluate(FOCUS_MATCH_JS, fp):
                return 0
        except Exception:
            return None
        # A control in the latter half of a long Tab order is reached from the end, with Shift+Tab, as a person who
        # sees it near the bottom of the page does (Phase 8f: live6 Loyola's chat button and cookie button lay past
        # the 60th Tab stop and were recorded as never reached).
        key = "Tab"
        try:
            idx, total = await page.evaluate(TAB_POSITION_JS, fp)
            if idx >= 0 and total > self.limits.tab_limit and idx >= total / 2:
                key = "Shift+Tab"
            # Phase 9: focus may already be part-way down the page (an embedded frame that takes focus on load,
            # live census.gov): the shorter way from where focus is, as a person would go.
            from accesspath.explore.kfg import TAB_DISTANCE_JS

            ti, ci, n, n_all = await page.evaluate(TAB_DISTANCE_JS, fp)
            if ti >= 0 and ci >= 0 and n:
                key = "Shift+Tab" if (ci - ti) % n < (ti - ci) % n else "Tab"
        except Exception:
            n_all = 0
        # One full cycle of the browser's Tab sequence (a person keeps pressing Tab: live loyno "ABOUT" is the 67th
        # stop, past submenu links that are transparent until focused), never fewer than the usual limit, at most
        # TAB_CAP. The walk ends early when focus comes back to where it started.
        limit = min(TAB_CAP, max(self.limits.tab_limit, n_all + 10))
        pressed = 0
        # Phase 9b (live10 tpgarcdemo: Shift+Tab from the top went into an embedded frame at the end of the page and
        # bounced between it and the page, so the cart button 14 Tabs from the top was "never reached"): a walk that
        # ends confined or after a full cycle is followed by one walk the other way, as a person would turn round.
        confined = True
        for direction in (key, "Tab" if key == "Shift+Tab" else "Shift+Tab"):
            if not confined:
                break  # a full cycle (or the limit) went past every stop: the other way passes the same ones
            confined = False
            seen: list[str] = []
            for _ in range(limit):
                slow = self.slow > 1
                if slow:
                    await self._mark_focus(page)
                try:
                    await ex.execute(PressKey(key=direction))
                except LoopDetected:
                    return None
                pressed += 1
                if slow:
                    # Perf P4: focus given up to the same time to arrive, no longer once it has (moved and stayed).
                    try:
                        await self._await_focus(page, FOCUS_MATCH_JS, fp, 0.05 * self.slow)
                    except Exception:  # noqa: BLE001 - the check below decides (and fails as before)
                        pass
                try:
                    if await page.evaluate(FOCUS_MATCH_JS, fp):
                        return pressed
                except Exception:
                    return None
                cur = await self._focus_fp(page)
                if seen and cur == seen[-1]:
                    continue  # Tab moved within one control (the day, month and year parts of a date field)
                if seen and cur == seen[0] and len(seen) > 1:
                    break  # completed a full cycle without reaching it
                if cur in seen[1:]:
                    confined = True
                    break  # focus confined to a region
                seen.append(cur)
        return None

    async def _kb_activate(self, page: Any, ex: ActionExecutor, role: str) -> bool:
        before_url = normalize_url(page.url)
        before = await self._signature(page)
        log = getattr(ex, "guard_log", None)
        n_events = len(log.events) if log is not None else 0

        def opened() -> bool:  # a window or a dialog (Phase 8d)
            return log is not None and len(log.events) > n_events

        await ex.execute(PressKey(key="Enter"))
        await self._settle(page)
        if normalize_url(page.url) != before_url or opened():
            return True
        after = await self._signature(page)
        if _changed(before, after):
            return True
        if role in SPACE_ROLES or not role:
            await ex.execute(PressKey(key="Space"))
            await self._settle(page)
            if normalize_url(page.url) != before_url or opened():
                return True
            return _changed(before, await self._signature(page))
        return False

    async def _signature(self, page: Any) -> dict[str, Any]:
        try:
            return await page.evaluate(SIGNATURE) or {}
        except Exception:
            return {}

    @_timed("crawl Tab sweep")
    async def _sweep(self, page: Any, ex: ActionExecutor, fs: Any = None) -> tuple[list[str], str]:
        """Tab through the state. With `fs` (explore/focus.py FocusSweep) the read after each Tab also records whether
        focus is visible on the control (same round trip); the stops and the outcome are the same either way."""
        stops: list[str] = []
        outcome = "limit"
        empty = 0
        if fs is not None:
            await fs.begin(page)
        try:
            return await self._sweep_loop(page, ex, fs, stops)
        finally:
            if fs is not None:
                await fs.end(page)

    async def _sweep_loop(self, page: Any, ex: ActionExecutor, fs: Any, stops: list[str]) -> tuple[list[str], str]:
        outcome = "limit"
        empty = same = 0
        wrapped = False
        for _ in range(self.limits.tab_limit):
            try:
                await ex.execute(PressKey(key="Tab"))
            except LoopDetected:
                break
            cur = await fs.after_tab(page) if fs is not None else await self._focus_fp(page)
            if cur == "BODY":
                if stops and not wrapped:
                    # Past the last control. Focus navigation can start partway down the page (a page that loads
                    # scrolled to a section): Tab once more wraps to the top, and the sweep goes on until it is back
                    # at its first stop.
                    wrapped = True
                    continue
                if stops:
                    outcome = "cycle"
                    break
                empty += 1
                if empty >= 3:  # nothing on the page takes keyboard focus
                    outcome = "none"
                    break
                continue
            if stops and cur == stops[-1] and same < 6:
                # Still on the same control: Tab moves between the parts of one native control (the month, day and
                # year of a date field) with focus on the field itself. Not a trap; the sweep goes on past it.
                same += 1
                continue
            same = 0
            if stops and cur == stops[0]:
                outcome = "cycle"
                break
            if cur in stops:
                outcome = "confined"
                break
            stops.append(cur)
        return stops, outcome

    # ------------------------------------------------------------------ candidates

    @staticmethod
    def _hover_candidate(c: SnapControl) -> bool:
        ev = c.evidence or {}
        return c.candidate_kind == "hover" or bool(ev.get("hover")) or (c.haspopup not in (None, "false") and not c.in_form)

    @staticmethod
    def _set_key(c: SnapControl) -> tuple[str, str, str]:
        role = c.role or c.tag
        pointer = bool(c.pointer_only or c.candidate_kind)
        shape = "" if pointer else re.sub(r"\d+", "#", c.label().lower()).strip()
        if not pointer and "#" not in shape and role not in {"radio", "option", "menuitemradio", "gridcell", "tab"}:
            return ("", c.tag, "")  # distinct semantic controls are each worth a probe
        return (c.group_context or c.group_label or "", c.tag, "p" if pointer else f"{role}|{shape}")

    def _probe_candidates(self, state: StateNode, snap: PageSnapshot, parent_fps: set[str] | None) -> list[tuple[str, SnapControl]]:
        """Deterministic, bounded list of (how, control) to probe on this state."""
        out: list[tuple[int, str, SnapControl]] = []
        per_set: dict[tuple[str, str], int] = {}
        set_size: dict[tuple[str, str, str], int] = {}
        for c in snap.controls:
            if c.visible and not (c.tag == "a" and c.href):
                k = self._set_key(c)
                set_size[k] = set_size.get(k, 0) + 1
        from accesspath.explore import kfg

        reach = {gc.fp: gc.keyboard_reachable for gc in state.controls}
        reachable_fps = [f for f, r in reach.items() if r]
        # Phase 9c (a state opened on the page by a control): the parent's controls are known by fingerprint, and by
        # shape and label when their ids carry numbers a script generates per load (a menu plugin's "sm-<clock>-<n>":
        # the same anchor in this state's copy has another fingerprint). The controls of this state that the opener's
        # probe did not see it show came into view as the page was scrolled to the opener (a sticky copy of the
        # header): they are the page's, not this state's.
        opener = None
        in_parent: tuple[set[str], set[tuple[str, str]]] = (set(), set())
        if parent_fps is not None and state.parent in self.snapshots:
            in_parent = kfg.present_in(self.snapshots[state.parent].controls, visible_only=False)
            opener = next((e for e in self.graph.edges if e.target == state.id and e.source == state.parent
                           and e.control_fp == state.reveal_fp), None)
        suspect_fps: list[str] = []
        per_suspect_set: dict[tuple[str, str, str], int] = {}
        per_template: dict[tuple[str, str], int] = {}
        for c in snap.controls:
            if not c.visible or c.disabled or c.submit or c.tag in {"input", "select", "textarea", "label"}:
                continue
            link_elsewhere = bool(c.tag == "a" and c.href and self._in_scope(c.href) and not self._denied(c.href)
                                  and urlsplit(c.href).path != urlsplit(snap.url).path)
            in_control = any(c.fp.startswith(f + " > ") for f in reachable_fps + suspect_fps)
            cls = kfg.classify(c, reach.get(c.fp), link_elsewhere, in_control)
            self.classes[(state.id, c.fp)] = cls
            if cls[0] == kfg.PROVEN and self.limits.prove_links and not self.recipes[state.id].steps:
                # Phase 9: a native link in the Tab order with no script on it is operated by the browser itself; its
                # page is explored from its address, with no probe (the probes go to the suspects). Only on a page as
                # loaded: inside a state some control opened, reaching the link depends on that control.
                if parent_fps is None or c.fp not in parent_fps:
                    out.append((-1, "proven", c))
                continue
            if parent_fps is not None and (c.fp in parent_fps or kfg.was_present(c, in_parent)) and c.fp != state.reveal_fp:
                # Already probed from the parent state. The control that revealed this state is probed again here:
                # used a second time it may close what it opened (a section collapsed, Phase 8e).
                continue
            if opener is not None and c.fp != state.reveal_fp and not kfg.probe_saw(opener, c):
                self._skip(state, c, f"not among what '{opener.label[:40] or opener.role}' was seen to show (it came into "
                                     "view another way, as the page was scrolled to the opener): part of the page, not "
                                     "of this state")
                continue
            role = c.role or c.tag
            label = c.label()
            is_link = c.tag == "a" and c.href
            if is_link:
                if not self._in_scope(c.href):
                    continue
                if self._denied(c.href):
                    self._skip(state, c, "deny list (GET is not assumed to be safe)")
                    continue
                if urlsplit(c.href).path != urlsplit(snap.url).path:
                    out.append((0, "click", c))
                    continue
                # A link to this same page ("#", a fragment, a script URL) leads nowhere new: it is probed like an
                # in-page control for what it shows (Phase 8d: an "Open lightbox" link with href to its own page was
                # never probed).
            if role in FIELD_ROLES:
                continue
            suspect = cls[0] in kfg.SUSPECTS
            if suspect:
                suspect_fps.append(c.fp)
            # Phase 9: a suspect is probed whatever its label (the crawl's contexts are read-only: a write sent after
            # an activation is never sent), except a control that ends the session or destroys data.
            if COMMIT_WORDS.search(label) and not (suspect and not SESSION_WORDS.search(label)):
                self._skip(state, c, "commit guard: label suggests a state-changing action")
                continue
            if c.in_form and not self.limits.in_form_reveals:
                self._skip(state, c, "in-form controls not probed (ablation)")
                continue
            # Members of one set (same container caption, same kind of element: "1 star" ... "5 stars", the days of a
            # calendar) behave alike: a few are probed and the rest are recorded as represented by them, so the
            # per-state budget goes to controls that can lead somewhere new.
            key = self._set_key(c)
            if suspect and state.id not in self._second:
                tkey = (re.sub(r"\d+", "#", _plain_digits(c.fp)), re.sub(r"\d+", "#", label.lower()))
                per_template[tkey] = per_template.get(tkey, 0) + 1
                if per_template[tkey] > TEMPLATE_SAMPLE:
                    self._skip(state, c, DEFER_NOTE + " (untested)")
                    self._deferred.setdefault(state.id, []).append(("hover" if self._hover_candidate(c) and self.limits.hover
                                                                     and c.candidate_kind == "hover" else "click", c))
                    continue
            if suspect:
                # Every member of a set of suspects is probed (each hint icon shows its own text), up to a cap.
                per_suspect_set[key] = per_suspect_set.get(key, 0) + 1
                if per_suspect_set[key] > self.limits.suspects_per_set:
                    self._skip(state, c, f"same set as probed siblings (inferred; {self.limits.suspects_per_set} probed)")
                    self._inferred.setdefault(state.id, {}).setdefault(key, []).append(c)
                    continue
                if self._hover_candidate(c) and self.limits.hover:
                    out.append((1, "hover", c))
                    if c.candidate_kind == "hover" and not (c.evidence or {}).get("activate"):
                        continue
                out.append((3, "click", c))
                continue
            per_set[key] = per_set.get(key, 0) + 1
            # A small set (a three-item concertina) is probed in full: inferring its last member saves little and
            # leaves that control untested (Phase 8d).
            if key[0] and per_set[key] > self.limits.same_set_probes and set_size.get(key, 0) > SMALL_SET:
                self._skip(state, c, "same set as probed siblings (inferred)")
                self._inferred.setdefault(state.id, {}).setdefault(key, []).append(c)
                continue
            if key[0] and set_size.get(key, 0) > SMALL_SET:
                self._set_of[(state.id, c.fp)] = key
            if self._hover_candidate(c) and self.limits.hover:
                out.append((1, "hover", c))
                if c.candidate_kind == "hover" and not (c.evidence or {}).get("activate"):
                    continue
            out.append((2 if not (c.pointer_only or c.candidate_kind) else 3, "click", c))
        out.sort(key=lambda t: t[0])
        # Phase 9: proven links cost no probe and every suspect is probed (never cut by the per-state budget); the
        # budget applies to the other controls, which are probed for the states they open.
        proven = [t for t in out if t[1] == "proven"]
        suspect = [t for t in out if t[1] != "proven" and self.classes.get((state.id, t[2].fp), ("", ""))[0] in kfg.SUSPECTS]
        # The strongest evidence first (a click listener or pointer-only semantics, then a hover listener or CSS hover
        # rule, then a pointer cursor alone), page order within a tier: the per-state bound cuts the weakest.
        order = {c.fp: i for i, c in enumerate(snap.controls)}
        # Phase 9b (it14 census.gov: two dozen day links of one calendar, each a copy of the same template, filled the
        # per-state bound before the header's search box): one of each kind first, then the copies.
        copy_n: dict[str, int] = {}
        rep: dict[str, int] = {}
        for c in snap.controls:
            shape = (c.tag or "") + "|" + re.sub(r":nth-of-type\(\d+\)", "", _fp_shape(c.fp))
            rep[c.fp] = copy_n.get(shape, 0)
            copy_n[shape] = rep[c.fp] + 1
        suspect.sort(key=lambda t: (rep.get(t[2].fp, 0) > 0, kfg.evidence_tier(t[2]), order.get(t[2].fp, 0), t[1] != "click"))
        out = [t for t in out if t[1] != "proven" and t not in suspect]
        # Links to other pages and in-page controls take turns, in-page first (Phase 8: on a page with many links the
        # whole budget went to links, and the page's own widgets, the ones a barrier sits in, were never probed).
        links = [t for t in out if t[2].tag == "a" and t[2].href]
        inpage = [t for t in out if not (t[2].tag == "a" and t[2].href)]
        mixed: list[tuple[int, str, SnapControl]] = []
        for i in range(max(len(links), len(inpage))):
            mixed.extend(x[i] for x in (inpage, links) if i < len(x))
        out = mixed
        for _, how, c in suspect[self.limits.max_suspects_per_state:]:
            self._skip(state, c, f"suspect limit per state ({self.limits.max_suspects_per_state}) reached")
        suspect = suspect[: self.limits.max_suspects_per_state]
        room = max(0, self.limits.max_actions_per_state - len(suspect))
        chosen = suspect + out[:room]
        for _, how, c in out[room:]:
            self._skip(state, c, f"per-state action budget ({self.limits.max_actions_per_state}) reached")
        return [(how, c) for _, how, c in proven + chosen] + [("click", c) for c in self._radio_candidates(state, snap, parent_fps)]

    def _radio_candidates(self, state: StateNode, snap: PageSnapshot, parent_fps: set[str] | None) -> list[SnapControl]:
        """Unchecked radio buttons, probed for what choosing them shows (a form whose panels switch with a radio
        group: "Find fares" / "Book a hotel"). A probe only records a state when the choice reveals new controls;
        choosing a radio commits nothing. Bounded per group and per state, outside the action budget (Phase 8: a
        panel's fields were never seen by discovery, so its tasks were planned with another panel's fields)."""
        if not self.limits.radio_reveals:
            return []
        per_group: dict[str, int] = {}
        out: list[SnapControl] = []
        for c in snap.controls:
            if not (c.role == "radio" or (c.tag == "input" and (c.type or "").lower() == "radio")):
                continue
            if not c.visible or c.disabled or c.checked or (parent_fps is not None and c.fp in parent_fps):
                continue
            key = c.group_label or c.group_context or ""
            per_group[key] = per_group.get(key, 0) + 1
            if per_group[key] > self.limits.radios_per_group:
                self._skip(state, c, f"radio group probe limit ({self.limits.radios_per_group})")
                continue
            if len(out) >= self.limits.radios_per_state:
                self._skip(state, c, f"radio probe limit ({self.limits.radios_per_state})")
                continue
            out.append(c)
        return out

    async def _kb_choose_radio(self, page: Any, ex: ActionExecutor, fp: str) -> tuple[int | None, bool, str]:
        """A keyboard user's way to a radio: Tab to its group (one tab stop for the group), then the arrow keys
        until it is checked. Returns (Tab presses or None, checked, note). None with "not reached" when the Tab
        limit ran out before the whole page was cycled (untested, never a failure)."""
        seen: list[str] = []
        presses = None
        for i in range(self.limits.tab_limit + 1):
            try:
                st = await page.evaluate(RADIO_FOCUS_JS, fp) or {}
            except Exception:
                return None, False, "page changed during the check"
            if st.get("member"):
                presses = i
                break
            if i == self.limits.tab_limit:
                return None, False, "not reached within the Tab limit (untested)"
            try:
                await ex.execute(PressKey(key="Tab"))
            except LoopDetected:
                return None, False, "not reached within the Tab limit (untested)"
            cur = await self._focus_fp(page)
            if seen and cur == seen[-1]:
                continue
            if (seen and cur == seen[0] and len(seen) > 1) or cur in seen[1:]:
                return None, False, "the radio group never received focus with Tab (a Tab sweep cycled)"
            seen.append(cur)
        for key in ("ArrowDown",) * 8 + ("Space",):
            try:
                st = await page.evaluate(RADIO_FOCUS_JS, fp) or {}
            except Exception:
                break
            if st.get("checked"):
                return presses, True, f"reached the group with {presses} Tab press(es), chose it with the arrow keys"
            try:
                await ex.execute(PressKey(key=key))
            except LoopDetected:
                break
            await self._settle(page)
        try:
            st = await page.evaluate(RADIO_FOCUS_JS, fp) or {}
        except Exception:
            st = {}
        if st.get("checked"):
            return presses, True, f"reached the group with {presses} Tab press(es), chose it with the arrow keys"
        return presses, False, "the group took focus but the arrow keys and Space did not choose this radio"

    @staticmethod
    async def _goto(page: Any, url: str) -> bool:
        """Load a page. One slow resource that holds the load event, or one transient network failure, must not
        lose a page: a second attempt waits only for the document."""
        for attempt, wait_until, timeout in ((0, "load", 15000), (1, "domcontentloaded", 20000)):
            try:
                resp = await paced_goto(page, url, wait_until=wait_until, timeout=timeout)
            except Exception:
                if attempt == 0:
                    await asyncio.sleep(2)
                continue
            if resp is not None and resp.status >= 400:
                if resp.status in (408, 429) or resp.status >= 500:
                    await asyncio.sleep(2)
                    continue
                try:  # why, for the report (never worked around: a bot check is the site's choice)
                    title = (await page.title() or "")[:60]
                except Exception:
                    title = ""
                page._ap_refused = f"HTTP {resp.status}" + (f", page titled '{title}'" if title else "") + (  # type: ignore[attr-defined]
                    " (an automated-visitor check)" if re.search(r"just a moment|attention required|verify you are human|"
                                                                  r"access denied|captcha", title, re.I) else "")
                return False
            try:
                await page.wait_for_load_state("networkidle", timeout=2000)
            except Exception:
                pass
            # A bot check served with a success status (an interstitial page, not the site): refused, as above.
            try:
                from accesspath.browser.botwall import bot_challenge

                marker = bot_challenge(await page.title(), (await page.inner_text("body", timeout=2000))[:6000],
                                       resp.status if resp is not None else None)
            except Exception:
                marker = None
            if marker:
                page._ap_refused = f"bot check ({marker}) (an automated-visitor check)"  # type: ignore[attr-defined]
                return False
            return True
        return False

    # ------------------------------------------------------------------ states and edges

    @_timed("crawl state snapshot")
    async def _add_state(self, recipe: Recipe, depth: int, parent: str | None, reveal_label: str | None,
                         how: str | None = None) -> StateNode | None:
        sid = f"S{len(self.graph.states)}"
        async with self._open(recipe, keyboard=False) as (page, _ex, ok):
            if not ok:
                return None
            snap = await take_snapshot(page)
            visible = await self._visible(page)
            try:
                lines_now = await self._lines(page)
            except Exception:
                lines_now = []
            shot: bytes | None = None
            if self.shots_dir is not None:
                # What the state looks like (for the UI's page previews and evidence); an image only, never HTML.
                try:
                    shot = await page.screenshot(type="jpeg", quality=55, full_page=False, timeout=4000)
                except Exception:
                    shot = None
            tips: list[dict[str, Any]] = []
            if not recipe.steps:
                try:
                    tips = await page.evaluate(TITLE_TIPS_JS) or []
                except Exception:
                    tips = []
        tips, tip_skips = await self._check_link_titles(tips) if tips else ([], [])
        if not self.limits.pointer_evidence:
            # Ablation "semantic only": the accessibility tree alone (no listener/cursor/SVG candidates).
            snap.controls = [c for c in snap.controls if not c.pointer_only and not c.candidate_kind]
            for c in snap.controls:
                c.visual_label, c.evidence = "", None
        fp_key = _fingerprint(snap.url if not recipe.steps else recipe.url, visible)
        if recipe.steps and fp_key in self._fingerprints:
            # profile only: this observation re-observed a state already in the graph
            _prof_visit("state re-observed", _state_key(self.graph.state(self._fingerprints[fp_key])))
            return self.graph.state(self._fingerprints[fp_key])  # same state reached another way (cycle)
        await self._discover_options(recipe, snap)
        async with self._open(recipe, keyboard=False) as (page, _ex, ok):
            # A separate context for the sweep: the keyboard policy is used for the Tab presses, the
            # recipe (if any) is reproduced with the pointer so that the sweep describes this state.
            kb_trace = RunTrace(run_id="crawl", mode=AgentMode.KEYBOARD, task_id="crawl", start_url=recipe.url)
            kb_ex = ActionExecutor(page, KEYBOARD_ONLY_POLICY, kb_trace, cancel=self.cancel, on_input=_ex._on_input,
                                   focus_probe=_ex._focus_probe)
            fs = self.focus.sweep(sid, recipe.url) if (ok and self.focus is not None) else None
            stops, outcome = await self._sweep(page, kb_ex, fs) if ok else ([], "error")
            self.stops[sid] = list(stops)  # Phase 9b: what Tab reaches in this state (verdicts on reveals)
            fps = [c.fp for c in snap.controls]
            try:
                reached = await page.evaluate(CONTAINMENT_JS, [stops, fps]) if stops else [False] * len(fps)
            except Exception:
                reached = [None] * len(fps)
            if outcome == "limit" and ok:
                # Phase 9: the sweep stopped at its limit, so "not reached" is not "unreachable". Beyond the sweep, a
                # control is in the Tab order when the page's own rules put it there (visible, tabbable, or inside a
                # tabbable element); the sweep found no trap before its limit.
                from accesspath.explore.kfg import STATIC_TAB_JS

                try:
                    static = await page.evaluate(STATIC_TAB_JS, fps)
                    self._tab_inferred.update((sid, f) for f, r, st in zip(fps, reached, static) if not r and st)
                    reached = [r if r else bool(st) for r, st in zip(reached, static)]
                except Exception:
                    reached = [r if r else None for r in reached]
        node = StateNode(
            id=sid, url=normalize_url(snap.url) if not recipe.steps else recipe.url,
            path=urlsplit(snap.url).path, title=snap.title, depth=depth, parent=parent,
            reveal_fp=recipe.reveal_fp, reveal_label=reveal_label, reveal_how=how,  # type: ignore[arg-type]
            reveal_depth=len(recipe.steps), fingerprint=fp_key,
            observation=compact_observation(snap, sid),
            controls=[GraphControl(fp=c.fp, role=c.kind(), label=c.label()[:80], href=c.href,
                                     inner_href=c.inner_href, keyboard_reachable=r)
                      for c, r in zip(snap.controls, reached)],
            headings=snap.headings, forms=snap.forms, dialogs=len(snap.dialogs), tab_stops=len(stops),
            tab_outcome=outcome, title_tips=tips,
            candidates={"total": len(snap.controls), "pointer_only": len([c for c in snap.controls if c.pointer_only or c.candidate_kind]),
                        "probed": 0, "verified": 0},
        )
        for label, reason in tip_skips:
            self._skip(node, None, reason, label)
        self.state_lines[sid] = lines_now
        self.graph.states.append(node)
        self._fingerprints[fp_key] = sid
        _prof_visit("state re-observed", _state_key(node))  # profile only: its first visit
        self.snapshots[sid] = snap
        self.recipes[sid] = recipe
        shot_name = None
        if shot and self.shots_dir is not None:
            try:
                self.shots_dir.mkdir(parents=True, exist_ok=True)
                (self.shots_dir / f"{sid}.jpg").write_bytes(shot)
                shot_name = f"{sid}.jpg"
            except OSError:
                shot_name = None
        await self._emit("crawl_state", {"id": sid, "url": node.url, "title": node.title, "depth": depth,
                                         "parent": parent, "shot": shot_name,
                                         "controls": len(node.controls), "tab_stops": node.tab_stops,
                                         "reveal": reveal_label, "how": how,
                                         "pointer_only": node.candidates["pointer_only"]})
        return node

    @_timed("crawl option discovery")
    async def _discover_options(self, recipe: Recipe, snap: PageSnapshot) -> None:
        """Editable comboboxes only reveal their options when opened: open each (pointer click, ArrowDown)
        in a fresh read-only context and record the visible options, so workflows can use real values."""
        combos = [c for c in snap.controls if c.role == "combobox" and c.tag == "input" and c.visible and not c.options][:3]

        async def one(c: SnapControl) -> None:
            async with self._open(recipe, keyboard=False) as (page, ex, ok):
                if not ok or not await self._click(page, ex, c.fp):
                    return
                await ex.execute(PressKey(key="ArrowDown"))
                await asyncio.sleep(0.25)
                try:
                    opts = await page.evaluate(POPUP_OPTIONS) or []
                except Exception:
                    opts = []
                labels = [str(o.get("name") or o.get("text") or "").strip()[:60] for o in opts]
                c.options = [x for x in dict.fromkeys(labels) if x][:12] or None

        await asyncio.gather(*(one(c) for c in combos), return_exceptions=True)

    @_timed("crawl probe")
    async def _probe(self, state: StateNode, how: str, c: SnapControl) -> tuple[Edge | None, Recipe | None, list[str]]:
        """Pointer, then keyboard, for one control; then (Phase 9) the key repertoire when the keyboard check failed.
        Returns (edge, recipe of a newly revealed state, new fps)."""
        if how == "proven":
            self._edge_n += 1
            edge = Edge(id=f"E{self._edge_n}", source=state.id, target_url=normalize_url(c.href or ""), kind="navigate",
                        how="click", control_fp=c.fp, label=c.label()[:80], role=c.role or c.tag,
                        keyboard_reachable=True, keyboard_ok=True,
                        kb_evidence="inferred" if (state.id, c.fp) in self._tab_inferred else "tab_order",
                        note="native link in the Tab order: the browser follows it with Enter (not probed)"
                        + ("; in the Tab order by the page's rules (the Tab sweep stopped before it)"
                           if (state.id, c.fp) in self._tab_inferred else ""))
            c.verified_effect = "navigates"
            return edge, None, []
        if _prof_now() is not None:  # profile only: the same control (fp, href, name) probed before, here or elsewhere
            _prof_visit("control re-probed", f"{how} {c.fp[-60:]} href={c.href or '-'} name={(c.name or c.text)[:40]!r}")
        edge, new_recipe, new_fps = await bounded(self._probe_once(state, how, c), PROBE_DEADLINE_S)
        if edge is not None and edge.keyboard_ok is False and edge.kind in ("reveal", "effect") \
                and self.limits.counterfactual and "could not be reproduced" not in (edge.note or ""):
            try:
                why, also = await bounded(self._neutral_control(state, how, c, edge, new_fps), NEUTRAL_DEADLINE_S)
            except Exception:  # noqa: BLE001  (no answer from the control: the probe's result stands)
                why, also = None, set()
            if also and not why:
                # Part of what it showed is shown by any input (scripts run on the first click): not the control's.
                self.any_input.setdefault(state.id, set()).update(also)
                new_fps = [f for f in new_fps if f not in also]
                edge.shown_fps = [f for f in (edge.shown_fps or []) if f not in also]
                edge.note = (edge.note or "") + f"; {len(also)} of the controls it showed also appear after an input " \
                    "that targets nothing (not counted as its outcome)"
            if why:
                # Kept as evidence (the control's record says why), not as an edge: nothing of it is the control's.
                self._skip(state, c, why)
                c.verified_effect = None
                state.candidates["verified"] = max(0, state.candidates.get("verified", 0) - 1)
                return None, None, []
        # The key repertoire has its own deadlines (one per attempt): its attempts never cost the probe its result.
        if edge is not None and edge.keyboard_ok is False and self.limits.repertoire \
                and "could not be reproduced" not in (edge.note or ""):
            tkey = (state.id, re.sub(r"\d+", "#", c.fp), re.sub(r"\d+", "#", c.label().lower()), how, edge.kind,
                    str(edge.keyboard_reachable))
            memo = self._rep_memo.setdefault(tkey, [0, 0])
            if memo[0] >= REPERTOIRE_TEMPLATE_FAILS and memo[1] == 0:
                edge.note = (edge.note or "") + (f"; other keys not tried again: they failed for {memo[0]} other "
                                                 "controls made from the same template")
                return edge, new_recipe, new_fps
            try:
                await self._kb_repertoire(state, how, c, edge, new_fps)
                if "did not finish" not in (edge.note or ""):
                    memo[1 if edge.keyboard_ok else 0] += 1
            except Exception as exc:  # noqa: BLE001  (a failed extra attempt leaves the first result)
                edge.note = (edge.note or "") + f"; key repertoire not completed ({exc.__class__.__name__})"
        return edge, new_recipe, new_fps

    async def _slotted(self, state: StateNode, how: str, c: SnapControl) -> tuple[Edge | None, Recipe | None, list[str]]:
        """One probe with its own deadline, which starts when the probe may run (not while it waits its turn)."""
        if how == "proven":
            return await self._probe(state, how, c)
        async with self._probe_slot:
            if self._over_budget():
                self._skip(state, c, "crawl time budget reached before this control was probed (untested)")
                return None, None, []
            return await self._probe(state, how, c)

    @_timed("crawl key repertoire")
    @_tracking
    async def _kb_repertoire(self, state: StateNode, how: str, c: SnapControl, edge: Edge, new_fps: list[str]) -> None:
        """Phase 9 (KAFE's key set): a keyboard user's other moves when Tab + Enter/Space on the control failed. Each
        attempt runs in a fresh keyboard context. On success the edge becomes keyboard-operable, with the route."""
        from accesspath.explore import kfg

        recipe = self.recipes[state.id]
        handles = self._handles.pop((state.id, c.fp), None)
        setup = await self._needs_pointer_setup(recipe)
        if handles is None:
            async with self._open(recipe, keyboard=True, pointer_setup=setup) as (page, _ex, ok):
                if not ok:
                    return
                try:
                    handles = await page.evaluate(kfg.HANDLES_JS, c.fp) or []
                except Exception:
                    handles = []
        plans: list[tuple[str, str, list[str]]] = []  # (how to describe it, fp to Tab to, keys after reaching it)
        if edge.keyboard_reachable:
            # Focus alone (a tooltip shown on focus; the keyboard check already tried it for revealed controls), then
            # the arrow keys on it.
            if edge.kind == "effect":
                plans.append(("keyboard focus on it", c.fp, []))
            plans += [("the arrow keys on it", c.fp, [k]) for k in kfg.ARROWS]
        # Order: its own focusable part or owner (Enter); for an effect, the keyboard controls near it (focus, then
        # Enter where it stays on the page); another item of its group (roving tab stop: the arrow keys toward it);
        # then the control before it (a submenu entered with the arrow keys).
        for h in handles:
            if h["why"] == "native":
                # The native check box / radio button a styled overlay stands for: Space on it.
                plans.insert(0, (f"Space on the {h.get('type') or 'form control'} it stands for", h["fp"], ["Space"]))
        for h in handles:
            if h["why"] in ("inner", "owner") and edge.kind != "navigate":
                # Focus alone on its focusable part (a CSS :focus-within menu: live loyno "ABOUT" opens as its link
                # takes focus; Enter on that link would leave the page).
                plans.append((f"keyboard focus on its {h['why']} element", h["fp"], []))
            if h["why"] in ("inner", "owner", "label"):
                plans.append((f"its {h['why']} element", h["fp"], ["Enter"]))
        for h in handles:
            if h["why"] == "field":
                plans.insert(0, ("Enter in a text field of its form (submits the form)", h["fp"], ["Enter"]))
        near: list[tuple[str, str, list[str]]] = []
        for h in handles:
            if h["why"] == "near" and edge.kind == "reveal" and not h.get("leaves") and h.get("level") == 0:
                # Only one beside it in its own parent (dev tpgarcdemo: "More Shop pages" opens Shop's submenu, not
                # that of "More" two items along).
                # Phase 9b (dev tpgarcdemo "Shop": the chevron button beside a menu item opens the same submenu).
                near.append((f"'{h.get('label') or 'a control'}' near it", h["fp"], ["Enter"]))
            if h["why"] == "near" and edge.kind == "effect":
                near.append((f"focus on '{h.get('label') or 'a control'}' near it", h["fp"], []))
                if not h.get("leaves"):
                    near.append((f"'{h.get('label') or 'a control'}' near it", h["fp"], ["Enter"]))
        plans += near
        for h in handles:
            if h["why"] == "sibling":
                keys = ("ArrowRight", "ArrowDown") if h.get("before") else ("ArrowLeft", "ArrowUp")
                plans += [(f"{k} from another item of its group", h["fp"], [f"{k}*"]) for k in keys]
        for h in handles:
            if h["why"] == "controller" or (h["why"] == "owner" and (c.role or "") in
                                            ("option", "treeitem", "gridcell", "menuitem", "row")):
                # A composite driven by aria-activedescendant: the arrow keys on the element that keeps focus.
                plans += [(f"{k} from the element that drives its list", h["fp"], [f"{k}*"]) for k in kfg.ARROWS]
        for h in handles:
            if h["why"] == "opener":
                plans += [(f"{k} from the control before it", h["fp"], [f"{k}*"]) for k in kfg.ARROWS]
        seen_plans: set[tuple[str, tuple[str, ...]]] = set()
        plans = [p for p in plans if (p[1], tuple(p[2])) not in seen_plans and not seen_plans.add((p[1], tuple(p[2])))]
        tried: list[str] = []
        for desc, fp, keys in plans[: kfg.MAX_ATTEMPTS]:
            try:
                done = await bounded(self._kb_attempt(recipe, how, c, edge, new_fps, fp, keys), ATTEMPT_DEADLINE_S)
            except Stalled:
                tried.append(f"{desc} (did not finish)")
                continue
            tried.append(desc)
            if done:
                edge.keyboard_ok = True
                edge.kb_evidence = "activated"  # the repertoire's keys made the pointer's outcome, observed
                edge.keyboard_reachable = True
                edge.note = f"reached by keyboard through {desc} (after Tab + Enter/Space on the control failed)"
                return
        if tried:
            edge.note = (edge.note or "") + "; also tried: " + ", ".join(dict.fromkeys(tried))

    async def _kb_attempt(self, recipe: Recipe, how: str, c: SnapControl, edge: Edge, new_fps: list[str], fp: str,
                          keys: list[str]) -> bool:
        """One repertoire attempt: Tab to `fp`, then the keys ("ArrowDown*" = press it until focus is on the control,
        then activate). True when the pointer's outcome follows."""
        from accesspath.explore import kfg

        setup = await self._needs_pointer_setup(recipe)
        async with self._open(recipe, keyboard=True, pointer_setup=setup) as (page, ex, ok):
            if not ok:
                return False
            # The page before any key: what the keys show (focus included) is measured against it.
            before_url = normalize_url(page.url)
            lines_before = set(await self._lines(page))
            before_sig = await self._signature(page)
            n_events = len(ex.guard_log.events)  # type: ignore[attr-defined]
            vis_before = await self._visible(page) if edge.kind == "reveal" or how == "hover" else []
            ptr_looks = self._own_looks.get((edge.source, c.fp)) if edge.kind == "effect" else None
            if ptr_looks:
                try:
                    await page.evaluate(LOOK_MARK)
                except Exception:
                    ptr_looks = None
            box_hidden = False
            if edge.kind == "effect" and edge.effect_box:
                try:
                    box_hidden = not await page.evaluate(kfg.SHOWN_JS, edge.effect_box)
                except Exception:
                    box_hidden = False
            if await self._tab_to(page, ex, fp) is None:
                return False
            for k in keys:
                if k.endswith("*"):
                    key, on = k[:-1], False
                    for _ in range(kfg.MAX_ARROWS):
                        await self._mark_focus(page)
                        await ex.execute(PressKey(key=key))
                        # Widgets move focus asynchronously (WET tabs: about 100 ms): wait for it before the next press,
                        # up to 0.4 s; once it has arrived on another item, the next press follows (Perf P4).
                        if await self._await_focus(page, kfg.FOCUS_IN_JS, c.fp, ARROW_FOCUS_WAIT_S):
                            on = True
                            break
                    if not on:
                        return False
                    await self._settle(page)  # a tab panel or submenu shows as focus arrives (not within 80 ms)
                    await asyncio.sleep(0.3)
                    if how == "hover" or (edge.kind == "reveal" and new_fps and await self._shown(page, new_fps, how, vis_before)):
                        break  # focus on it is the outcome (a tab selected, a submenu item reached): nothing to press
                    if not await self._kb_activate(page, ex, c.role or c.tag):
                        pass
                else:
                    await ex.execute(PressKey(key=k))
                    await self._settle(page)
            await asyncio.sleep(0.3)
            if edge.kind == "navigate":
                if normalize_url(page.url) == edge.target_url:
                    return True
                ev = event_condition(ex.guard_log.events[n_events:])  # type: ignore[attr-defined]
                return bool(edge.effect_event and ev and ev == edge.effect_event)
            if edge.kind == "reveal":
                return bool(new_fps) and await self._shown(page, new_fps, how, vis_before)
            lines_after = await self._lines(page)
            if box_hidden:
                # The same hidden element the pointer showed is shown (its words may name the input: a focus tooltip).
                try:
                    if await page.evaluate(kfg.SHOWN_JS, edge.effect_box):
                        return True
                except Exception:
                    pass
            if edge.effect_checked:  # the same check boxes / radio buttons checked or cleared
                try:
                    now = await page.evaluate(kfg.CHECKED_JS) or {}
                except Exception:
                    now = {}
                if all(now.get(f) == v for f, v in edge.effect_checked.items()):
                    return True
            if edge.effect_text:
                return edge.effect_text in lines_after and (edge.effect_more or edge.effect_text not in lines_before)
            if edge.effect_gone and edge.kind == "effect":  # what the pointer took away goes (a drawer closed)
                return edge.effect_gone in lines_before and edge.effect_gone not in lines_after
            if edge.effect_lines:  # a hover's words (Phase 9): the words it adds are shown
                need = [w for w in (kfg._added(x, list(lines_before)) for x in edge.effect_lines[:6]) if len(w) >= 4]
                shown = [kfg._norm(x) for x in lines_after]
                return bool(need) and all(any(w in x for x in shown) for w in need)
            if edge.effect_event:
                ev = event_condition(ex.guard_log.events[n_events:])  # type: ignore[attr-defined]
                return bool(ev) and ev.split(":")[0] == edge.effect_event.split(":")[0]
            if ptr_looks:
                # Phase 9b: the pointer's own outcome was a look on particular elements (a choice shown by its colour):
                # the keys must give those elements the same look, not just change something (a slideshow turns).
                try:
                    d = await page.evaluate(LOOK_DIFF, None) or {}
                except Exception:
                    d = {}
                return same_change(ptr_looks, d.get("changed") or [])
            # No words and no event: only "the page changed", which Tab presses alone can cause (a skip link shown).
            return bool(keys) and normalize_url(page.url) == before_url and _changed(before_sig, await self._signature(page))

    async def _shown(self, page: Any, new_fps: list[str], how: str, before: list[str] | None = None) -> bool:
        return _shown_in(new_fps, await self._visible(page), before or [], need_all=how == "hover", strict=True)

    async def _blocking_layers(self, page: Any) -> set[str]:
        """The dismissable layers over the page now (the interruption rules: a modal, or a layer covering the page with
        a control that dismisses it)."""
        from accesspath.agents.base import dismiss_controls
        from accesspath.browser.observer import Observer

        out: set[str] = set()
        try:
            for d in await Observer(page).dialogs():
                if len(d.get("controls") or []) > 25 or not dismiss_controls(d):
                    continue
                if d.get("modal") or await page.evaluate(BLOCKS_PAGE_JS, d.get("fp")):
                    out.add(d.get("fp") or "")
        except Exception:
            return out
        return out

    @_timed("crawl motion check")
    async def _page_motion(self, state: StateNode) -> dict[str, Any] | None:
        """What the state's page does by itself (Phase 9b): opened again and watched with no action for
        COUNTERFACTUAL_S seconds. Once per state. Returns the elements whose look changed (path -> what they showed),
        every line seen, the lines shown the whole time, and whether a state attribute changed; None when the page
        could not be opened again."""
        if state.id in self._motion:
            return self._motion[state.id]
        out: dict[str, Any] | None = None
        async with self._open(self.recipes[state.id], keyboard=False) as (page, ex, ok):
            if ok:
                await self._late_layer(page, ex, keyboard=False)
                try:
                    await page.evaluate(LOOK_MARK)
                    sig0 = await self._signature(page)
                    lines0 = await self._lines(page)
                except Exception:
                    sig0, lines0 = None, None
                if sig0 is not None:
                    looks: dict[str, set[Any]] = {}
                    seen, always = set(lines0), set(lines0)
                    state_changed = False
                    for _ in range(COUNTERFACTUAL_S):
                        await asyncio.sleep(1.0)
                        try:
                            d = await page.evaluate(LOOK_DIFF, None) or {}
                            sig = await self._signature(page)
                            now = await self._lines(page)
                        except Exception:
                            continue
                        for row in d.get("changed") or []:
                            looks.setdefault(row[0], set()).add(row[1])
                        seen |= set(now)
                        always &= set(now)
                        state_changed = state_changed or sig.get("state_hash") != sig0.get("state_hash")
                    out = {"looks": looks, "lines": seen, "always": always, "state_changed": state_changed}
        self._motion[state.id] = out
        return out

    @_timed("probe attempt (pointer + keyboard)")
    @_tracking
    async def _probe_once(self, state: StateNode, how: str, c: SnapControl,
                          pre_wait: float = 0.0) -> tuple[Edge | None, Recipe | None, list[str]]:
        """Pointer, then keyboard (Tab + Enter/Space), for one control. A layer over the page that appears during the
        pointer action (a consent modal on a timer) may not be the control's doing: the probe is made once more after a
        longer wait (`pre_wait`), by when a timed layer has arrived and is dismissed before measuring; a layer the
        control opens appears again and is kept."""
        recipe = self.recipes[state.id]
        role = c.role or c.tag
        late_layer = False
        async with self._open(recipe, keyboard=False) as (page, ex, ok):
            if not ok:
                # Never silent: a control whose state could not be rebuilt is recorded as untested.
                self._skip(state, c, "its state could not be reproduced for the pointer probe (untested)")
                return None, None, []
            if pre_wait:
                await asyncio.sleep(pre_wait)
            # Phase 9: scrolled to first (live irs.gov: a click at the page foot scrolled a sticky header into view,
            # which was taken for what the click showed).
            from accesspath.explore.kfg import SCROLL_TO_JS

            try:
                if await page.evaluate(SCROLL_TO_JS, c.fp):
                    await asyncio.sleep(0.4 * self.slow)
            except Exception:
                pass
            # A layer that arrived since the page opened (a consent modal shown late) is dismissed before measuring:
            # its going away is not something the control did.
            if not recipe.steps:  # once per address: regions that change by themselves (a carousel)
                await self._watch_churn(page, normalize_url(page.url), ex)
            await self._late_layer(page, ex, keyboard=False)
            layers_before = await self._blocking_layers(page)
            before_url = normalize_url(page.url)
            before = await self._signature(page)
            vis_before = set(await self._visible(page))
            lines_before = await self._lines(page)
            churn = self._churn.get(before_url) or set()
            if churn:  # the words a self-changing region shows now are not counted (they change on their own)
                own = set(await self._lines(page, churn))
                lines_before = [ln for ln in lines_before if ln not in own]
            from accesspath.explore.kfg import SCROLL_RESTORE_JS, SCROLLS_JS

            try:
                scrolls_before = await page.evaluate(SCROLLS_JS)
            except Exception:
                scrolls_before = None
            from accesspath.explore.kfg import CHECKED_JS

            try:
                checked_before = await page.evaluate(CHECKED_JS) or {}
            except Exception:
                checked_before = {}
            n_events = len(ex.guard_log.events)  # type: ignore[attr-defined]
            try:  # a mark on this document: gone after the action when the page was loaded again (same address)
                await page.evaluate("() => { window.__apDoc = 1; }")
            except Exception:
                pass
            look_diff = None
            if self.limits.counterfactual:
                try:
                    if how == "click":
                        # The pointer onto the control first: how it looks under the pointer is not what the press did.
                        ctr = await self._center(page, c.fp)
                        if ctr:
                            await ex.execute(MouseMove(x=max(0.0, ctr["x"]), y=max(0.0, ctr["y"]), steps=1))
                            await asyncio.sleep(0.3)
                    await page.evaluate(LOOK_MARK)  # each element's look now, to tell later what the action changed
                except Exception:
                    pass
            held = 0
            if how == "click" and (c.tag or "").lower() not in _NATIVE_TAGS:
                try:
                    held = int(await page.evaluate(HELD_CONTROLS_JS, c.fp) or 0)
                except Exception:
                    held = 0
            area_share = 0.0
            if how == "click" and recipe.steps and not (c.text or "").strip():
                try:  # for a click that may only close what was opened: is it a backdrop (see below)
                    area_share = float(await page.evaluate(AREA_SHARE_JS, c.fp) or 0)
                except Exception:
                    area_share = 0.0
            done = await (self._hover(page, ex, c.fp) if how == "hover" else self._click(page, ex, c.fp))
            if not done:
                if c.fp in self._covered:
                    self._skip(state, c, "covered by another element at its centre: not clicked (untested)")
                return None, None, []
            await asyncio.sleep(0.3)  # a window opens asynchronously
            event = event_condition(ex.guard_log.events[n_events:])  # type: ignore[attr-defined]
            after_url = normalize_url(page.url)
            if after_url == before_url and how == "click" and (c.role == "link" or c.tag == "a"):
                # A single-page app changes its address after its route loads (live bstackdemo "Sign In").
                await asyncio.sleep(0.8)
                after_url = normalize_url(page.url)
            if after_url == before_url and how == "click" and not event:
                # Nothing yet: some pages answer a click late (live bstackdemo "Checkout" changed its address after
                # 1.5 s). Watched a little longer before "no effect" is concluded.
                for _ in range(int(4 * self.slow)):
                    now_sig = await self._signature(page)  # words or structure, not styling (a pressed look)
                    if any(before.get(k) != now_sig.get(k) for k in ("text_hash", "dialogs", "nodes")) \
                            or normalize_url(page.url) != before_url \
                            or len(ex.guard_log.events) > n_events:  # type: ignore[attr-defined]
                        await asyncio.sleep(0.5)  # let what started finish
                        break
                    await asyncio.sleep(0.5)
                event = event_condition(ex.guard_log.events[n_events:])  # type: ignore[attr-defined]
                after_url = normalize_url(page.url)
            effect_checked: dict[str, bool] = {}
            if checked_before and after_url == before_url and how == "click":
                try:
                    now = await page.evaluate(CHECKED_JS) or {}
                    effect_checked = {f: v for f, v in now.items() if f in checked_before and checked_before[f] != v}
                except Exception:
                    effect_checked = {}
            reloaded = False
            if after_url == before_url and how == "click":
                try:
                    reloaded = not await page.evaluate("() => window.__apDoc === 1")
                except Exception:
                    reloaded = False
            after = await self._signature(page)
            if self.limits.counterfactual:
                try:
                    look_diff = await page.evaluate(LOOK_DIFF, c.fp)
                except Exception:
                    look_diff = None
            vis_after = await self._visible(page)
            if scrolls_before is not None and after_url == before_url and any(f not in vis_before for f in vis_after):
                # Phase 9: controls that only scrolled into view (focus scrolled a dialog's panel, live Deque) are not
                # what the control revealed. Scroll positions are put back, the count is made again, then restored.
                try:
                    scrolls_after = await page.evaluate(SCROLLS_JS)
                    if scrolls_after != scrolls_before:
                        await page.evaluate(SCROLL_RESTORE_JS, scrolls_before)
                        still = set(await self._visible(page))
                        vis_after = [f for f in vis_after if f in vis_before or f in still]
                        await page.evaluate(SCROLL_RESTORE_JS, scrolls_after)
                except Exception:
                    pass
            if how == "click" and after_url == before_url and any(f not in vis_before for f in vis_after):
                # Phase 9b (it15 innorater: a filter's click read as showing a card's links, caught halfway through the
                # animation that hid that card): what a click shows counts once the page has settled, when it is
                # still shown.
                settled: set[str] | None = None
                for _ in range(5):
                    await asyncio.sleep(0.4)
                    try:
                        busy = bool(await page.evaluate(ANIMATING_JS))
                    except Exception:
                        busy = False
                    now_vis = set(await self._visible(page))
                    if not busy and settled is not None and now_vis == settled:
                        break
                    settled = now_vis
                if settled is not None:
                    vis_after = [f for f in vis_after if f in vis_before or f in settled]
            lines_after = await self._lines(page)
            if churn:
                own = set(await self._lines(page, churn))
                lines_after = [ln for ln in lines_after if ln not in own]
            # Phase 9: the links it showed (its navigation goals), read while they are shown.
            revealed_links: list[list[str]] = []
            shown_now = [f for f in vis_after if f not in vis_before]
            if shown_now:
                from accesspath.explore.kfg import LINKS_OF_JS, PEERS_JS

                try:
                    peers = set(await page.evaluate(PEERS_JS, [c.fp, shown_now[:200]]) or [])
                except Exception:
                    peers = set()
                if peers:
                    vis_after = [f for f in vis_after if f not in peers]
                    shown_now = [f for f in shown_now if f not in peers]
                if churn and after_url == before_url:
                    # Phase 9 (live deque-mars: a carousel turned while 'MarsElite Pass' was hovered, and its next slide's
                    # links were taken for what the hover showed): a region that changes with no action changes on its
                    # own, except for the region's own controls (its arrows), which are what turn it.
                    def _by_itself(f: str) -> bool:
                        return any(f.startswith(r + " > ") and not c.fp.startswith(r.rsplit(" > ", 1)[0] + " > ")
                                   for r in churn)

                    drop = {f for f in shown_now if _by_itself(f)}
                    if drop:
                        vis_after = [f for f in vis_after if f not in drop]
                        shown_now = [f for f in shown_now if f not in drop]

                try:
                    revealed_links = await page.evaluate(LINKS_OF_JS, shown_now[:60]) or []
                except Exception:
                    revealed_links = []
            if not pre_wait and normalize_url(page.url) == before_url and \
                    (await self._blocking_layers(page)) - layers_before:
                late_layer = True
            effect_text, effect_more, effect_base = effect_line(lines_before, lines_after)
            effect_gone = gone_line(lines_before, lines_after) if not effect_text else None
            effect_box = None
            if effect_text and not effect_more and after_url == before_url:
                from accesspath.explore.kfg import BOX_JS

                try:
                    effect_box = await page.evaluate(BOX_JS, effect_text)
                except Exception:
                    effect_box = None
            toggles = False
            if how == "click" and effect_text and not effect_more and not event and normalize_url(page.url) == before_url:
                # Used a second time, does the control take back what it showed (a section collapsed)? That is a
                # function of its own, tested as its own task (Phase 8e: a concertina's "collapse").
                try:
                    if await self._click(page, ex, c.fp):
                        await asyncio.sleep(0.3)
                        toggles = normalize_url(page.url) == before_url and effect_text not in await self._lines(page)
                except Exception:
                    toggles = False
        if late_layer:
            return await self._probe_once(state, how, c, pre_wait=LATE_LAYER_WAIT_S)
        new_fps = [f for f in vis_after if f not in vis_before]
        is_radio = c.role == "radio" or (c.tag == "input" and (c.type or "").lower() == "radio")
        if is_radio and (after_url != before_url or not new_fps):
            return None, None, []  # a radio probe records only the controls a choice reveals
        self._edge_n += 1
        eid = f"E{self._edge_n}"
        state.candidates["probed"] = state.candidates.get("probed", 0) + 1
        label = c.label()[:80]
        # A link that opens its page in a new window (target="_blank"): the window is closed by the guard, so the page
        # is reached by its address instead and explored like any other (Phase 8e: live5 friendpurr's only way into
        # the demo was such a link, and the crawl never saw the demo).
        window_to = None
        if after_url == before_url and event and event.startswith("window") and c.tag == "a" and c.href \
                and self._in_scope(c.href) and urlsplit(c.href).path != urlsplit(before_url).path:
            window_to = normalize_url(c.href)
        elif after_url == before_url and event and event.startswith("window:") and how == "click":
            # Phase 9b (live10 tpgarcdemo: a header icon opened /shop in a new window): any element that opens a page
            # of the site in a new window leads to that page; its goal is the page, reached by whatever route.
            for ev_s in ex.guard_log.events[n_events:]:  # type: ignore[attr-defined]
                kind, _, rest = ev_s.partition(":")
                u = rest.strip()
                if kind == "window" and u.startswith(("http:", "https:")) and self._in_scope(u) \
                        and urlsplit(u).path != urlsplit(before_url).path:
                    window_to = normalize_url(u)
                    break
        if reloaded and not window_to:
            # The page was loaded again at the same address (a link to the page itself, live UIC's submenu): a
            # navigation to where the person already is, not something it revealed. Nothing to test.
            self._skip(state, c, "loads the page it is on again (a link to the current page): no function to test")
            return None, None, []
        if after_url != before_url or window_to:
            target = window_to or after_url
            if not self._in_scope(target):
                return None, None, []
            edge = Edge(id=eid, source=state.id, target_url=target, kind="navigate", how=how, control_fp=c.fp,  # type: ignore[arg-type]
                        label=label, role=role)
            if window_to:
                edge.effect_event = event
            new_recipe = None
            c.verified_effect = "opens the page in a new window" if window_to else "navigates"
        elif new_fps or after.get("dialogs", 0) > before.get("dialogs", 0):
            edge = Edge(id=eid, source=state.id, kind="reveal", how=how, control_fp=c.fp, label=label, role=role,  # type: ignore[arg-type]
                        shown_fps=list(new_fps[:60]))
            new_recipe = recipe.then(how, c.fp, role, new_fps) if len(recipe.steps) < self.limits.max_reveal_depth else None
            if new_recipe is None:
                self._skip(state, c, f"reveal depth limit ({self.limits.max_reveal_depth})")
            c.verified_effect = "opens " + ("a dialog" if after.get("dialogs", 0) > before.get("dialogs", 0) else
                                             f"{len(new_fps)} more control(s)") + (" on hover" if how == "hover" else "")
        elif _changed(before, after) if not churn else (
                effect_text or effect_gone or effect_checked or after.get("dialogs", 0) != before.get("dialogs", 0)
                or before.get("state_hash") != after.get("state_hash")):
            # On a page that changes by itself (Phase 9, a carousel), a changed text or structure count is not the
            # control's doing: words outside the changing region, a check box or a dialog are.
            plain = not (effect_checked or event or after.get("dialogs", 0) != before.get("dialogs", 0))
            if plain and how == "click" and not effect_text and held >= 3 \
                    and (c.role or "") not in _CONTROL_ROLES:
                # Phase 10 (dev wmata.com: a click on the page's main region, which holds the page's links and buttons,
                # was credited with hiding a header line): a region holding several controls is where a click lands,
                # not a control. A click there that only takes something away or changes a look (the page scrolled,
                # a popup closed on a click outside it) gives a keyboard user nothing to miss.
                self._skip(state, c, f"a region holding {held} controls, whose click only took something away or changed "
                                     "a look (a click outside, or the page scrolling): nothing of its own to test")
                return None, None, []
            if plain and how == "hover" and before.get("text_hash") == after.get("text_hash"):
                # Phase 9b (live10 tpgarcdemo: a gallery image that zooms under the pointer; dev ons-gov-uk: a menu link
                # whose hover sets aria-expanded with no submenu to show): a hover that shows no words and no controls
                # gives a person nothing to read or use; there is no function a keyboard user lacks.
                self._skip(state, c, "the hover shows no words or controls (only a look or a state attribute): nothing to test")
                return None, None, []
            # (A state the opener announces, aria-expanded going back to false on it, and a layer that goes away are part
            # of the closing; a dialog that opens is not.)
            openers = {st[1] for st in recipe.steps}
            if how == "click" and not event and after.get("dialogs", 0) <= before.get("dialogs", 0) \
                    and all(any(f == o or f.startswith(o + " > ") or o.startswith(f + " > ") for o in openers)
                            for f in (effect_checked or {})) \
                    and not effect_text and recipe.steps and c.fp != recipe.reveal_fp \
                    and not (c.text or "").strip() and (c.tag or "").lower() not in _NATIVE_TAGS \
                    and (c.role or "") in ("", "generic", "presentation", "none"):
                # Phase 9b (it14 tpgarcdemo: a click on a section's background layer while a menu was open closed the
                # menu): an element with no words and no control semantics of its own, whose click only takes away
                # what the opener showed, is the click-outside (or the backdrop) that closes an open menu anywhere. It
                # has no function of its own; closing what was opened is the opener's to test. Among what was opened,
                # only a backdrop (no name, a quarter of the window or more): a close button or icon there is judged.
                opened = set(recipe.expect)
                for e in self.graph.edges:
                    if e.target == state.id:
                        opened.update(getattr(e, "shown_fps", None) or [])
                base = {x.fp for x in self.snapshots[state.parent].controls} if state.parent in self.snapshots else set()
                gone = [f for f in vis_before if f not in set(vis_after)]
                inside = c.fp in opened or any(c.fp.startswith(f + " > ") for f in opened)
                if gone and any(f in opened for f in gone) and all(f in opened or f not in base for f in gone) \
                        and (not inside or (not (c.name or "").strip() and area_share >= 0.25)):
                    self._skip(state, c, "its click only closes what was opened over the page (a click outside it, "
                                         "on something with no words or controls of its own): nothing of its own to test")
                    return None, None, []
            if plain and self.limits.counterfactual:
                # Phase 9b (live10 tpgarcdemo: clicks on a section background and a header icon were credited with a
                # slideshow turning by itself): what the same page does with no action. A change it makes by itself,
                # or next to what it changes by itself, is not the control's doing.
                motion = await self._page_motion(state)
                if motion is not None:
                    own_looks = None
                    if look_diff and look_diff.get("changed") and not look_diff.get("more") and look_diff.get("ctl"):
                        own_looks = own_changes({row[0]: row[1] for row in look_diff["changed"]}, look_diff["ctl"],
                                                motion["looks"])
                    elif look_diff is not None and not look_diff.get("changed"):
                        own_looks = []
                    if not effect_is_own(how, effect_text, effect_gone,
                                         before.get("state_hash") != after.get("state_hash"), own_looks, motion):
                        self._skip(state, c, f"what changed after the {how} also changes with no action (the page's "
                                             "own motion), or is only a look: no effect of its own")
                        return None, None, []
                    if own_looks and look_diff:
                        # The keys are compared with every element the press changed (their changes, not any change).
                        self._own_looks[(state.id, c.fp)] = {row[0]: (row[1], row[2] if len(row) > 2 else None)
                                                             for row in look_diff["changed"]}
            edge = Edge(id=eid, source=state.id, kind="effect", how=how, control_fp=c.fp, label=label, role=role)  # type: ignore[arg-type]
            new_recipe = None
            c.verified_effect = "changes page content"
        elif event and how == "click":
            edge = Edge(id=eid, source=state.id, kind="effect", how=how, control_fp=c.fp, label=label, role=role)  # type: ignore[arg-type]
            new_recipe = None
            c.verified_effect = "opens a window" if event.startswith("window") else "shows a message dialog"
        else:
            return None, None, []
        state.candidates["verified"] = state.candidates.get("verified", 0) + 1
        if edge.kind == "reveal":
            edge.revealed_links = revealed_links
        if edge.kind != "navigate" and how == "click" and effect_text:
            edge.effect_text, edge.effect_more, edge.effect_base = effect_text, effect_more, effect_base
        elif edge.kind == "reveal" and how == "hover" and effect_text and not effect_more:
            # The lines a hover menu shows (Phase 8e): the outcome of "show the menu" when every item in it leads to
            # another page. All of them: the pointer crossing another menu on its way shows that menu's lines first.
            was = set(lines_before)
            edge.effect_text = effect_text
            edge.effect_lines = [ln for ln in dict.fromkeys(lines_after) if ln not in was and len(ln) >= 4
                                 and any(ch.isalpha() for ch in ln)][:30]
        elif edge.kind == "effect" and how == "hover":
            # Phase 9: what a hover shows, for goal reachability (the same words shown somewhere the keyboard reaches).
            was = set(lines_before)
            edge.effect_lines = [ln for ln in dict.fromkeys(lines_after) if ln not in was and len(ln) >= 4
                                 and any(ch.isalpha() for ch in ln)][:30]
        if edge.kind == "effect" and effect_box:
            edge.effect_box = effect_box
        if edge.kind != "navigate" and effect_checked:
            edge.effect_checked = effect_checked
        if edge.kind != "navigate" and how == "click" and effect_gone:
            edge.effect_gone = effect_gone
        if edge.kind != "navigate" and toggles:
            edge.toggles_back = True
        if edge.kind != "navigate" and how == "click" and event:
            edge.effect_event = event
        # Keyboard: reproduce the source state with the keyboard, Tab to the control, Enter/Space
        # (hover triggers: focus alone may already reveal the same controls).
        setup = await self._needs_pointer_setup(recipe)
        if setup:
            edge.kb_setup = "pointer"
        async with self._open(recipe, keyboard=True, pointer_setup=setup) as (page, ex, ok):
            if not ok:
                edge.keyboard_reachable, edge.keyboard_ok = False, False
                edge.kb_evidence = "inferred"  # no key reached the control: the verdict is not an observation of it
                edge.note = "source state could not be reproduced" + ("" if setup else " with the keyboard")
                return edge, new_recipe, new_fps
            # From here every keyboard verdict is observed: keys are pressed in this context and their outcome read.
            edge.kb_evidence = "activated"
            if self.limits.repertoire and not is_radio:
                # Phase 9: the elements a keyboard user could operate it through, read here (no extra page load).
                from accesspath.explore import kfg

                try:
                    self._handles[(state.id, c.fp)] = await page.evaluate(kfg.HANDLES_JS, c.fp) or []
                except Exception:
                    pass
            kb_vis0 = await self._visible(page) if new_fps else []  # before any key (shapes of new controls are new since)
            if is_radio:
                presses, chosen, note = await self._kb_choose_radio(page, ex, c.fp)
                if presses is None and "untested" in note:
                    edge.keyboard_reachable, edge.keyboard_ok, edge.note = None, None, note
                    edge.kb_evidence = None
                    return edge, new_recipe, new_fps
                edge.keyboard_reachable = presses is not None
                await asyncio.sleep(0.25)
                edge.keyboard_ok = chosen and _shown_in(new_fps, await self._visible(page), kb_vis0, strict=True)
                edge.note = note
                if chosen and not edge.keyboard_ok:
                    edge.note = note + ", but the same controls did not appear"
                return edge, new_recipe, new_fps
            presses = await self._tab_to(page, ex, c.fp)
            edge.keyboard_reachable = presses is not None
            if presses is None:
                edge.keyboard_ok = False
                edge.note = "control never received focus with Tab"
                idle = await self._idle_control(page, edge, kb_vis0, reached=False)
                return edge, new_recipe, [f for f in new_fps if f not in idle]
            if new_fps and (how == "hover" or edge.kind == "reveal"):
                # Focus alone may show them: a hover menu, or a menu shown by :focus-visible / :focus-within (Phase 8:
                # gutenberg.org's About menu opens on focus and ignores Enter and Space).
                await asyncio.sleep(0.25)
                if _shown_in(new_fps, await self._visible(page), kb_vis0, need_all=how == "hover", strict=True):
                    edge.keyboard_ok = True
                    edge.note = f"focus reveals the same controls ({presses} Tab press(es))"
                    self._focus_reveals.add(c.fp)  # replayed by focus alone (Enter or Space may close it)
                    return edge, new_recipe, new_fps
            before_url = normalize_url(page.url)
            before_sig = await self._signature(page)
            kb_lines_before = await self._lines(page) if edge.kind == "effect" and (edge.effect_text or edge.effect_gone) \
                else []
            kb_box_hidden = False
            if edge.kind == "effect" and edge.effect_box:
                from accesspath.explore.kfg import SHOWN_JS

                try:
                    kb_box_hidden = not await page.evaluate(SHOWN_JS, edge.effect_box)
                except Exception:
                    kb_box_hidden = False
            kb_events = len(ex.guard_log.events)  # type: ignore[attr-defined]
            ptr_looks = self._own_looks.get((state.id, c.fp)) if edge.kind == "effect" else None
            if ptr_looks:
                try:
                    await page.evaluate(LOOK_MARK)
                except Exception:
                    ptr_looks = None
            activated = await self._kb_activate(page, ex, role)
            if edge.kind == "navigate":
                edge.keyboard_ok = normalize_url(page.url) == edge.target_url
                if not edge.keyboard_ok and edge.effect_event:
                    await asyncio.sleep(0.3)
                    kb_event = event_condition(ex.guard_log.events[kb_events:])  # type: ignore[attr-defined]
                    edge.keyboard_ok = kb_event is not None and kb_event == edge.effect_event
                if not edge.keyboard_ok:
                    edge.note = "Enter/Space did not navigate to the same page"
            elif edge.kind == "reveal":
                edge.keyboard_ok = activated and (not new_fps or _shown_in(new_fps, await self._visible(page), kb_vis0,
                                                                          strict=True))
                if not edge.keyboard_ok and new_fps and await self._focus_fp(page) == c.fp:
                    # The revealed controls may come next in the Tab order and show as each gets focus.
                    await ex.execute(PressKey(key="Tab"))
                    await asyncio.sleep(0.2)
                    f = await self._focus_fp(page)
                    if f in new_fps and f in set(await self._visible(page)):
                        edge.keyboard_ok = True
                        self._focus_reveals.add(c.fp)
                        edge.note = f"the revealed controls take focus next and show as they get it ({presses + 1} Tab presses)"
                        return edge, new_recipe, new_fps
                if not edge.keyboard_ok:
                    edge.note = "Enter/Space did not reveal the same controls"
            else:
                after_sig = await self._signature(page)
                if edge.effect_event:
                    await asyncio.sleep(0.3)
                kb_event = event_condition(ex.guard_log.events[kb_events:])  # type: ignore[attr-defined]
                same_event = edge.effect_event is not None and kb_event is not None \
                    and kb_event.split(":")[0] == edge.effect_event.split(":")[0]
                if edge.effect_text:
                    # Phase 9: the same outcome, not any change (live: Enter on a list box chose its first option
                    # where the pointer had chosen another; the page changed, the outcome differed).
                    lines_now = await self._lines(page)
                    same = edge.effect_text in lines_now and (edge.effect_more or edge.effect_text not in kb_lines_before)
                    if not same and kb_box_hidden:
                        from accesspath.explore.kfg import SHOWN_JS

                        try:
                            same = bool(await page.evaluate(SHOWN_JS, edge.effect_box))
                        except Exception:
                            same = False
                    edge.keyboard_ok = activated and (same or same_event)
                    if not edge.keyboard_ok:
                        edge.note = ("Enter/Space produced no change" if not _changed(before_sig, after_sig)
                                     else "Enter/Space changed the page, but not as the pointer did")
                elif edge.effect_gone and edge.kind == "effect":
                    # What the pointer took away (a drawer closed) must go: not any change.
                    lines_now = await self._lines(page)
                    same = edge.effect_gone in kb_lines_before and edge.effect_gone not in lines_now
                    edge.keyboard_ok = activated and (same or same_event)
                    if not edge.keyboard_ok:
                        edge.note = ("Enter/Space produced no change" if not _changed(before_sig, after_sig)
                                     else "Enter/Space changed the page, but not as the pointer did")
                elif ptr_looks:
                    # Phase 9b: the same elements given the same look as the pointer gave them (not any change: a
                    # slideshow turning by itself).
                    try:
                        d = await page.evaluate(LOOK_DIFF, None) or {}
                    except Exception:
                        d = {}
                    edge.keyboard_ok = activated and (same_event or same_change(ptr_looks, d.get("changed") or []))
                    if not edge.keyboard_ok:
                        edge.note = "Enter/Space did not give the control's elements the look the pointer gave them"
                else:
                    edge.keyboard_ok = activated and (normalize_url(page.url) != before_url or _changed(before_sig, after_sig)
                                                      or same_event)
                    if not edge.keyboard_ok:
                        edge.note = "Enter/Space produced no change"
            if edge.keyboard_ok:
                edge.note = f"reached with {presses} Tab press(es)"
            else:
                idle = await self._idle_control(page, edge, kb_vis0, reached=True)
                new_fps = [f for f in new_fps if f not in idle]
        return edge, new_recipe, new_fps

    # ------------------------------------------------------------------ main loop

    def _page_state(self, sid: str) -> str:
        """The page-level state (no in-page steps) a revealed state belongs to."""
        st = self.graph.state(sid)
        while st is not None and st.reveal_fp is not None and st.parent:
            st = self.graph.state(st.parent)
        return st.id if st is not None else sid

    def _record_revealed(self, state: StateNode, how: str, trigger: SnapControl, child: StateNode | None, new_fps: list[str]) -> None:
        if child is None or child.id not in self.snapshots:
            return
        new = [c for c in self.snapshots[child.id].controls if c.fp in set(new_fps) or (not new_fps and c.in_dialog)]
        if new:
            self.revealed.setdefault(self._page_state(state.id), []).append((how, trigger.label()[:60], new))

    def perceivable(self, state_id: str) -> list[SnapControl]:
        """Controls a workflow starting on this page state can use: its own and those its triggers reveal."""
        own = list(self.snapshots[state_id].controls) if state_id in self.snapshots else []
        seen = {c.fp for c in own}
        for _how, _label, controls in self.revealed.get(state_id, []):
            for c in controls:
                if c.fp not in seen:
                    seen.add(c.fp)
                    own.append(c)
        return own

    def refresh_observations(self) -> None:
        self._finalize_observations()

    def _finalize_observations(self) -> None:
        """Rebuild observations with verified effects and the controls revealed by in-page triggers."""
        for st in self.graph.states:
            snap = self.snapshots.get(st.id)
            if snap is None:
                continue
            extra: list[str] = []
            # A control that is hidden on the page state and becomes visible after a trigger (for example inside a
            # closed <dialog>) is listed under that trigger, not as a hidden control of the page: the order matters
            # to a plan.
            revealed_fps = {c.fp for _h, _l, cs in self.revealed.get(st.id, []) for c in cs if c.visible}
            base = [c for c in snap.controls if c.visible or c.fp not in revealed_fps]
            if len(base) != len(snap.controls):
                snap = snap.model_copy(update={"controls": base})
            n = len(snap.controls)
            shown = {c.fp for c in snap.controls}
            # Sections that reveal form fields (a panel a radio or tab shows) come first: they hold tasks. A site-wide
            # menu's links come after them and are the first to be left out.
            sections = self.revealed.get(st.id, [])
            order = sorted(range(len(sections)), key=lambda i: (
                not any(c.visible and (c.tag in {"input", "select", "textarea"} or c.role in FIELD_ROLES)
                        for c in sections[i][2]), i))
            for how, label, controls in [sections[i] for i in order][:8]:
                fresh = [c for c in controls if c.fp not in shown][:12]
                if not fresh:
                    continue
                verb = "hovering" if how == "hover" else "activating"
                extra.append(f"REVEALED after {verb} \"{label}\":")
                for c in fresh:
                    n += 1
                    shown.add(c.fp)
                    extra.append(compact_observation(PageSnapshot(url=snap.url, controls=[c]), st.id, control_start=n,
                                                     controls_only=True))
            st.observation = compact_observation(snap, st.id, extra_lines=extra)

    async def run(self) -> AccessibilityGraph:
        # A crawl's state loads test no control: whatever control the caller's context tracks is not this crawl's.
        token = _TRACKED.set(())
        try:
            return await self._run()
        finally:
            _TRACKED.reset(token)

    async def _run(self) -> AccessibilityGraph:
        start = await self._add_state(Recipe(url=self.start_url), 0, None, None)
        refused = getattr(self, "_start_refused", "")
        if start is None and refused and self.on_blocked is not None:
            # A bot check stood in front of the site: a person may clear it (hand-off; never solved by the tool), and
            # the scan then continues in the browser identity they cleared.
            if await self.on_blocked(self.start_url, refused):
                self._start_refused = ""
                start = await self._add_state(Recipe(url=self.start_url), 0, None, None)
        if start is None:
            why = f" ({self._start_refused})" if getattr(self, "_start_refused", "") else ""
            self.graph.stats = {"error": "start URL could not be loaded" + why}
            return self.graph
        url_to_state = {start.url: start.id}
        frontier = [start]
        while frontier and not self._over_budget():
            # Breadth first; within a depth, pages with form fields first (they hold the tasks), then the rest.
            def _key(st: Any) -> tuple[int, int]:
                sn = self.snapshots.get(st.id)
                fields = bool(sn) and (sn.forms > 0 or any(c.tag in {"input", "select", "textarea"} for c in sn.controls))
                # A state's second pass (deferred copies) comes after every first pass.
                return (st.depth + (1000 if st.id in self._second else 0), 0 if fields else 1)
            state = min(frontier, key=_key)
            frontier.remove(state)
            snap = self.snapshots[state.id]
            parent_fps = None
            if state.reveal_fp is not None and state.parent:
                parent_fps = {c.fp for c in self.snapshots[state.parent].controls}
            if state.id in self._second:
                cands = self._deferred.pop(state.id, [])
                for _how, c in cands:
                    self._unskip(state, c)
            else:
                cands = self._probe_candidates(state, snap, parent_fps)
                if self._deferred.get(state.id):
                    self._second.add(state.id)
                    frontier.append(state)
            # Each probe has its own hard deadline: one stuck page call costs one probe, not the crawl.
            results = await asyncio.gather(*(self._slotted(state, how, c) for how, c in cands), return_exceptions=True)
            # Siblings inferred from probed members are probed after all when a probed member turned out to be a
            # control only the pointer can use that shows something: then each member is a goal of its own (live6:
            # seven "?" hint icons, each opening a different hint, of which five were inferred and never tasked).
            # Alike siblings (stars, calendar days) that work by keyboard stay inferred.
            follow: list[tuple[str, SnapControl]] = []
            for (how, c), res in zip(cands, results):
                key = self._set_of.get((state.id, c.fp))
                if key is None or isinstance(res, BaseException) or res[0] is None:
                    continue
                e = res[0]
                if e.keyboard_ok is False and e.kind in ("reveal", "effect") and (e.effect_text or e.kind == "reveal"):
                    for sib in self._inferred.get(state.id, {}).pop(key, []):
                        if len(follow) < self.limits.set_followups:
                            follow.append(("click", sib))
                            self._unskip(state, sib)
            if follow:
                more = await asyncio.gather(*(self._slotted(state, how, c) for how, c in follow), return_exceptions=True)
                cands, results = list(cands) + follow, list(results) + list(more)
            for (how, c), res in zip(cands, results):
                if isinstance(res, Stalled):
                    self._skip(state, c, f"probe stopped: a page call did not return in {PROBE_DEADLINE_S:.0f} s")
                    continue
                if isinstance(res, BaseException) or res[0] is None:
                    continue
                edge, new_recipe, new_fps = res
                if edge.kind == "navigate":
                    tid = url_to_state.get(edge.target_url or "")
                    original = language_variant_of(edge.target_url or "", url_to_state) if tid is None else None
                    if original is not None:
                        self._variants[original] = self._variants.get(original, 0) + 1
                    if original is not None and self._variants[original] > LANGUAGE_VARIANTS:
                        # The same page in another language (a language menu's entries, wmata.com: thirteen): the link was
                        # probed (pointer and keyboard, recorded on the edge); the copy is not crawled again.
                        first = self.graph.state(url_to_state[original])
                        edge.note = (edge.note + "; " if edge.note else "") + \
                            f"the same page as '{first.title if first else original}' in another language (not explored again)"
                        self._skip(state, c, "the same page in another language (its link was checked; the page was not "
                                   "explored again)", label=edge.target_url)
                    elif tid is None and state.depth + 1 <= self.limits.max_depth and len(self.graph.states) < self.limits.max_states:
                        node = await self._add_state(Recipe(url=edge.target_url or ""), state.depth + 1, state.id, None)
                        if node is not None:
                            url_to_state[node.url] = node.id
                            frontier.append(node)
                            tid = node.id
                    if tid is None and (original is None or self._variants[original] <= LANGUAGE_VARIANTS):
                        self.graph.truncated = True
                        self._skip(state, c, "state budget or depth limit reached", label=edge.target_url)
                    edge.target = tid
                elif edge.kind == "reveal" and new_recipe is not None:
                    key = (how, edge.label, frozenset(new_fps))
                    menu = self._menus.get(key) if new_fps else None
                    if menu is not None and menu[1] and menu[0] != self._page_state(state.id):
                        # The same site-wide menu (same trigger, same links) already explored on another page: record
                        # the edge and its keyboard result, but do not spend the state budget exploring it again.
                        first = self.graph.state(menu[0])
                        edge.note = (edge.note + "; " if edge.note else "") + \
                            f"same site-wide menu as on '{first.title if first else menu[0]}' (not explored again)"
                        if menu[2] is not None:
                            self._record_revealed(state, how, c, menu[2], new_fps)
                    elif len(self.graph.states) < self.limits.max_states or (
                            edge.role == "radio" and self._radio_states < self.limits.radios_per_state):
                        # A panel a radio choice shows belongs to this page's tasks: it is recorded even when other
                        # pages have used the state budget (bounded separately).
                        if len(self.graph.states) >= self.limits.max_states:
                            self._radio_states += 1
                        known = {s.id for s in self.graph.states}
                        node = await self._add_state(new_recipe, state.depth, state.id, edge.label, how)
                        if node is not None:
                            edge.target = node.id
                            self._record_revealed(state, how, c, node, new_fps)
                            if new_fps and key not in self._menus:
                                revealed = [x for x in self.snapshots[node.id].controls if x.fp in set(new_fps)]
                                links_only = bool(revealed) and all(x.tag == "a" or x.role == "link" for x in revealed)
                                self._menus[key] = (self._page_state(state.id), links_only, node)
                            if node.id not in known:
                                frontier.append(node)
                    else:
                        self.graph.truncated = True
                        self._skip(state, c, "state budget reached")
                self.graph.edges.append(edge)
                await self._emit("crawl_edge", edge.model_dump())
            if self._over_budget():
                self.graph.truncated = True
                for s in frontier:
                    if s.id in self._second:
                        continue  # its deferred copies are already recorded as untested
                    self._skip(s, None, "time budget reached before this state was probed", label=s.title)
        self._finalize_observations()
        self.graph.finalize()
        self.graph.stats["crawl_s"] = round(time.monotonic() - self._t0, 2)
        if self.interruptions:
            self.graph.stats["interruptions"] = self.interruptions
        return self.graph
