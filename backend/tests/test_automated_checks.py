"""Automated WCAG checks (axe-core): read back from the runs' stored results, grouped, kept apart from the agents'
verdicts. Synthetic data only."""

from __future__ import annotations

import json

import httpx

from accesspath.api.app import create_app
from accesspath.scan.automated import summarize
from accesspath.storage import Store

CONTRAST = {"id": "color-contrast", "impact": "serious", "help": "Elements must meet minimum color contrast ratio thresholds",
            "helpUrl": "https://dequeuniversity.com/rules/axe/4.10/color-contrast", "tags": ["cat.color", "wcag2aa", "wcag143"],
            "nodes": [{"target": [".hdr > a.cta"], "html": "<a class=\"cta\">Donate</a>"},
                      {"target": ["footer p"], "html": "<p>Fine print</p>"}]}
ALT = {"id": "image-alt", "impact": "critical", "help": "Images must have alternative text", "helpUrl": "",
       "tags": ["cat.text-alternatives", "wcag2a", "wcag111"], "nodes": [{"target": ["img.logo"], "html": "<img class=\"logo\">"}]}
REGION = {"id": "region", "impact": "moderate", "help": "All page content should be contained by landmarks", "helpUrl": "",
          "tags": ["cat.keyboard", "best-practice"], "nodes": [{"target": ["div.x"], "html": "<div class=\"x\">"}]}


def _runs() -> list[list[dict]]:
    return [
        [{"state": "initial", "url": "https://site.test/", "violations": [CONTRAST, ALT, REGION]},
         {"state": "step", "url": "https://site.test/#menu", "violations": [CONTRAST]}],
        [{"state": "initial", "url": "https://site.test/donate", "violations": [CONTRAST]},
         {"state": "initial", "url": "about:blank", "violations": [ALT]},
         {"state": "initial", "url": "https://site.test/broken", "violations": [], "error": "page closed"}],
    ]


def test_wcag_rules_are_grouped_each_element_once_with_criteria_and_a_fix() -> None:
    out = summarize(_runs())
    assert out["available"] and out["tool"] == "axe-core"
    assert out["pages_checked"] == ["https://site.test/", "https://site.test/donate"]
    # Most severe first; axe best-practice rules are not WCAG requirements and are only listed as omitted.
    assert [r["rule"] for r in out["rules"]] == ["image-alt", "color-contrast"]
    assert out["best_practice_rules_omitted"] == ["region"]
    alt, contrast = out["rules"]
    assert alt["level"] == "A" and alt["criteria"][0]["id"] == "1.1.1" and alt["criteria"][0]["name"] == "Non-text Content"
    assert alt["criteria"][0]["url"].endswith("/non-text-content") and "alt" in alt["fix"]
    # The same element on several pages (and states) is one element, with its pages.
    assert contrast["element_count"] == 2 and out["element_count"] == 3
    cta = next(e for e in contrast["elements"] if e["selector"] == ".hdr > a.cta")
    assert cta["pages"] == ["https://site.test/", "https://site.test/donate"]
    assert contrast["level"] == "AA" and contrast["criteria"][0]["id"] == "1.4.3" and "4.5:1" in contrast["fix"]


def test_an_audit_without_stored_results_has_none() -> None:
    out = summarize([[], [{"url": "about:blank", "violations": [ALT]}]])
    assert not out["available"] and out["rules"] == [] and out["element_count"] == 0


async def test_the_endpoint_reads_only_the_audits_own_runs(tmp_path) -> None:
    store = Store(tmp_path / "a.db")
    store.create_exploration("20261221-000000-aaaaaa", "https://site.test/", {})
    store.update_exploration("20261221-000000-aaaaaa", status="finished")
    for i, (parent, states) in enumerate([("20261221-000000-aaaaaa", _runs()[0]), ("20261221-000000-bbbbbb", _runs()[1])]):
        rid = f"20261221-00000{i}-run{i:03d}"
        store.create_run(rid, kind="differential", task={"id": "t"}, execution_mode="ai", scenario_id=None, variant=None,
                         parent_id=parent)
        store.update(rid, report_json=json.dumps({"standard": {"axe_states": states}, "keyboard": {"axe_states": []}}))
    app = create_app(start_bench=False, store=store)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver",
                                 headers={"X-AccessPath-Token": app.state.api_token}) as c:
        r = await c.get("/api/explorations/20261221-000000-aaaaaa/automated-checks")
        assert r.status_code == 200
        body = r.json()
        assert body["pages_checked"] == ["https://site.test/"] and {x["rule"] for x in body["rules"]} == {"image-alt", "color-contrast"}
        assert (await c.get("/api/explorations/20261221-000000-zzzzzz/automated-checks")).status_code == 404
