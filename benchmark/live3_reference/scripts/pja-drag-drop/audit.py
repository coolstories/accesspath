"""Reference audit: https://pauljadam.com/demos/drag-drop.html
Run: cd scripts/pja-drag-drop && <venv python> audit.py > audit_output.txt
"""
import sys, os, datetime
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from playwright.sync_api import sync_playwright
from pja4_helpers import make_context, active, press, tab_cycle, mouse_click_center, clicks

URL = "https://pauljadam.com/demos/drag-drop.html"
TARGET = [("mars", 0), ("earth", 1), ("saturn", 2), ("jupiter", 3)]  # smallest -> largest
out = []
P = out.append

STATE_JS = """() => {
  const lis = [...document.querySelectorAll('ol li')];
  const slots = lis.map(li => [...li.querySelectorAll('button[draggable]')].map(b => b.id).join('+') || '-');
  const pool = [...document.querySelectorAll('div[ondrop] fieldset button[draggable]')].map(b => b.id);
  return {slots, pool, alert: document.querySelector('[role=alert]').innerText,
          pressed: [...document.querySelectorAll('button[aria-pressed=true]')].map(b=>b.id),
          dropButtonsVisible: [...document.querySelectorAll('ol li button:not([draggable])')].filter(b=>!b.hidden).length};
}"""


def fresh(browser, log):
    ctx = make_context(browser, URL, log)
    page = ctx.new_page()
    page.on("console", lambda m: P(f"  console[{m.type}]: {m.text[:160]}"))
    page.goto(URL, wait_until="load")
    page.wait_for_timeout(500)
    return ctx, page


def drag_mouse(page, src_sel, dst_sel):
    s = page.locator(src_sel).first.bounding_box()
    d = page.locator(dst_sel).first.bounding_box()
    sx, sy = s["x"] + s["width"] / 2, s["y"] + s["height"] / 2
    dx, dy = d["x"] + d["width"] / 2, d["y"] + d["height"] / 2
    page.mouse.move(sx, sy)
    page.mouse.down()
    page.mouse.move(sx + 5, sy + 5, steps=3)
    page.mouse.move(dx, dy, steps=15)
    page.mouse.up()
    page.wait_for_timeout(200)
    P(f"  mouse drag {src_sel} ({sx:.0f},{sy:.0f}) -> {dst_sel} ({dx:.0f},{dy:.0f})")


