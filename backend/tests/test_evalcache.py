"""The observation library is sent to each document once (browser/evalcache.py): every observation returns what the
whole-script call returns, a navigation never lets a call read the previous document, and a stale handle falls back
to the whole script."""

from __future__ import annotations

import pytest
from playwright.async_api import async_playwright

from accesspath.browser import evalcache, scripts
from accesspath.browser.session import get_browser_manager  # noqa: F401  (installs the patch)

pytestmark = pytest.mark.browser

PAGE_A = """<html><head><style>.menu:hover .sub { display: block }</style></head><body>
<h1>Page A</h1><nav class="menu"><button id="m">Menu</button><div class="sub" style="display:none">
<a href="#x">Sub link</a></div></nav><a href="#frag">Same page</a><input aria-label="Name" value="v">
<div onclick="1" style="cursor:pointer;width:40px;height:40px">pointer only</div>
<iframe srcdoc="<button>In frame</button>"></iframe></body></html>"""
PAGE_B = "<html><body><h1>Page B</h1><button>Only on B</button></body></html>"

CALLS = [(scripts.CANDIDATES, 600), (scripts.VISIBLE_TEXT, 4000), (scripts.VISIBLE_LINES, 4000), (scripts.FOCUSED, None),
         (scripts.SIGNATURE, None), (scripts.DIALOGS, None), (scripts.FORM_STATE, None), (scripts.COLLAPSED, None)]


def _whole(script: str) -> str:
    # The same script, not recognised as a library script: the original whole-script path.
    return script.replace("(arg) => { ", "(arg) =>  { ", 1)


async def test_cached_library_returns_what_the_whole_script_returns() -> None:
    assert evalcache.is_library_script(scripts.CANDIDATES) and not evalcache.is_library_script(_whole(scripts.CANDIDATES))
    async with async_playwright() as p:
        b = await p.chromium.launch()
        page = await (await b.new_context()).new_page()
        await page.set_content(PAGE_A)
        await page.focus("#m")
        for script, arg in CALLS:
            assert await page.evaluate(script, arg) == await page.evaluate(_whole(script), arg)
        frame = page.frames[1]
        assert await frame.evaluate(scripts.CANDIDATES, 50) == await frame.evaluate(_whole(scripts.CANDIDATES), 50)
        # The hover-rule cache starts empty at every call: a style sheet added later is seen, as with the whole script.
        await page.add_style_tag(content="#late:hover + p { visibility: visible }")
        await page.evaluate("() => { const b = document.createElement('button'); b.id = 'late'; b.textContent = 'Late';"
                            " document.body.append(b); document.body.append(document.createElement('p')); }")
        assert await page.evaluate(scripts.CANDIDATES, 600) == await page.evaluate(_whole(scripts.CANDIDATES), 600)
        # A same-document navigation (fragment) and a new document: never the previous document's content.
        await page.click("text=Same page")
        assert await page.evaluate(scripts.VISIBLE_TEXT, 4000) == await page.evaluate(_whole(scripts.VISIBLE_TEXT), 4000)
        await page.set_content(PAGE_B)
        text = await page.evaluate(scripts.VISIBLE_TEXT, 4000)
        assert "Page B" in text and "Page A" not in text
        await page.goto("data:text/html,<p>Third</p>")
        assert "Third" in await page.evaluate(scripts.VISIBLE_TEXT, 4000)
        await page.go_back()  # (set_content made no history entry: back is the blank page before it)
        assert await page.evaluate(scripts.VISIBLE_TEXT, 4000) == await page.evaluate(_whole(scripts.VISIBLE_TEXT), 4000)
        await page.go_forward()
        assert "Third" in await page.evaluate(scripts.VISIBLE_TEXT, 4000)
        await b.close()


async def test_every_observation_script_returns_what_the_whole_script_returns() -> None:
    """All library scripts of the observation module, on a page with odd values (NaN sizes, undefined fields)."""
    names = [n for n in dir(scripts) if n.isupper() and evalcache.is_library_script(getattr(scripts, n))]
    assert len(names) > 30
    async with async_playwright() as p:
        b = await p.chromium.launch()
        page = await (await b.new_context()).new_page()
        await page.set_content(PAGE_A + "<svg width='0' height='0'><rect/></svg><div style='width:calc(0/0)'>x</div>")
        await page.focus("#m")
        fp = await page.evaluate(scripts.FOCUSED)
        for n in names:
            for arg in (None, fp["fp"] if fp else None, 50):
                try:
                    want = await page.evaluate(_whole(getattr(scripts, n)), arg)
                except Exception:
                    with pytest.raises(Exception):
                        await page.evaluate(getattr(scripts, n), arg)
                    continue
                got = await page.evaluate(getattr(scripts, n), arg)
                assert repr(got) == repr(want), n  # repr: NaN == NaN
        got = await page.evaluate(scripts.wrap("return [undefined, NaN, -Infinity, {a: undefined}, null];"))
        assert got[0] is None and got[1] != got[1] and got[2] == float("-inf") and got[3] == {"a": None} and got[4] is None
        await b.close()


async def test_a_stale_handle_falls_back_to_the_whole_script() -> None:
    async with async_playwright() as p:
        b = await p.chromium.launch()
        page = await (await b.new_context()).new_page()
        await page.set_content(PAGE_A)
        await page.evaluate(scripts.VISIBLE_TEXT, 4000)
        stale = getattr(page.main_frame._impl_obj, "_ap_lib_handle")
        assert stale is not None
        await page.goto("data:text/html,<p>Next</p>")
        # Even if the handle survived the navigation event, the call must read the current document.
        setattr(page.main_frame._impl_obj, "_ap_lib_handle", stale)
        assert "Next" in await page.evaluate(scripts.VISIBLE_TEXT, 4000)
        # A script's own error is raised as before.
        with pytest.raises(Exception, match="boom"):
            await page.evaluate(scripts.wrap("throw new Error('boom');"))
        await b.close()
