"""Phase 9: the keyboard flow graph (classification, scheduling, key repertoire, goal reachability, graph verdicts).

Synthetic fixtures only (benchmark/sites/t9-kfg)."""

from __future__ import annotations

import pytest

from accesspath.browser.session import authorized_origins
from accesspath.config import get_settings
from accesspath.explore import kfg
from accesspath.explore.crawler import CrawlLimits, Crawler


def _crawler(path: str, **limits) -> Crawler:
    return Crawler(get_settings().bench_origin + path, authorized_origins(), "/sites/", CrawlLimits(**limits))


def _by_name(findings, words: str):
    return [f for f in findings if words in f["workflow"]["name"]]


class _C:  # a snapshot control, for the classifier alone
    def __init__(self, **kw):
        self.tag, self.href, self.role, self.candidate_kind, self.pointer_only = "div", None, "", None, False
        self.evidence = {}
        self.__dict__.update(kw)


def test_the_classifier_reads_only_page_evidence() -> None:
    link = _C(tag="a", href="https://x.test/a")
    assert kfg.classify(link, True, True)[0] == kfg.PROVEN
    # A link with a script on it, or one Tab never reached, is not proven.
    assert kfg.classify(_C(tag="a", href="https://x.test/a", evidence={"activate": ["click"]}), True, True)[0] != kfg.PROVEN
    assert kfg.classify(link, False, True)[0] != kfg.PROVEN
    assert kfg.classify(_C(evidence={"activate": ["click"]}, pointer_only=True), False, False)[0] == kfg.UNREACHABLE
    assert kfg.classify(_C(evidence={"activate": ["click"]}), True, False)[0] == kfg.INERT
    assert kfg.classify(_C(evidence={"activate": ["click"], "keys": ["keydown"]}), True, False)[0] != kfg.INERT
    assert kfg.classify(_C(tag="span", evidence={"hover": ["mouseenter"]}), None, False)[0] == kfg.HOVER


@pytest.mark.browser
async def test_plain_links_cost_no_probe_and_a_late_pointer_control_is_still_probed(bench_server, browser_manager) -> None:
    c = _crawler("/sites/t9-kfg/many-links", max_states=8, max_depth=1, time_budget_s=150)
    g = await c.run()
    proven = [e for e in g.edges if "not probed" in (e.note or "")]
    assert len(proven) >= 30 and all(e.keyboard_ok for e in proven)
    # The topic pages are explored from the links' addresses.
    assert {s.url.rsplit("/", 1)[-1] for s in g.states} >= {"topic-0", "topic-1", "topic-2", "topic-3"}
    # The help icon after forty links is probed (a suspect is never cut by the per-state budget) and confirmed.
    found = await kfg.graph_verdicts(c)
    conf = [f for f in found if f["verdict"] == "barrier_confirmed"]
    assert len(conf) == 1 and "(?)" in conf[0]["workflow"]["name"], [(f["verdict"], f["workflow"]["name"]) for f in found]


@pytest.mark.browser
async def test_graph_verdicts_confirm_report_dependents_and_clear_reachable_goals(bench_server, browser_manager) -> None:
    c = _crawler("/sites/t9-kfg/controls", max_states=8, max_depth=0, time_budget_s=150)
    g = await c.run()
    found = await kfg.graph_verdicts(c)
    verdict = {f["workflow"]["name"]: f["verdict"] for f in found}
    # Focusable but inert (click handler, no key handler): confirmed.
    assert _by_name(found, "Show balance") and _by_name(found, "Show balance")[0]["verdict"] == "barrier_confirmed", verdict
    # The same control with a key handler: keyboard-operable, never a finding.
    assert not [f for f in _by_name(found, "Show plan") if f["verdict"] == "barrier_confirmed"], verdict
    # Never focusable: confirmed; the button inside what it opens is its dependent, not a second root.
    assert _by_name(found, "Open settings")[0]["verdict"] == "barrier_confirmed", verdict
    dark = _by_name(found, "dark theme")
    assert dark and dark[0]["verdict"] == "dependent", verdict
    # A hover tip whose words a keyboard user reads in the disclosure: no barrier, with the route.
    tip = [f for f in found if f["workflow"]["steps"][0]["action"] == "hover"]
    assert tip and all(f["verdict"] == "no_barrier" and "same words" in f["verdict_reason"] for f in tip), verdict
    assert len([f for f in found if f["verdict"] == "barrier_confirmed"]) == 2, verdict


