"""Reference audit: https://pauljadam.com/demos/obstacle-course.html
Run: cd scripts/pja-obstacle-course && <venv python> audit.py > audit_output.txt
"""
import sys, os, datetime
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from playwright.sync_api import sync_playwright
from pja4_helpers import make_context, active, press, tab_cycle, tab_to, mouse_click_center, clicks

URL = "https://pauljadam.com/demos/obstacle-course.html"
out = []
P = out.append

ANSWERS = {
    "obstacle1": "Lucky Charms", "obstacle2": "Monday, March 2015", "obstacle3": "5",
    "obstacle4": "Shipping Address", "obstacle5": "Portfolio", "obstacle6": "Name & Email",
    "obstacle7": "Test answer", "obstacle8": "Graphical User Interface", "obstacle9": "DANGER WILL ROBINSON!, DANGER!",
}
# invented values for the demo forms (Obstacle 4 shipping + billing, Obstacle 6 contact form)
FORM_FIELDS_JS = """() => {
  const fs = [...document.querySelectorAll('fieldset input'), ...document.querySelectorAll('form[name=task-validation] input')];
  return fs.map((e,i) => (e.closest('fieldset') ? e.closest('fieldset').querySelector('legend').innerText : 'Obstacle 6 form') + ' / ' + e.closest('label').innerText.trim() + ' = ' + JSON.stringify(e.value) + (e.required ? (e.validity.valid ? ' [required, valid]' : ' [required, invalid]') : ''));
}"""
FORM_VALUES = ["Test Person", "1 Test Street", "12", "12345", "Test Person", "1 Test Street", "12345",
               "Test Person", "5550100", "test@example.test", "30"]


def fresh(browser, log, dialogs):
    ctx = make_context(browser, URL, log)
    page = ctx.new_page()
    page.on("console", lambda m: P(f"  console[{m.type}]: {m.text[:140]}"))

    def on_dialog(d):
        dialogs.append(f"{d.type}: {d.message}")
        P(f"  DIALOG {d.type}: " + d.message.replace("\n", " | ")[:700])
        d.accept()
    page.on("dialog", on_dialog)
    page.goto(URL, wait_until="load")
    page.wait_for_timeout(500)
    return ctx, page


def values(page):
    return page.evaluate("() => Object.fromEntries([...document.querySelectorAll('input[name^=obstacle]')].map(e => [e.name, e.value]))")


