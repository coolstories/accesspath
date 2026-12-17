"""Reference audit: https://pauljadam.com/demos/tooltip.html

One task per tooltip widget (plus the red SVG circle at the bottom, which has
its own click handler). Mouse: page.mouse.move to the trigger centre (hover)
and page.mouse.click where the widget reacts to clicks. Keyboard: Tab from the
top of a freshly loaded page, then Enter / Space / Escape.
A tooltip counts as shown when its computed visibility is 'visible' and
display is not 'none' and it has a non-zero box.
"""
import os, sys, datetime
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from safety import make_context, active

URL = "https://pauljadam.com/demos/tooltip.html"
SAFETY_LOG = []

TIP = """(id)=>{const e=document.getElementById(id);if(!e) return {shown:false, note:'element not in document (page '+location.href+')'};const cs=getComputedStyle(e);const r=e.getBoundingClientRect();
return {shown: cs.visibility==='visible' && cs.display!=='none' && r.width>0 && r.height>0,
        visibility:cs.visibility, display:cs.display, text:e.innerText.trim().replace(/\\s+/g,' ').slice(0,80)}}"""
TIPS = ["mytooltip", "mytooltip2", "tooltip-html", "mytooltip3", "tooltip", "mytooltip4", "mytooltip5"]
ALL = """(ids)=>ids.map(id=>{const e=document.getElementById(id);const cs=getComputedStyle(e);const r=e.getBoundingClientRect();
return id+':'+((cs.visibility==='visible'&&cs.display!=='none'&&r.width>0)?'SHOWN':'hidden')})"""


def tip(page, i):
    return page.evaluate(TIP, i)


def shown(page):
    return [s for s in page.evaluate(ALL, TIPS) if s.endswith("SHOWN")]


def fresh(browser):
    ctx = make_context(browser, URL, SAFETY_LOG)
    page = ctx.new_page()
    page.on("pageerror", lambda e: print("    [pageerror]", e))
    page.on("framenavigated", lambda f: print("    [framenavigated]", f.url) if f == page.main_frame else None)
    page.goto(URL, wait_until="networkidle")
    page.wait_for_timeout(500)
    return ctx, page


def centre(page, sel):
    b = page.locator(sel).first.bounding_box()
    return b["x"] + b["width"] / 2, b["y"] + b["height"] / 2


def scroll_into_view_with_wheel(page, sel):
    """Mouse-wheel scroll until the element's centre is inside the viewport."""
    for _ in range(20):
        b = page.locator(sel).first.bounding_box()
        cy = b["y"] + b["height"] / 2
        if 80 < cy < 820:
            return
        page.mouse.wheel(0, 300 if cy >= 820 else -300)
        page.wait_for_timeout(250)


def hover(page, sel, tip_id):
    page.mouse.move(5, 5)
    page.wait_for_timeout(200)
    scroll_into_view_with_wheel(page, sel)
    c = centre(page, sel)
    page.mouse.move(c[0], c[1], steps=6)
    page.wait_for_timeout(400)
    print(f"    mouse hover {sel} at ({c[0]:.0f},{c[1]:.0f}) -> {tip_id}: {tip(page, tip_id)}")
    return c


def key(page, k, tip_id, n=1, wait=300):
    for _ in range(n):
        page.keyboard.press(k)
        page.wait_for_timeout(wait)
    print(f"    key {k} x{n} -> active={active(page)} | {tip_id}: {tip(page, tip_id)}")


def tab_to(page, css, tip_id=None, limit=30):
    for i in range(1, limit + 1):
        page.keyboard.press("Tab")
        page.wait_for_timeout(300)
        hit = page.evaluate("(c)=>!!document.activeElement && document.activeElement.matches(c)", css)
        print(f"    Tab #{i}: {active(page)}" + (f" | {tip_id}: {tip(page, tip_id)['shown']}" if tip_id else ""))
        if hit:
            return i
    return None


def header(t):
    print("\n" + "=" * 70 + f"\n{t}\n" + "=" * 70)