@pytest.mark.browser
async def test_composites_late_layers_scroll_and_partly_covered_controls(bench_server, browser_manager) -> None:
    """Research-driven cases (WAI-ARIA APG, Playwright actionability, KAFE's visible-set states): options of a list box
    that keeps focus on itself (aria-activedescendant) are keyboard-operable; a consent modal that arrives after load is
    dismissed before measuring; what scrolling alone shows (a sticky bar) is no control's outcome; a control whose
    centre is under a fixed header is clicked where it shows."""
    c = _crawler("/sites/t9-kfg/composite", max_states=6, max_depth=0, time_budget_s=200)
    await c.run()
    found = await kfg.graph_verdicts(c)
    conf = sorted(f["workflow"]["name"] for f in found if f["verdict"] == "barrier_confirmed")
    detail = "\n".join(f'{f["verdict"]} | {f["workflow"]["name"]} | {f["workflow"]["steps"][0]["anchor"]} | {f.get("verdict_reason", "")[:160]}' for f in found)
    # The list box's options: reached with the arrow keys on the list box, never a barrier.
    assert not [n for n in conf if any(w in n for w in ("Apple", "Pear", "Plum"))], detail
    # The footer span does nothing; the bar that scrolling shows is not its outcome.
    assert not [n for n in conf if "ABOUT US" in n], detail
    # Pointer-only controls are confirmed: the plain div, the hint icon (clicked after the late modal is dismissed),
    # and the X whose centre is under the header (clicked on its visible part).
    assert any("teal" in n for n in conf), detail
    assert any(n.startswith("Use 'X'") or "'X'" in n for n in conf), detail
    hint = [f for f in found if f["workflow"]["steps"][0]["anchor"].endswith("#hint") or "#hint" in f["workflow"]["steps"][0]["anchor"]]
    assert hint and hint[0]["verdict"] == "barrier_confirmed", detail


@pytest.mark.browser
async def test_controls_inside_a_pointer_only_state_are_tested_by_keyboard(bench_server, browser_manager) -> None:
    """A drawer that only the pointer opens: each control inside it is tested with the keyboard from inside the state
    (set up with the pointer). The pointer-only cross is a barrier of its own; the real button is only a dependent."""
    c = _crawler("/sites/t9-kfg/drawer", max_states=4, max_depth=1, time_budget_s=200)
    await c.run()
    found = await kfg.graph_verdicts(c)
    by = {f["workflow"]["name"]: f for f in found}
    detail = "\n".join(f'{f["verdict"]} | {f["workflow"]["name"]} | {f.get("verdict_reason", "")[:200]}' for f in found)
    conf = [n for n, f in by.items() if f["verdict"] == "barrier_confirmed"]
    assert any("Open bag" in n for n in conf), detail
    x = [f for n, f in by.items() if "'X'" in n]
    assert x and x[0]["verdict"] == "barrier_confirmed" and "only the pointer opens" in x[0]["verdict_reason"], detail
    assert not [n for n in conf if "Save for later" in n], detail
    # A key on the focusable opener changes the page (a log line) but opens nothing: the wishlist state is not taken as
    # reached, so its real button is not reported as unreachable.
    assert any("Open wishlist" in n for n in conf), detail
    assert not [n for n in conf if "Share wishlist" in n], detail


