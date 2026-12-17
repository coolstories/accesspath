"""The journey map: what a keyboard user can and cannot do on the site, page by page and task by task.

Deterministic, no AI. Built from evidence only:

* a page is reachable when the crawl's keyboard probe reached it, or when a navigation task to it passed for both
  agents;
* a node is BLOCKED only when a differential barrier on it was CONFIRMED (reproduced on a repeat run, with the
  analyzer's kind-specific corroboration). A crawl observation alone is never a finding: a page the crawl could not
  reach with the keyboard becomes a navigation task (`navigation_tasks`) and is confirmed or cleared by the same
  differential, repeat, investigation and repair loop as any other task;
* BLOCKED UPSTREAM: the node is only reachable through a blocked page;
* BROKEN: the task was not completed with the mouse either (neither the deterministic standard agent nor the AI
  rehearsal finished it). It is not an accessibility finding;
* UNKNOWN: not established either way.
"""

from __future__ import annotations

import re
from typing import Any

from accesspath.explore.discover import DiscoveredWorkflow
from accesspath.explore.graph import AccessibilityGraph, Edge, StateNode
from accesspath.models import TaskStep

MAX_NAVIGATION_TASKS = 6
STATUS_ORDER = {"blocked": 0, "blocked_upstream": 1, "broken": 2, "unknown": 3, "works": 4}
STATUS_TEXT = {
    "works": "works with the keyboard",
    "blocked": "keyboard users cannot do this (confirmed)",
    "blocked_upstream": "keyboard users cannot get here",
    "broken": "not completed with the mouse either",
    "unknown": "not established",
}


def _page_of(graph: AccessibilityGraph, sid: str) -> StateNode | None:
    st = graph.state(sid)
    while st is not None and st.reveal_fp is not None and st.parent:
        st = graph.state(st.parent)
    return st


def _reaches(adj: dict[str, set[str]], a: str, b: str) -> bool:
    seen, stack = {a}, [a]
    while stack:
        cur = stack.pop()
        if cur == b:
            return True
        for nxt in adj.get(cur, ()):
            if nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)
    return False


def page_name(st: StateNode) -> str:
    for h in st.headings:
        h = re.sub(r"^h[1-6]\s+", "", " ".join(h.split()))
        if h:
            return h[:60]
    title = re.sub(r"\s*\(synthetic test site\)\s*", "", st.title or "").strip()
    title = re.split(r"\s+[|–—·-]\s+", title)[0] if title else ""
    return (title or st.path or st.url)[:60]


def _in_page_route(graph: AccessibilityGraph, path: list[Edge]) -> tuple[StateNode, list[Edge]] | None:
    """The page-level state a route's final hop starts from, and the in-page edges from it (reveals, then the link)."""
    tail: list[Edge] = []
    for e in reversed(path):
        tail.insert(0, e)
        src = graph.state(e.source)
        if src is not None and src.reveal_fp is None:
            return src, tail
    return None


def navigation_tasks(graph: AccessibilityGraph, id_prefix: str, limit: int = MAX_NAVIGATION_TASKS) -> list[DiscoveredWorkflow]:
    """Pages the crawl reached with the pointer but not with the keyboard, at the frontier (the page the last hop starts
    from IS keyboard-reachable), as tasks: reproduce the in-page route (hover/open the trigger, activate the link) and
    check that the final URL is the page. Further pages behind them are inferred (blocked upstream), not tested."""
    ptr = graph.reachable(keyboard=False)
    out: list[DiscoveredWorkflow] = []
    seen: set[str] = set()
    for st in graph.states:
        if len(out) >= limit:
            break
        if st.reveal_fp is not None or st.keyboard_reached is not False or st.id not in ptr or st.path in seen:
            continue
        route = _in_page_route(graph, ptr[st.id])
        if route is None:
            continue
        origin, edges = route
        if origin.keyboard_reached is not True or edges[-1].kind != "navigate" or not all(e.label for e in edges):
            continue
        steps = [TaskStep(action="hover" if e.how == "hover" else "activate", target=e.label[:200]) for e in edges[:-1]]
        steps.append(TaskStep(action="activate", target=edges[-1].label[:200]))
        seen.add(st.path)
        name = page_name(st)
        # A link that opens its page in a new window: the window (at that page) is the outcome, not the main page's address.
        win = edges[-1].effect_event if (edges[-1].effect_event or "").startswith("window") else None
        out.append(DiscoveredWorkflow(
            id=f"{id_prefix}-nav-{st.id.lower()}"[:80], name=f"Reach '{name}'"[:120],
            goal=f"Open the '{name}' page from '{page_name(origin)}'"[:300], state=origin.id, start_url=origin.url,
            steps=steps, kind="navigation", completion_path=None if win else st.path, completion_event=win,
            notes=["built from the crawl route; the crawl's keyboard probe did not reach this page"]))
    return out


