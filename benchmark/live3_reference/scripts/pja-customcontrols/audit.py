"""Reference audit: https://pauljadam.com/demos/customcontrols.html

Demo page of 15 button-like widgets; each, when activated, writes a message
into div#status (role=alert). One task per widget.
Mouse: page.mouse.click at element centre on a fresh page.
Keyboard: page.keyboard only on a fresh page: Tab until the widget is the
activeElement (or a full cycle proves it never is), then Enter / Space
(separate fresh loads), plus arrows for widgets that do not respond.
"""
import os, sys
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import make_context, active

URL = "https://pauljadam.com/demos/customcontrols.html"
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)

WIDGETS = "[...document.querySelectorAll('button, [role=button]')]"
IDX = f"() => {WIDGETS}.indexOf(document.activeElement)"
STATUS = "() => document.getElementById('status').innerText.trim()"
STATE = "() => ({status: document.getElementById('status').innerText.trim(), hash: location.hash, scrollY: Math.round(scrollY)})"

P("audit started", datetime.now(timezone.utc).isoformat())
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    log = []
    ctx = make_context(b, URL, log)

    def fresh():
        page = ctx.new_page()
        page.on("dialog", lambda d: (P("  dialog:", d.message), d.accept()))
        page.goto(URL, wait_until="networkidle")
        return page

    page = fresh()
    info = page.evaluate(f"""() => {WIDGETS}.map((e, i) => {{
        const r = e.getBoundingClientRect();
        return {{i, tag: e.tagName.toLowerCase(), cls: e.className || '', tabindex: e.getAttribute('tabindex'),
                 href: e.getAttribute('href'), title: e.getAttribute('title'),
                 text: (e.innerText || e.getAttribute('aria-label') || '').trim(),
                 tabIndexProp: e.tabIndex, w: Math.round(r.width), h: Math.round(r.height)}}; }})""")
    P("== Widgets (DOM order) ==")
    for w in info:
        P(" ", w)

    # ---- full Tab cycle ----
    P("\n== Full Tab cycle from fresh load ==")
    order = []
    for i in range(1, 20):
        page.keyboard.press("Tab")
        idx = page.evaluate(IDX)
        P(f"Tab x{i}: widget#{idx} {active(page)}")
        if idx in order:
            break
        if idx >= 0:
            order.append(idx)
    P("widgets reached by Tab (in order):", order)
    unreachable = [w["i"] for w in info if w["i"] not in order]
    P("widgets never focused in full Tab cycle:", unreachable)
    page.keyboard.press("Shift+Tab"); P("Shift+Tab ->", active(page))
    page.close()

    for w in info:
        i = w["i"]
        P(f"\n== Widget #{i}: <{w['tag']}> class='{w['cls']}' tabindex={w['tabindex']} text='{w['text']}' title='{w['title']}' ==")
        # Mouse
        page = fresh()
        loc = page.locator("button, [role=button]").nth(i)
        loc.scroll_into_view_if_needed()
        box = loc.bounding_box()
        cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        page.mouse.click(cx, cy); page.wait_for_timeout(300)
        P(f"MOUSE click centre ({cx:.0f},{cy:.0f}) -> {page.evaluate(STATE)}; active={active(page)}")
        page.close()
        # Keyboard
        if i not in order:
            P("KEYBOARD: never receives focus in a full Tab cycle (see cycle above); no keyboard route to it")
            continue
        n_tabs = order.index(i) + 1
        for keys in (["Enter"], ["Space"], ["ArrowDown", "ArrowRight", "NumpadEnter"]):
            page = fresh()
            for _ in range(n_tabs):
                page.keyboard.press("Tab")
            assert page.evaluate(IDX) == i, (page.evaluate(IDX), i)
            seq = []
            for k in keys:
                page.keyboard.press(k); page.wait_for_timeout(250)
                seq.append(f"{k} -> {page.evaluate(STATE)}")
            P(f"KEYBOARD: Tab x{n_tabs} -> {active(page)}; " + " | ".join(seq))
            page.close()

    P("\nSafety log:", log if log else "no POST/PUT/PATCH/DELETE, WebSocket or out-of-scope navigation attempted")
    ctx.close(); b.close()
P("audit finished", datetime.now(timezone.utc).isoformat())
open(os.path.join(HERE, "audit_output.txt"), "w").write("\n".join(out) + "\n")
