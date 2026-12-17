"""Repair verification on a real site's shapes (live bito.ai, dev data), on synthetic fixtures.

benchmark/sites/t9-kfg/repair-menu: header menu anchors without an address (one a CSS hover menu behind a theme's
generic "a:hover" rule, one opened by a script under the pointer only), a passing disclosure, and a share control that
answers real pointer presses only (no catalog transform can make it a keyboard control).
benchmark/sites/t9-kfg/repair-icons: a row of logos that show their names in tooltips under the pointer (not
focusable), and a headline that turns its word when attention reaches the hero (a press inside it, or focus).

Checked here:
* the task repair loop finds the hover container from a :hover rule that SHOWS something (not "a:hover") or, with no
  such rule, the element that holds the hidden menu, and verifies both menu tasks without any model call;
* the regression sweep: control runs (a task failing without the overlay too is not the overlay's doing), second runs,
  AI-judged tasks, and one sweep per overlay;
* the keyboard graph's findings are repaired and verified by the probe that found them, with the pointer outcome
  unchanged; a control no catalog transform can fix stays unverified;
* what is shown on a copy of the page without the action (content the site's delayed scripts show seconds after the
  first input) is not among what an icon's click showed: its hover and its click are one finding.
"""

from __future__ import annotations

import pytest

from accesspath.browser.executor import CancelToken
from accesspath.browser.session import authorized_origins
from accesspath.config import get_settings
from accesspath.repair import sandbox
from accesspath.repair.transforms import RepairSpecError, overlay_script, page_scope


# ----------------------------------------------------------------------------------------------- sweep (no browser)

class _Status:
    def __init__(self, v: str) -> None:
        self.value = v


class _Trace:
    def __init__(self, status: str) -> None:
        self.status = _Status(status)


class _Rep:
    n = 0

    def __init__(self, verdict: str, mouse: str = "completed") -> None:
        _Rep.n += 1
        self.run_id = f"r{_Rep.n}"
        self.verdict = verdict
        self.verdict_reason = verdict
        self.standard = _Trace(mouse)


class _Opt:
    ai_keyboard = True


class _Pipe:
    """Differential runs scripted per (workflow, with overlay?): a queue of reports each."""

    def __init__(self, script: dict[tuple[str, bool], list[_Rep]], ai: list[bool] | None = None) -> None:
        self.script = script
        self.calls: list[tuple[str, bool]] = []
        self.cancel = CancelToken()
        self.opt = _Opt()
        self.ai = list(ai or [])

    async def _differential(self, wf, kind, init_scripts=None, screenshots=None):  # noqa: ANN001
        key = (wf.name, bool(init_scripts))
        self.calls.append(key)
        return self.script[key].pop(0)

    def over_cost(self, reserve: bool = True) -> bool:  # noqa: ARG002
        return False

    async def _ai_keyboard(self, wf, rep, init_scripts=None, cancel=None):  # noqa: ANN001, ARG002
        return {"same_outcome": self.ai.pop(0)}


class _Wf:
    def __init__(self, name: str) -> None:
        self.name = name
        self.id = name


def _passing(*names: str, ai: tuple[str, ...] = ()) -> tuple[list[dict], dict]:
    recs = [{"workflow": {"id": n}, "verdict": "no_barrier",
             **({"keyboard_ai": {"same_outcome": True}} if n in ai else {})} for n in names]
    return recs, {n: _Wf(n) for n in names}


async def test_a_task_failing_without_the_overlay_too_is_not_a_regression() -> None:
    passing, wfs = _passing("faq", "stale")
    pipe = _Pipe({("faq", True): [_Rep("no_barrier")], ("stale", True): [_Rep("inconclusive", "ambiguous")],
                  ("stale", False): [_Rep("inconclusive", "ambiguous")]})
    out = await sandbox.regression_sweep(pipe, "/*o1*/", passing, wfs, "1")
    assert [x["regressed"] for x in out] == [False, False]
    assert "fails without the overlay too" in out[1]["not_attributable"]
    assert pipe.calls == [("faq", True), ("stale", True), ("stale", False)]


