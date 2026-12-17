"""Reference keyboard audit for https://codepo8.github.io/a11y-demos/page-with-errors.html (prefix /a11y-demos/).

Every (task, mode) pair runs on a fresh browser context + page.
Mouse mode uses only real mouse actions (locator.click / page.mouse) plus typing into a clicked field.
Keyboard mode uses only page.keyboard; page.evaluate is used only to OBSERVE state, never to focus or click.
"""
import sys, json, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import safety  # own helper in this folder
from playwright.sync_api import sync_playwright

START = "https://codepo8.github.io/a11y-demos/page-with-errors.html"
VIEWPORT = {"width": 1280, "height": 720}

ACTIVE_JS = """() => { const e = document.activeElement; if (!e || e === document.body) return {tag: e ? e.tagName : null};
 const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
 return {tag: e.tagName, id: e.id, cls: typeof e.className === 'string' ? e.className : '', text: (e.innerText || e.value || '').trim().slice(0, 30),
   href: e.getAttribute('href'), type: e.getAttribute('type'), outline: cs.outlineStyle + ' ' + cs.outlineWidth, top: Math.round(r.top)}; }"""

STATE_JS = """() => ({url: location.href, scrollY: Math.round(scrollY),
  nav_current: [...document.querySelectorAll('#sitenavigation li.current')].map(l => l.innerText.trim()),
  donation_current: [...document.querySelectorAll('.donationbutton.current')].map(d => d.innerText.trim()),
  other_value: document.querySelector('#freedonation').value,
  search_value: document.querySelector('input[type=search]').value})"""


def out(*a):
    print(*a, flush=True)


DIALOGS = []


def fresh(browser):
    ctx = browser.new_context(viewport=VIEWPORT)
    safety.install(ctx)
    page = ctx.new_page()

    def on_dialog(d):
        DIALOGS.append(d.message)
        out(f"    DIALOG {d.type}: {d.message!r}")
        d.accept()
    page.on("dialog", on_dialog)
    r = page.goto(START, wait_until="load")
    out(f"    loaded {page.url} HTTP {r.status if r else None}")
    page.wait_for_timeout(800)
    return ctx, page


def active(page):
    return page.evaluate(ACTIVE_JS)


def state(page):
    return page.evaluate(STATE_JS)


def tab_until(page, pred_js, maxn=40, key="Tab"):
    seen = []
    for i in range(1, maxn + 1):
        page.keyboard.press(key)
        a = active(page)
        seen.append(a)
        if page.evaluate(f"() => {{ const e = document.activeElement; return !!(e && ({pred_js})); }}"):
            out(f"    reached after {i} x {key}: {json.dumps(a)}")
            return i, seen
    out(f"    NOT reached after {maxn} x {key}")
    return None, seen


def tab_order(browser):
    out("\n=== full Tab order (keyboard sweep) ===")
    ctx, page = fresh(browser)
    for i in range(1, 30):
        page.keyboard.press("Tab")
        a = active(page)
        out(f"    {i:2d} {json.dumps(a)}")
        if a.get("tag") in (None, "BODY") and i > 1:
            break
    divs = page.evaluate("() => [...document.querySelectorAll('.donationbutton,.submitbutton')].map(d => d.outerHTML + ' tabIndex=' + d.tabIndex)")
    out(f"    donation divs: {divs}")
    ctx.close()


def t_search(browser):
    out("\n=== search-submit ===")
    ctx, page = fresh(browser)
    out("  MOUSE:")
    page.locator('header input[type=search]').click()
    page.keyboard.type("cats")
    with page.expect_navigation():
        page.locator('header input[type=submit]').click()
    page.wait_for_timeout(600)
    out(f"    after click 'go': {state(page)}")
    ctx.close()
    ctx, page = fresh(browser)
    out("  KEYBOARD (Enter in field):")
    tab_until(page, "e.matches('header input[type=search]')", 5)
    page.keyboard.type("cats")
    with page.expect_navigation():
        page.keyboard.press("Enter")
    page.wait_for_timeout(600)
    out(f"    after Enter: {state(page)}")
    ctx.close()
    ctx, page = fresh(browser)
    out("  KEYBOARD (Tab to 'go', Space):")
    tab_until(page, "e.matches('header input[type=search]')", 5)
    page.keyboard.type("cats")
    page.keyboard.press("Tab")
    out(f"    Tab -> {json.dumps(active(page))}")
    with page.expect_navigation():
        page.keyboard.press("Space")
    page.wait_for_timeout(600)
    out(f"    after Space on 'go': {state(page)}")
    ctx.close()


