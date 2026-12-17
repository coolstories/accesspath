"""Scoring of exploration results against explore_truth.yaml (no browser, no AI)."""

from accesspath.bench.explore_harness import load_explore_truth, score_exploration


def _wf(page, verdict, confirmed=False, alt=None):
    return {"workflow": {"start_url": f"http://127.0.0.1:1{page}"}, "verdict": verdict, "confirmed": confirmed,
            "alternative": alt, "attempts": [{"kind": "initial"}], "repair": {"verified": False} if confirmed else None}


def test_truth_file_is_consistent() -> None:
    truth = load_explore_truth()
    for portal, t in truth.items():
        assert t["start"].startswith(f"/sites/{portal}/")
        for page, label in t["workflow_pages"].items():
            if label.get("alternative"):
                assert label["blocked"] and not t["workflow_pages"][label["alternative"]]["blocked"]


def test_scoring_counts_fp_fn_and_wrong_alternative() -> None:
    truth = load_explore_truth()["portal-school"]
    result = {
        "workflows": [
            _wf("/sites/form-datepicker-readonly-enrollment/broken", "barrier_confirmed", True,
                {"start_url": "http://x/sites/ok-apg-combobox-course/accessible", "keyboard_completed": True}),
            _wf("/sites/portal-school/enroll-assisted", "barrier_confirmed", True),  # false positive
            _wf("/sites/trap-rich-text-notes/broken", "inconclusive"),               # missed barrier
            _wf("/sites/portal-school/calendar", "no_barrier"),                       # not a labelled workflow page
        ],
        "graph": {"states": [{"path": "/sites/portal-school/transport", "reveal_fp": None, "keyboard_reached": False},
                             {"path": "/sites/portal-school/home", "reveal_fp": "#more", "keyboard_reached": False}]},
    }
    s = score_exploration(result, truth)
    assert s["counts"]["tp"] == 1 and s["counts"]["fp"] == 1 and s["counts"]["fn"] == 1
    assert s["discovery_recall"] == 0.75 and s["discovery_precision"] == 0.75
    det = {d["page"]: d for d in s["detection"]}
    assert det["/sites/form-datepicker-readonly-enrollment/broken"]["alternative_correct"] is False
    assert s["unreachable_tp"] == 1 and s["unreachable_fp"] == 0
    assert det["/sites/ok-apg-combobox-course/accessible"]["outcome"] == "not_discovered"