MAX_CONTROL_TASKS = 16


def control_tasks(graph: AccessibilityGraph, id_prefix: str, existing: list[DiscoveredWorkflow],
                  visual_labels: dict[str, str] | None = None, limit: int = MAX_CONTROL_TASKS) -> list[DiscoveredWorkflow]:
    """In-page controls the crawl clicked and saw show something (a line of text that was not there: a panel, a
    slide, an added row), whose keyboard check then failed, as tasks: activate the control; success = that line is
    shown. No AI. Each is tested like any task (both agents, a repeat, and an AI keyboard user who may reach the same
    line any other way, which clears it), so a control whose function the keyboard reaches another way is not a
    barrier. Controls a discovered task already uses are left to that task (Phase 8: whether the broken control was
    tested no longer depends on the AI proposing a task around it)."""
    used_fps = {st.anchor for w in existing for st in w.steps if st.anchor}
    used = {" ".join((st.target or "").lower().split()) for w in existing for st in w.steps if not st.anchor}
    labels = visual_labels or {}

    def _key(e: Any) -> str:
        return " ".join((e.label or labels.get(e.control_fp) or "").lower().split())

    def _line(t: str) -> str:
        return " ".join(re.sub(r"\d+", "#", t or "").lower().split())

    # Per page: which controls carry each name, and which show each result line (any click edge, kept or not).
    named: dict[tuple[str, str], list[str]] = {}
    showing: dict[tuple[str, str], set[str]] = {}
    for e in graph.edges:
        if e.kind == "navigate" or e.how != "click":
            continue
        k = _key(e)
        if k and e.control_fp not in named.setdefault((e.source, k), []):
            named[(e.source, k)].append(e.control_fp)
        if e.effect_text:
            showing.setdefault((e.source, _line(e.effect_text)), set()).add(e.control_fp)
        if e.effect_event:
            showing.setdefault((e.source, "event:" + e.effect_event.split(":")[0]), set()).add(e.control_fp)
    out: list[DiscoveredWorkflow] = []
    closes: list[DiscoveredWorkflow] = []
    closing: set[tuple[str, str]] = set()
    seen: set[tuple[str, str]] = set()
    ptr = graph.reachable(keyboard=False)
    # Controls that reveal other controls (a panel, a row of fields) first, then those that change the text, then those
    # inside an opened panel.
    def _inside(x: Any) -> bool:
        s0 = graph.state(x.source)
        return s0 is not None and s0.reveal_fp is not None

    for e in sorted(graph.edges, key=lambda x: (_inside(x), x.kind != "reveal")):
        if len(out) >= limit:
            break
        if e.kind == "navigate" or e.how != "click" or e.keyboard_ok is not False or e.role == "radio" \
                or not (e.effect_text or e.effect_event or e.effect_gone):
            continue
        st = graph.state(e.source)
        if st is None:
            continue
        # A control inside an opened panel (a lightbox's close button, a section's heading used again to collapse it):
        # the task first opens the panel the way the pointer did, then uses the control (Phase 8e).
        lead: list[TaskStep] = []
        if st.reveal_fp is not None:
            route = _in_page_route(graph, ptr.get(st.id) or [])
            if route is None or not route[1] or not all(x.label for x in route[1]):
                continue
            st = route[0]
            lead = [TaskStep(action="hover" if x.how == "hover" else "activate", target=x.label[:200], anchor=x.control_fp[:400])
                    for x in route[1]]
        label = (e.label or labels.get(e.control_fp) or "").strip()
        key = " ".join(label.lower().split())
        same_name = named.get((st.id, key), [e.control_fp])
        # A task naming the control without pinning it tested the first control of that name only; one that pinned
        # it tested that control. Controls sharing a name are different controls (Phase 8c: two "Deque" images, one
        # focusable and one not, were folded into one task).
        if not label or (st.id, e.control_fp) in seen:
            continue
        taken = e.control_fp in used_fps or (key in used and same_name[:1] == [e.control_fp])
        if taken and not (e.toggles_back and e.effect_text):
            continue
        seen.add((st.id, e.control_fp))
        nth = same_name.index(e.control_fp) + 1 if e.control_fp in same_name else 1
        which = f" (#{nth} of {len(same_name)} so named)" if len(same_name) > 1 else ""
        event = None if e.effect_text else e.effect_event
        gone = e.effect_gone if not (e.effect_text or event) else None
        what = (e.effect_text or ("a new window" if (event or "").startswith("window") else "a message dialog"))[:120]
        shown_by = showing.get((st.id, "event:" + event.split(":")[0]) if event else (st.id, _line(e.effect_text or "")), set())
        shared = len(shown_by - {e.control_fp}) > 0 and not gone
        goal = (f"On this page, use '{label[:60]}'{which} so that '{gone[:80]}' is no longer shown" if gone else
                f"On this page, use '{label[:60]}'{which} to show '{what[:80]}'" + (" once more" if e.effect_more else ""))
        if not taken:
            out.append(DiscoveredWorkflow(
                id=f"{id_prefix}-ctl-{len(out) + 1}"[:80], name=f"Use '{label[:60]}'{which}"[:120],
                goal=goal[:300], state=st.id, start_url=st.url,
                steps=lead + [TaskStep(action="activate", target=label[:200], anchor=e.control_fp[:400])],
                completion_text=None if (e.effect_more or event or gone) else what,
                completion_gone=gone[:300] if gone else None,
                completion_more=what if (e.effect_more and not event and not gone) else None, completion_event=event,
                own_control=e.control_fp[:400] if shared else None,
                notes=[f"built from the crawl: a pointer click on '{label[:60]}'{which} showed '{what[:80]}'; the keyboard "
                       f"check failed ({e.note[:100]})"] + ([("other controls on this page show the same line: only this "
                                                              "control showing it counts")] if shared else [])))
        if e.toggles_back and e.effect_text and (st.id, key) not in closing:
            # The same control used again takes back what it showed: closing is a task of its own (Phase 8e), even when
            # a discovered task already opens with it (live4 dev rerun: the AI's "expand" tasks used the headings, and
            # collapsing was never tested). Controls sharing a name toggle alike: one close task for them (Phase 8f:
            # seven hint icons gave seven close tasks, and the cap then dropped the seventh hint's own task). Close
            # tasks come after every open task.
            closing.add((st.id, key))
            closes.append(DiscoveredWorkflow(
                id="pending", name=f"Use '{label[:60]}'{which} again to close it"[:120],
                goal=f"On this page, open '{label[:60]}'{which}, then use it again so that '{what[:80]}' is no longer shown"[:300],
                state=st.id, start_url=st.url,
                steps=lead + [TaskStep(action="activate", target=label[:200], anchor=e.control_fp[:400]),
                              TaskStep(action="activate", target=label[:200], anchor=e.control_fp[:400])],
                completion_gone=what[:300],
                notes=[f"built from the crawl: a second pointer click on '{label[:60]}'{which} took back '{what[:80]}'"]))
    out += hover_tasks(graph, id_prefix, used_fps, used, limit - len(out), start=len(out))
    out += tooltip_tasks(graph, id_prefix, limit - len(out), start=len(out))
    for w in closes:
        if len(out) >= limit:
            break
        w.id = f"{id_prefix}-ctl-{len(out) + 1}"[:80]
        out.append(w)
    return out