def main():
    P(f"audit start {datetime.datetime.utcnow().isoformat()}Z  url={URL}")
    log = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # ---------------- MOUSE: HTML5 drag and drop ----------------
        P("\n=== MOUSE task order-planets: native drag (mouse down/move/up) ===")
        ctx, page = fresh(browser, log)
        P(f"  initial state: {page.evaluate(STATE_JS)}")
        for planet, idx in TARGET:
            drag_mouse(page, f"#{planet}", f"ol li >> nth={idx}")
            P(f"  state: {page.evaluate(STATE_JS)}")

        P("\n=== MOUSE task reset: click Reset ===")
        mouse_click_center(page, "button[onclick^=resetView]", out)
        page.wait_for_timeout(200)
        P(f"  state after Reset: {page.evaluate(STATE_JS)}")
        ctx.close()

        P("\n=== MOUSE alternate route: click planet (grab) then click slot button ===")
        ctx, page = fresh(browser, log)
        for planet, idx in TARGET:
            mouse_click_center(page, f"#{planet}", out)
            page.wait_for_timeout(150)
            mouse_click_center(page, f"ol li >> nth={idx} >> button:not([draggable])", out)
            page.wait_for_timeout(150)
            P(f"  state: {page.evaluate(STATE_JS)}")
        ctx.close()

        # ---------------- KEYBOARD: full Tab cycle ----------------
        P("\n=== KEYBOARD: full Tab cycle from fresh load ===")
        ctx, page = fresh(browser, log)
        P(f"  start active: {active(page)}")
        tab_cycle(page, out)
        ctx.close()

        # ---------------- KEYBOARD: order planets ----------------
        P("\n=== KEYBOARD task order-planets (Tab + Enter/Space only) ===")
        ctx, page = fresh(browser, log)
        total = {"Tab": 0, "Enter": 0, "Space": 0}
        for n, (planet, idx) in enumerate(TARGET):
            act_key = "Enter" if n % 2 == 0 else "Space"
            # Tab forward to the planet button
            for i in range(1, 40):
                page.keyboard.press("Tab"); total["Tab"] += 1
                page.wait_for_timeout(60)
                a = active(page)
                P(f"  Tab -> {a}")
                if page.evaluate(f"() => document.activeElement.id === '{planet}'"):
                    break
            else:
                P(f"  could not reach #{planet} by Tab"); break
            press(page, act_key, out); total[act_key] += 1
            P(f"  after {act_key} on {planet}: {page.evaluate(STATE_JS)}")
            slot_label = ["Smallest", "Small", "Large", "Largest"][idx]
            for i in range(1, 40):
                page.keyboard.press("Tab"); total["Tab"] += 1
                page.wait_for_timeout(60)
                a = active(page)
                P(f"  Tab -> {a}")
                if page.evaluate(f"() => document.activeElement.tagName==='BUTTON' && !document.activeElement.draggable && document.activeElement.innerText.trim()==='{slot_label}'"):
                    break
            else:
                P(f"  could not reach slot button {slot_label} by Tab"); break
            press(page, act_key, out); total[act_key] += 1
            P(f"  after {act_key} on slot {slot_label}: {page.evaluate(STATE_JS)}")
        P(f"  KEY TOTALS order-planets: {total}")
        P(f"  final state: {page.evaluate(STATE_JS)}")

        # ---------------- KEYBOARD: reset ----------------
        P("\n=== KEYBOARD task reset (continuing same page) ===")
        n = 0
        for i in range(1, 40):
            page.keyboard.press("Tab"); n += 1
            page.wait_for_timeout(60)
            a = active(page)
            P(f"  Tab -> {a}")
            if page.evaluate("() => (document.activeElement.getAttribute('onclick')||'').startsWith('resetView')"):
                break
        press(page, "Enter", out)
        P(f"  Tabs to Reset: {n}; state after Enter on Reset: {page.evaluate(STATE_JS)}")
        ctx.close()

        P("\n=== KEYBOARD task reset from fresh page after one keyboard move (Space on Reset) ===")
        ctx, page = fresh(browser, log)
        for k in ["Tab", "Tab", "Tab", "Enter", "Tab", "Tab", "Tab", "Tab", "Enter"]:
            press(page, k, out)
        P(f"  state: {page.evaluate(STATE_JS)}")
        n = 0
        for i in range(1, 40):
            page.keyboard.press("Tab"); n += 1
            page.wait_for_timeout(60)
            if page.evaluate("() => (document.activeElement.getAttribute('onclick')||'').startsWith('resetView')"):
                break
        P(f"  Tabs to Reset: {n} -> {active(page)}")
        press(page, "Space", out)
        P(f"  state after Space on Reset: {page.evaluate(STATE_JS)}")
        ctx.close()

        # ---------------- KEYBOARD: Escape cancels a grab ----------------
        P("\n=== KEYBOARD extra: grab then Escape ===")
        ctx, page = fresh(browser, log)
        for k in ["Tab", "Tab", "Tab"]:
            press(page, k, out)
        press(page, "Enter", out)
        P(f"  after grab: {page.evaluate(STATE_JS)}")
        press(page, "Escape", out)
        P(f"  after Escape: {page.evaluate(STATE_JS)}")
        ol = page.evaluate("() => getComputedStyle(document.activeElement).outlineStyle + ' ' + getComputedStyle(document.activeElement).outlineWidth")
        P(f"  focus outline on active: {ol}")
        ctx.close()

        browser.close()
    P("\nSAFETY LOG (aborted requests/navigations):")
    for l in log or ["  (none)"]:
        P("  " + l)
    P(f"audit end {datetime.datetime.utcnow().isoformat()}Z")


if __name__ == "__main__":
    try:
        main()
    finally:
        print("\n".join(out))