@pytest.mark.browser
async def test_styled_checkbox_focus_scroll_and_self_link_are_not_barriers(bench_server, browser_manager) -> None:
    """A styled overlay for a native check box (Space on the transparent input does the same), a text block whose
    click only scrolls its panel (focus), and a link to the page itself (a reload) are not barriers; a span that
    toggles on click alone is."""
    c = _crawler("/sites/t9-kfg/forms", max_states=6, max_depth=0, time_budget_s=200)
    await c.run()
    found = await kfg.graph_verdicts(c)
    detail = "\n".join(f'{f["verdict"]} | {f["workflow"]["name"]} | {f["workflow"]["steps"][0]["anchor"]} | {f.get("verdict_reason", "")[:160]}' for f in found)
    conf = [f for f in found if f["verdict"] == "barrier_confirmed"]
    anchors = [f["workflow"]["steps"][0]["anchor"] for f in conf]
    assert any(a.endswith("#gift") for a in anchors), detail
    # A span that changes the address 1.5 s after its click: seen as navigating (watched long enough), confirmed.
    late = [f for f in conf if f["workflow"]["steps"][0]["anchor"].endswith("#late")]
    assert late and late[0]["kfg"]["kind"] == "navigate", detail
    assert not any(a.endswith("#newsbox") for a in anchors), detail
    assert not any(a.endswith("#notes") for a in anchors), detail
    assert not [f for f in conf if "This page" in f["workflow"]["name"]], detail


@pytest.mark.browser
async def test_drawn_ids_and_unseen_elements_are_not_barriers(bench_server, browser_manager) -> None:
    """Rows whose ids carry a number drawn at each render (a real button removes a row inside a pointer-only editor):
    the keyboard's outcome is the same rows under other numbers, not a barrier. A click that only adds a script element
    to the head shows nothing to anyone. The pointer-only opener stays a barrier."""
    c = _crawler("/sites/t9-kfg/volatile", max_states=4, max_depth=1, time_budget_s=200)
    await c.run()
    found = await kfg.graph_verdicts(c)
    detail = "\n".join(f'{f["verdict"]} | {f["workflow"]["name"]} | {f.get("verdict_reason", "")[:200]}' for f in found)
    conf = [f["workflow"]["name"] for f in found if f["verdict"] == "barrier_confirmed"]
    assert any("Edit recipe" in n for n in conf), detail
    assert not [n for n in conf if "trash can" in n], detail
    assert not [n for n in conf if "Offers" in n], detail


@pytest.mark.browser
async def test_a_region_that_changes_by_itself_is_not_what_a_hover_shows(bench_server, browser_manager) -> None:
    """A carousel turns every second. A tooltip on a link with no address (out of the Tab order) is shown by hover
    alone: the carousel's next slide, shown meanwhile, is not what the hover revealed, and the tooltip is a barrier."""
    c = _crawler("/sites/t9-kfg/carousel", max_states=4, max_depth=1, time_budget_s=200)
    await c.run()
    found = await kfg.graph_verdicts(c)
    detail = "\n".join(f'{f["verdict"]} | {f["workflow"]["name"]} | {f.get("verdict_reason", "")[:200]}' for f in found)
    conf = [f["workflow"]["name"] for f in found if f["verdict"] == "barrier_confirmed"]
    assert any("hovering 'Synthetic Pass'" in n or ("'Synthetic Pass'" in n and "reveals" in n) for n in conf), detail
    # A button that does nothing: the slide shown meanwhile is not what it revealed.
    assert not [n for n in conf if "Search trips" in n or "trip" in n], detail
    assert not [f for f in found if "Search trips" in f["workflow"]["name"] and f["verdict"] != "no_barrier"], detail