def simple_task(b, name, trigger_sel, tip_id, click=True, activate_keys=True):
    header(f"TASK {name}: MOUSE")
    ctx, page = fresh(b)
    print("    initial:", tip(page, tip_id))
    c = hover(page, trigger_sel, tip_id)
    page.mouse.move(5, 5, steps=4)
    page.wait_for_timeout(300)
    print(f"    mouse moved away -> {tip_id}: {tip(page, tip_id)}")
    if click:
        page.mouse.move(c[0], c[1], steps=4)
        page.mouse.click(c[0], c[1])
        page.wait_for_timeout(400)
        print(f"    mouse click trigger -> {tip_id}: {tip(page, tip_id)} url={page.url}")
    ctx.close()

    header(f"TASK {name}: KEYBOARD")
    ctx, page = fresh(b)
    n = tab_to(page, trigger_sel, tip_id)
    print(f"    reached {trigger_sel} with {n} Tabs")
    if n:
        key(page, "Escape", tip_id)
        if activate_keys:
            key(page, "Enter", tip_id)
            key(page, "Enter", tip_id)
            key(page, "Space", tip_id)
            key(page, "Space", tip_id)
        key(page, "Tab", tip_id)
        key(page, "Shift+Tab", tip_id)
    print("    url at end:", page.url)
    ctx.close()


