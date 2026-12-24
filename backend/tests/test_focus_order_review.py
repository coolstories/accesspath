"""Focus order (review flags drawn from the real Tab sweep) and the manual review queue (a person's checks, stored next
to the audit, never changing its results)."""

from __future__ import annotations

import csv
import io

import httpx
import pytest

from accesspath.api.app import create_app
from accesspath.explore.focus import FocusAudit, focus_order, order_flags
from accesspath.storage import Store


def _stop(n: int, y: int, **kw):
    return {"n": n, "name": f"C{n}", "y": y, **kw}


def test_order_flags_backwards_jump_offscreen() -> None:
    flags = order_flags([_stop(1, 10), _stop(2, 2000), _stop(3, 100), _stop(4, -500, offscreen=True), _stop(5, 150)], 800)
    assert [(f["kind"], f["n"], f["prev"]) for f in flags] == [("jump", 2, 1), ("backwards", 3, 2), ("offscreen", 4, 3)]
    assert all("check" in f["text"] or "cannot see" in f["text"] for f in flags)


def test_order_flags_ignore_small_moves_and_fixed_elements() -> None:
    # A row of controls, a little back up the page (a sidebar), a fixed header reached in between: nothing to review.
    stops = [_stop(1, 100), _stop(2, 100), _stop(3, 700), _stop(4, 400), _stop(5, 0, fixed=True), _stop(6, 900)]
    assert order_flags(stops, 800) == []


class _Sweep:
    def __init__(self, state, records, meta=None, shot=None):
        self.state_id, self.url, self.records = state, "http://x.test/", records
        self.page_meta, self.page_shot = meta or {"vh": 800}, shot


def test_focus_order_builds_page_coordinates_and_saves_shot(tmp_path) -> None:
    a = FocusAudit()
    recs = [
        {"fp": "a", "tab_index": 1, "name": "Home", "rect": {"x": 10, "y": 10, "width": 50, "height": 20}, "scroll": [0, 0]},
        {"fp": "b", "tab_index": 2, "name": "Low", "rect": {"x": 10, "y": 300, "width": 50, "height": 20}, "scroll": [0, 2000]},
        {"fp": "c", "tab_index": 3, "name": "Gone", "rect": {"x": -9999, "y": 0, "width": 1, "height": 1}, "scroll": [0, 0]},
    ]
    a.sweeps = [_Sweep("S0", recs, {"width": 1280, "height": 3000, "vw": 1280, "vh": 800}, b"\xff\xd8jpeg"),
                _Sweep("S0", recs)]  # the same state swept twice is drawn once
    out = focus_order(a, tmp_path)
    assert len(out["pages"]) == 1
    p = out["pages"][0]
    assert [s["y"] for s in p["stops"]] == [10, 2300, 0] and p["stops"][2]["offscreen"]
    assert (tmp_path / p["shot"]).read_bytes() == b"\xff\xd8jpeg" and p["shot"].endswith(".jpg")
    kinds = [f["kind"] for f in out["flags"]]
    assert kinds == ["jump", "offscreen"] and all(f["id"].startswith("FO-") for f in out["flags"])
    assert p["flags"] == [f["id"] for f in out["flags"]]


@pytest.fixture
async def api(tmp_path):
    store = Store(tmp_path / "api.db")
    app = create_app(start_bench=False, store=store)
    store.create_exploration("20261224-120000-abcdef", "http://x.test/", {})
    store.update_exploration("20261224-120000-abcdef", status="finished",
                             result={"focus": {"findings": [], "order": {"flags": [
                                 {"id": "FO-1", "kind": "jump", "n": 4, "state": "S0", "url": "http://x.test/",
                                  "text": "One Tab press moves far"}]}}})
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver",
                                 headers={"X-AccessPath-Token": app.state.api_token}) as c:
        yield c, store


async def test_review_queue_round_trip_and_exports(api) -> None:
    c, store = api
    eid = "20261224-120000-abcdef"
    assert (await c.get(f"/api/explorations/{eid}/reviews")).json() == {"reviews": {}}
    r = await c.put(f"/api/explorations/{eid}/reviews/order:FO-1", json={"verdict": "passes", "note": " fine ", "label": "Focus order: press 4"})
    assert r.status_code == 200 and r.json()["review"]["note"] == "fine"
    got = (await c.get(f"/api/explorations/{eid}/reviews")).json()["reviews"]
    assert got["order:FO-1"]["verdict"] == "passes"
    # The engine's results are untouched.
    assert "reviews" not in (store.get_exploration(eid)["result"] or {})
    data = (await c.get(f"/api/explorations/{eid}/export.json")).json()
    assert data["reviews"]["order:FO-1"]["verdict"] == "passes"
    rows = list(csv.reader(io.StringIO((await c.get(f"/api/explorations/{eid}/export.csv")).text)))
    hows = [row[5] for row in rows[1:]]
    assert "focus order" in hows and "person review" in hows
    # Clearing the verdict and the note removes the item.
    await c.put(f"/api/explorations/{eid}/reviews/order:FO-1", json={"verdict": None, "note": ""})
    assert (await c.get(f"/api/explorations/{eid}/reviews")).json() == {"reviews": {}}


async def test_review_queue_rejects_bad_input(api) -> None:
    c, _ = api
    eid = "20261224-120000-abcdef"
    assert (await c.put(f"/api/explorations/{eid}/reviews/bad%20id!", json={"verdict": "passes"})).status_code == 400
    assert (await c.put(f"/api/explorations/{eid}/reviews/x", json={"verdict": "maybe"})).status_code == 422
    assert (await c.put("/api/explorations/20990101-000000-ffffff/reviews/x", json={"verdict": "passes"})).status_code == 404
