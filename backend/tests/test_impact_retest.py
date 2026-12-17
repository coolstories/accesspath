"""The report's keyboard-unreachable pages must respect re-test verdicts.

A control whose first keyboard try failed during the crawl, but whose re-test from a fresh page passed
(verdict no_barrier), is not evidence that the page behind it is unreachable. The crawl statistic itself
(graph.stats) is left as observed because the benchmark scores the crawl.
"""

from accesspath.explore.coverage import assess
from accesspath.explore.graph import AccessibilityGraph, Edge, StateNode
from accesspath.explore.impact import compute_impact


def _graph() -> AccessibilityGraph:
    g = AccessibilityGraph(start_url="http://x/", states=[
        StateNode(id="S0", url="http://x/", path="/"),
        StateNode(id="S1", url="http://x/a", path="/a", parent="S0"),
        StateNode(id="S2", url="http://x/b", path="/b", parent="S0"),
    ], edges=[
        Edge(id="E1", source="S0", target="S1", kind="navigate", control_fp="a", label="A", role="link", keyboard_ok=False),
        Edge(id="E2", source="S0", target="S2", kind="navigate", control_fp="b", label="B", role="link", keyboard_ok=False),
    ])
    g.finalize()
    return g


def _result(edge: str, verdict: str) -> dict:
    return {"workflow": {"id": f"k-{edge}", "name": edge, "state": "S0", "steps": []}, "verdict": verdict,
            "confirmed": verdict == "barrier_confirmed", "kfg": {"edge": edge, "kind": "navigate", "how": "click"}}


def test_crawl_statistic_is_unchanged():
    g = _graph()
    assert g.stats["keyboard_unreachable_states"] == ["S1", "S2"]


def test_passed_retest_removes_the_page_from_the_impact_list():
    g = _graph()
    imp = compute_impact(g, [_result("E1", "no_barrier"), _result("E2", "barrier_confirmed")], {})
    assert [s["id"] for s in imp["keyboard_unreachable_states"]] == ["S2"]
    # The crawl statistic stays as observed.
    assert g.stats["keyboard_unreachable_states"] == ["S1", "S2"]


def test_inconclusive_retest_keeps_the_page_listed():
    g = _graph()
    imp = compute_impact(g, [_result("E1", "inconclusive"), _result("E2", "inconclusive")], {})
    assert [s["id"] for s in imp["keyboard_unreachable_states"]] == ["S1", "S2"]


def test_coverage_report_uses_the_same_rule():
    g = _graph()
    cov = assess(g.model_dump(), [_result("E1", "no_barrier"), _result("E2", "barrier_confirmed")])
    assert [u["state"] for u in cov["keyboard_unreachable"]] == ["S2"]
    cov2 = assess(g.model_dump(), [_result("E1", "inconclusive"), _result("E2", "inconclusive")])
    assert [u["state"] for u in cov2["keyboard_unreachable"]] == ["S1", "S2"]
