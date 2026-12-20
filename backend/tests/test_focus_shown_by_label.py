"""A visually hidden radio styled through its <label> is not an invisible focus stop when its focus is shown on the
label (bookshare.org's donation amounts: a 1x1 px radio, a 3 px outline on its label when focused). A hidden control
whose label shows nothing, or whose labels are always outlined, still is."""

from __future__ import annotations

import pytest
from playwright.async_api import async_playwright

from accesspath.browser import scripts
from accesspath.models import ElementDescriptor

pytestmark = pytest.mark.browser

HIDE = "input{position:absolute;opacity:0;width:1px;height:1px}"
PAGE = """<html><head><style>{hide} {extra}</style></head><body><fieldset><legend>Amount</legend>
<label class="a"><input type="radio" name="amt" id="r1" value="50">$50</label>
<label class="a"><input type="radio" name="amt" id="r2" value="100">$100</label>
<label class="a"><input type="radio" name="amt" id="r3" value="500">$500</label></fieldset>
<button id="after">Give</button></body></html>"""


async def _focused(extra: str) -> ElementDescriptor:
    async with async_playwright() as p:
        b = await p.chromium.launch()
        page = await (await b.new_context()).new_page()
        await page.set_content(PAGE.replace("{hide}", HIDE).replace("{extra}", extra))
        await page.keyboard.press("Tab")
        d = ElementDescriptor(**await page.evaluate(scripts.FOCUSED))
        await b.close()
        return d


async def test_focus_ring_on_the_label_counts_as_visible_focus() -> None:
    d = await _focused("label.a:focus-within{outline:3px solid #fb4}")
    assert d.fp and not d.visible and d.focus_shown_by == "$50"
    d = await _focused("label.a:has(input:focus){box-shadow:0 0 0 3px #06c}")
    assert not d.visible and d.focus_shown_by == "$50"


async def test_no_focus_style_or_an_always_present_outline_is_still_invisible() -> None:
    d = await _focused("")
    assert not d.visible and not d.focus_shown_by
    d = await _focused("label.a{outline:2px solid #333}")
    assert not d.visible and not d.focus_shown_by


def test_observe_stop_skips_a_stop_shown_on_its_label() -> None:
    from types import SimpleNamespace

    from accesspath.agents.base import BaseAgent

    events: list[str] = []
    fake = SimpleNamespace(_seen_invisible=set(), focus_event=lambda kind, detail, el=None: events.append(kind))
    hidden = dict(fp="#r1", tag="input", visible=False)
    BaseAgent.observe_stop(fake, ElementDescriptor(**hidden, focus_shown_by="$50"))
    assert events == []
    BaseAgent.observe_stop(fake, ElementDescriptor(**hidden))
    assert events == ["invisible_focus_stop"]
