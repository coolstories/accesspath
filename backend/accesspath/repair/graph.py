"""Repairs of the keyboard flow graph's confirmed findings, verified by the probe that found them.

A keyboard-graph finding is one control in one page state: the pointer shows something (or goes somewhere) and the
keyboard cannot. It is not a replayable task, so the task repair loop (repair/sandbox.py) cannot verify a repair of it.
Here the repair is verified by the SAME check that confirmed the barrier (Crawler._probe_once, the kfg probe):

1. a repair from the catalog (reviewed transforms only; selectors and parameters are data), chosen from the evidence,
   is applied as a runtime overlay in fresh isolated contexts (the site is never modified). The overlay is scoped to
   the finding's page (origin and path): every other page stays as the site serves it;
2. the probe runs again with the overlay: the pointer action first, then Tab to the control and Enter/Space (or focus
   alone, for what a hover shows);
3. verified only if ALL hold: the pointer still produces the outcome it produced when the barrier was found (the same
   kind of outcome; for a reveal, the same controls shown: all of them for a hover, at least half for a click; for a
   navigation, the same page); Tab reaches the control; the keyboard then produces that outcome; and every tab stop
   the overlay adds has a role and a name, none inside another (no dead or nameless stops: STOPS_JS);
4. and the regression sweep passes: every passing task that visits the page, run again with the overlay (as task
   repairs are swept: sandbox.regression_sweep). A task that never visits the page cannot be affected by an overlay
   scoped to it.

Candidates (at most MAX_RUNS, deterministic, no model):
- content shown under the pointer (a hover finding, a click finding whose control shows the same under a hover, or a
  control with hover evidence): open_on_focus on the control;
- a click-only control: make_button (make_link for an anchor without an address that leads to another page);
- both together, when the first two did not verify on their own.
Several confirmed findings on controls of one template in one state (the icons of one list, the items of one menu) are
repaired by one overlay on all of them (the template's selector); each finding is still verified by its own probe, and
the sweep of that one overlay is shared.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from accesspath.repair.transforms import CATALOG, RepairSpecError, overlay_script, page_scope, validate_spec

if TYPE_CHECKING:  # pragma: no cover
    from accesspath.explore.discover import DiscoveredWorkflow
    from accesspath.explore.pipeline import ExplorationPipeline

MAX_RUNS = 3
SWEEP_LIMIT = 6

METHOD = ("runtime overlay (page-scoped) in fresh isolated contexts, verified by re-running the keyboard flow graph probe "
          "that found the barrier: pointer first, then Tab and Enter/Space (site not modified)")


def _anchor(r: dict[str, Any]) -> str:
    return r["workflow"]["steps"][0]["anchor"]


def template_selector(r: dict[str, Any], results: list[dict[str, Any]]) -> str | None:
    """The selector of every control of this finding's template in its state, when another confirmed finding of the
    same state is a control of that template (its path differs only in the last step's position): else None."""
    from accesspath.repair.sandbox import generalise

    a = _anchor(r)
    g = generalise(a)
    if g == a:
        return None
    twins = [o for o in results if o is not r and o.get("confirmed") and "kfg" in o
             and o["workflow"].get("state") == r["workflow"].get("state") and _anchor(o) != a and generalise(_anchor(o)) == g]
    return g if twins else None


def _spec(transform: str, selector: str) -> dict[str, Any] | None:
    try:
        return validate_spec({"transform": transform, "selector": selector, "params": {}})
    except RepairSpecError:
        return None


async def hover_container(crawler: Any, state: Any, fp: str) -> str | None:
    """The element whose hover shows the content (sandbox.HOVER_JS, read in the finding's state): the rule head of a
    CSS :hover rule that shows something (every element of that rule: the icons of one list), else the nearest element
    around the control that holds hidden links or buttons (a menu a script opens). None when neither is found."""
    from accesspath.repair.sandbox import HOVER_JS

    memo = crawler.__dict__.setdefault("_hover_container_memo", {})
    key = (state.id, fp)
    if key in memo:
        return memo[key]
    got = None
    try:
        async with crawler._open(crawler.recipes[state.id], keyboard=False) as (page, _ex, ok):
            if ok:
                res = await page.evaluate(HOVER_JS, [fp, []])
                got = (res or {}).get("container") or None
    except Exception:  # noqa: BLE001 - no container: the control itself is used
        got = None
    memo[key] = got
    return got


def hoverish(r: dict[str, Any], edge: Any, control: Any, graph: Any) -> bool:
    """Whether what the control shows is shown under the pointer: a hover finding (or one merged with a hover), the same
    control's hover showing the same controls as its click (the pointer rests on it when it clicks), or hover evidence."""
    from accesspath.explore.crawler import _fp_shape

    kv = r.get("kfg") or {}
    hows = {kv.get("how") or getattr(edge, "how", "click")} | {m.get("how") for m in kv.get("same_outcome") or []}
    shown = frozenset(_fp_shape(f) for f in (getattr(edge, "shown_fps", None) or []))
    hover_same = bool(shown) and any(
        x.how == "hover" and x.source == edge.source and x.control_fp == edge.control_fp
        and frozenset(_fp_shape(f) for f in (x.shown_fps or [])) == shown for x in getattr(graph, "edges", []) or [])
    ev = getattr(control, "evidence", None) or {}
    return "hover" in hows or hover_same or kv.get("class") == "hover" or bool(ev.get("hover")) \
        or getattr(control, "candidate_kind", None) == "hover"


def candidates(r: dict[str, Any], results: list[dict[str, Any]], edge: Any, control: Any, graph: Any,
               container: str | None = None) -> list[dict[str, Any]]:
    """Repairs that follow from the finding's evidence, most likely first. `container`: where the hover is handled
    (hover_container), when known."""
    kv = r.get("kfg") or {}
    how = kv.get("how") or getattr(edge, "how", "click")
    sel = template_selector(r, results) or _anchor(r)
    tag = (getattr(control, "tag", "") or "").lower()
    focus = _spec("open_on_focus", container or sel)
    press = _spec("make_link" if kv.get("kind") == "navigate" and tag == "a" else "make_button", sel)
    hover_c = {"origin": "candidate:graph-hover", "specs": [focus],
               "rationale": "what the control shows under the pointer is shown when keyboard focus reaches it (its :hover "
                            "rules mirrored for focus); the control takes focus",
               "source_patch": "Make the trigger focusable (a <button>, or tabindex=0) and show what it shows on hover also "
                               "on :focus-within / focus (and hide it on blur)."} if focus else None
    press_c = {"origin": "candidate:graph-press", "specs": [press],
               "rationale": "a pointer-only control becomes a keyboard control: it takes focus and Enter/Space run its "
                            "click", "source_patch": "Use a <button type=\"button\"> (or a link with href when it leads to "
                                                     "another page) instead of a clickable element without keyboard support."} \
        if press else None
    if not hoverish(r, edge, control, graph):
        out = [press_c]
    elif how == "hover":
        out = [hover_c]  # what a hover shows is not made by a press: Enter would run a click the pointer never made
    else:
        out = [hover_c, press_c]
        if focus and press:
            out.append({"origin": "candidate:graph-both", "specs": [focus, press],
                        "rationale": "focus shows what the pointer shows, and Enter/Space run the control's click",
                        "source_patch": hover_c["source_patch"] + " " + press_c["source_patch"]})
    return [c for c in out if c][:MAX_RUNS]


def same_pointer_outcome(orig: Any, new: Any, how: str) -> tuple[bool, str]:
    """Whether the pointer, with the overlay in place, still produces what it produced when the barrier was found."""
    from accesspath.explore.crawler import _shown_in

    if new is None:
        return False, "the pointer outcome did not repeat with the overlay in place"
    in_place = {"reveal", "effect"}
    if new.kind != orig.kind and not {new.kind, orig.kind} <= in_place:
        return False, f"with the overlay the pointer {new.kind}s instead ({orig.kind} before)"
    if orig.kind == "navigate":
        ok = (new.target_url or "") == (orig.target_url or "")
        return ok, "the pointer reaches the same page" if ok else f"the pointer now goes to {new.target_url}"
    want = list(getattr(orig, "shown_fps", None) or [])
    if orig.kind == "reveal" and want:
        got = list(getattr(new, "shown_fps", None) or [])
        ok = _shown_in(want, got, [], need_all=how == "hover", strict=True)
        return ok, ("the pointer shows the same controls" if ok else
                    f"the pointer no longer shows the same controls ({len(got)} shown, {len(want)} before)")
    if getattr(orig, "effect_text", None):
        lines = [new.effect_text or ""] + list(new.effect_lines or [])
        ok = orig.effect_text in lines
        return ok, "the pointer shows the same words" if ok else "the pointer no longer shows the same words"
    if getattr(orig, "effect_lines", None):
        need = set(orig.effect_lines)
        ok = 2 * len(need & set(new.effect_lines or [])) >= len(need)
        return ok, "the pointer shows the same words" if ok else "the pointer no longer shows the same words"
    if getattr(orig, "effect_event", None):
        ok = (new.effect_event or "").split(":")[0] == orig.effect_event.split(":")[0]
        return ok, "the pointer has the same effect" if ok else "the pointer no longer has the same effect"
    return True, "the pointer has an outcome of the same kind"


# The tab stops the overlay itself made (open_on_focus's trigger, a repaired element that is now tabbable), visible on
# the page with the overlay applied: each must have a role and a name (WCAG 4.1.2), and none may sit inside another
# (two stops for one control, the second a dead one). Read in the page's own world (the overlay's expando marks).
STOPS_JS = """() => {
  const vis = (n) => { const r = n.getBoundingClientRect(); const s = getComputedStyle(n);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  const path = (n) => { const p = []; for (let x = n; x && x.nodeType === 1 && x !== document.documentElement; x = x.parentElement) {
    let k = 1; for (let y = x.previousElementSibling; y; y = y.previousElementSibling) if (y.tagName === x.tagName) k++;
    p.unshift(x.tagName.toLowerCase() + ':nth-of-type(' + k + ')'); } return p.join(' > '); };
  const roles = {A: 'link', BUTTON: 'button', INPUT: 'input', SELECT: 'combobox', TEXTAREA: 'textbox'};
  const mine = Array.from(document.querySelectorAll('*')).filter((n) =>
    (n.__apAddedTab || (n.__apRepaired && n.__apRepaired.size)) && n.tabIndex >= 0 && !n.disabled && vis(n));
  return mine.map((n) => {
    const name = (n.getAttribute('aria-label') || '').trim() || (n.getAttribute('aria-labelledby') ? 'labelledby' : '')
      || (n.innerText || '').trim() || (n.getAttribute('title') || '').trim()
      || Array.from(n.querySelectorAll('img[alt]')).map((i) => i.alt.trim()).join(' ').trim()
      || ((n.labels && n.labels.length) ? 'label' : '');
    return {path: path(n), name: name.slice(0, 60), role: n.getAttribute('role') || roles[n.tagName] || '',
            inside: mine.some((o) => o !== n && o.contains(n))};
  });
}"""


async def added_stops(crawler: Any, state: Any) -> dict[str, Any]:
    """The tab stops the overlay (already set in SCAN_INIT_SCRIPTS) added on the state's page: ok when each has a role
    and a name and none is nested in another."""
    try:
        async with crawler._open(crawler.recipes[state.id], keyboard=False) as (page, _ex, ok):
            if not ok:
                return {"ok": False, "note": "the state did not open to check the tab stops the overlay adds"}
            await page.wait_for_timeout(4200)  # the overlay's later passes (up to 4 s: naming once the page settles)
            stops = await page.evaluate(STOPS_JS)
    except Exception as exc:  # noqa: BLE001 - not checked: not verified
        return {"ok": False, "note": f"the tab-stop check did not finish: {exc.__class__.__name__}"}
    bad = [x for x in stops if not x["name"] or not x["role"] or x["inside"]]
    note = (f"{len(stops)} tab stop(s) added, each named, none nested" if not bad else
            "; ".join(("a stop inside another" if x["inside"] else "a stop without a " + ("name" if not x["name"] else "role"))
                      + f" ({x['path'][-60:]})" for x in bad[:4]))
    return {"ok": not bad, "added": len(stops), "problems": len(bad), "note": note}


async def probe_with_overlay(crawler: Any, state: Any, how: str, control: Any, orig: Any, overlay: str) -> dict[str, Any]:
    """The finding's kfg probe (Crawler._probe_once: pointer, then Tab + Enter/Space or focus), in fresh contexts with
    the overlay injected. The crawl's own records are left as they were (the probe's edge is not added to the graph)."""
    from accesspath.browser.session import SCAN_INIT_SCRIPTS
    from accesspath.deadline import bounded
    from accesspath.explore.crawler import PROBE_DEADLINE_S

    saved = (control.verified_effect, set(crawler._focus_reveals), dict(state.candidates),
             crawler._own_looks.get((state.id, control.fp)), set(crawler.shown_anyway.get(state.id) or ()))
    token = SCAN_INIT_SCRIPTS.set((overlay,))
    try:
        with crawler.isolated(slow=1.0):
            new, _recipe, _fps = await bounded(crawler._probe_once(state, how, control), PROBE_DEADLINE_S)
            stops = await added_stops(crawler, state) if new is not None and new.keyboard_ok is True else None
    except Exception as exc:  # noqa: BLE001 - a probe that did not finish verifies nothing
        return {"passed": False, "note": f"the probe did not finish: {exc.__class__.__name__}"}
    finally:
        SCAN_INIT_SCRIPTS.reset(token)
        control.verified_effect, crawler._focus_reveals, state.candidates = saved[0], saved[1], saved[2]
        crawler.shown_anyway[state.id] = saved[4]
        if saved[3] is None:
            crawler._own_looks.pop((state.id, control.fp), None)
        else:
            crawler._own_looks[(state.id, control.fp)] = saved[3]
    pointer_ok, pointer_note = same_pointer_outcome(orig, new, how)
    out: dict[str, Any] = {"pointer_same": pointer_ok, "pointer": pointer_note}
    if new is not None:
        out.update({"kind": new.kind, "keyboard_reachable": new.keyboard_reachable, "keyboard_ok": new.keyboard_ok,
                    "note": new.note, "shown": len(new.shown_fps or [])})
    if stops is not None:
        out["tab_stops"] = stops
    out["passed"] = bool(pointer_ok and new is not None and new.keyboard_reachable is True and new.keyboard_ok is True
                         and stops is not None and stops["ok"])
    return out


def _visits(o: dict[str, Any], scope: str) -> bool:
    """Whether a passing task's recorded runs visited the page (by origin and path). Unknown runs: assumed to."""
    reps = [x for x in (o.get("_report"), o.get("_repeat")) if x is not None]
    if not reps:
        return True
    urls = [o["workflow"].get("start_url") or ""]
    for rep in reps:
        for tr in (getattr(rep, "standard", None), getattr(rep, "keyboard", None)):
            if tr is None:
                continue
            urls += [tr.start_url or "", tr.final_url or ""] + [a.url_after for a in tr.actions if a.url_after]
    return any(page_scope(u) == scope for u in urls if u)


async def repair_graph_finding(pipe: "ExplorationPipeline", r: dict[str, Any], results: list[dict[str, Any]],
                               workflows: dict[str, "DiscoveredWorkflow"]) -> dict[str, Any]:
    from accesspath.repair.sandbox import regression_sweep, sweep_clean

    record: dict[str, Any] = {"attempts": [], "verified": False, "method": METHOD, "check": "keyboard flow graph probe"}
    crawler = getattr(pipe, "crawler", None)
    kv = r.get("kfg") or {}
    if crawler is None:
        record["skipped"] = "no crawl to probe the control in"
        return record
    edges = {e.id: e for e in crawler.graph.edges}
    edge = edges.get(kv.get("edge") or "")
    state = next((s for s in crawler.graph.states if s.id == r["workflow"].get("state")), None)
    snap = crawler.snapshots.get(r["workflow"].get("state"))
    control = next((c for c in (snap.controls if snap else []) if c.fp == _anchor(r)), None)
    if edge is None or state is None or control is None:
        record["skipped"] = "the control's state or probe record is no longer available"
        return record
    how = kv.get("how") or edge.how
    scope = page_scope(state.url)
    record["page_scope"] = scope
    passing = [o for o in results if o is not r and o.get("verdict") == "no_barrier" and o["workflow"]["id"] in workflows
               and _visits(o, scope)][:SWEEP_LIMIT]
    container = await hover_container(crawler, state, control.fp) if hoverish(r, edge, control, crawler.graph) else None
    record["hover_container"] = container
    for cand in candidates(r, results, edge, control, crawler.graph, container):
        if pipe.cancel.cancelled:
            break
        specs = cand["specs"]
        n = len(record["attempts"]) + 1
        entry: dict[str, Any] = {"attempt": n, "origin": cand["origin"], "rationale": cand["rationale"],
                                 "source_patch": cand["source_patch"], "spec": specs[0], "specs": specs}
        try:
            overlay = overlay_script(specs, page=scope)
        except RepairSpecError as exc:
            entry["error"] = f"overlay refused: {exc}"
            record["attempts"].append(entry)
            continue
        probe = await probe_with_overlay(crawler, state, how, control, edge, overlay)
        entry["probe"] = probe
        sweep: list[dict[str, Any]] = []
        if probe["passed"]:
            sweep = await regression_sweep(pipe, overlay, passing, workflows, f"kfg-{edge.id}-{n}")
        entry["regression_sweep"] = sweep
        entry["verified"] = bool(probe["passed"]) and sweep_clean(sweep, entry) and not pipe.cancel.cancelled
        record["attempts"].append(entry)
        if entry["verified"]:
            record.update({"verified": True, "spec": specs[0], "specs": specs, "origin": cand["origin"],
                           "transform_description": " + ".join(CATALOG[x["transform"]]["description"] for x in specs),
                           "source_patch": cand["source_patch"], "overlay_js_bytes": len(overlay)})
            break
    return record
