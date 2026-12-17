"""Workstream E2 (items 3 and 6): keyboard-activated reach kept apart from reach inferred from the Tab order, and page
reachability kept apart from whether what is on the page works.

* Edge.kb_evidence: "activated" (keys pressed, outcome observed), "tab_order" (a native link reached by Tab, Enter not
  pressed), "inferred" (a rule, not an observation), None (no keyboard verdict).
* StateNode.kb_reach and the stats pages_reached_by_activation / pages_reached_by_tab_order_only; the existing
  statistics keep their meaning (the benchmark scores them).
* coverage.function_status: a keyboard-reachable state with a confirmed barrier on it is "has_barriers", never usable.
"""

import asyncio
from types import SimpleNamespace

from accesspath.explore.coverage import function_status
from accesspath.explore.crawler import Crawler
from accesspath.explore.graph import AccessibilityGraph, Edge, StateNode, edge_kb_evidence


def _s(sid: str, parent: str | None = None, reveal: str | None = None) -> StateNode:
    return StateNode(id=sid, url=f"http://x/{sid}", path=f"/{sid}", parent=parent, reveal_fp=reveal)


def _e(eid: str, src: str, tgt: str | None, ok: bool | None, ev: str | None, kind: str = "navigate") -> Edge:
    return Edge(id=eid, source=src, target=tgt, kind=kind, control_fp=f"#{eid}", label=eid, role="link",  # type: ignore[arg-type]
                keyboard_ok=ok, kb_evidence=ev)  # type: ignore[arg-type]


def _g(states: list[StateNode], edges: list[Edge]) -> AccessibilityGraph:
    g = AccessibilityGraph(start_url="http://x/S0", states=states, edges=edges)
    g.finalize()
    return g


def _confirmed(sid: str, wid: str = "w1", kfg_edge: str | None = None) -> dict:
    r = {"workflow": {"id": wid, "name": wid, "state": sid, "steps": []}, "verdict": "barrier_confirmed", "confirmed": True}
    if kfg_edge:
        r["kfg"] = {"edge": kfg_edge}
    return r


def test_proven_only_reach_counts_as_tab_order_not_activated():
    g = _g([_s("S0"), _s("S1", "S0")], [_e("E1", "S0", "S1", True, "tab_order")])
    assert g.state("S1").kb_reach == "tab_order"
    assert g.state("S0").kb_reach == "activated"  # the start page, loaded by its address
    assert g.stats["pages_reached_by_activation"] == 1
    assert g.stats["pages_reached_by_tab_order_only"] == 1
    # The existing statistic still counts every keyboard_ok edge (its meaning is unchanged).
    assert g.stats["keyboard_reachable_states"] == 2
    assert g.state("S1").keyboard_reached is True


def test_activated_path_counted_even_when_a_proven_link_also_leads_there():
    g = _g([_s("S0"), _s("S1", "S0"), _s("S2", "S1")], [
        _e("E1", "S0", "S1", True, "tab_order"),
        _e("E2", "S0", "S1", True, "activated"),
        _e("E3", "S1", "S2", True, "tab_order"),
    ])
    assert [g.state(x).kb_reach for x in ("S0", "S1", "S2")] == ["activated", "activated", "tab_order"]
    assert g.stats["pages_reached_by_activation"] == 2
    assert g.stats["pages_reached_by_tab_order_only"] == 1


def test_inferred_and_legacy_edges_are_not_activation():
    legacy = _e("E2", "S0", "S2", True, None)  # a graph saved before kb_evidence existed
    g = _g([_s("S0"), _s("S1", "S0"), _s("S2", "S0")], [_e("E1", "S0", "S1", True, "inferred"), legacy])
    assert edge_kb_evidence(legacy) == "inferred"
    assert g.state("S1").kb_reach == "inferred" and g.state("S2").kb_reach == "inferred"
    assert g.stats["pages_reached_by_activation"] == 1
    assert g.stats["pages_reached_by_tab_order_only"] == 2
    assert g.stats["kb_reach_counts"] == {"activated": 1, "tab_order": 0, "inferred": 2, "unreachable": 0, "unknown": 0}