async def test_a_task_passing_without_the_overlay_must_pass_again_with_it() -> None:
    passing, wfs = _passing("flaky", "broken")
    pipe = _Pipe({("flaky", True): [_Rep("inconclusive", "ambiguous"), _Rep("no_barrier")],
                  ("flaky", False): [_Rep("no_barrier")],
                  ("broken", True): [_Rep("barrier_confirmed"), _Rep("barrier_confirmed")],
                  ("broken", False): [_Rep("no_barrier")]})
    out = await sandbox.regression_sweep(pipe, "/*o2*/", passing, wfs, "1")
    assert out[0]["regressed"] is False and "second run" in out[0]["verified_by"]
    assert out[1]["regressed"] is True and out[1]["control"]["passes"] is True and out[1]["second_run"]["regressed"]


async def test_an_ai_judged_task_regresses_when_the_ai_keyboard_user_no_longer_reaches_the_outcome() -> None:
    passing, wfs = _passing("tabs", "help", ai=("tabs", "help"))
    pipe = _Pipe({("tabs", True): [_Rep("barrier_confirmed")], ("help", True): [_Rep("barrier_confirmed")]},
                 ai=[True, False])
    out = await sandbox.regression_sweep(pipe, "/*o3*/", passing, wfs, "1")
    assert out[0]["regressed"] is False and out[0]["verified_by"] == "ai_keyboard_user"
    # Mouse user completed, AI keyboard user failed WITH the overlay: a regression, no control run.
    assert out[1]["regressed"] is True and "control" not in out[1]
    assert ("help", False) not in pipe.calls


async def test_one_sweep_per_overlay_and_a_bounded_number_of_extra_runs() -> None:
    names = [f"t{i}" for i in range(4)]
    passing, wfs = _passing(*names)
    script = {}
    for n in names:
        script[(n, True)] = [_Rep("inconclusive", "ambiguous")] * 3
        script[(n, False)] = [_Rep("no_barrier")]
    pipe = _Pipe(script)
    out = await sandbox.regression_sweep(pipe, "/*o4*/", passing, wfs, "1")
    extra = [c for c in pipe.calls if not c[1]] + [c for c in pipe.calls if c[1]][4:]
    assert len(extra) <= sandbox.SWEEP_EXTRA_RUNS
    assert all(x["regressed"] for x in out)  # beyond the extra runs, a failure is a regression
    n = len(pipe.calls)
    again = await sandbox.regression_sweep(pipe, "/*o4*/", passing, wfs, "2")
    assert len(pipe.calls) == n and all(x.get("reused") for x in again)
    assert [x["regressed"] for x in again] == [x["regressed"] for x in out]


# ----------------------------------------------------------------------------------------------- what appeared anyway


def _edge(shown: list[str]):
    from accesspath.explore.graph import Edge

    return Edge(id="E1", source="S0", kind="reveal", how="click", control_fp="#logos > li:nth-of-type(2)", label="",
                role="li", shown_fps=shown, note="control never received focus with Tab")


def _crawler(visible_now: list[str]):
    from accesspath.explore.crawler import CrawlLimits, Crawler

    c = Crawler("http://127.0.0.1:1/sites/x/home", {"http://127.0.0.1:1"}, "/sites/", CrawlLimits())

    async def vis(_page):  # noqa: ANN001, ANN202
        return list(visible_now)

    c._visible = vis  # type: ignore[method-assign]
    return c


TIP, FAQ_ICON = "#logos > li:nth-of-type(2) > span:nth-of-type(2)", "#faq-title-1 > span > span:nth-of-type(2)"


async def test_controls_shown_on_a_copy_without_the_action_are_not_its_outcome() -> None:
    """bito.ai: the site's delayed scripts open the first FAQ item seconds after the first input; a logo's click probe
    measured before and after it, and kept the FAQ item's icon among what the click showed. On the keyboard copy (no
    pointer action) the icon is shown before any key: not the click's outcome, so click and hover show the same."""
    e = _edge([TIP, FAQ_ICON])
    idle = await _crawler([])._idle_control(None, e, [FAQ_ICON], reached=True)
    assert idle == {FAQ_ICON} and e.shown_fps == [TIP] and "without the action" in e.note
    # Tab never reached the control: what the page shows at the end of the Tab sweep came without it too.
    e = _edge([TIP, FAQ_ICON])
    assert await _crawler([FAQ_ICON])._idle_control(None, e, [], reached=False) == {FAQ_ICON}
    assert e.shown_fps == [TIP]


