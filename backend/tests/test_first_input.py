"""Phase 9c: pages that hold their scripts back until the first input (a "delay JavaScript execution" optimiser).

Synthetic fixture only (benchmark/sites/t9-kfg/delayed): a loader runs the page's scripts on the first keydown,
mousedown, mousemove, touch or wheel; those scripts open an accordion's first item at the foot of the page. A row of
decorative icons (list items holding only an svg, with a pointer cursor from a theme rule and no handler) must not be
taken for controls that reveal that content. Two real barriers stay: header menu anchors without an address that open
their submenus under the pointer only, and a div whose click alone shows a panel."""

from __future__ import annotations

import pytest

from accesspath.browser.session import authorized_origins
from accesspath.config import get_settings
from accesspath.explore import kfg
from accesspath.explore.crawler import CrawlLimits, Crawler
from accesspath.explore.snapshot import take_snapshot



def _crawler(path: str, **limits) -> Crawler:
    return Crawler(get_settings().bench_origin + path, authorized_origins(), "/sites/", CrawlLimits(**limits))


def _detail(found) -> str:
    return "\n".join(f'{f["verdict"]} | {f["workflow"]["name"]} | {f["workflow"]["steps"][0]["anchor"]} | '
                     f'{f.get("verdict_reason", "")[:200]}' for f in found)


def _icon(anchor: str) -> bool:
    return "section:nth-of-type(1) > ul" in anchor or " > svg" in anchor or anchor.endswith(("> path", "> rect", "> g"))


async def _audit(path: str):
    c = _crawler(path, max_states=4, max_depth=1, time_budget_s=300)
    await c.run()
    return c, await kfg.graph_verdicts(c)


@pytest.mark.browser
async def test_the_parts_of_an_icon_are_not_controls_of_their_own(bench_server, browser_manager) -> None:
    """An icon's svg, g, path and rect (and the span around them) inherit the list item's pointer cursor and have no
    evidence of their own: they are the list item, listed once. The header anchor inside its hover-menu item stays."""
    s = get_settings()
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        await page.goto(f"{s.bench_origin}/sites/t9-kfg/delayed")
        snap = await take_snapshot(page)
    fps = [c.fp for c in snap.controls]
    icons = [f for f in fps if "section:nth-of-type(1) > ul" in f]
    assert len(icons) == 4 and all(f.endswith(("li:nth-of-type(1)", "li:nth-of-type(2)", "li:nth-of-type(3)",
                                                 "li:nth-of-type(4)")) for f in icons), icons
    assert not [f for f in fps if " > svg" in f], fps
    assert any(f.endswith("#products-item > a") for f in fps) and any(f.endswith("#resources-item > a") for f in fps), fps


@pytest.mark.browser
async def test_what_the_first_input_wakes_is_no_controls_effect(bench_server, browser_manager) -> None:
    """The page is woken (one input that targets nothing) before anything is measured, in every copy: the accordion's
    first item is open before the pointer reaches the icons, so they reveal nothing and are not barriers. The header
    anchors without an address (a CSS hover menu, and one a held-back script opens under the pointer) and the div that
    shows a panel on click stay confirmed barriers; no control has two contradictory verdicts."""
    c, found = await _audit("/sites/t9-kfg/delayed")
    detail = _detail(found)
    conf = [f for f in found if f["verdict"] == "barrier_confirmed"]
    anchors = [f["workflow"]["steps"][0]["anchor"] for f in conf]
    assert not [a for a in anchors if _icon(a)], detail
    assert not [f for f in found if _icon(f["workflow"]["steps"][0]["anchor"])], detail
    assert any("#products-item" in a for a in anchors), detail
    assert any("#resources-item" in a for a in anchors), detail
    assert any(a.endswith("#info-toggle") for a in anchors), detail
    # Nothing the woken scripts did is any control's outcome: the accordion's controls are no barrier's dependents.
    assert not [f for f in found if f["verdict"] == "dependent" and "#faq" in f["workflow"]["steps"][0]["anchor"]], detail
    # The page was seen to answer its first input.
    assert any(v[0] for v in c._wake_memo.values()), c._wake_memo
    _no_contradiction(found, detail)