def test_reach_counts_partition_states_and_match_the_existing_statistic():
    g = _g([_s("S0"), _s("S1", "S0"), _s("S2", "S0"), _s("S3", "S0"), _s("S4", "S0"), _s("M", "S1", reveal="#m")], [
        _e("E1", "S0", "S1", True, "activated"),
        _e("E2", "S0", "S2", True, "tab_order"),
        _e("E3", "S0", "S3", False, "activated"),
        _e("E4", "S0", "S4", None, None),
        _e("E5", "S1", "M", True, "activated", kind="reveal"),
    ])
    rc = g.stats["kb_reach_counts"]
    assert rc == {"activated": 3, "tab_order": 1, "inferred": 0, "unreachable": 1, "unknown": 1}
    assert sum(rc.values()) == g.stats["states"]
    assert rc["activated"] + rc["tab_order"] + rc["inferred"] == g.stats["keyboard_reachable_states"]
    assert g.stats["keyboard_unreachable_states"] == ["S3"]
    # Pages exclude the in-page menu M; states include it.
    assert (g.stats["pages_reached_by_activation"], g.stats["states_reached_by_activation"]) == (2, 3)
    assert g.stats["pages_reached_by_tab_order_only"] == 1
    assert g.stats["edges_by_kb_evidence"] == {"activated": 3, "tab_order": 1, "inferred": 0}


def test_existing_stats_unchanged():
    g = _g([_s("S0"), _s("S1", "S0"), _s("S2", "S0"), _s("S3", "S1"), _s("M", "S0", reveal="#m")], [
        _e("E1", "S0", "S1", True, "tab_order"),
        _e("E2", "S0", "S2", False, "activated"),
        _e("E3", "S1", "S3", None, None),
        _e("E4", "S0", "M", True, "activated", kind="reveal"),
        _e("E5", "S0", None, False, "activated", kind="effect"),
    ])
    old = {k: g.stats[k] for k in ("states", "pages", "edges", "pointer_reachable_states", "keyboard_reachable_states",
                                   "keyboard_unreachable_states", "edges_keyboard_ok", "edges_keyboard_failed",
                                   "tab_stops_total", "pointer_only_controls", "pointer_only_keyboard_failed", "hover_edges")}
    assert old == {"states": 5, "pages": 4, "edges": 5, "pointer_reachable_states": 5, "keyboard_reachable_states": 3,
                   "keyboard_unreachable_states": ["S2"], "edges_keyboard_ok": 2, "edges_keyboard_failed": 2,
                   "tab_stops_total": 0, "pointer_only_controls": 0, "pointer_only_keyboard_failed": 1, "hover_edges": 0}
    # The same graph with no evidence recorded at all gives the same existing statistics.
    bare = _g([s.model_copy() for s in g.states], [e.model_copy(update={"kb_evidence": None}) for e in g.edges])
    assert {k: bare.stats[k] for k in old} == old
    assert [s.keyboard_reached for s in bare.states] == [s.keyboard_reached for s in g.states]


def test_kb_evidence_is_serialised_with_the_graph():
    g = _g([_s("S0"), _s("S1", "S0")], [_e("E1", "S0", "S1", True, "tab_order")])
    d = g.model_dump()
    assert d["edges"][0]["kb_evidence"] == "tab_order"
    assert d["states"][1]["kb_reach"] == "tab_order"
    assert AccessibilityGraph(**d).edges[0].kb_evidence == "tab_order"


def test_reachable_state_with_confirmed_barrier_has_barriers():
    g = _g([_s("S0"), _s("S1", "S0"), _s("S2", "S0"), _s("S3", "S0")], [
        _e("E1", "S0", "S1", True, "activated"),
        _e("E2", "S0", "S2", False, "activated"),
        _e("E3", "S0", "S3", None, None),
    ])
    fs = function_status(g, [_confirmed("S1"), _confirmed("S0", "k-E2", kfg_edge="E2")])
    st = fs["states"]
    assert st["S1"]["function_status"] == "has_barriers"
    assert st["S0"]["function_status"] == "has_barriers"  # the failing link is on S0
    assert st["S2"]["function_status"] == "unreachable"
    assert st["S3"]["function_status"] == "unknown"
    assert fs["counts"]["pages"] == {"usable": 0, "has_barriers": 2, "unreachable": 1, "unknown": 1}