async def test_nothing_is_dropped_when_it_would_be_all_the_action_showed_or_focus_may_have_shown_it() -> None:
    e = _edge([TIP, FAQ_ICON])
    assert await _crawler([TIP, FAQ_ICON])._idle_control(None, e, [], reached=False) == set()
    assert e.shown_fps == [TIP, FAQ_ICON]
    # The control was reached: what keys showed after reaching it may be its own outcome (only `vis0` counts).
    e = _edge([TIP, FAQ_ICON])
    assert await _crawler([FAQ_ICON])._idle_control(None, e, [], reached=True) == set()
    assert e.shown_fps == [TIP, FAQ_ICON]


def test_hover_and_click_merge_when_one_saw_content_the_page_shows_anyway() -> None:
    """bito.ai (second audit): a help beacon the site's delayed scripts show ~1.2 s after the first input landed inside
    one logo's hover probe; the same beacon was seen after an input that targets nothing elsewhere in the state. Left
    out of the comparison, the logo's hover and click show the same tooltip: one finding."""
    from accesspath.explore.kfg import merge_same_outcome

    beacon = [f"#beacon-container > div > div > div > iframe >>> #beacon-container > div > button > span:nth-of-type({i})"
              for i in (1, 2)]
    hover, click = _edge([TIP] + beacon), _edge([TIP])
    hover.id, hover.how, click.id = "E9", "hover", "E10"

    def rec(e):  # noqa: ANN001, ANN202
        return {"verdict": "barrier_confirmed", "verdict_reason": "control never received focus with Tab",
                "workflow": {"id": f"kfg-{e.id}", "name": f"Show what 'li' reveals (by {e.how})", "state": "S0",
                             "steps": [{"anchor": e.control_fp}]},
                "kfg": {"edge": e.id, "how": e.how, "kind": "reveal"}}

    out = [rec(hover), rec(click)]
    merge_same_outcome(out, {"E9": hover, "E10": click})
    assert len(out) == 2  # without the evidence: two findings (the defect)
    out = [rec(hover), rec(click)]
    merge_same_outcome(out, {"E9": hover, "E10": click}, {"S0": set(beacon)})
    assert len(out) == 1 and out[0]["kfg"]["same_outcome"][0]["edge"] == "E10"
    # Content the page shows anyway is never all an outcome holds: a tooltip that is itself in the set still compares.
    out = [rec(hover), rec(click)]
    merge_same_outcome(out, {"E9": hover, "E10": click}, {"S0": {TIP}})
    assert len(out) == 2


async def test_idle_controls_are_recorded_for_the_state() -> None:
    c = _crawler([])
    await c._idle_control(None, _edge([TIP, FAQ_ICON]), [FAQ_ICON], reached=True)
    assert c.shown_anyway == {"S0": {FAQ_ICON}}


def test_page_scope_and_scoped_overlay() -> None:
    assert page_scope("https://Example.org:443/a/b/?run=x#f") == "https://example.org/a/b"
    assert page_scope("http://127.0.0.1:8995/sites/x/y?run=1") == "http://127.0.0.1:8995/sites/x/y"
    js = overlay_script([{"transform": "make_button", "selector": "#a", "params": {}}], page="https://example.org/a")
    assert 'const PAGE = "https://example.org/a";' in js
    assert "const PAGE = null;" in overlay_script([{"transform": "make_button", "selector": "#a", "params": {}}])
    with pytest.raises(RepairSpecError):
        overlay_script([{"transform": "make_button", "selector": "#a", "params": {}}], page="javascript:alert(1)")


def test_placeholders_in_untrusted_values_do_not_reach_the_other_value() -> None:
    """A selector (a site's class name) holding "__PAGE__", or a page path holding "__CONFIG__", stays inside its own
    JSON string: one substitution pass."""
    js = overlay_script([{"transform": "make_button", "selector": ".x__PAGE__y", "params": {}}],
                        page="https://example.org/__CONFIG__")
    assert '"selector": ".x__PAGE__y"' in js
    assert 'const PAGE = "https://example.org/__CONFIG__";' in js


def test_a_sweep_needs_one_task_passing_with_the_overlay() -> None:
    clean = {"workflow": "a", "regressed": False}
    excused = {"workflow": "b", "regressed": False, "not_attributable": "fails without the overlay too"}
    second = {"workflow": "c", "regressed": False, "verified_by": "a second run with the overlay"}
    assert sandbox.sweep_clean([]) is True  # nothing to sweep: as before
    assert sandbox.sweep_clean([clean, {"workflow": "d", "regressed": True}]) is False
    assert sandbox.sweep_clean([excused, excused]) is False
    entry: dict = {}
    assert sandbox.sweep_clean([excused, excused], entry) is False and entry["sweep_inconclusive"]
    entry = {}
    assert sandbox.sweep_clean([clean, excused, second], entry) is True
    assert entry["sweep_caveats"] == {"swept": 3, "not_attributable": 1, "passed_on_second_run": 1}
    assert "sweep_inconclusive" not in entry