def t_sidebar(browser):
    out("\n=== sidebar-jump-to-section ===")
    js = "() => Math.round(document.querySelector('#horses').getBoundingClientRect().top)"
    ctx, page = fresh(browser)
    out(f"  MOUSE: before {state(page)} #horses top {page.evaluate(js)}")
    page.locator('#sidebar a[href="#horses"]').click()
    page.wait_for_timeout(1500)
    out(f"    click 'Horses': {state(page)} #horses top {page.evaluate(js)}")
    ctx.close()
    ctx, page = fresh(browser)
    out("  KEYBOARD:")
    tab_until(page, "e.matches('#sidebar a[href=\"#horses\"]')", 20)
    page.keyboard.press("Enter")
    page.wait_for_timeout(1500)
    out(f"    Enter: {state(page)} #horses top {page.evaluate(js)}; active {json.dumps(active(page))}")
    for target in ["#cats", "#dogs", "#sheep", "#alpacas"]:
        ctx.close()
        ctx, page = fresh(browser)
        tab_until(page, f"e.matches('#sidebar a[href=\"{target}\"]')", 20)
        page.keyboard.press("Enter")
        page.wait_for_timeout(1500)
        t = page.evaluate(f"() => Math.round(document.querySelector('{target}').getBoundingClientRect().top)")
        out(f"    Enter on {target}: url {page.url} section top {t}")
    ctx.close()


def t_sitenav(browser):
    out("\n=== sitenav-select-item ===")
    ctx, page = fresh(browser)
    out(f"  MOUSE: before {state(page)}")
    page.locator('#sitenavigation a', has_text="Adopt a Pet").click()
    page.wait_for_timeout(500)
    out(f"    click 'Adopt a Pet': {state(page)}")
    page.locator('#sitenavigation a', has_text="Jobs").click()
    page.wait_for_timeout(500)
    out(f"    click 'Jobs': {state(page)}")
    ctx.close()
    ctx, page = fresh(browser)
    out("  KEYBOARD:")
    tab_until(page, "e.closest('#sitenavigation') && e.innerText.trim() === 'Adopt a Pet'", 30)
    page.keyboard.press("Enter")
    page.wait_for_timeout(500)
    out(f"    Enter: {state(page)}")
    page.keyboard.press("Tab")
    page.keyboard.press("Tab")
    out(f"    Tab x2 -> {json.dumps(active(page))}")
    page.keyboard.press("Enter")
    page.wait_for_timeout(500)
    out(f"    Enter: {state(page)}")
    ctx.close()


def t_preset(browser):
    out("\n=== donation-preset-select ===")
    ctx, page = fresh(browser)
    out(f"  MOUSE: before {state(page)}")
    page.locator('.donationbutton', has_text="100").click()
    page.wait_for_timeout(300)
    out(f"    click '100': {state(page)}")
    page.locator('.donationbutton', has_text="200").click()
    page.wait_for_timeout(300)
    out(f"    click '200': {state(page)}")
    ctx.close()
    ctx, page = fresh(browser)
    out("  KEYBOARD:")
    n, seen = tab_until(page, "e.classList.contains('donationbutton')", 30)
    out(f"    stops visited: {[ (s.get('tag'), s.get('text') or s.get('id') or s.get('href')) for s in seen]}")
    ctx.close()
    ctx, page = fresh(browser)
    out("  KEYBOARD (keys around the preset row: Tab to 'Alpacas' link, then arrows/Space/Enter; Shift+Tab from 'Other'):")
    tab_until(page, "e.matches('#sidebar a[href=\"#alpacas\"]')", 20)
    for k in ["Tab"]:
        page.keyboard.press(k)
    out(f"    Tab after 'Alpacas' -> {json.dumps(active(page))} (preset buttons skipped)")
    for k in ["Shift+Tab", "ArrowDown", "ArrowRight", "Space", "Enter"]:
        page.keyboard.press(k)
        page.wait_for_timeout(200)
    out(f"    after Shift+Tab, ArrowDown, ArrowRight, Space, Enter: active {json.dumps(active(page))} {state(page)}")
    ctx.close()


