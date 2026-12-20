"""Coverage and evidence categories for one exploration (T21; Phase 5 WS3 and WS7).

Every tested or proposed task ends in exactly one category:

* confirmed_barrier: the keyboard-only run was blocked while the pointer run completed with a verified outcome, and a
  repeat run reproduced it (a page/state the pointer reached and the keyboard could not is also confirmed, with the
  failing edge as evidence).
* accessible: both agents completed the task and the outcome was verified (for the tested plan and outcomes only).
* accessible_via_equivalent: the control the mouse user used failed for the keyboard user, but other keyboard-operable
  controls on the same page produced exactly the same submitted outcome (and a repeat run agreed).
* partially_accessible: the task works for some outcomes (an option, a day, a quantity) and is a confirmed barrier for
  another; it counts as a barrier.
* covered_on_other_page: its rehearsal could finish only on another page, whose own task was tested (a link such as
  "change a delivery without tracking it first"); the result is that page's.
* unexplored: never tested (budget ceiling, not proposed, rehearsal failed), with the reason.
* inconclusive: tested, but no attributable verdict (including a barrier that a repeat run did not reproduce).

Nothing unexplored or inconclusive is ever reported as accessible. Ground truth is never used here.
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Any

STATUSES = ("confirmed_barrier", "accessible", "accessible_via_equivalent", "partially_accessible", "covered_on_other_page",
            "no_task", "unexplored", "inconclusive")



def _task_key(name: Any) -> str:
    """A task name compared without case, punctuation, quotes or articles ("Expand the 'What is X?' panel" =
    "Expand What is X panel")."""
    words = re.sub(r"[^\w\s]", " ", str(name or "").casefold()).split()
    return " ".join(x for x in words if x not in ("the", "a", "an"))

def workflow_status(r: dict[str, Any], variants: list[dict[str, Any]] | None = None) -> tuple[str, str, str]:
    """(status, confidence, reason) for one tested workflow; `variants` are its option/outcome variants."""
    verdict = r.get("verdict")
    repeats = [a for a in r.get("attempts", []) if a.get("kind") == "repeat"]
    if verdict == "dependent":  # Phase 9: blocked behind a confirmed barrier (its root), from the keyboard flow graph
        return "confirmed_barrier", "high", r.get("verdict_reason") or "only reachable through a confirmed barrier"
    if r.get("confirmed"):
        return "confirmed_barrier", "high", "keyboard-only run blocked, pointer run verified, reproduced on a repeat run"
    if verdict == "barrier_confirmed" and (r.get("equivalent") or {}).get("kind") == "same_page_route":
        return "accessible_via_equivalent", "medium", ("the mouse user's route failed for the keyboard user, but another "
                                                       "route on the same page submitted every value the person supplied: "
                                                       + "; ".join((r["equivalent"].get("routes") or [])[:2]))
    if verdict == "barrier_confirmed":
        if repeats:
            return "inconclusive", "low", "a barrier on the first run was not reproduced on the repeat run"
        return "inconclusive", "low", "a barrier was observed on one run only (no repeat run)"
    if verdict == "no_barrier":
        blocked = [v for v in variants or [] if v.get("confirmed")]
        if blocked:
            v = blocked[0]
            what = (v.get("outcome_variant") or {})
            other = (f"{what.get('field')} = '{what.get('new_value')}'" if what else f"'{v['workflow']['name']}'")
            return "partially_accessible", "high", (f"works with the tested outcome, but a confirmed barrier with {other}: "
                                                    "not every choice is available to keyboard users")
        if r.get("equivalent"):
            return "accessible_via_equivalent", "medium", ("the mouse user's control failed for the keyboard user, but other "
                                                           "controls on the page gave the same submitted outcome: "
                                                           + "; ".join((r["equivalent"].get("routes") or [])[:2]))
        return "accessible", "medium", "both agents completed the task and the outcome was verified (for this plan only)"
    return "inconclusive", "low", f"result {verdict}: the plan or environment did not allow a verdict"


FUNCTION_STATUSES = ("usable", "has_barriers", "unreachable", "unknown")
KB_REACH = ("activated", "tab_order", "inferred", "unreachable", "unknown")


def function_status(graph: Any, results: list[dict[str, Any]], annotate: bool = False) -> dict[str, Any]:
    """Page reachability kept apart from what works on the page (items 3 and 6), after the verdicts.

    `graph`: an AccessibilityGraph or its dict (res["graph"]). `results`: the exploration's workflow results, task
    workflows and kfg records alike ({"workflow": {"id", "name", "state", "kind"}, "verdict", "confirmed", "kfg"?}).

    Per state:
    * kb_reach: as AccessibilityGraph.finalize (activated / tab_order / inferred / unreachable / unknown), recomputed
      with the verdicts: a control whose first keyboard try failed but whose re-test passed (kfg verdict no_barrier)
      counts as operated by a key press (the re-test pressed keys and saw the outcome), as in impact.py. The crawl's
      own kb_reach and statistics are left as observed.
    * function_status: "unreachable" / "unknown" from kb_reach; otherwise "has_barriers" when a confirmed barrier
      (result confirmed=True, by its workflow's state) is on the state or on a menu, dialog or panel opened on it (so a
      page is never shown as fully usable while something on it is blocked), else "usable": reachable and no confirmed
      barrier, which is not a claim that everything on it was tested (inconclusive results are counted per state).

    Returns {"states": {sid: {...}}, "counts": {"states": {status: n}, "pages": {status: n}}, "reach": {...}}. With
    annotate=True, each state (model or dict) also gets its function_status."""
    g = graph.model_dump() if hasattr(graph, "model_dump") else graph
    from accesspath.explore.graph import KB_EVIDENCE_ORDER, edge_kb_evidence

    states = g.get("states", [])
    edges = g.get("edges", [])
    by_id = {s["id"]: s for s in states}
    passed = {(r.get("kfg") or {}).get("edge") for r in results if r.get("verdict") == "no_barrier"} - {None}

    def ev(e: dict[str, Any]) -> tuple[bool | None, str | None]:
        if e.get("keyboard_ok") is not True and e.get("id") in passed:
            return True, "activated"
        return e.get("keyboard_ok"), edge_kb_evidence(e)

    def reach(keyboard: bool, allowed: tuple[str, ...] = KB_EVIDENCE_ORDER, untested_ok: bool = False) -> set[str]:
        if not states:
            return set()
        start = states[0]["id"]
        seen, queue = {start}, [start]
        while queue:
            sid = queue.pop(0)
            for e in edges:
                if e.get("source") != sid or not e.get("target") or e["target"] in seen:
                    continue
                if keyboard:
                    ok, kind = ev(e)
                    if not ((ok is True and kind in allowed) or (untested_ok and ok is None)):
                        continue
                elif not e.get("pointer_ok", True):
                    continue
                seen.add(e["target"])
                queue.append(e["target"])
        return seen

    by_act, by_tab = reach(True, ("activated",)), reach(True, ("activated", "tab_order"))
    kb, kb_maybe, ptr = reach(True), reach(True, untested_ok=True), reach(False)

    def kb_reach(sid: str) -> str:
        return ("activated" if sid in by_act else "tab_order" if sid in by_tab else "inferred" if sid in kb
                else "unreachable" if sid in ptr and sid not in kb_maybe else "unknown")

    def within(sid: str) -> list[str]:
        """The state and every state it was opened from in-page (up to its page)."""
        out, cur, guard = [], by_id.get(sid), 0
        while cur is not None and guard < len(states) + 1:
            out.append(cur["id"])
            if cur.get("reveal_fp") is None or not cur.get("parent"):
                break
            cur, guard = by_id.get(cur["parent"]), guard + 1
        return out

    barriers: dict[str, list[dict[str, Any]]] = {s["id"]: [] for s in states}
    own: dict[str, int] = {s["id"]: 0 for s in states}
    inconclusive: dict[str, int] = {s["id"]: 0 for s in states}
    for r in results:
        w = r.get("workflow") or {}
        sid = w.get("state")
        if sid not in by_id:
            continue
        if r.get("confirmed"):
            own[sid] += 1
            item = {"id": w.get("id"), "name": w.get("name"), "state": sid, "source": "kfg" if "kfg" in r else "task"}
            for x in within(sid):
                barriers[x].append(item)
        elif r.get("verdict") == "inconclusive":
            inconclusive[sid] += 1

    out: dict[str, dict[str, Any]] = {}
    for s in states:
        sid = s["id"]
        rr = kb_reach(sid)
        status = rr if rr in ("unreachable", "unknown") else "has_barriers" if barriers[sid] else "usable"
        page = within(sid)[-1] if within(sid) else sid
        out[sid] = {"kb_reach": rr, "function_status": status, "is_page": s.get("reveal_fp") is None, "page": page,
                    "barriers_confirmed": len(barriers[sid]), "barriers_on_state": own[sid],
                    "barriers": barriers[sid], "inconclusive": inconclusive[sid]}
    if annotate:
        targets = graph.states if hasattr(graph, "states") else states
        for s in targets:
            sid = s.id if hasattr(s, "id") else s["id"]
            if hasattr(s, "id"):
                s.function_status = out[sid]["function_status"]  # type: ignore[union-attr]
            else:
                s["function_status"] = out[sid]["function_status"]
    pages = [sid for sid, v in out.items() if v["is_page"]]
    return {
        "states": out,
        "counts": {"states": {k: len([1 for v in out.values() if v["function_status"] == k]) for k in FUNCTION_STATUSES},
                   "pages": {k: len([1 for p in pages if out[p]["function_status"] == k]) for k in FUNCTION_STATUSES}},
        "reach": {
            "pages_reached_by_activation": len([p for p in pages if out[p]["kb_reach"] == "activated"]),
            "pages_reached_by_tab_order_only": len([p for p in pages if out[p]["kb_reach"] in ("tab_order", "inferred")]),
            "states_reached_by_activation": len([1 for v in out.values() if v["kb_reach"] == "activated"]),
            "states_reached_by_tab_order_only": len([1 for v in out.values() if v["kb_reach"] in ("tab_order", "inferred")]),
            "kb_reach_counts": {k: len([1 for v in out.values() if v["kb_reach"] == k]) for k in KB_REACH},
        },
        "note": "Reachability and function are separate: 'usable' means keyboard-reachable with no confirmed barrier on "
                "it (not that everything on it was tested); a reachable page with a confirmed barrier is 'has_barriers'. "
                "'tab_order' reach rests on native links in the Tab order that were never pressed.",
    }


def assess(graph: dict[str, Any], results: list[dict[str, Any]], untested: list[dict[str, Any]] | None = None,
           not_proposed: list[str] | None = None, budget: dict[str, Any] | None = None,
           outcome_variants: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    states = graph.get("states", [])
    edges = graph.get("edges", [])
    tested_states = {r["workflow"]["state"] for r in results}
    variants: dict[str, list[dict[str, Any]]] = {}
    for r in results:
        if r.get("variant_of"):
            variants.setdefault(r["variant_of"], []).append(r)
    by_status: Counter[str] = Counter()
    wf: list[dict[str, Any]] = []
    for r in results:
        status, conf, why = workflow_status(r, variants.get(r["workflow"]["id"]))
        by_status[status] += 1
        wf.append({"id": r["workflow"]["id"], "name": r["workflow"]["name"], "state": r["workflow"]["state"],
                   "status": status, "confidence": conf, "reason": why, "variant_of": r.get("variant_of")})
    from urllib.parse import urlsplit

    tested_on = {}
    untested_seen: dict[tuple[str, str], dict[str, Any]] = {}
    for r, row in zip(results, wf):
        tested_on.setdefault(urlsplit(r["workflow"].get("start_url") or "").path.rstrip("/"), row)
    for u in untested or []:
        w = u.get("workflow") or {}
        m = re.match(r"finished only through another page \(([^)]+)\)", str(u.get("reason") or ""))
        other = tested_on.get(m.group(1).rstrip("/")) if m else None
        if other is not None:
            # Its intent is the other page's task (a link "do X without Y first"), and that page's task was tested.
            by_status["covered_on_other_page"] += 1
            wf.append({"id": w.get("id"), "name": w.get("name"), "state": w.get("state"), "status": "covered_on_other_page",
                       "confidence": "medium", "reason": f"done on {m.group(1)}, tested there as '{other['name']}' ({other['status']})",
                       "variant_of": None})
            continue
        from accesspath.explore.discover import GENERIC_INTENT

        if str(w.get("name") or "").startswith(GENERIC_INTENT) and str(u.get("reason") or "").startswith("gave up"):
            # No task was proposed for this page (twice), and the AI operator, sent to do whatever its form is for,
            # examined it and found nothing to submit (a search box that only filters the page): reported as such.
            by_status["no_task"] += 1
            wf.append({"id": w.get("id"), "name": w.get("name"), "state": w.get("state"), "status": "no_task",
                       "confidence": "medium", "reason": ("no task found: the AI operator examined the page's form and "
                                                          f"reported: {str(u.get('reason'))[8:200]}"), "variant_of": None})
            continue
        # The same untested task proposed on several pages (a language switcher in every page's header) is one
        # entry that names every page it was seen on, not one entry per page.
        reason = str(u.get("reason") or "not tested")[:200]
        key = (_task_key(w.get("name")), reason)
        prev = untested_seen.get(key)
        if prev is not None:
            prev["states"].append(w.get("state"))
            continue
        by_status["unexplored"] += 1
        row = {"id": w.get("id"), "name": w.get("name"), "state": w.get("state"), "status": "unexplored",
               "confidence": "none", "reason": reason, "variant_of": None, "states": [w.get("state")]}
        untested_seen[key] = row
        wf.append(row)

    for row in untested_seen.values():
        if len(row["states"]) > 1:
            row["reason"] = f"{row['reason']}; the same task on {len(row['states'])} pages"
        else:
            del row["states"]

    # Variants (another value, another kind of option) that were planned but not tested are coverage gaps too.
    for o in outcome_variants or []:
        st = str(o.get("status") or "")
        if st.startswith("unexplored"):
            by_status["unexplored"] += 1
            what = ", ".join(o.get("kind_examples") or []) or f"a different {o.get('field')}"
            wf.append({"id": f"{o.get('workflow_id')}-variant", "name": f"variant of {o.get('workflow_id')}: {what}"[:120],
                       "state": None, "status": "unexplored", "confidence": "none", "reason": st[:200],
                       "variant_of": o.get("workflow_id")})

    # Page states that probably hold a task but no tested workflow covers them.
    effect_sources = {e["source"] for e in edges if e.get("kind") == "effect"}
    untested_tasks = []
    for s in states:
        if s["id"] in tested_states or s.get("reveal_fp"):
            continue
        reasons = []
        if s.get("forms"):
            reasons.append(f"{s['forms']} form(s)")
        if s["id"] in effect_sources:
            reasons.append("controls with a verified effect")
        if reasons:
            untested_tasks.append({"state": s["id"], "path": s.get("path"), "why": ", ".join(reasons)})

    unreachable = []
    by_id = {s["id"]: s for s in states}
    # A control whose first keyboard try failed but whose re-test passed (no_barrier) counts as working here, as in impact.py.
    passed = {(r.get("kfg") or {}).get("edge") for r in results if r.get("verdict") == "no_barrier"} - {None}
    still = set((graph.get("stats") or {}).get("keyboard_unreachable_states", []))
    if passed and still and states:
        seen, queue = {states[0]["id"]}, [states[0]["id"]]
        while queue:
            sid = queue.pop(0)
            for e in edges:
                if e.get("source") == sid and e.get("target") and e["target"] not in seen and \
                        (e.get("keyboard_ok") is not False or e.get("id") in passed):
                    seen.add(e["target"])
                    queue.append(e["target"])
        still -= seen
    for sid in [x for x in (graph.get("stats") or {}).get("keyboard_unreachable_states", []) if x in still]:
        s = by_id.get(sid, {})
        edge = next((e for e in edges if e.get("target") == sid and e.get("keyboard_ok") is False), None)
        unreachable.append({"state": sid, "path": s.get("path"), "reveal": s.get("reveal_label"),
                            "evidence": (f"{edge['how']} '{edge['label']}': {edge.get('note', '')}" if edge else "no keyboard-operable path")})

    # Pointer-only controls whose keyboard check failed but which no workflow exercised.
    kb_failed_effects = [e for e in edges if e.get("kind") == "effect" and e.get("keyboard_ok") is False]
    untested_effect_controls = [{"state": e["source"], "label": e["label"], "note": e.get("note", "")}
                                for e in kb_failed_effects if e["source"] not in tested_states][:20]

    unexplored = graph.get("unexplored", [])
    reasons = Counter(u.get("reason", "") for u in unexplored)
    cov = (graph.get("stats") or {}).get("coverage", {})
    crawl_conf = "partial" if graph.get("truncated") or unexplored else "complete within limits"
    pages = [s for s in states if not s.get("reveal_fp")]
    return {
        "workflows": wf,
        "workflow_status_counts": {k: by_status[k] for k in STATUSES if by_status[k]},
        "confirmed_barriers": by_status["confirmed_barrier"] + by_status["partially_accessible"] + len(unreachable),
        "keyboard_unreachable": unreachable,
        "untested_task_states": untested_tasks,
        "untested_pointer_only_controls": untested_effect_controls,
        "not_proposed": list(not_proposed or [])[:40],
        "outcome_variants": list(outcome_variants or []),
        "pages": {"known": len(pages), "states": len(states),
                  "unvisited": [{"label": u.get("label"), "reason": u.get("reason")} for u in unexplored][:40]},
        "tasks": {"tested": len(results), "unexplored": len(untested or []),
                  "variants_tested": len([r for r in results if r.get("variant_of")])},
        "budget": budget or {},
        "unexplored_branches": len(unexplored),
        "unexplored_by_reason": dict(reasons),
        "candidates": cov.get("candidates"),
        "candidates_probed": cov.get("probed"),
        "probed_ratio": cov.get("probed_ratio"),
        "crawl": crawl_conf,
        "note": "Only confirmed and partially accessible items are established barriers. 'Accessible' holds for the "
                "tested plan and outcomes only; unexplored and inconclusive items are unknown, not accessible.",
    }