# ----------------------------------------------------------------------------------------------- browser


def _url(page: str) -> str:
    return f"{get_settings().bench_origin}/sites/t9-kfg/{page}"


@pytest.mark.browser
async def test_hover_container_comes_from_a_rule_that_shows_something(bench_server, browser_manager) -> None:
    """The theme's "a:hover" (every link) is not the menu's container; ".has-sub:hover > .sub" is. With no CSS rule (a
    script opens the menu on mouseenter), the list item that holds the hidden submenu is."""
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        await page.goto(_url("repair-menu"))
        prod = await page.evaluate(sandbox.HOVER_JS, ["#products-item > a", []])
        res = await page.evaluate(sandbox.HOVER_JS, ["#resources-item > a", []])
        res_li = await page.evaluate(sandbox.HOVER_JS, ["#resources-item", []])  # the item itself (a graph finding's)
        await page.goto(_url("repair-icons"))
        icon = await page.evaluate(sandbox.HOVER_JS, ["#hero > ul > li:nth-of-type(2)", []])
    assert prod["container"] == ".has-sub" and not prod["by_script"], prod
    assert res["container"] == "#resources-item" and res["by_script"], res
    assert res_li["container"] == "#resources-item" and res_li["by_script"], res_li
    assert icon["container"] == ".logos li", icon


@pytest.mark.browser
async def test_scoped_overlay_applies_on_its_page_only(bench_server, browser_manager) -> None:
    spec = [{"transform": "make_button", "selector": "#share", "params": {}}]
    js = overlay_script(spec, page=page_scope(_url("repair-menu")))
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True,
                                                init_scripts=[js]) as (_c, page, _l):
        await page.goto(_url("repair-menu") + "?run=scope1")
        await page.wait_for_timeout(300)
        assert await page.evaluate("() => document.getElementById('share').tabIndex") == 0
    other = overlay_script(spec, page=page_scope(_url("repair-icons")))
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True,
                                                init_scripts=[other]) as (_c, page, _l):
        await page.goto(_url("repair-menu"))
        await page.wait_for_timeout(300)
        assert await page.evaluate("() => document.getElementById('share').tabIndex") == -1
    # A site that routes in the page: the scope is checked each time the overlay applies, not once at load.
    spa = overlay_script(spec, page=page_scope(_url("repair-menu") + "/routed"))
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True,
                                                init_scripts=[spa]) as (_c, page, _l):
        await page.goto(_url("repair-menu"))
        await page.wait_for_timeout(300)
        assert await page.evaluate("() => document.getElementById('share').tabIndex") == -1
        await page.evaluate("() => { history.pushState({}, '', location.pathname + '/routed');"
                            " document.body.appendChild(document.createElement('div')); }")
        await page.wait_for_timeout(300)
        assert await page.evaluate("() => document.getElementById('share').tabIndex") == 0


@pytest.mark.browser
async def test_icon_overlay_adds_one_named_stop_per_icon(bench_server, browser_manager) -> None:
    """open_on_focus on each logo plus make_button on it: one tab stop per logo (not a second, nameless one on its icon),
    named by its tooltip's words, also when the site shows one tooltip by itself while the overlay first runs (live
    bito.ai). The repair check (graph.STOPS_JS) sees the same."""
    from accesspath.repair.graph import STOPS_JS

    shown_at_load = ("document.addEventListener('DOMContentLoaded', () => { const t = document.querySelectorAll('.logos .tip')[2];"
                     " t.style.visibility = 'visible'; setTimeout(() => { t.style.visibility = ''; }, 800); });")
    scope = page_scope(_url("repair-icons"))
    both = [{"transform": "open_on_focus", "selector": ".logos li", "params": {}},
            {"transform": "make_button", "selector": "#hero > ul > li", "params": {}}]
    names = ["Synthetic Quill", "Synthetic Lathe", "Synthetic Kiln", "Synthetic Loom"]
    for specs in (both, both[:1]):
        async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True,
                                                    init_scripts=[shown_at_load, overlay_script(specs, page=scope)]) as (_c, page, _l):
            await page.goto(_url("repair-icons"))
            await page.wait_for_timeout(4300)
            stops = await page.evaluate(STOPS_JS)
            assert [x["name"] for x in stops] == names, (specs, stops)
            assert all(x["role"] == "button" and not x["inside"] for x in stops), stops
            await page.mouse.move(1, 1)
            hits = []
            for _ in range(12):
                await page.keyboard.press("Tab")
                hits.append(await page.evaluate("() => [...document.querySelectorAll('.logos li')].findIndex((li) => li.contains(document.activeElement))"))
            i = hits.index(0)
            lap = []
            for h in hits[i:]:  # the first pass through the logos (Tab wraps around a short page)
                if h < 0:
                    break
                lap.append(h)
            assert lap == [0, 1, 2, 3], (specs, hits)