def t_other(browser):
    out("\n=== donation-other-amount ===")
    ctx, page = fresh(browser)
    out("  MOUSE:")
    page.locator('#freedonation').click()
    page.keyboard.type("75")
    out(f"    click 'Other' field, type 75: {state(page)}")
    ctx.close()
    ctx, page = fresh(browser)
    out("  KEYBOARD:")
    tab_until(page, "e.id === 'freedonation'", 30)
    page.keyboard.type("75")
    out(f"    typed 75: {state(page)}")
    page.keyboard.press("Enter")
    page.wait_for_timeout(500)
    out(f"    Enter in field (no form, nothing happens): {state(page)} dialogs so far {DIALOGS}")
    ctx.close()


def t_donate(browser):
    out("\n=== donate-submit ===")
    ctx, page = fresh(browser)
    out("  MOUSE:")
    d0 = len(DIALOGS)
    page.locator('.donationbutton', has_text="50").click()
    page.locator('.submitbutton').click()
    page.wait_for_timeout(600)
    out(f"    click '50' then 'Donate': dialogs {DIALOGS[d0:]} {state(page)}")
    ctx.close()
    ctx, page = fresh(browser)
    out("  KEYBOARD:")
    d0 = len(DIALOGS)
    n, seen = tab_until(page, "e.classList.contains('submitbutton')", 30)
    out("    (30 Tabs = more than one full cycle of the 18 Tab stops; 'Donate' never focused)")
    ctx.close()
    ctx, page = fresh(browser)
    out("  KEYBOARD (route attempt: amount in 'Other', then Enter / Tab onward):")
    tab_until(page, "e.id === 'freedonation'", 30)
    page.keyboard.type("50")
    page.keyboard.press("Enter")
    page.wait_for_timeout(400)
    out(f"    Enter in 'Other' field -> active {json.dumps(active(page))}; dialogs {DIALOGS[d0:]}")
    page.keyboard.press("Tab")
    page.wait_for_timeout(300)
    out(f"    Tab from 'Other' field -> active {json.dumps(active(page))} (Donate div skipped; next stop is site nav)")
    page.keyboard.press("Shift+Tab")
    out(f"    Shift+Tab -> active {json.dumps(active(page))}")
    page.keyboard.press("Space")
    page.wait_for_timeout(400)
    out(f"    Space in field: value {state(page)['other_value']!r}; dialogs {DIALOGS[d0:]}")
    ctx.close()


def main():
    out(f"audit start {datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}")
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        out(f"chromium {browser.version}, viewport {VIEWPORT}")
        only = sys.argv[1:]
        for key, fn in [("order", tab_order), ("search", t_search), ("sidebar", t_sidebar), ("sitenav", t_sitenav),
                        ("preset", t_preset), ("other", t_other), ("donate", t_donate)]:
            if only and key not in only:
                continue
            try:
                fn(browser)
            except Exception as ex:
                out(f"  !! exception in {key}: {type(ex).__name__}: {str(ex)[:300]}")
        browser.close()
    out("\nSAFETY LOG (all):")
    for l in safety.LOG:
        out("  " + l)
    out(f"DIALOGS (all): {DIALOGS}")
    out(f"audit end {datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}")


if __name__ == "__main__":
    main()
