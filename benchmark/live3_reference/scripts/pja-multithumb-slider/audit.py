"""Reference audit: https://pauljadam.com/demos/multithumb-slider.html

Two "multi-thumb" sliders, each built from two overlapping native
<input type=range> elements (pointer-events:none on the input, pointer-events:all
on the thumb). Mouse: drag each thumb with mouse down/move/up. Keyboard: Tab from
the top of a fresh page, arrows / Home / End / PageUp / PageDown.
"""
import os, sys, datetime
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from safety import make_context, active

URL = "https://pauljadam.com/demos/multithumb-slider.html"
SAFETY_LOG = []
ST = """()=>{const r=[...document.querySelectorAll('input[type=range]')];
const sp=[...document.querySelectorAll('span[id$="-value"]')];
return {inputs:r.map((e,i)=>'#'+i+'('+e.id+')='+e.value), outputs:sp.map((e,i)=>'span#'+i+'('+e.id+')='+e.textContent.trim())}}"""


def st(page):
    return page.evaluate(ST)


def fresh(browser):
    ctx = make_context(browser, URL, SAFETY_LOG)
    page = ctx.new_page()
    page.on("pageerror", lambda e: print("    [pageerror]", e))
    page.goto(URL, wait_until="networkidle")
    page.wait_for_timeout(500)
    return ctx, page


def key(page, k, n=1, wait=120):
    for _ in range(n):
        page.keyboard.press(k)
        page.wait_for_timeout(wait)
    print(f"    key {k} x{n} -> active={active(page)} {st(page)}")


def header(t):
    print("\n" + "=" * 70 + f"\n{t}\n" + "=" * 70)


THUMB_X = """(i)=>{const e=document.querySelectorAll('input[type=range]')[i];const r=e.getBoundingClientRect();
const min=+e.min,max=+e.max,v=+e.value;const thumb=16; // chromium default thumb width approx
return {x:r.left+thumb/2+(r.width-thumb)*(v-min)/(max-min), y:r.top+r.height/2, left:r.left, width:r.width, top:r.top, height:r.height}}"""

HIT = """([x,y])=>{const e=document.elementFromPoint(x,y);return e? (e.tagName+'#'+e.id+' idx='+[...document.querySelectorAll('input[type=range]')].indexOf(e)) : null}"""


def drag_thumb(page, idx, to_value, label):
    t = page.evaluate(THUMB_X, idx)
    tx = t["left"] + 8 + (t["width"] - 16) * to_value / 10
    print(f"    {label}: thumb of input #{idx} at ({t['x']:.0f},{t['y']:.0f}); elementFromPoint there = {page.evaluate(HIT, [t['x'], t['y']])}")
    page.mouse.move(t["x"], t["y"], steps=4)
    page.mouse.down()
    page.mouse.move(tx, t["y"], steps=12)
    page.mouse.up()
    page.wait_for_timeout(300)
    print(f"    mouse drag to x={tx:.0f} (value {to_value}) -> {st(page)}")


def run(p):
    b = p.chromium.launch(headless=True)
    print("Browser: Chromium", b.version, "headless, viewport 1280x900")

    header("Geometry and tab order")
    ctx, page = fresh(b)
    print("    initial", st(page))
    for i in range(4):
        print(f"    input #{i} rect:", page.evaluate(THUMB_X, i))
    print("    duplicate ids:", page.evaluate("()=>['min','max','min-value','max-value'].map(i=>i+':'+document.querySelectorAll('#'+i).length)"))
    print("    labels:", page.evaluate("()=>[...document.querySelectorAll('input[type=range]')].map(e=>e.labels.length+' label(s): '+[...e.labels].map(l=>l.textContent.trim()).join('|'))"))
    for i in range(1, 9):
        page.keyboard.press("Tab")
        page.wait_for_timeout(150)
        idx = page.evaluate("()=>[...document.querySelectorAll('input[type=range]')].indexOf(document.activeElement)")
        print(f"    Tab #{i}: {active(page)} range-index={idx}")
    ctx.close()

    header("TASK set-number-range (fieldset 1): MOUSE")
    ctx, page = fresh(b)
    drag_thumb(page, 0, 3, "drag Min thumb 1 -> 3")
    drag_thumb(page, 1, 6, "drag Max thumb 9 -> 6")
    # click on track (not thumb) to see if pointer-events:none blocks it
    t = page.evaluate(THUMB_X, 0)
    x = t["left"] + t["width"] * 0.85
    print("    elementFromPoint on bare track:", page.evaluate(HIT, [x, t["y"]]))
    page.mouse.click(x, t["y"])
    page.wait_for_timeout(300)
    print("    mouse click on bare track at 85% ->", st(page))
    ctx.close()

    header("TASK set-number-range (fieldset 1): KEYBOARD")
    ctx, page = fresh(b)
    page.keyboard.press("Tab"); page.keyboard.press("Tab"); page.keyboard.press("Tab")
    page.wait_for_timeout(150)
    print("    after Tab x3:", active(page))
    key(page, "ArrowRight", n=2)
    key(page, "ArrowUp")
    key(page, "ArrowLeft")
    key(page, "Tab")
    key(page, "ArrowLeft", n=3)
    key(page, "ArrowDown")
    key(page, "End")
    key(page, "Home")
    key(page, "PageUp")
    key(page, "PageDown")
    ctx.close()

    header("TASK set-number-range-margin-left (fieldset 2): MOUSE")
    ctx, page = fresh(b)
    drag_thumb(page, 2, 4, "drag second-fieldset Min thumb 1 -> 4")
    drag_thumb(page, 3, 7, "drag second-fieldset Max thumb 9 -> 7")
    ctx.close()

    header("TASK set-number-range-margin-left (fieldset 2): KEYBOARD")
    ctx, page = fresh(b)
    for i in range(5):
        page.keyboard.press("Tab")
        page.wait_for_timeout(100)
    print("    after Tab x5:", active(page),
          "range-index=", page.evaluate("()=>[...document.querySelectorAll('input[type=range]')].indexOf(document.activeElement)"))
    key(page, "ArrowRight", n=3)
    key(page, "Tab")
    print("    range-index=", page.evaluate("()=>[...document.querySelectorAll('input[type=range]')].indexOf(document.activeElement)"))
    key(page, "ArrowLeft", n=2)
    ctx.close()

    print("\nSAFETY LOG (attempted and aborted):", SAFETY_LOG or "none")
    b.close()


if __name__ == "__main__":
    print("audit run at", datetime.datetime.now(datetime.timezone.utc).isoformat())
    with sync_playwright() as p:
        run(p)
