"""Reference audit: https://pauljadam.com/demos/keyboard-focus-only.html
Run: cd scripts/pja-keyboard-focus-only && <venv python> audit.py > audit_output.txt
"""
import sys, os, datetime
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from playwright.sync_api import sync_playwright
from pja4_helpers import make_context, active, press, tab_cycle, tab_to, mouse_click_center, clicks

URL = "https://pauljadam.com/demos/keyboard-focus-only.html"
out = []
P = out.append

# Watches DOM mutations other than the page's own html class toggling (as-mouseuser/as-keyboarduser)
OBSERVER = """() => { window.__muts = [];
  new MutationObserver(ms => ms.forEach(m => { if (!(m.target === document.documentElement && m.attributeName === 'class'))
     window.__muts.push(m.type + ' ' + (m.target.tagName||'#text') + ' ' + (m.attributeName||'')); }))
   .observe(document.body, {subtree:true, childList:true, attributes:true, characterData:true}); }"""

STATE_JS = """() => { const k = document.getElementById('keyboard-only');
  return {text: k.querySelector('input[type=text]').value, checkbox: document.getElementById('checkbox').checked,
          radio: document.getElementById('radio').checked, select: document.getElementById('select').value,
          htmlClass: document.documentElement.className, url: location.href, mutations: window.__muts ? window.__muts.slice(0,10) : null}; }"""

OUTLINE_JS = "() => { const a = document.activeElement, cs = getComputedStyle(a); return a.tagName + ' outline: ' + cs.outlineStyle + ' ' + cs.outlineWidth + ' ' + cs.outlineColor; }"


def fresh(browser, log):
    ctx = make_context(browser, URL, log)
    page = ctx.new_page()
    page.on("console", lambda m: P(f"  console[{m.type}]: {m.text[:140]}"))
    page.goto(URL, wait_until="load")
    page.wait_for_timeout(600)
    page.evaluate(OBSERVER)
    return ctx, page


def st(page):
    return page.evaluate(STATE_JS)