# ----------------------------------------------------------------------------------------------- repairs, end to end


class _NoAI:
    name, model = "none", "none"

    async def complete(self, *a, **k):  # noqa: ANN002, ANN003, ANN201
        from accesspath.llm.base import LLMError

        raise LLMError("no model in this test: repairs must come from the catalog candidates")


def _pipe(page: str):
    from accesspath.explore.pipeline import ExplorationPipeline, ExploreOptions
    from accesspath.llm.client import LLMClient

    return ExplorationPipeline("t-real-repair", _url(page), LLMClient(_NoAI()),
                               ExploreOptions(ai_keyboard=False, screenshots="none", source_repair=False))


def _wf(i: str, name: str, step: dict, text: str):
    from accesspath.explore.discover import DiscoveredWorkflow
    from accesspath.models import TaskStep

    return DiscoveredWorkflow(id=i, name=name, goal=name, state="S0", start_url=_url("repair-menu"),
                              steps=[TaskStep(**step)], completion_text=text)


async def _record(pipe, wf) -> dict:  # noqa: ANN001
    rep = await pipe._differential(wf, "initial")
    return {"workflow": wf.model_dump(), "run_id": rep.run_id, "verdict": rep.verdict,
            "confirmed": rep.verdict == "barrier_confirmed", "_report": rep, "_repeat": None}


@pytest.mark.browser
async def test_menu_task_repairs_verify_from_the_catalog_without_a_model(bench_server, browser_manager) -> None:
    """The Products and Resources menu tasks (live bito.ai: both hit the repair deadline) are repaired by the hover
    candidate alone: open_on_focus on the container a :hover rule that shows the menu names (".has-sub", not the
    theme's "a:hover"), or on the item a script opens; the passing FAQ is swept and has not regressed; a task that fails
    without the overlay too is not counted against it."""
    from accesspath.repair.sandbox import repair_workflow

    pipe = _pipe("repair-menu")
    prod = _wf("w-prod", "Open the Products menu", {"action": "hover", "target": "Products"}, "Synthetic code reviewer")
    res = _wf("w-res", "Open the Resources menu", {"action": "hover", "target": "Resources"}, "Synthetic field notes")
    faq = _wf("w-faq", "Read the free plan answer", {"action": "activate", "target": "Is the synthetic reviewer free?"},
              "The synthetic reviewer is free for small synthetic teams.")
    stale = _wf("w-stale", "Open the synthetic archive", {"action": "activate", "target": "Synthetic archive"},
                "Synthetic archive opened")
    by_id = {w.id: w for w in (prod, res, faq, stale)}
    results = [await _record(pipe, w) for w in (prod, res, faq)]
    assert [r["verdict"] for r in results] == ["barrier_confirmed", "barrier_confirmed", "no_barrier"]
    results.append({"workflow": stale.model_dump(), "run_id": "", "verdict": "no_barrier", "confirmed": False})
    for r, container in zip(results[:2], (".has-sub", "#resources-item")):
        rec = await repair_workflow(pipe, r, results, by_id)
        r["repair"] = rec
        assert rec["verified"], rec
        ok = rec["attempts"][-1]
        assert ok["origin"] == "candidate:hover"
        assert {"transform": "open_on_focus", "selector": container, "params": {}} in ok["specs"]
        sweep = {s["workflow"]: s for s in ok["regression_sweep"]}
        assert sweep["Read the free plan answer"]["regressed"] is False
        assert sweep["Open the synthetic archive"]["regressed"] is False
        assert "without the overlay too" in sweep["Open the synthetic archive"]["not_attributable"]
        assert pipe.client.ledger.summary().get("calls", 0) == 0