MAX_REVEALED_TASKS = 3
MAX_TOOLTIPS_PER_PAGE = 3
# Phase 8g: across the whole crawl, and one per kind of element (tag and classes): a repeated component (a
# timestamp whose title is the full date, live7 Guardian) is one pattern, tested once.
MAX_TOOLTIPS = 3


def tooltip_tasks(graph: AccessibilityGraph, id_prefix: str, room: int, start: int = 0) -> list[DiscoveredWorkflow]:
    """Words a page gives only in an element's native title (Phase 8f: live6 Loyola's "Enter the raffle" link, whose
    hover text a keyboard user never sees): "see the hover text" as a task, with the title as its outcome. The browser
    shows a title as a tooltip while the pointer rests on the element and never for keyboard focus, so a keyboard user
    passes only where the page renders the words itself (a scripted tooltip that also shows on focus), or shows them
    any other way the AI keyboard user finds. Up to three in all (MAX_TOOLTIPS), those in the page's main content first;
    the same words, or another element of the same kind (tag and classes), are not asked again."""
    out: list[DiscoveredWorkflow] = []
    asked: set[tuple[str, str]] = set()
    kinds: set[str] = set()
    room = min(room, MAX_TOOLTIPS)
    for st in graph.states:
        if len(out) >= room:
            break
        if st.reveal_fp is not None or not st.title_tips:
            continue
        tips = sorted(st.title_tips, key=lambda t: not t.get("main"))
        n_page = 0
        for t in tips:
            if len(out) >= room or n_page >= MAX_TOOLTIPS_PER_PAGE:
                break
            title, fp = str(t.get("title") or "").strip(), str(t.get("fp") or "")
            label = str(t.get("label") or "").strip() or title
            key = (" ".join(label.lower().split()), " ".join(title.lower().split()))
            kind = str(t.get("kind") or "")
            if not title or not fp or key in asked or (kind and kind in kinds):
                continue
            asked.add(key)
            if kind:
                kinds.add(kind)
            n_page += 1
            n = start + len(out)
            out.append(DiscoveredWorkflow(
                id=f"{id_prefix}-tip-{n + 1}"[:80], name=f"See the hover text of '{label[:60]}'"[:120],
                goal=f"On this page, see the text '{title[:80]}' that '{label[:60]}' shows when the pointer rests on it"[:300],
                state=st.id, start_url=st.url,
                steps=[TaskStep(action="hover", target=label[:200], anchor=fp[:400])],
                completion_text=title[:300], completion_title_of=fp[:400],
                notes=[f"built from the crawl: '{label[:60]}' has the title '{title[:80]}', words the page shows nowhere "
                       "else; a browser shows a title only while the pointer rests on its element"]))
    return out


