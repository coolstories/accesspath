"""Reference keyboard audit of https://overlaysdontwork.com/ (kind: demo).

Each task: (a) MOUSE on a fresh page with real page.mouse actions, (b) KEYBOARD on a fresh page with keys only.
No element.focus()/click() is used in the mouse or keyboard parts. Script-side reads (evaluate) are observation only.
One clearly labelled DIAGNOSTIC (synthetic element.click() on the disclosure heading) confirms what the page's
own script does, because the real mouse cannot reach anything on this page (see method notes).
"""
import os
import sys
import json
import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety
from playwright.sync_api import sync_playwright

START = "https://overlaysdontwork.com/"
RESULTS = {}


def out(*a):
    print(*a, flush=True)


DESC = """() => { const e = document.activeElement; if (!e) return null;
  const t = (e.innerText || e.value || '').trim().replace(/\\s+/g,' ').slice(0,40);
  return e.tagName + (e.id ? '#'+e.id : '') + (e.getAttribute('name') ? '[name='+e.getAttribute('name')+']' : '')
    + (e.getAttribute('href') ? '[href='+e.getAttribute('href')+']' : '') + (t ? ' "'+t+'"' : ''); }"""


def fresh(ctx):
    page = ctx.new_page()
    safety.goto(page, START)
    page.wait_for_function("document.querySelectorAll('.problem').length===12", timeout=30000)
    page.wait_for_function("window.jQuery && jQuery._data && document.querySelector('.disc h2') && jQuery._data(document.querySelector('.disc h2'),'events')", timeout=30000)
    page.wait_for_function("document.querySelector('.theForm span') && jQuery._data(document.querySelector('.theForm span'),'events')", timeout=30000)
    page.wait_for_timeout(300)
    page.evaluate("window.__clicks=[];document.addEventListener('click',e=>window.__clicks.push(e.target.tagName+(e.target.className?'.'+e.target.className:'')),true)")
    return page


def active(page):
    return page.evaluate(DESC)


def tab_until(page, pred_js, max_tabs=80, key="Tab"):
    trail = []
    for i in range(max_tabs):
        page.keyboard.press(key)
        d = active(page)
        trail.append(d)
        if page.evaluate(pred_js):
            return True, trail
    return False, trail


def mouse_click_center(page, locator):
    locator.scroll_into_view_if_needed()
    bb = locator.bounding_box()
    x, y = bb["x"] + min(20, bb["width"] / 2), bb["y"] + bb["height"] / 2
    page.mouse.move(x, y, steps=5)
    page.wait_for_timeout(150)
    hit = page.evaluate("([x,y])=>{const e=document.elementFromPoint(x,y);return e?e.tagName:null}", [x, y])
    pe = page.evaluate("getComputedStyle(document.documentElement).pointerEvents")
    page.mouse.down()
    page.mouse.up()
    page.wait_for_timeout(400)
    return {"x": round(x), "y": round(y), "elementFromPoint": hit, "html_pointer_events_while_hovered": pe,
            "click_targets": page.evaluate("window.__clicks")}


def playwright_click_attempt(page, locator):
    try:
        locator.click(timeout=2500)
        return "page.click succeeded"
    except Exception as e:
        msg = str(e).split("\n")
        keep = [m for m in msg if "intercepts" in m or "Timeout" in m][:3]
        return "page.click failed: " + " | ".join(keep)


def full_cycle(page, key="Tab", n=70):
    seq = []
    for i in range(n):
        page.keyboard.press(key)
        seq.append(active(page))
    return seq