def main():
    P(f"audit start {datetime.datetime.utcnow().isoformat()}Z  url={URL}")
    log = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # ======================= MOUSE =======================
        ctx, page = fresh(browser, log)
        P(f"  initial: {st(page)}")
        P("\n=== MOUSE task follow-pauljadam-link ===")
        n0 = len(log)
        mouse_click_center(page, "#keyboard-only a", out)
        page.wait_for_timeout(1000)
        P(f"  new safety-log entries: {log[n0:]}  url now={page.url}")
        ctx.close()
        P("  (aborted navigation leaves an error page; reloading a fresh page for the next tasks)")
        ctx, page = fresh(browser, log)

        P("\n=== MOUSE task press-open-button ===")
        mouse_click_center(page, "#keyboard-only button", out)
        page.wait_for_timeout(300)
        P(f"  state: {st(page)}  active={active(page)}  {page.evaluate(OUTLINE_JS)}")
        P(f"  click log: {clicks(page)}")
        P(f"  button attrs: {page.evaluate('() => { const b = document.querySelector(`#keyboard-only button`); return {type: b.type, onclick: b.getAttribute(`onclick`), form: !!b.form}; }')}")

        P("\n=== MOUSE task type-in-text-field ===")
        mouse_click_center(page, "#keyboard-only input[type=text]", out)
        page.keyboard.type("Test Person")
        P(f"  state: {st(page)}  {page.evaluate(OUTLINE_JS)}")

        P("\n=== MOUSE task toggle-checkbox ===")
        mouse_click_center(page, "#checkbox", out)
        page.wait_for_timeout(100)
        P(f"  click box -> checkbox={st(page)['checkbox']}  {page.evaluate(OUTLINE_JS)}")
        mouse_click_center(page, "label[for=checkbox]", out)
        page.wait_for_timeout(100)
        P(f"  click label -> checkbox={st(page)['checkbox']}")

        P("\n=== MOUSE task select-radio-button ===")
        mouse_click_center(page, "#radio", out)
        page.wait_for_timeout(100)
        P(f"  radio={st(page)['radio']}  {page.evaluate(OUTLINE_JS)}")

        P("\n=== MOUSE task choose-select-option ===")
        mouse_click_center(page, "#select", out)
        page.wait_for_timeout(400)
        box = page.locator("#select").bounding_box()
        P(f"  select box: {box}; active={active(page)}")
        # Native popup: try clicking where 'Option 2' would be drawn below the select
        page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] * 2.5)
        page.wait_for_timeout(300)
        P(f"  after clicking below select (popup Option 2 position): select={st(page)['select']}")
        ctx.close()

        # ======================= KEYBOARD: full Tab cycle =======================
        P("\n=== KEYBOARD: full Tab cycle from fresh load (includes iframe) ===")
        ctx, page = fresh(browser, log)
        P(f"  start active: {active(page)}")
        tab_cycle(page, out, max_tabs=60)
        ctx.close()

        # ======================= KEYBOARD tasks =======================
        ctx, page = fresh(browser, log)
        P("\n=== KEYBOARD task follow-pauljadam-link ===")
        n = tab_to(page, "() => document.activeElement.closest && !!document.activeElement.closest('#keyboard-only') && document.activeElement.tagName==='A'", out)
        P(f"  Tabs: {n}  {page.evaluate(OUTLINE_JS)}  htmlClass={st(page)['htmlClass']}")
        n0 = len(log)
        page.keyboard.press("Enter"); page.wait_for_timeout(1000)
        P(f"  Enter -> new safety-log entries: {log[n0:]} url now={page.url}")
        ctx.close()

        ctx, page = fresh(browser, log)
        P("\n=== KEYBOARD task press-open-button ===")
        n = tab_to(page, "() => document.activeElement.tagName==='BUTTON'", out)
        P(f"  Tabs: {n}  {page.evaluate(OUTLINE_JS)}")
        press(page, "Enter", out)
        press(page, "Space", out)
        P(f"  state after Enter+Space: {st(page)}  clicks={clicks(page)}")

        P("\n=== KEYBOARD task type-in-text-field ===")
        press(page, "Tab", out)
        page.keyboard.type("Test Person")
        P(f"  typed 'Test Person': {st(page)['text']!r}  {page.evaluate(OUTLINE_JS)}")

        P("\n=== KEYBOARD task toggle-checkbox ===")
        press(page, "Tab", out)
        P(f"  {page.evaluate(OUTLINE_JS)}")
        press(page, "Space", out)
        P(f"  Space -> checkbox={st(page)['checkbox']}")
        press(page, "Enter", out)
        P(f"  Enter -> checkbox={st(page)['checkbox']} (Enter does not toggle native checkboxes)")

        P("\n=== KEYBOARD task select-radio-button ===")
        press(page, "Tab", out)
        P(f"  {page.evaluate(OUTLINE_JS)}")
        P(f"  radio checked on focus (single radio, focus alone does not check): {st(page)['radio']}")
        press(page, "Space", out)
        P(f"  Space -> radio={st(page)['radio']}")

        P("\n=== KEYBOARD task choose-select-option ===")
        press(page, "Tab", out)
        P(f"  {page.evaluate(OUTLINE_JS)}")
        press(page, "ArrowDown", out)
        P(f"  ArrowDown -> select={st(page)['select']}")
        press(page, "ArrowUp", out)
        P(f"  ArrowUp -> select={st(page)['select']}")
        press(page, "End", out)
        P(f"  End -> select={st(page)['select']}")
        press(page, "Home", out)
        P(f"  Home -> select={st(page)['select']}")
        ctx.close()

        P("\n  -- select: alternative Space to open + ArrowDown + Enter, fresh page --")
        ctx, page = fresh(browser, log)
        n = tab_to(page, "() => document.activeElement.id==='select'", [], max_tabs=20)
        P(f"  Tabs to select: {n} -> {active(page)}")
        press(page, "Space", out)
        press(page, "ArrowDown", out)
        press(page, "Enter", out)
        P(f"  Space, ArrowDown, Enter -> select={st(page)['select']}")
        P(f"  final state: {st(page)}")
        ctx.close()

        browser.close()
    P("\nSAFETY LOG (aborted requests/navigations):")
    for l in log or ["(none)"]:
        P("  " + l)
    P(f"audit end {datetime.datetime.utcnow().isoformat()}Z")


if __name__ == "__main__":
    try:
        main()
    finally:
        print("\n".join(out))