@pytest.mark.browser
async def test_a_page_woken_only_by_a_press_is_caught_by_the_neutral_input_control(bench_server, browser_manager) -> None:
    """A loader that wakes only on the first press of a pointer button (Shift and a pointer move do not wake it): the
    click on an icon still runs the held-back scripts. A fresh copy given a click on an empty point shows all the same
    content, so it is no effect of the icon's (recorded as such, with the reason). The real barriers stay."""
    c, found = await _audit("/sites/t9-kfg/delayed?wake=press")
    detail = _detail(found)
    conf = [f for f in found if f["verdict"] == "barrier_confirmed"]
    anchors = [f["workflow"]["steps"][0]["anchor"] for f in conf]
    assert not [a for a in anchors if _icon(a)], detail
    assert any("#products-item" in a for a in anchors), detail
    assert any(a.endswith("#info-toggle") for a in anchors), detail
    why = [u for u in c.graph.unexplored if _icon(u.get("control_fp") or "") and "targets nothing" in u["reason"]]
    assert why, c.graph.unexplored
    # The div's click also ran the held-back scripts: what they show is not behind the div.
    assert not [f for f in found if f["verdict"] == "dependent" and "#faq" in f["workflow"]["steps"][0]["anchor"]], detail
    _no_contradiction(found, detail)


def _no_contradiction(found, detail: str) -> None:
    by: dict[tuple[str, str, str], set[str]] = {}
    for f in found:
        key = (f["workflow"]["state"], f["workflow"]["steps"][0]["anchor"], f["workflow"]["name"])
        by.setdefault(key, set()).add(f["verdict"])
    assert not [k for k, v in by.items() if {"barrier_confirmed", "no_barrier"} <= v], detail


def _rec(state: str, anchor: str, name: str, verdict: str, how: str, kind: str = "reveal") -> dict:
    return {"workflow": {"id": f"kfg-{anchor}-{how}", "name": name, "state": state,
                         "steps": [{"action": "activate", "target": name, "anchor": anchor}]},
            "verdict": verdict, "confirmed": verdict == "barrier_confirmed", "verdict_reason": "r",
            "kfg": {"how": how, "kind": kind}}


def test_one_control_does_not_keep_contradictory_verdicts() -> None:
    # The same element (or a part of it) used the same way: the observations disagree, nothing is confirmed.
    out = [_rec("S0", "ul > li", "Show what 'li' reveals", "barrier_confirmed", "click"),
           _rec("S0", "ul > li > span > svg > g", "Show what 'g' reveals", "no_barrier", "click")]
    kfg.reconcile(out)
    assert out[0]["verdict"] == "inconclusive" and not out[0]["confirmed"]
    assert "disagree" in out[0]["verdict_reason"] and out[1]["verdict"] == "no_barrier"
    # The same element used in two ways (hover, click) is two functions: both kept, each name says which.
    out = [_rec("S0", "#m > a", "Show what 'M' reveals", "barrier_confirmed", "hover"),
           _rec("S0", "#m > a", "Show what 'M' reveals", "no_barrier", "click")]
    kfg.reconcile(out)
    assert [r["verdict"] for r in out] == ["barrier_confirmed", "no_barrier"]
    assert out[0]["workflow"]["name"].endswith("(by hover)") and out[1]["workflow"]["name"].endswith("(by click)")
    # Other states, unrelated elements and other outcomes are left alone.
    out = [_rec("S0", "#a", "Use 'A'", "barrier_confirmed", "click"),
           _rec("S1", "#a", "Use 'A'", "no_barrier", "click"),
           _rec("S0", "#b", "Use 'B'", "no_barrier", "click"),
           _rec("S0", "#a > i", "Use 'i'", "no_barrier", "click", kind="navigate")]
    kfg.reconcile(out)
    assert out[0]["verdict"] == "barrier_confirmed" and out[0]["workflow"]["name"] == "Use 'A'"


# ------------------------------------------------------------------ Phase 9c-2: generated ids, sticky header, duplicates