async def test_graph_records_are_not_taken_for_replayable_tasks() -> None:
    """live10 innorater crashed with KeyError 'kfg-E4': after a task-level barrier was confirmed, the search for another
    route looked up every passing result as a replayable task, including the keyboard flow graph's control records."""
    from types import SimpleNamespace

    from accesspath.explore.discover import DiscoveredWorkflow
    from accesspath.explore.pipeline import ExplorationPipeline

    st = SimpleNamespace(id="S0", url="https://example.test/", path="/", title="Home", headings=[], controls=[],
                         keyboard_reached=True, reveal_fp=None)
    graph = SimpleNamespace(states=[st], state=lambda i: st, out_edges=lambda i: [])
    blocked = DiscoveredWorkflow(id="w1", name="Filter the portfolio", goal="Filter the portfolio", state="S0",
                                 start_url="https://example.test/", steps=[])
    stub = SimpleNamespace(crawler=SimpleNamespace(graph=graph, snapshots={}), client=None)
    r = {"workflow": blocked.model_dump(), "verdict": "barrier_confirmed", "confirmed": True}
    other = kfg._record(SimpleNamespace(id="E4", source="S0", label="Contact", role="a", how="click", kind="navigate",
                                        control_fp="#c"), SimpleNamespace(url="https://example.test/about"),
                        "no_barrier", "reached by keyboard", {})
    other["workflow"]["start_url"] = "https://example.test/about"
    await ExplorationPipeline.find_alternative(stub, r, [r, other], {"w1": blocked})
    assert r["alternative_search"]["candidates"] == []


def test_what_changes_by_itself_is_not_the_clicks_doing() -> None:
    """own_changes: a slide next to a slide that turned by itself is the page's motion; a slideshow's own arrow, a
    class the click put on the control, and a look the pointer alone gives are told apart."""
    from accesspath.explore.crawler import own_changes

    root = "body > main"
    show = f"{root} > #sale > #slides"
    by_itself = {f"{show} > div:nth-of-type(1)": {"a"}, f"{show} > div:nth-of-type(2)": {"b"},
                 f"{root} > #g1": {"zoom"}}
    # A click on a sibling section's background: the slides it "changed" are the slideshow's own turning.
    assert own_changes({f"{show} > div:nth-of-type(3)": "c", f"{show} > div:nth-of-type(1)": "a"},
                       f"{root} > #banner > #bg", by_itself) == []
    # The slideshow's arrow, next to the slide list: what it turns is its doing.
    assert own_changes({f"{show} > div:nth-of-type(3)": "c"}, f"{root} > #sale > button", by_itself) \
        == [f"{show} > div:nth-of-type(3)"]
    # A choice shown only by its look: nothing changes there by itself.
    amt = f"{root} > #amounts > div:nth-of-type(1)"
    assert own_changes({amt: "current"}, amt, by_itself) == [amt]
    # What the pointer alone does to the control (the same look with no press) is not the press's doing.
    assert own_changes({f"{root} > #g1": "zoom"}, f"{root} > #g1", by_itself) == []
    assert own_changes({f"{root} > #g1": "zoom selected"}, f"{root} > #g1", by_itself) == [f"{root} > #g1"]


@pytest.mark.browser
async def test_page_builder_blocks_slideshow_zoom_and_a_popup_trigger(bench_server, browser_manager) -> None:
    """live10 tpgarcdemo, synthetic: blocks with click listeners that do nothing, a slideshow that turns by itself, a
    gallery item that zooms under the pointer, and a focusable "More" (aria-haspopup) whose menu opens only under the
    pointer, with more suspects on the page than the per-state budget. Only "More" and the amount choice are barriers."""
    c = _crawler("/sites/t9-kfg/storefront", max_states=4, max_depth=1, time_budget_s=400)
    await c.run()
    found = await kfg.graph_verdicts(c)
    detail = "\n".join(f'{f["verdict"]} | {f["workflow"]["name"]} | {f["workflow"]["steps"][0]["anchor"]} | '
                       f'{f.get("verdict_reason", "")[:160]}' for f in found)
    conf = [f for f in found if f["verdict"] == "barrier_confirmed"]
    anchors = [f["workflow"]["steps"][0]["anchor"] for f in conf]
    assert any("#more" in a for a in anchors), detail
    assert any("amounts" in a for a in anchors), detail
    assert not [a for a in anchors if "#bg" in a or "#decor" in a or "tile" in a or "#g1" in a or "slides" in a], detail