def main():
    with sync_playwright() as p:
        b = p.chromium.launch()
        out("browser chromium", b.version, "playwright 1.58.0, viewport 1280x900, headless")
        ctx = b.new_context(viewport={"width": 1280, "height": 900})
        safety.install(ctx)
        safety.FORM_NAV_ABORT[0] = True

        # ---------------- general facts ----------------
        page = fresh(ctx)
        out("problem order this load:", page.eval_on_selector_all(".problem h1", "e=>e.map(x=>x.textContent)"))
        out("CSS rule check: pointer-events of h2.disc while not hovered:",
            page.evaluate("getComputedStyle(document.querySelector('.disc h2')).pointerEvents"))
        out("disc h2 tabindex attr:", page.evaluate("document.querySelector('.disc h2').getAttribute('tabindex')"),
            "tabIndex prop:", page.evaluate("document.querySelector('.disc h2').tabIndex"),
            "span tabIndex:", page.evaluate("document.querySelector('.theForm span').tabIndex"))
        out("forms on page:", page.evaluate("[...document.forms].map(f=>f.name+':'+[...f.elements].map(e=>e.name).join(','))"))
        out("Register button form owner:", page.evaluate("(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.textContent.includes('Register'));return b.form?b.form.name:null})()"))
        out("layout submit form owner:", page.evaluate("(()=>{const b=document.querySelector('.layout_table input[type=submit]');return b.form?b.form.name:null})()"))
        out("srInfo link box:", page.locator("a.give-me-sanity").bounding_box(), "clip:",
            page.evaluate("getComputedStyle(document.querySelector('a.give-me-sanity').parentElement).clip"))
        page.mouse.move(640, 450, steps=3)
        page.wait_for_timeout(200)
        out("after moving mouse into viewport: html pointer-events =",
            page.evaluate("getComputedStyle(document.documentElement).pointerEvents"),
            "; :hover chain =", page.evaluate("[...document.querySelectorAll(':hover')].map(e=>e.tagName).join('>')"))
        out("Full forward Tab cycle (70 presses):")
        cyc = full_cycle(page)
        for i, d in enumerate(cyc):
            out(f"  Tab {i+1}: {d}")
        page.close()

        # ---------------- T1 disclosure expand ----------------
        out("\n=== T1 disclosure-expand")
        page = fresh(ctx)
        h2 = page.locator(".disc h2")
        out("p visible before:", page.locator(".disc p").is_visible())
        r = mouse_click_center(page, h2)
        out("MOUSE click on h2:", r, "p visible after:", page.locator(".disc p").is_visible())
        r2 = mouse_click_center(page, h2)
        out("MOUSE second click:", r2, "p visible:", page.locator(".disc p").is_visible())
        out("Playwright actionability click:", playwright_click_attempt(page, h2))
        page.close()

        page = fresh(ctx)
        out("DIAGNOSTIC (not a user route): synthetic element.click() on .disc h2 ->")
        page.evaluate("document.querySelector('.disc h2').click()")
        out("  p visible:", page.locator(".disc p").is_visible())
        page.evaluate("document.querySelector('.disc h2').click()")
        out("  after second synthetic click p visible:", page.locator(".disc p").is_visible())
        page.close()

        page = fresh(ctx)
        fwd = full_cycle(page, "Tab", 70)
        reached = any(d and d.startswith("H2") for d in fwd)
        out("KEYBOARD forward Tab x70: h2 focused at any point:", reached)
        page.keyboard.press("Escape")
        back = full_cycle(page, "Shift+Tab", 70)
        out("KEYBOARD Shift+Tab x70: h2 focused at any point:", any(d and d.startswith("H2") for d in back))
        # press activation/arrow keys wherever focus now is; check p stays hidden
        for k in ["Enter", "Space", "ArrowDown", "ArrowRight", "Home", "End"]:
            page.keyboard.press(k)
        out("KEYBOARD after Enter/Space/arrows/Home/End with focus on", active(page), "-> p visible:",
            page.locator(".disc p").is_visible(), "url:", page.url)
        RESULTS["disclosure"] = {"tab_reached": reached}
        page.close()

        # ---------------- T3 search submit ----------------
        out("\n=== T3 search-submit")
        page = fresh(ctx)
        inp = page.locator("input[name=formInput]")
        r = mouse_click_center(page, inp)
        out("MOUSE click on Search input:", r, "activeElement:", active(page))
        page.keyboard.type("cats")
        out("  typed 'cats' after mouse click -> input value:", repr(inp.input_value()))
        span = page.locator(".theForm span")
        before = len(safety.NAV_LOG)
        r = mouse_click_center(page, span)
        page.wait_for_timeout(800)
        out("MOUSE click on magnifier span:", r, "navigations:", safety.NAV_LOG[before:])
        out("Playwright actionability click on input:", playwright_click_attempt(page, inp))
        page.close()

        page = fresh(ctx)
        out("DIAGNOSTIC (not a user route): value set by keyboard is not possible for mouse; synthetic span.click() with empty field ->")
        before = len(safety.NAV_LOG)
        page.evaluate("document.querySelector('.theForm span').click()")
        page.wait_for_timeout(1000)
        out("  navigations:", safety.NAV_LOG[before:])
        page.close()

        page = fresh(ctx)
        ok, trail = tab_until(page, "document.activeElement && document.activeElement.name==='formInput'", 80)
        out("KEYBOARD Tab to Search field:", ok, "presses:", len(trail))
        out("  trail:", trail)
        page.keyboard.type("cats")
        out("  value:", repr(page.locator("input[name=formInput]").input_value()))
        page.keyboard.press("Tab")
        out("  next Tab goes to:", active(page), "(span never focusable)")
        page.keyboard.press("Shift+Tab")
        out("  Shift+Tab back to:", active(page))
        before = len(safety.NAV_LOG)
        page.keyboard.press("Enter")
        page.wait_for_timeout(1500)
        out("  Enter in field -> navigations:", safety.NAV_LOG[before:])
        page.close()

        # ---------------- T4 read more link ----------------
        out("\n=== T4 read-more-link")
        safety.FORM_NAV_ABORT[0] = True
        page = fresh(ctx)
        link = page.locator("a[href='/path/to/story1.html']")
        before = len(safety.NAV_LOG)
        r = mouse_click_center(page, link)
        page.wait_for_timeout(1500)
        out("MOUSE click on first 'Read More...':", r, "navigations:", safety.NAV_LOG[before:], "url:", page.url)
        out("Playwright actionability click:", playwright_click_attempt(page, link))
        out("  url after:", page.url)
        page.close()

        page = fresh(ctx)
        ok, trail = tab_until(page, "document.activeElement && document.activeElement.getAttribute('href')==='/path/to/story1.html'", 80)
        out("KEYBOARD Tab to first Read More:", ok, "presses:", len(trail))
        before = len(safety.NAV_LOG)
        safety.pace()
        resp_holder = {}
        page.on("response", lambda r: resp_holder.setdefault(r.url, r.status) if r.request.is_navigation_request() else None)
        page.keyboard.press("Enter")
        page.wait_for_load_state("load")
        page.wait_for_timeout(800)
        out("  Enter -> navigations:", safety.NAV_LOG[before:], "url:", page.url, "status:", resp_holder,
            "title:", page.title())
        page.close()

        # ---------------- T5/T6 unlabelled register form ----------------
        out("\n=== T5 register-fields + T6 state-select")
        page = fresh(ctx)
        for sel in ["#fname", "#lname", "#addy"]:
            r = mouse_click_center(page, page.locator(sel).first)
            page.keyboard.type("Test")
            out(f"MOUSE click {sel} -> active {active(page)}; typed 'Test' -> value {page.locator(sel).first.input_value()!r}")
        r = mouse_click_center(page, page.locator("#tehState"))
        page.wait_for_timeout(300)
        out("MOUSE click on select #tehState:", r, "active:", active(page))
        page.keyboard.press("ArrowDown")
        out("  value after (arrow pressed only if it had opened/focused):", page.locator("#tehState").input_value())
        reg = page.locator("button", has_text="Register")
        r = mouse_click_center(page, reg)
        out("MOUSE click on Register:", r)
        page.close()

        page = fresh(ctx)
        ok, trail = tab_until(page, "document.activeElement && document.activeElement.id==='fname'", 80)
        out("KEYBOARD Tab to #fname:", ok, "presses:", len(trail))
        vals = {}
        for fid, v in [("fname", "Alex"), ("lname", "Sample"), ("addy", "1 Main St"), ("city", "Springfield")]:
            out("  focused:", active(page))
            page.keyboard.type(v)
            page.keyboard.press("Tab")
        out("  after 4 fields focus on:", active(page))
        out("  values:", page.evaluate("['fname','lname','addy'].map(i=>document.getElementById(i).value).concat([document.querySelectorAll('#city')[0].value])"))
        page.keyboard.type("NY")
        out("  typed 'NY' on select -> value:", page.locator("#tehState").input_value())
        page.keyboard.press("ArrowDown")
        out("  ArrowDown -> value:", page.locator("#tehState").input_value())
        page.keyboard.press("Tab")
        out("  next Tab:", active(page))
        before = len(safety.NAV_LOG)
        page.keyboard.press("Enter")
        page.wait_for_timeout(800)
        out("  Enter on Register -> navigations:", safety.NAV_LOG[before:], "requests aborted so far:", len(safety.LOG))
        page.close()

        # ---------------- T7 layout table form ----------------
        out("\n=== T7 layout-table-fields")
        page = fresh(ctx)
        for sel in ["#first_name", "#phone"]:
            mouse_click_center(page, page.locator(sel))
            page.keyboard.type("Test")
            out(f"MOUSE click {sel} -> active {active(page)}; value {page.locator(sel).input_value()!r}")
        page.close()

        page = fresh(ctx)
        ok, trail = tab_until(page, "document.activeElement && document.activeElement.id==='first_name'", 80)
        out("KEYBOARD Tab to #first_name:", ok, "presses:", len(trail))
        order = []
        for v in ["Alex", "1 Main St", "Sample", "Springfield", "5550100", "NY"]:
            order.append(active(page))
            page.keyboard.type(v)
            page.keyboard.press("Tab")
        out("  focus order through layout table:", order)
        out("  then:", active(page))
        out("  values:", page.evaluate("['first_name','address','last_name','phone','state'].map(i=>i+'='+document.getElementById(i).value).concat(['layout city='+document.querySelector('.layout_table #city').value])"))
        page.close()

        # ---------------- T8 search with mouse on page reload? none ----------------
        out("\nSAFETY LOG:")
        for l in safety.LOG:
            out("  ", l[:300])
        out("audited_at", datetime.datetime.utcnow().isoformat() + "Z")
        b.close()


if __name__ == "__main__":
    main()