def main():
    P(f"audit start {datetime.datetime.utcnow().isoformat()}Z  url={URL}")
    log = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        dialogs = []

        # ======================= MOUSE =======================
        ctx, page = fresh(browser, log, dialogs)
        P("\n=== MOUSE task skip-to-magic-phrase ===")
        mouse_click_center(page, "#skip-link", out)
        page.wait_for_timeout(300)
        P(f"  url={page.url} active={active(page)} scrollY={page.evaluate('scrollY')} magicTop={page.evaluate('document.getElementById(`magic-phrase`).getBoundingClientRect().top')}")
        mouse_click_center(page, "a[href='#skip-link']", out)
        page.wait_for_timeout(300)
        P(f"  Back to Skip Link: url={page.url} active={active(page)} scrollY={page.evaluate('scrollY')}")

        P("\n=== MOUSE task answer-obstacle-questions ===")
        for name, val in ANSWERS.items():
            mouse_click_center(page, f"input[name={name}]", out)
            page.keyboard.type(val)
        P(f"  values: {values(page)}")

        P("\n=== MOUSE task fill-demo-forms (Obstacle 4 + Obstacle 6) ===")
        sel = "fieldset input, form[name=task-validation] input"
        for i, val in enumerate(FORM_VALUES):
            mouse_click_center(page, f"{sel} >> nth={i}", out)
            page.keyboard.type(val)
        for l in page.evaluate(FORM_FIELDS_JS):
            P("  " + l)

        P("\n=== MOUSE task use-menu-links (Obstacle 5 menu) ===")
        P(f"  #show-menu checkbox display={page.evaluate('getComputedStyle(document.getElementById(`show-menu`)).display')} label display={page.evaluate('getComputedStyle(document.querySelector(`label.show-menu`)).display')} #menu display={page.evaluate('getComputedStyle(document.getElementById(`menu`)).display')}")
        page.evaluate("history.replaceState(null,'',location.pathname)")
        mouse_click_center(page, "#menu a:has-text('Portfolio')", out)
        page.wait_for_timeout(200)
        P(f"  url={page.url} last click={clicks(page)[-1]}")

        P("\n=== MOUSE task trigger-aria-alert ===")
        mouse_click_center(page, "#trigger-alert", out)
        page.wait_for_timeout(200)
        P(f"  alert region text: {page.evaluate('document.querySelector(`[role=alert]`).innerText')!r}")

        P("\n=== MOUSE task check-answers ===")
        n0 = len(dialogs)
        mouse_click_center(page, "#check-answers", out)
        page.wait_for_timeout(500)
        P(f"  dialogs raised: {len(dialogs) - n0}")
        ctx.close()

        # ======================= KEYBOARD: full Tab cycle =======================
        P("\n=== KEYBOARD: full Tab cycle from fresh load ===")
        ctx, page = fresh(browser, log, dialogs)
        P(f"  start active: {active(page)}")
        tab_cycle(page, out, max_tabs=120)
        ctx.close()

        # ======================= KEYBOARD: skip link =======================
        P("\n=== KEYBOARD task skip-to-magic-phrase ===")
        ctx, page = fresh(browser, log, dialogs)
        n = tab_to(page, "() => document.activeElement.id === 'skip-link'", out)
        P(f"  Tabs to skip link: {n}")
        press(page, "Enter", out)
        page.wait_for_timeout(200)
        P(f"  after Enter: url={page.url} scrollY={page.evaluate('scrollY')} magic phrase visible text={page.evaluate('document.getElementById(`magic-phrase`).innerText')!r} rectTop={page.evaluate('document.getElementById(`magic-phrase`).getBoundingClientRect().top')}")
        press(page, "Tab", out)
        P("  (next Tab from the magic phrase moves on to 'Back to Skip Link')")
        press(page, "Enter", out)
        P(f"  after Enter on Back to Skip Link: url={page.url} scrollY={page.evaluate('scrollY')}")
        press(page, "Tab", out)
        P("  typing the magic phrase into the focused Obstacle 1 field:")
        page.keyboard.type("Lucky Charms")
        P(f"  obstacle1 value={values(page)['obstacle1']!r}")
        ctx.close()

        # ======================= KEYBOARD: answer all fields =======================
        P("\n=== KEYBOARD task answer-obstacle-questions (Tab + type) ===")
        ctx, page = fresh(browser, log, dialogs)
        tabs = 0
        for name, val in ANSWERS.items():
            n = tab_to(page, f"() => document.activeElement.name === '{name}'", [], max_tabs=80)
            tabs += n or 0
            P(f"  Tab x{n} -> {active(page)}; type {val!r}")
            page.keyboard.type(val)
        P(f"  total Tabs: {tabs}")
        P(f"  values: {values(page)}")
        ctx.close()

        # ======================= KEYBOARD: fill forms =======================
        P("\n=== KEYBOARD task fill-demo-forms (Tab + type) ===")
        ctx, page = fresh(browser, log, dialogs)
        n = tab_to(page, "() => !!document.activeElement.closest('fieldset')", [], max_tabs=80)
        P(f"  Tab x{n} to first Shipping field -> {active(page)}")
        tabs = n
        for i, val in enumerate(FORM_VALUES):
            if i == 7:  # after billing zip: Tab past obstacle4 + menu links + obstacle5 to Obstacle 6 Name
                k = tab_to(page, "() => !!document.activeElement.closest('form')", [], max_tabs=20)
                tabs += k
                P(f"  Tab x{k} to Obstacle 6 Name -> {active(page)}")
            elif i > 0:
                page.keyboard.press("Tab"); tabs += 1
                page.wait_for_timeout(50)
            P(f"  focused {active(page)}; type {val!r}")
            page.keyboard.type(val)
        P(f"  total Tabs: {tabs}")
        for l in page.evaluate(FORM_FIELDS_JS):
            P("  " + l)
        ctx.close()

        # ======================= KEYBOARD: menu links =======================
        P("\n=== KEYBOARD task use-menu-links ===")
        ctx, page = fresh(browser, log, dialogs)
        n = tab_to(page, "() => document.activeElement.innerText === 'Portfolio'", [], max_tabs=80)
        P(f"  Tab x{n} -> {active(page)}")
        bg = page.evaluate("() => getComputedStyle(document.activeElement).backgroundColor + ' / outline ' + getComputedStyle(document.activeElement).outline")
        P(f"  focused style: {bg}")
        press(page, "Enter", out)
        P(f"  url={page.url} last click={clicks(page)[-1]}")
        ctx.close()

        # ======================= KEYBOARD: trigger alert =======================
        P("\n=== KEYBOARD task trigger-aria-alert ===")
        ctx, page = fresh(browser, log, dialogs)
        n = tab_to(page, "() => document.activeElement.id === 'trigger-alert'", [], max_tabs=90)
        P(f"  Tab x{n} -> {active(page)}")
        press(page, "Enter", out)
        P(f"  after Enter alert text: {page.evaluate('document.querySelector(`[role=alert]`).innerText')!r}")
        page.evaluate("document.querySelector('[role=alert]').innerHTML=''")
        P("  (alert region cleared by script to test Space separately)")
        press(page, "Space", out)
        P(f"  after Space alert text: {page.evaluate('document.querySelector(`[role=alert]`).innerText')!r}")
        ctx.close()

        # ======================= KEYBOARD: check answers =======================
        P("\n=== KEYBOARD task check-answers ===")
        ctx, page = fresh(browser, log, dialogs)
        n = tab_to(page, "() => document.activeElement.id === 'check-answers'", [], max_tabs=90)
        P(f"  Tab x{n} -> {active(page)}")
        n0 = len(dialogs)
        page.keyboard.press("Enter"); page.wait_for_timeout(500)
        P(f"  dialogs raised by Enter: {len(dialogs) - n0}")
        n0 = len(dialogs)
        page.keyboard.press("Space"); page.wait_for_timeout(500)
        P(f"  dialogs raised by Space: {len(dialogs) - n0}")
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