def _snap(fps_labels: list[tuple[str, str]]):
    from accesspath.explore.snapshot import PageSnapshot, SnapControl

    return PageSnapshot(url="http://x/", controls=[SnapControl(fp=f, tag="a", name=n, visible=True) for f, n in fps_labels])


def test_controls_with_generated_ids_are_the_same_controls_in_another_copy() -> None:
    """A menu plugin's ids ("sm-<clock>-<n>") differ in every copy of the page: the target state's copy of 'Products'
    is not something the reveal showed. A control the probe did not see the action show (a sticky header's copy that
    came in as the page scrolled) is not either; what it did show (the tooltip) is."""
    from accesspath.explore.graph import Edge

    src = _snap([("#sm-17973229043557705-1", "Products"), ("#sm-17973229043557705-3", "Resources"), ("#ok", "Home")])
    tgt = _snap([("#sm-1797323076803339-1", "Products"), ("#sm-1797323076803339-3", "Resources"), ("#ok", "Home"),
                 ("ul > li:nth-of-type(1) > span", "Synthetic Alpha Agent"), ("div.sticky > ul > li:nth-of-type(3) > a", "Pricing"),
                 # a new row whose id has a number like an existing row's, but another name: new
                 ("#sm-1797323076803339-5", "Synthetic agents")])
    e = Edge(id="E1", source="S0", target="S1", kind="reveal", how="hover", control_fp="ul > li:nth-of-type(1)",
             label="", role="li", shown_fps=["ul > li:nth-of-type(1) > span", "#sm-17973231000000000-5"])
    crawler = type("C", (), {"snapshots": {"S0": src, "S1": tgt}})()
    shown = [c.fp for c in kfg.shown_controls(crawler, e)]
    assert shown == ["ul > li:nth-of-type(1) > span", "#sm-1797323076803339-5"], shown
    # With no record of what the probe saw, the states' own difference stands (ids still compared by shape).
    e.shown_fps = []
    shown = [c.fp for c in kfg.shown_controls(crawler, e)]
    assert "#sm-1797323076803339-1" not in shown and "div.sticky > ul > li:nth-of-type(3) > a" in shown, shown


def _krec(edge: str, how: str, verdict: str, anchor: str = "ul > li:nth-of-type(2)", state: str = "S0") -> dict:
    return {"workflow": {"id": f"kfg-{edge}", "name": "Show what 'li' reveals", "state": state,
                         "steps": [{"action": "hover" if how == "hover" else "activate", "target": "", "anchor": anchor}]},
            "verdict": verdict, "confirmed": verdict == "barrier_confirmed", "verdict_reason": f"r-{how}",
            "kfg": {"edge": edge, "how": how, "kind": "reveal"}}


def test_a_hover_and_a_click_that_show_the_same_thing_are_one_finding() -> None:
    from accesspath.explore.graph import Edge

    tip = ["ul > li:nth-of-type(2) > span:nth-of-type(2)"]
    edges = {i: Edge(id=i, source="S0", target=None, kind="reveal", how=h, control_fp=a, label="", role="li",
                     shown_fps=s, effect_text=t)
             for i, h, a, s, t in [("E7", "click", "ul > li:nth-of-type(2)", tip, "Cursor"),
                                   ("E8", "hover", "ul > li:nth-of-type(2)", tip, None),
                                   ("E9", "click", "ul > li:nth-of-type(3)", ["ul > li:nth-of-type(3) > span"], None),
                                   ("E10", "hover", "ul > li:nth-of-type(3)", ["ul > li:nth-of-type(3) > span"], None),
                                   ("E11", "click", "ul > li:nth-of-type(4)", ["x"], None),
                                   ("E12", "hover", "ul > li:nth-of-type(4)", ["y"], None)]}
    out = [_krec("E7", "click", "barrier_confirmed"), _krec("E8", "hover", "barrier_confirmed"),
           _krec("E9", "click", "barrier_confirmed", "ul > li:nth-of-type(3)"),
           _krec("E10", "hover", "no_barrier", "ul > li:nth-of-type(3)"),
           _krec("E11", "click", "barrier_confirmed", "ul > li:nth-of-type(4)"),
           _krec("E12", "hover", "barrier_confirmed", "ul > li:nth-of-type(4)")]
    kfg.merge_same_outcome(out, edges)
    ids = [r["workflow"]["id"] for r in out]
    # E7 + E8: one finding naming both; E9/E10 disagree (kept apart); E11/E12 show different things (kept apart).
    assert ids == ["kfg-E7", "kfg-E9", "kfg-E10", "kfg-E11", "kfg-E12"], ids
    assert out[0]["workflow"]["name"].endswith("(by hover or click)")
    assert out[0]["kfg"]["same_outcome"][0]["edge"] == "E8" and "r-hover" in out[0]["verdict_reason"]