def test_barrier_in_a_menu_marks_its_page_and_inconclusive_is_counted():
    g = _g([_s("S0"), _s("S1", "S0"), _s("M", "S1", reveal="#menu"), _s("S2", "S0")], [
        _e("E1", "S0", "S1", True, "tab_order"),
        _e("E2", "S1", "M", True, "activated", kind="reveal"),
        _e("E3", "S0", "S2", True, "activated"),
    ])
    inconc = {"workflow": {"id": "w2", "name": "w2", "state": "S2", "steps": []}, "verdict": "inconclusive", "confirmed": False}
    fs = function_status(g, [_confirmed("M"), inconc])
    st = fs["states"]
    assert st["M"]["function_status"] == "has_barriers" and st["M"]["page"] == "S1"
    assert st["S1"]["function_status"] == "has_barriers"
    assert st["S1"]["barriers_on_state"] == 0 and st["S1"]["barriers_confirmed"] == 1
    assert st["S1"]["kb_reach"] == "tab_order"
    # Reachable, nothing confirmed: usable, with its inconclusive result counted (not hidden).
    assert st["S2"]["function_status"] == "usable" and st["S2"]["inconclusive"] == 1
    assert st["S0"]["function_status"] == "usable"
    assert fs["counts"]["pages"]["has_barriers"] == 1 and fs["counts"]["states"]["has_barriers"] == 2
    assert fs["reach"]["pages_reached_by_tab_order_only"] == 1


def test_passed_retest_counts_as_activation_without_changing_crawl_stats():
    g = _g([_s("S0"), _s("S1", "S0")], [_e("E1", "S0", "S1", False, "activated")])
    retest = {"workflow": {"id": "k-E1", "name": "A", "state": "S0", "steps": []}, "verdict": "no_barrier",
              "confirmed": False, "kfg": {"edge": "E1"}}
    fs = function_status(g.model_dump(), [retest])
    assert fs["states"]["S1"]["kb_reach"] == "activated"
    assert fs["states"]["S1"]["function_status"] == "usable"
    assert g.stats["keyboard_unreachable_states"] == ["S1"] and g.state("S1").kb_reach == "unreachable"


def test_annotate_sets_function_status_on_model_and_dict():
    g = _g([_s("S0"), _s("S1", "S0")], [_e("E1", "S0", "S1", True, "activated")])
    function_status(g, [_confirmed("S1")], annotate=True)
    assert [s.function_status for s in g.states] == ["usable", "has_barriers"]
    d = _g([_s("S0"), _s("S1", "S0")], [_e("E1", "S0", "S1", True, "activated")]).model_dump()
    assert d["states"][1]["function_status"] is None
    function_status(d, [_confirmed("S1")], annotate=True)
    assert d["states"][1]["function_status"] == "has_barriers"


class _Ctl:
    def __init__(self, fp: str) -> None:
        self.fp, self.href, self.role, self.tag, self.verified_effect = fp, "http://x/next", None, "a", None

    def label(self) -> str:
        return "Next"


def test_proven_link_edge_is_tab_order_or_inferred_never_activated():
    fake = SimpleNamespace(_edge_n=0, _tab_inferred={("S0", "#static")})
    swept, _, _ = asyncio.run(Crawler._probe(fake, _s("S0"), "proven", _Ctl("#swept")))  # type: ignore[arg-type]
    static, _, _ = asyncio.run(Crawler._probe(fake, _s("S0"), "proven", _Ctl("#static")))  # type: ignore[arg-type]
    assert swept.keyboard_ok is True and swept.kb_evidence == "tab_order"
    assert static.keyboard_ok is True and static.kb_evidence == "inferred"
    assert "Tab sweep stopped" in static.note