def hover_tasks(graph: AccessibilityGraph, id_prefix: str, used_fps: set[str], used_names: set[str], room: int,
                start: int = 0) -> list[DiscoveredWorkflow]:
    """A menu shown only on hover, which the keyboard check could not show, as tasks (Phase 8d: a dropdown whose items
    keyboard users never reach gave no task). Only revealed controls that do not lead to another page count: a hover
    menu of links to other pages is tested by the navigation tasks, where any other keyboard route to the page clears
    it. Tasks: show the menu (success = its first such control is shown), then use each such control (up to three)."""
    from urllib.parse import urlsplit

    out: list[DiscoveredWorkflow] = []
    claimed: set[str] = set()  # names already a menu's (the pointer crossing one menu on its way to another shows it)
    # What the same control shows when a keyboard user activates it (a click edge whose keyboard check passed): a menu
    # that opens on hover and also on Enter is reached by the keyboard, and is no hover task (Phase 8f: live6's site
    # header menus, which open both ways, took the task budget from the in-page menus that open only on hover).
    # Matched by what is shown (the same state, or the same line), not by element: the hover may be on a list item and
    # the click on the button inside it.
    kb_shows: dict[str, set[str]] = {}
    for x in graph.edges:
        if x.how == "click" and x.kind == "reveal" and x.keyboard_ok:
            kb_shows.setdefault(x.source, set()).update(
                {x.target or ""} | {" ".join(ln.lower().split()) for ln in ([x.effect_text] if x.effect_text else [])})
    for e in graph.edges:
        if len(out) >= room:
            break
        if e.kind != "reveal" or e.how != "hover" or e.keyboard_ok is not False or not e.target:
            continue
        src, dst = graph.state(e.source), graph.state(e.target)
        if src is None or dst is None or src.reveal_fp is not None or e.control_fp in used_fps:
            continue
        by_kb = kb_shows.get(e.source, set())
        if e.target in by_kb or (e.effect_text and " ".join(e.effect_text.lower().split()) in by_kb):
            continue
        before = {c.fp for c in src.controls}
        page = urlsplit(src.url).path

        def in_page(c: Any) -> bool:
            h = c.href or getattr(c, "inner_href", None)
            return not h or urlsplit(h).path == page

        fresh = [c for c in dst.controls if c.fp not in before and c.label.strip()]
        if e.effect_lines:
            # The menu's items are among the lines the hover showed (Phase 8f: skip links that became visible in the
            # same snapshot were taken for the items of live6's "Cruisers" menu, and its task waited for them).
            shown_lines = {" ".join(ln.lower().split()) for ln in e.effect_lines}
            fresh = [c for c in fresh if " ".join(c.label.lower().split()) in shown_lines]
        # A name any revealed control carries as a link to another page (the list item around it too) is that link's
        # (Phase 8d: python.org's "Socialize" items, links to other sites, were kept through their list items).
        # All of the state's controls: the links may already have been listed (hidden) before the hover.
        away = {" ".join(c.label.lower().split()) for c in dst.controls if c.label.strip() and not in_page(c)}
        shown = [c for c in fresh if in_page(c) and " ".join(c.label.lower().split()) not in away
                 and " ".join(c.label.lower().split()) not in claimed
                 and c.fp not in used_fps and " ".join(c.label.lower().split()) not in used_names]
        # One control per name: a list item and the link inside it carry the same words; the link is what is used.
        best: dict[str, Any] = {}
        for c in shown:
            k = " ".join(c.label.lower().split())
            if k not in best or (c.href and not best[k].href) or (c.role in {"link", "button"} and best[k].role not in {"link", "button"}):
                best[k] = c
        shown = list(best.values())
        if not shown:
            # Every item leads to another page (python.org's "Socialize": links to other sites). Whether a keyboard
            # user can reach those pages is not what the menu is for; seeing and choosing from it is. "Show the menu"
            # is tested, with the first line it shows as its outcome; any other keyboard route that shows it clears it.
            labels = {" ".join(c.label.lower().split()) for c in dst.controls if c.label.strip()}
            lines = [ln for ln in (e.effect_lines or [e.effect_text or ""]) if ln.strip()
                     and " ".join(ln.lower().split()) not in claimed]
            # Prefer a line that names one of the menu's own controls (its first item).
            line = next((ln for ln in lines if " ".join(ln.lower().split()) in labels), lines[0] if lines else "")
            if line and len(out) < room:
                claimed.add(" ".join(line.lower().split()))
                n = start + len(out)
                out.append(DiscoveredWorkflow(
                    id=f"{id_prefix}-hov-{n + 1}"[:80], name=f"Show what '{e.label[:50]}' reveals"[:120],
                    goal=f"On this page, show the menu '{e.label[:50]}' opens, with '{line[:60]}'"[:300],
                    state=src.id, start_url=src.url,
                    steps=[TaskStep(action="hover", target=e.label[:200], anchor=e.control_fp[:400])],
                    completion_text=line[:300],
                    notes=[f"built from the crawl: hovering '{e.label[:60]}' showed a menu of links to other pages, "
                           f"starting '{line[:60]}'; the keyboard check failed ({e.note[:100]})"]))
            continue
        claimed |= set(best) | {" ".join(ln.lower().split()) for ln in e.effect_lines}
        trigger = TaskStep(action="hover", target=e.label[:200], anchor=e.control_fp[:400])
        n = start + len(out)
        out.append(DiscoveredWorkflow(
            id=f"{id_prefix}-hov-{n + 1}"[:80], name=f"Show what '{e.label[:50]}' reveals"[:120],
            goal=f"On this page, show the menu '{e.label[:50]}' opens, with '{shown[0].label[:60]}'"[:300],
            state=src.id, start_url=src.url, steps=[trigger], completion_text=shown[0].label[:300],
            notes=[f"built from the crawl: hovering '{e.label[:60]}' showed {len(shown)} control(s) that stay on this "
                   f"page; the keyboard check failed ({e.note[:100]})"]))
        for c in shown[:MAX_REVEALED_TASKS]:
            if len(out) >= room:
                break
            n = start + len(out)
            out.append(DiscoveredWorkflow(
                id=f"{id_prefix}-hov-{n + 1}"[:80], name=f"Use '{c.label[:50]}' in the '{e.label[:30]}' menu"[:120],
                goal=f"On this page, open the '{e.label[:40]}' menu and use '{c.label[:60]}'"[:300],
                state=src.id, start_url=src.url,
                steps=[trigger, TaskStep(action="activate", target=c.label[:200], anchor=c.fp[:400])],
                completion_text=c.label[:300],
                notes=[f"built from the crawl: '{c.label[:60]}' is shown only while '{e.label[:40]}' is hovered; "
                       "success = it is shown and used"]))
    return out