def run(p):
    b = p.chromium.launch(headless=True)
    print("Browser: Chromium", b.version, "headless, viewport 1280x900")

    header("Full tab order from fresh load (30 Tabs) with shown tooltips")
    ctx, page = fresh(b)
    print("    initially shown:", shown(page))
    for i in range(1, 31):
        page.keyboard.press("Tab")
        page.wait_for_timeout(300)
        print(f"    Tab #{i}: {active(page)} | shown={shown(page)}")
    print("    circle1 tabIndex:", page.evaluate("()=>document.getElementById('circle1').tabIndex"),
          "| svg <a> tabIndex:", page.evaluate("()=>document.querySelectorAll('svg a')[0].tabIndex"),
          "| rect tabIndex:", page.evaluate("()=>document.querySelector('svg rect[tabindex]').tabIndex"))
    ctx.close()

    simple_task(b, "help-button-describedby", "#mytooltipbutton", "mytooltip")
    simple_task(b, "help-button-labelledby", "#mytooltipbutton2", "mytooltip2")
    # click / Enter on this real link would leave scope (pauljadam.com home), so neither is sent
    simple_task(b, "link-tooltip", "#mytooltiplink", "mytooltip3", click=False, activate_keys=False)
    simple_task(b, "div-role-button-tooltip", "#mytooltipdiv", "mytooltip4")
    simple_task(b, "javascript-link-tooltip", "#mytooltiplinkprevent", "mytooltip5")

    # ------------------------------------------------------------ Math Help HTML tooltip
    header("TASK math-help-html-tooltip: MOUSE")
    ctx, page = fresh(b)
    c = hover(page, "#tooltip-button-html", "tooltip-html")
    tb = page.locator("#tooltip-html").bounding_box()
    print("    tooltip box:", tb)
    lk = centre(page, "#tooltip-html a")
    page.mouse.move(tb["x"] + 20, tb["y"] + 20, steps=4)
    page.wait_for_timeout(400)
    print("    mouse moved into tooltip ->", tip(page, "tooltip-html"))
    page.mouse.move(lk[0], lk[1], steps=6)
    page.wait_for_timeout(300)
    print("    mouse over link inside tooltip ->", tip(page, "tooltip-html")["shown"])
    page.mouse.click(lk[0], lk[1])
    page.wait_for_timeout(1200)
    print("    mouse click link inside tooltip -> url", page.url, "| safety log so far:", SAFETY_LOG[-1:] )
    ctx.close()
    ctx, page = fresh(b)
    scroll_into_view_with_wheel(page, "#tooltip-button-html")
    c = centre(page, "#tooltip-button-html")
    page.mouse.move(c[0], c[1], steps=4)
    page.mouse.click(c[0], c[1])
    page.wait_for_timeout(300)
    print("    mouse click Math Help button (while hovering) ->", tip(page, "tooltip-html")["shown"],
          page.evaluate("()=>document.getElementById('tooltip-button-html').getAttribute('aria-expanded')"))
    page.mouse.move(c[0] + 400, c[1], steps=4)
    page.wait_for_timeout(400)
    print("    mouse moved away after click ->", tip(page, "tooltip-html")["shown"])
    ctx.close()

    header("TASK math-help-html-tooltip: KEYBOARD")
    ctx, page = fresh(b)
    n = tab_to(page, "#tooltip-button-html", "tooltip-html")
    print(f"    reached Math Help? button with {n} Tabs ->", tip(page, "tooltip-html"))
    key(page, "Tab", "tooltip-html")
    key(page, "Tab", "tooltip-html")
    print("    link inside tooltip focused?", page.evaluate("()=>document.activeElement===document.querySelector('#tooltip-html a')"))
    key(page, "Shift+Tab", "tooltip-html")
    key(page, "Escape", "tooltip-html")
    key(page, "Shift+Tab", "tooltip-html")
    key(page, "Enter", "tooltip-html")
    key(page, "Space", "tooltip-html")
    ctx.close()
    ctx, page = fresh(b)
    n = tab_to(page, "#tooltip-html a", "tooltip-html")
    print(f"    reached link inside tooltip with {n} Tabs")
    key(page, "Enter", "tooltip-html", wait=1200)
    print("    url after Enter on link:", page.url, "| safety log:", SAFETY_LOG[-1:])
    ctx.close()

    # ------------------------------------------------------------ SVG rect tooltip
    header("TASK svg-rect-tooltip: MOUSE")
    ctx, page = fresh(b)
    hover(page, "svg rect[tabindex]", "tooltip")
    c = centre(page, "svg rect[tabindex]")
    page.mouse.click(c[0], c[1])
    page.wait_for_timeout(300)
    print("    mouse click rect ->", tip(page, "tooltip"))
    page.mouse.move(5, 5, steps=3)
    page.wait_for_timeout(300)
    print("    mouse away ->", tip(page, "tooltip"))
    ctx.close()
    header("TASK svg-rect-tooltip: KEYBOARD")
    ctx, page = fresh(b)
    n = tab_to(page, "svg rect[tabindex]", "tooltip")
    print(f"    reached svg rect with {n} Tabs ->", tip(page, "tooltip"))
    key(page, "Enter", "tooltip")
    key(page, "Space", "tooltip")
    key(page, "Tab", "tooltip")
    ctx.close()

    # ------------------------------------------------------------ SVG link tooltip
    header("TASK svg-link-tooltip: MOUSE")
    ctx, page = fresh(b)
    hover(page, "svg a rect", "tooltip")
    c = centre(page, "svg a rect")
    page.mouse.click(c[0], c[1])
    page.wait_for_timeout(300)
    print("    mouse click svg link ->", tip(page, "tooltip"), "url", page.url)
    ctx.close()
    header("TASK svg-link-tooltip: KEYBOARD")
    ctx, page = fresh(b)
    n = tab_to(page, "svg a", "tooltip")
    print(f"    reached svg <a> with {n} Tabs ->", tip(page, "tooltip"))
    key(page, "Enter", "tooltip")
    key(page, "Tab", "tooltip")
    ctx.close()

    # ------------------------------------------------------------ red circle
    COL = "()=>document.getElementById('circle1').style.fill"
    header("TASK red-circle: MOUSE")
    ctx, page = fresh(b)
    print("    initial fill:", page.evaluate(COL))
    scroll_into_view_with_wheel(page, "#circle1")
    c = centre(page, "#circle1")
    page.mouse.move(c[0], c[1], steps=4)
    page.mouse.click(c[0], c[1])
    page.wait_for_timeout(300)
    print(f"    mouse click circle at ({c[0]:.0f},{c[1]:.0f}) -> fill {page.evaluate(COL)} active={active(page)}")
    ctx.close()
    header("TASK red-circle: KEYBOARD")
    ctx, page = fresh(b)
    n = tab_to(page, "#circle1")
    print(f"    reached circle with {n} Tabs; fill={page.evaluate(COL)}")
    for k in ["Enter", "Tab", "Shift+Tab", "Space"]:
        page.keyboard.press(k); page.wait_for_timeout(250)
        print(f"    {k} -> fill {page.evaluate(COL)} active={active(page)} url={page.url}")
    ctx.close()

    print("\nSAFETY LOG (attempted and aborted):", SAFETY_LOG or "none")
    b.close()


if __name__ == "__main__":
    print("audit run at", datetime.datetime.now(datetime.timezone.utc).isoformat())
    with sync_playwright() as p:
        run(p)
