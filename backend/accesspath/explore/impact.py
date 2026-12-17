"""Practical consequences of what was measured (deterministic, from traces and the graph).

* lost functionality: confirmed-blocked workflows with no keyboard route to the same outcome,
  and states (pages, menus) that keyboard users cannot reach from the start page;
* degraded functionality: blocked workflows whose alternative loses some of the user's choices;
* unavailable choices: options of the blocking control (and of controls only reachable after it)
  that a keyboard-only user cannot select;
* additional cost: dollar amounts stated only on the alternative route (heuristic, labelled);
* interaction effort: keyboard key presses versus standard-agent actions for the same workflow,
  and for alternative routes including the navigation to reach them.
"""

from __future__ import annotations

from typing import Any

from accesspath.explore.graph import AccessibilityGraph
from accesspath.explore.snapshot import PageSnapshot
from accesspath.targeting import MATCH, similarity


def _unreachable_after_retests(graph: AccessibilityGraph, results: list[dict[str, Any]]) -> list[str]:
    """The crawl's keyboard-unreachable states, less those a keyboard reaches once the controls whose first keyboard
    try failed but whose re-test from a fresh page passed (verdict no_barrier) are counted as working. The crawl
    statistic itself (graph.stats) is left as observed: the benchmark scores the crawl, not this report."""
    listed = list(graph.stats.get("keyboard_unreachable_states", []))
    passed = {(r.get("kfg") or {}).get("edge") for r in results if r.get("verdict") == "no_barrier"} - {None}
    if not listed or not passed or not graph.states:
        return listed
    start = graph.states[0].id
    seen, queue = {start}, [start]
    while queue:
        sid = queue.pop(0)
        for e in graph.out_edges(sid):
            if e.target in seen:
                continue
            # Same rule as the crawl statistic (an untested edge is not evidence of unreachability), plus re-tests.
            if e.keyboard_ok is True or e.keyboard_ok is None or e.id in passed:
                seen.add(e.target)
                queue.append(e.target)
    return [s for s in listed if s not in seen]


def _options_for(snap: PageSnapshot | None, target: str) -> list[str]:
    if snap is None:
        return []
    best, best_s = None, 0.0
    for c in snap.controls:
        if c.tag == "label" or not (c.label() or c.group_label):
            continue
        s = max(similarity(target, c.label()), similarity(target, c.group_label) if c.group_label else 0.0)
        if s > best_s:
            best, best_s = c, s
    if best is None or best_s < MATCH:
        return []
    if best.options:
        return [o for o in best.options if o and not o.lower().startswith(("choose", "select"))]
    group = best.group_label or best.label()
    members = [c.label() for c in snap.controls if c.role in {"radio", "option", "menuitemradio"} and c.group_label == group]
    return members


def compute_impact(graph: AccessibilityGraph, results: list[dict[str, Any]], snapshots: dict[str, PageSnapshot]) -> dict[str, Any]:
    # Navigation tasks (reaching a page) are reported as keyboard-unreachable states, not as lost workflows.
    results = [r for r in results if r["workflow"].get("kind") != "navigation"]
    confirmed = [r for r in results if r.get("confirmed")]
    lost, degraded, via_alt, choices = [], [], [], []
    for r in confirmed:
        alt = r.get("alternative") or {}
        outcome = alt.get("outcome") or {}
        entry = {"workflow": r["workflow"]["name"], "workflow_id": r["workflow"]["id"]}
        if alt.get("keyboard_completed") and outcome.get("outcome_preserved"):
            via_alt.append({**entry, "alternative": alt.get("workflow_name"), "extra_cost_usd": alt.get("extra_cost_usd", 0.0),
                            "effort_ratio": alt.get("effort_ratio")})
        elif alt.get("keyboard_completed"):
            degraded.append({**entry, "alternative": alt.get("workflow_name"), "lost_values": outcome.get("lost", []),
                             "extra_cost_usd": alt.get("extra_cost_usd", 0.0)})
        else:
            lost.append(entry)
        step_index = r.get("failed_step")
        steps = r["workflow"]["steps"]
        snap = snapshots.get(r["workflow"]["state"])
        if step_index is not None:
            for st in steps[step_index:]:
                if st["action"] in {"select", "choose"}:
                    opts = _options_for(snap, st["target"])
                    if opts:
                        choices.append({"workflow": r["workflow"]["name"], "control": st["target"], "options": opts})
    completed_both = [r for r in results if r.get("verdict") == "no_barrier"]
    ratios = [r["metrics"]["effort_ratio"] for r in completed_both if r.get("metrics", {}).get("effort_ratio")]
    unreachable = _unreachable_after_retests(graph, results)
    return {
        "workflows_discovered": len(results),
        "workflows_completed_standard": len([r for r in results if r.get("standard_completed")]),
        "workflows_completed_keyboard": len([r for r in results if r.get("keyboard_completed")]),
        "barriers_confirmed": len(confirmed),
        "lost_workflows": lost,
        "degraded_workflows": degraded,
        "available_via_alternative": via_alt,
        "unavailable_choices": choices,
        "unavailable_choice_count": sum(len(c["options"]) for c in choices),
        "additional_cost_usd": round(sum(a.get("extra_cost_usd") or 0.0 for a in via_alt + degraded), 2),
        "keyboard_unreachable_states": [{"id": s, "title": (graph.state(s).title if graph.state(s) else ""),
                                         "path": (graph.state(s).path if graph.state(s) else "")} for s in unreachable],
        "mean_keyboard_effort_ratio": round(sum(ratios) / len(ratios), 2) if ratios else None,
        "cost_note": "additional cost is a heuristic: dollar amounts stated only on the alternative route",
    }