def _fix(r: dict[str, Any]) -> dict[str, Any] | None:
    rep, src = r.get("repair") or {}, r.get("source_repair") or {}
    if not rep.get("verified") and not src.get("verified"):
        if rep or src:
            return {"verified": False, "summary": "a repair was attempted but could not be verified"}
        return None
    out: dict[str, Any] = {"verified": True}
    if rep.get("verified"):
        att = next((a for a in reversed(rep.get("attempts") or []) if a.get("verified")), {})
        out["overlay"] = {"rationale": att.get("rationale"), "suggested_source_change": att.get("source_patch"),
                          "transforms": [s.get("transform") for s in att.get("specs") or []], "run_id": att.get("run_id")}
    if src.get("verified"):
        out["source"] = {"diff": src.get("diff"), "file": src.get("file")}
    out["summary"] = (out.get("overlay") or {}).get("suggested_source_change") or "a source patch was verified"
    return out


def _task_status(r: dict[str, Any], variants: list[dict[str, Any]], rehearsal: dict[str, Any] | None) -> tuple[str, str]:
    every = [r] + variants
    confirmed = [x for x in every if x.get("confirmed")]
    if confirmed:
        x = confirmed[0]
        why = x.get("verdict_reason") or "confirmed barrier"
        if x is not r:
            ov = x.get("outcome_variant") or {}
            other = f"{ov.get('field')} = '{ov.get('new_value')}'" if ov else f"another option ('{x['workflow']['name']}')"
            lead = "partially accessible: works as first tested, but" if r.get("verdict") == "no_barrier" else ""
            why = f"{lead} blocked with {other}: {why}".strip()
        return "blocked", why
    if all(x.get("verdict") == "no_barrier" for x in every):
        via = next((x.get("equivalent") for x in every if x.get("equivalent")), None)
        return "works", "both agents completed it and the outcome was verified" + (
            f" (also with another option)" if variants else "") + (
            " (through an equivalent keyboard control, same outcome)" if via else "")
    reh_failed = rehearsal is not None and not rehearsal.get("completed") and not rehearsal.get("rerouted") \
        and not str(rehearsal.get("reason") or "").startswith(("AI call failed", "rehearsal budget", "rehearsal time"))
    if not r.get("standard_completed") and (reh_failed or rehearsal is None and r["workflow"].get("kind") == "navigation"):
        return "broken", "not completed with the mouse either: " + (r.get("verdict_reason") or "")[:200]
    return "unknown", r.get("verdict_reason") or "not established"