def test_the_keyboard_must_make_the_same_change_as_the_press() -> None:
    """same_change: the keys must add what the press added (a class "current" on the chosen amount), whatever the
    pointer's presence gave the element (a hover class) and whatever else changed (a slideshow)."""
    from accesspath.explore.crawler import same_change

    amt = "body > main > #amounts > div:nth-of-type(1)"
    ptr = {amt: ("amount hover current##,,,,,,#50", "amount hover##,,,,,,#50")}
    assert same_change(ptr, [[amt, "amount current##,,,,,,#50", "amount##,,,,,,#50"]])
    assert not same_change(ptr, [[amt, "amount focused##,,,,,,#50", "amount##,,,,,,#50"]])
    assert not same_change(ptr, [["body > main > #sale > div:nth-of-type(2)", "on##,,,,,,#2/3", "##,,,,,,#2/3"]])
    assert not same_change(ptr, [])


def test_the_same_toggle_from_the_other_side_counts() -> None:
    """dev mass-gov: the pointer's hover had opened the menu, so its click closed it; Enter on the focused button opened
    it. The keys moved the same elements between the same looks: the control works by keyboard."""
    from accesspath.explore.crawler import same_change

    li, btn = "nav > ul > li:nth-of-type(1)", "nav > ul > li:nth-of-type(1) > #b1"
    ptr = {li: ("item##,,,,,,#", "item is-open##,,,,,,#"), btn: ("top##false,,,,,,#Living", "top##true,,,,,,#Living")}
    assert same_change(ptr, [[li, "item is-open##,,,,,,#", "item##,,,,,,#"], [btn, "top##true,,,,,,#Living", "top##false,,,,,,#Living"]])
    assert not same_change(ptr, [[li, "item focused##,,,,,,#", "item##,,,,,,#"]])


def test_a_reveal_without_a_state_of_its_own_is_judged_by_the_controls_it_showed() -> None:
    """dev innorater portfolio: a hover overlay whose links are transparent but in the Tab order; the reveal opened no
    state of its own (the state limit), so the controls the probe saw it show decide."""
    from types import SimpleNamespace as NS

    ctl = lambda fp, tag="a", vis=False: NS(fp=fp, tag=tag, role="", visible=vis, label=lambda: fp)  # noqa: E731
    src = NS(controls=[ctl("#card", "div", True), ctl("#zoom"), ctl("#info")])
    cr = NS(snapshots={"S0": src}, stops={"S0": ["#nav", "#zoom", "#info"]})
    e = NS(source="S0", target=None, control_fp="#card", shown_fps=["#zoom", "#zoom > i", "#info"])  # an icon in a link
    assert kfg.shown_controls_in_tab_order(cr, e)
    e2 = NS(source="S0", target=None, control_fp="#card", shown_fps=["#zoom", "#menu-only"])
    assert kfg.shown_controls_in_tab_order(cr, e2) is None


@pytest.mark.browser
async def test_a_control_on_a_page_that_shuffles_its_parts_is_found_again(bench_server, browser_manager) -> None:
    """dev overlaysdontwork: the sections come in a new order on every load, so a control's path leads elsewhere in a
    fresh page. It is found again by its tag and name; the mouse-only heading is confirmed."""
    c = _crawler("/sites/t9-kfg/shuffled", max_states=2, max_depth=1, time_budget_s=300)
    await c.run()
    found = await kfg.graph_verdicts(c)
    detail = "\n".join(f'{f["verdict"]} | {f["workflow"]["name"]} | {f.get("verdict_reason", "")[:160]}' for f in found)
    assert any(f["verdict"] == "barrier_confirmed" and "compost" in f["workflow"]["name"] for f in found), detail