async def _crawl(page: str, states: int = 1):
    from accesspath.explore import kfg
    from accesspath.explore.crawler import CrawlLimits, Crawler

    c = Crawler(_url(page), authorized_origins(), "/sites/", CrawlLimits(max_states=states, max_depth=1, time_budget_s=400))
    await c.run()
    return c, await kfg.graph_verdicts(c)


@pytest.mark.browser
async def test_graph_findings_are_repaired_and_verified_by_the_probe_that_found_them(bench_server, browser_manager) -> None:
    """Keyboard-graph findings on header menu items and a share control: the probe that found each barrier is run
    again with a page-scoped overlay. The menus verify (the pointer still shows the same items; Tab reaches the item and
    focus shows them); the share control, which answers real pointer presses only, does not: the keyboard still fails."""
    from accesspath.repair.graph import repair_graph_finding

    c, found = await _crawl("repair-menu")
    by_anchor = {f["workflow"]["steps"][0]["anchor"]: f for f in found if f["confirmed"]}
    assert {"#products-item", "#resources-item", "#share"} <= set(by_anchor)
    pipe = _pipe("repair-menu")
    pipe.crawler = c
    faq = _wf("w-faq", "Read the free plan answer", {"action": "activate", "target": "Is the synthetic reviewer free?"},
              "The synthetic reviewer is free for small synthetic teams.")
    found.append(await _record(pipe, faq))
    assert found[-1]["verdict"] == "no_barrier"
    want = {"#products-item": ".has-sub", "#resources-item": "#resources-item"}
    for anchor, container in want.items():
        rec = await repair_graph_finding(pipe, by_anchor[anchor], found, {"w-faq": faq})
        assert rec["verified"], rec
        assert rec["specs"] == [{"transform": "open_on_focus", "selector": container, "params": {}}]
        assert rec["page_scope"] == page_scope(_url("repair-menu"))
        probe = rec["attempts"][-1]["probe"]
        assert probe["pointer_same"] and probe["keyboard_reachable"] and probe["keyboard_ok"], probe
        assert [s["workflow"] for s in rec["attempts"][-1]["regression_sweep"]] == ["Read the free plan answer"]
        assert not any(s["regressed"] for s in rec["attempts"][-1]["regression_sweep"])
    share = await repair_graph_finding(pipe, by_anchor["#share"], found, {"w-faq": faq})
    assert share["verified"] is False and share["attempts"], share
    assert all(not a["probe"]["passed"] for a in share["attempts"])
    assert all(not a["regression_sweep"] for a in share["attempts"])  # no sweep for a repair the probe rejected
    # The crawl's own records are as they were.
    assert by_anchor["#share"]["kfg"]["edge"] in {e.id for e in c.graph.edges}


@pytest.mark.browser
async def test_icon_hover_and_click_are_one_finding_and_its_repair_verifies(bench_server, browser_manager) -> None:
    """A row of logos with hover tooltips, under a headline that turns its word when attention reaches the hero, above a
    FAQ whose delayed scripts open its first answer after the first input. Each logo is ONE finding (its click and its
    hover show the same tooltip), and the tooltips are repaired by open_on_focus on every logo (".logos li"), verified
    by the probe: Tab reaches the logo, focus shows its name, and the pointer still shows it."""
    from accesspath.repair.graph import repair_graph_finding

    c, found = await _crawl("repair-icons")
    logos = [f for f in found if f["confirmed"] and f["workflow"]["steps"][0]["anchor"].startswith("#hero > ul > li")]
    anchors = [f["workflow"]["steps"][0]["anchor"] for f in logos]
    assert len(anchors) == len(set(anchors)) >= 2, anchors  # one finding per logo: hover and click merged
    for f in logos:
        assert {m["how"] for m in f["kfg"].get("same_outcome") or []} | {f["kfg"]["how"]} == {"click", "hover"}, f["kfg"]
    pipe = _pipe("repair-icons")
    pipe.crawler = c
    rec = await repair_graph_finding(pipe, logos[1], found, {})
    assert rec["verified"], rec
    assert rec["specs"] == [{"transform": "open_on_focus", "selector": ".logos li", "params": {}}]
    assert rec["attempts"][-1]["probe"]["pointer_same"] is True