def test_tasks_that_fail_at_the_same_control_for_the_same_reason_are_one_finding() -> None:
    from accesspath.explore.pipeline import merge_same_findings

    why = "Control cannot be reached with the keyboard at milestone 'hover 'Products' in 'Menu''"

    def res(i: str, state: str, steps: list[tuple[str, str]], failed: int, reason: str = why, confirmed: bool = True):
        return {"workflow": {"id": i, "name": i, "state": state, "start_url": "u",
                             "steps": [{"action": a, "target": "t", "anchor": f} for a, f in steps]},
                "verdict": "barrier_confirmed" if confirmed else "no_barrier", "confirmed": confirmed,
                "verdict_reason": reason, "failed_step": failed if confirmed else None, "run_id": i}

    menu = "#menu-1-1f2ff27 > li:nth-of-type(1) > a"
    results = [res("w4", "S0", [("hover", menu)], 0),
               res("w6", "S0", [("hover", "#menu-1-1f2ff27 > li:nth-of-type(3) > a"), ("activate", "#sm-17973234778807368-3")], 0,
                   why.replace("Products", "Resources")),
               res("w7", "S18", [("hover", menu), ("activate", "#sm-17973234993386167-2 > li:nth-of-type(1) > a")], 0),
               res("w8", "S0", [("activate", menu)], 0),  # the same anchor used another way: kept
               res("w9", "S0", [("hover", menu)], 0, "another reason"),  # another reason: kept
               res("w10", "S0", [("hover", menu)], 0, confirmed=False)]
    gone = merge_same_findings(results)
    assert [r["workflow"]["id"] for r in gone] == ["w7"]
    assert [r["workflow"]["id"] for r in results] == ["w4", "w6", "w8", "w9", "w10"]
    assert results[0]["same_finding"][0]["workflow"]["id"] == "w7" and results[0]["same_finding"][0]["run_id"] == "w7"
    # Ids a script generates per load do not keep the same control apart.
    results = [res("a", "S0", [("hover", "#sm-17973234778807368-3")], 0), res("b", "S3", [("hover", "#sm-17973299999999999-3")], 0)]
    assert [r["workflow"]["id"] for r in merge_same_findings(results)] == ["b"]


def test_the_wake_waits_only_for_what_can_change_the_page() -> None:
    from accesspath.explore.crawler import wake_weight

    site = "127.0.0.1"
    assert wake_weight("script", "http://127.0.0.1:1/sites/_slow/lib.js", site) == "site"
    assert wake_weight("fetch", "http://127.0.0.1:1/api", site) == "site"
    assert wake_weight("stylesheet", "http://localhost:1/x.css", site) == "other"
    assert wake_weight("script", "https://cdn.example.net/jquery.js", "example.com") == "other"
    assert wake_weight("script", "https://static.example.com/app.js", "example.com") == "site"
    for kind, url in [("image", "http://127.0.0.1:1/pixel.gif"), ("fetch", "http://localhost:1/beacon"),
                      ("ping", "https://t.example.net/collect"), ("font", "http://127.0.0.1:1/f.woff2"),
                      ("xhr", "https://analytics.example.net/collect"), ("websocket", "ws://127.0.0.1:1/")]:
        assert wake_weight(kind, url, site) is None, (kind, url)


def _with_beacon() -> set[str]:
    # The fixture's tracker beacon goes to localhost on the bench port: another site than 127.0.0.1. It is let through
    # (by default the guard refuses it at once, and nothing would wait for it).
    return authorized_origins() | {f"http://localhost:{get_settings().bench_port}"}


