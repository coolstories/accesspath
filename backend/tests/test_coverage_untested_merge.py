"""The same untested task proposed on several pages is one coverage entry naming how many pages it was on."""

from __future__ import annotations

from accesspath.explore.coverage import assess

REASON = "budget: workflow ceiling (8) reached"


def _u(i: int, name: str, state: str) -> dict:
    return {"workflow": {"id": f"unexplored-{i}", "name": name, "state": state}, "reason": REASON}


def test_repeated_untested_tasks_are_merged_with_their_page_count() -> None:
    untested = [_u(1, "Change site language", "S1"), _u(2, "Change site language", "S2"),
                _u(3, "change the site-language", "S3"), _u(4, "Expand the 'What is X?' panel", "S1"),
                _u(5, "Expand What is X panel", "S4"), _u(6, "Search events", "S5")]
    cov = assess({"states": [], "edges": []}, [], untested=untested)
    rows = [w for w in cov["workflows"] if w["status"] == "unexplored"]
    assert [(w["name"], w.get("states")) for w in rows] == [
        ("Change site language", ["S1", "S2", "S3"]), ("Expand the 'What is X?' panel", ["S1", "S4"]),
        ("Search events", None)]
    assert rows[0]["reason"] == REASON + "; the same task on 3 pages" and rows[2]["reason"] == REASON
    assert cov["workflow_status_counts"]["unexplored"] == 3