@pytest.mark.browser
async def test_a_click_outside_an_open_menu_and_a_calendar_of_copies(bench_server, browser_manager) -> None:
    """dev it14, synthetic: a click on the dimmed backdrop while a menu is open only closes the menu (tpgarcdemo), and
    a dozen identical calendar cells come before the one search box (census.gov). The search box, opened only with the
    pointer, is the barrier; the background is not, and the copies do not crowd the search box out. A small close icon
    in the menu that only the pointer can use is still judged."""
    c = _crawler("/sites/t9-kfg/clickaway", max_states=3, max_depth=1, time_budget_s=400, max_suspects_per_state=4)
    await c.run()
    found = await kfg.graph_verdicts(c)
    detail = "\n".join(f'{f["verdict"]} | {f["workflow"]["name"]} | {f["workflow"]["steps"][0]["anchor"]} | '
                       f'{f.get("verdict_reason", "")[:160]}' for f in found)
    conf = [f for f in found if f["verdict"] == "barrier_confirmed"]
    anchors = [f["workflow"]["steps"][0]["anchor"] for f in conf]
    assert any("#search" in a for a in anchors), detail
    assert not [a for a in anchors if a in ("#bg", "#backdrop")], detail
    # The close icon inside the menu is a control of the menu's own: judged, never taken for a click outside.
    assert any(f["workflow"]["steps"][0]["anchor"] == "#menux" for f in found), detail
    assert len(c.graph.states) >= 2, "the open menu is a state of its own"


def test_ids_that_start_with_a_digit_are_one_template() -> None:
    # A browser escapes an id that starts with a digit ("10" is written "\31 0"): the numbered cards of one set must still
    # read as copies of one template, and a different element must not.
    from accesspath.explore.crawler import _fp_shape, _plain_digits

    one, ten = "#\\31  > div:nth-of-type(4)", "#\\31 0 > div:nth-of-type(4)"
    assert _plain_digits(one) == "#1 > div:nth-of-type(4)" and _plain_digits(ten) == "#10 > div:nth-of-type(4)"
    assert _fp_shape(one) == _fp_shape(ten)
    assert _fp_shape(one) != _fp_shape("#\\31 0 > div:nth-of-type(4) > span")
    assert _fp_shape("#search > button") == "#search > button"


@pytest.mark.browser
async def test_graph_verdicts_past_their_stop_time_start_no_check_and_confirm_nothing(bench_server, browser_manager) -> None:
    # An audit with a time limit keeps time for its repairs: past `stop_by` no control is re-tested, and a control not
    # judged has no verdict either way (inconclusive, never confirmed or cleared).
    import time

    c = _crawler("/sites/t9-kfg/many-links", max_states=8, max_depth=1, time_budget_s=150)
    await c.run()
    found = await kfg.graph_verdicts(c, stop_by=time.monotonic() - 1)
    assert not [f for f in found if f["verdict"] == "barrier_confirmed"]
    late = [f for f in found if "time limit" in (f.get("verdict_reason") or "")]
    assert late and all(f["verdict"] == "inconclusive" for f in late)


@pytest.mark.browser
async def test_a_repeat_that_returns_nothing_is_run_again_and_never_read_as_not_repeating(bench_server, browser_manager) -> None:
    # A repeat whose probe fails says nothing about the page: it is run once more. One failure, then a real repeat:
    # confirmed as before. Failing every time: inconclusive, said as such (not "did not repeat").
    c = _crawler("/sites/t9-kfg/controls", max_states=8, max_depth=0, time_budget_s=150)
    await c.run()
    real = c._probe_once
    calls = {"n": 0}

    async def flaky(*a, **k):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("page call failed")
        return await real(*a, **k)

    c._probe_once = flaky
    found = await kfg.graph_verdicts(c)
    assert _by_name(found, "Open settings")[0]["verdict"] == "barrier_confirmed"
    assert calls["n"] >= 2

    c2 = _crawler("/sites/t9-kfg/controls", max_states=8, max_depth=0, time_budget_s=150)
    await c2.run()

    async def broken(*a, **k):
        raise RuntimeError("page call failed")

    c2._probe_once = broken
    found = await kfg.graph_verdicts(c2)
    assert not [f for f in found if f["verdict"] == "barrier_confirmed"]
    why = [f["verdict_reason"] for f in found if f["verdict"] == "inconclusive"]
    assert why and all("did not repeat" not in w for w in why) and any("could not be completed (twice)" in w for w in why)