@pytest.mark.browser
async def test_the_wake_is_not_held_by_another_sites_slow_beacon(bench_server, browser_manager) -> None:
    """benchmark/sites/t9-kfg/sticky: the first input fetches the page's library (same site, 0.4 s) and runs the held-back
    scripts; a tracker's beacon to another site answers after 2.5 s. The wake ends once the page's own scripts have run
    (the sticky copy and the accordion are there), not when the beacon answers."""
    import time

    s = get_settings()
    c = Crawler(s.bench_origin + "/sites/t9-kfg/sticky", _with_beacon(), "/sites/", CrawlLimits())
    took = []
    async with browser_manager.isolated_context(_with_beacon(), "/sites/", read_only=True) as (_c, page, _l):
        beacon: list[float] = []
        page.on("requestfinished", lambda r: beacon.append(time.monotonic()) if "beacon.gif" in r.url else None)
        for _ in range(2):  # the first copy of an address, then a later copy
            await page.goto(f"{s.bench_origin}/sites/t9-kfg/sticky")
            t0 = time.monotonic()
            assert await c._wake(page, page.url)
            took.append(time.monotonic() - t0)
            woken = await page.evaluate("() => !!document.querySelector('.sticky-copy')"
                                        " && document.querySelector('.faq-item').classList.contains('open')")
            assert woken, "the held-back scripts had not run when the wake ended"
        await page.wait_for_timeout(3000)
    assert beacon, "the slow beacon was never answered: the fixture did not exercise it"
    assert max(took) < 1.5, took
    print("wake seconds:", [round(x, 2) for x in took])


@pytest.mark.browser
async def test_a_sticky_header_copy_is_nothing_an_icon_shows_and_each_barrier_is_one_finding(bench_server,
                                                                                             browser_manager) -> None:
    """benchmark/sites/t9-kfg/sticky: once scrolled past 200 px the page shows a fixed copy of its header (menu ids
    generated at each load, "sm-<clock>-<n>"). The four logo icons below the fold show a tooltip under the pointer
    (hover or click): a genuine barrier, one finding per icon, with no header controls as its dependents. The header's
    href-less "Products" and "Resources" stay confirmed barriers, one finding each."""
    import time

    s = get_settings()
    c = Crawler(s.bench_origin + "/sites/t9-kfg/sticky", _with_beacon(), "/sites/",
                CrawlLimits(max_states=8, max_depth=1, time_budget_s=400))
    wakes: list[tuple[float, bool]] = []
    orig = c._wake

    async def timed(page, url):
        t0 = time.monotonic()
        r = await orig(page, url)
        wakes.append((time.monotonic() - t0, r))
        return r

    c._wake = timed  # type: ignore[method-assign]
    await c.run()
    found = await kfg.graph_verdicts(c)
    detail = _detail(found)
    anchor = lambda f: f["workflow"]["steps"][0]["anchor"]  # noqa: E731
    icons = [f for f in found if "section:nth-of-type(2) > ul" in anchor(f)]
    conf = [f for f in icons if f["verdict"] == "barrier_confirmed"]
    assert sorted(anchor(f)[-17:] for f in conf) == [f"li:nth-of-type({i})" for i in range(1, 5)], detail
    assert len(icons) == len(conf), detail  # one record per icon (hover and click merged)
    icon_edges = {f["kfg"]["edge"] for f in conf} | {m["edge"] for f in conf for m in f["kfg"].get("same_outcome") or []}
    assert not [f for f in found if f["kfg"].get("root_edge") in icon_edges], detail
    assert not [f for f in found if "sm-" in anchor(f) or anchor(f).startswith("body > div")], detail
    for word in ("Products", "Resources"):
        mine = [f for f in found if word in f["workflow"]["name"] and f["verdict"] == "barrier_confirmed"]
        assert len(mine) == 1, detail
    answered = [w for w, a in wakes if a]
    assert answered and max(answered) < 1.5, wakes
    print("answered wakes:", len(answered), "mean", round(sum(answered) / len(answered), 3), "max", round(max(answered), 3))