def build_journey(graph: AccessibilityGraph, results: list[dict[str, Any]], rehearsals: dict[str, dict[str, Any]] | None = None,
                  untested: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    rehearsals = rehearsals or {}
    pages = [s for s in graph.states if s.reveal_fp is None]
    if not pages:
        return {"nodes": [], "edges": [], "summary": {}, "lines": []}
    start = pages[0]
    ptr = graph.reachable(keyboard=False, start=start.id)

    # Tree parent of each page: the page its pointer route's last hop starts from.
    parent: dict[str, str | None] = {start.id: None}
    for st in pages[1:]:
        if st.id in ptr and ptr[st.id]:
            route = _in_page_route(graph, ptr[st.id])
            parent[st.id] = route[0].id if route else start.id
        else:
            parent[st.id] = start.id

    nav = {r["workflow"].get("completion_path"): r for r in results if r["workflow"].get("kind") == "navigation"}
    base = [r for r in results if r["workflow"].get("kind") != "navigation" and not r.get("variant_of")]
    variants: dict[str, list[dict[str, Any]]] = {}
    for r in results:
        if r.get("variant_of"):
            variants.setdefault(r["variant_of"], []).append(r)

    # Every known route into each page (page level: a link inside a revealed panel belongs to the panel's page), and
    # whether a keyboard user can follow it.
    page_ids = {p.id for p in pages}
    routes: dict[str, dict[tuple[str, str], dict[str, Any]]] = {p.id: {} for p in pages}
    for e in graph.edges:
        if e.kind != "navigate" or not e.target or not e.pointer_ok:
            continue
        a, b = _page_of(graph, e.source), graph.state(e.target)
        if a is None or b is None or b.id not in page_ids or a.id == b.id:
            continue
        key = (a.id, e.label)
        prev = routes[b.id].get(key)
        kb = e.keyboard_ok is True
        if prev is None or (kb and not prev["keyboard"]):
            routes[b.id][key] = {"from": a.id, "label": e.label[:80], "keyboard": kb}

    nodes: dict[str, dict[str, Any]] = {}
    order = sorted(pages, key=lambda s: (len(ptr.get(s.id, [])) if s.id in ptr else 99, s.id))
    for st in order:
        node = {"id": st.id, "kind": "page", "name": "Home page" if st is start else page_name(st), "path": st.path,
                "state": st.id, "parent": parent.get(st.id), "status": "unknown", "reason": "", "fix": None,
                "runs": [], "workflow_id": None}
        r = nav.get(st.path)
        if st is start or st.keyboard_reached:
            node["status"], node["reason"] = "works", "reached with the keyboard" + (" (start page)" if st is start else "")
        elif r is not None:
            node["workflow_id"] = r["workflow"]["id"]
            node["runs"] = [a.get("run_id") for a in r.get("attempts") or []]
            if r.get("confirmed"):
                node["status"], node["reason"] = "blocked", r.get("verdict_reason") or "confirmed barrier"
                node["finding"] = (r.get("findings") or [None])[0]
                node["fix"] = _fix(r)
            elif r.get("verdict") == "no_barrier":
                node["status"], node["reason"] = "works", "the keyboard agent reached it (the crawl's quick probe had not)"
            else:
                node["status"], node["reason"] = "unknown", r.get("verdict_reason") or "not established"
        else:
            node["status"], node["reason"] = "unknown", "the crawl's keyboard probe did not reach it; not confirmed"
        nodes[st.id] = node

    # Blocked upstream: with the confirmed-blocked pages removed, the page can no longer be reached from the start page
    # at all, so EVERY known route into it passes through a page keyboard users cannot reach (cycle-safe).
    blocked_pages = {i for i, n in nodes.items() if n["status"] == "blocked"}
    adj: dict[str, set[str]] = {}
    for tgt, rs in routes.items():
        for r in rs.values():
            adj.setdefault(r["from"], set()).add(tgt)
    seen = {start.id}
    stack = [start.id]
    while stack:
        cur = stack.pop()
        for nxt in adj.get(cur, ()):
            if nxt not in seen and nxt not in blocked_pages:
                seen.add(nxt)
                stack.append(nxt)
    for i, n in nodes.items():
        if n["status"] != "unknown" or i in seen or not routes.get(i):
            continue
        via = [nodes[b]["name"] for b in blocked_pages if b in nodes and _reaches(adj, b, i)]
        k = len(routes[i])
        n["status"] = "blocked_upstream"
        n["reason"] = (f"every known route ({k}) passes through a page keyboard users cannot reach"
                       + (f": {', '.join(sorted(via)[:3])}" if via else ""))
    # Route summary on every page: which ways in work with the keyboard.
    for i, n in nodes.items():
        rs = list(routes.get(i, {}).values())
        n["routes"] = [{**r, "from_name": nodes[r["from"]]["name"] if r["from"] in nodes else r["from"]} for r in rs]
        mouse_only = [r for r in n["routes"] if not r["keyboard"]]
        if n["status"] == "works" and mouse_only and i != start.id:
            n["reason"] += (f"; {len(mouse_only)} of {len(rs)} known routes need a mouse ("
                            + ", ".join(f"'{r['label']}' on {r['from_name']}" for r in mouse_only[:3]) + ")")
        elif n["status"] == "blocked" and rs:
            n["reason"] = f"no keyboard route among the {len(rs)} known; " + n["reason"]

    for r in base:
        wf = r["workflow"]
        page = _page_of(graph, wf["state"])
        pid = page.id if page is not None else start.id
        status, reason = _task_status(r, variants.get(wf["id"], []), rehearsals.get(wf["id"]))
        pnode = nodes.get(pid)
        if status != "blocked" and pnode is not None and pnode["status"] in {"blocked", "blocked_upstream"}:
            status, reason = "blocked_upstream", f"on '{pnode['name']}', which keyboard users cannot reach"
        every = [r] + variants.get(wf["id"], [])
        blocked = next((x for x in every if x.get("confirmed")), None)
        nodes[f"T:{wf['id']}"] = {
            "id": f"T:{wf['id']}", "kind": "task", "name": wf["name"][:60], "path": (page.path if page else ""), "state": wf["state"],
            "parent": pid, "status": status, "reason": reason, "workflow_id": wf["id"],
            "runs": [a.get("run_id") for x in every for a in x.get("attempts") or []],
            "finding": (blocked.get("findings") or [None])[0] if blocked else None,
            "fix": _fix(blocked) if blocked else None,
            "alternative": (blocked or {}).get("alternative") and {
                "name": blocked["alternative"].get("workflow_name"), "keyboard_completed": blocked["alternative"].get("keyboard_completed"),
                "outcome_preserved": (blocked["alternative"].get("outcome") or {}).get("outcome_preserved")},
        }
    for u in untested or []:
        wf = u.get("workflow") or {}
        page = _page_of(graph, wf.get("state", ""))
        pid = page.id if page is not None else start.id
        nodes[f"T:{wf.get('id')}"] = {
            "id": f"T:{wf.get('id')}", "kind": "task", "name": str(wf.get("name", ""))[:60], "path": page.path if page else "",
            "state": wf.get("state"), "parent": pid, "status": "unknown", "workflow_id": wf.get("id"), "runs": [], "fix": None,
            "reason": (f"not tested ({str(u.get('reason'))[:160]})" if str(u.get("reason") or "").startswith("budget")
                       else f"not tested: the AI could not complete it with the mouse ({str(u.get('reason') or '')[:160]})")}

    def keyboard_route(src: str, tgt: str) -> bool | None:
        rs = [r for r in routes.get(tgt, {}).values() if r["from"] == src]
        return any(r["keyboard"] for r in rs) if rs else None

    edges: list[dict[str, Any]] = []
    for n in nodes.values():
        if n["parent"]:
            kb = keyboard_route(n["parent"], n["id"]) if n["kind"] == "page" else None
            edges.append({"source": n["parent"], "target": n["id"], "tree": True, "keyboard": kb})
    have = {(e["source"], e["target"]) for e in edges}
    for tgt, rs in routes.items():
        for r in rs.values():
            src = r["from"]
            if tgt == start.id or (src, tgt) in have or (tgt, src) in have:
                continue
            have.add((src, tgt))
            edges.append({"source": src, "target": tgt, "tree": False, "keyboard": keyboard_route(src, tgt)})

    ordered = list(nodes.values())
    counts: dict[str, int] = {}
    for n in ordered:
        counts[n["status"]] = counts.get(n["status"], 0) + 1
    lines = []
    for n in ordered:
        line = f"{n['name']}: {STATUS_TEXT[n['status']]}"
        if n["status"] in {"blocked", "blocked_upstream", "broken"}:
            line += f" ({n['reason'][:160]})"
        if n.get("fix") and n["fix"].get("verified"):
            line += " Verified fix available."
        lines.append(line)
    return {"nodes": ordered, "edges": edges, "summary": counts, "lines": lines, "status_text": STATUS_TEXT}


__all__ = ["build_journey", "navigation_tasks", "page_name", "MAX_NAVIGATION_TASKS"]
