"""Mouse and keyboard-only runs for pja-contact-before tasks."""
import sys
from harness import *

TEXT = [("firstName", 0, "Test"), ("lastName", 0, "Person"), ("email", 0, "test@example.test"),
        ("phone", 0, "555-0100"), ("street", 0, "1 Test Street"), ("apt", 0, "Apt 2"),
        ("lastName", 1, "Testville"), ("zip", 0, "00000"), ("website", 0, "https://example.test")]

STATE_JS = """() => {
  const f = document.getElementById('contact-form');
  if (!f) return {no_form: true, url: location.href, title: document.title};
  return {url: location.href,inputs: [...f.querySelectorAll('input,textarea,select')].map(e => (e.type==='checkbox' ? (e.value+':'+e.checked) : (e.name+'='+e.value))),
          errors: document.querySelectorAll('.errorMessage').length,
          errorAfter: [...document.querySelectorAll('.errorMessage')].map(b => { const p = b.previousElementSibling; return p ? (p.name || p.value) : '?'; })};
}"""


def state(page):
    return page.evaluate(STATE_JS)


def report(title, page, log=None):
    print(f"--- {title}")
    if log:
        print("\n".join(f"  {i+1}: {l}" for i, l in enumerate(log)))
    dump(state(page))
    dump(LOG)


def reset_log():
    for k in list(LOG):
        LOG[k] = []


# ---------------- Task 1: submit the contact form ----------------
def submit_mouse(p):
    reset_log()
    b, ctx, page = open_page(p)
    for name, idx, val in TEXT:
        click_center(page, page.locator(f'#contact-form [name="{name}"]').nth(idx))
        page.keyboard.type(val)   # typing into the clicked field
    sel = page.locator("#state")
    click_center(page, sel)
    # The native option popup is not part of the DOM and cannot be clicked with page.mouse in headless Chromium;
    # choose the option as the popup would set it.
    page.keyboard.press("Escape")
    sel.select_option("CA")
    for v in ("emailMe", "callMe", "mailMe"):
        click_center(page, page.locator(f'input[value="{v}"]'))
    click_center(page, page.locator('textarea[name="message"]'))
    page.keyboard.type("Test message, please ignore.")
    print("before submit:")
    dump(state(page))
    click_center(page, page.locator('button[type=submit]'))
    page.wait_for_timeout(800)
    report("submit MOUSE", page)
    b.close()


def submit_keyboard(p):
    reset_log()
    b, ctx, page = open_page(p)
    log = []
    n, a = tab_until(page, lambda a: a["name"] == "firstName", log=log)
    print("Tabs to firstName:", n)
    vals = ["Test", "Person", "test@example.test", "555-0100", "1 Test Street", "Apt 2", "Testville"]
    for i, v in enumerate(vals):
        if i:
            press(page, "Tab", log)
        page.keyboard.type(v)
        log.append(f"type {v!r}")
    # select: type-ahead and arrow keys
    a = press(page, "Tab", log)
    assert a["tag"] == "SELECT", a
    page.keyboard.type("Cal")
    log.append(f"type 'Cal' -> select value {page.evaluate('document.activeElement.value')}")
    press(page, "ArrowDown", log)
    log.append(f"ArrowDown -> select value {page.evaluate('document.activeElement.value')}")
    press(page, "ArrowUp", log)
    log.append(f"ArrowUp -> select value {page.evaluate('document.activeElement.value')}")
    for v in ("00000", "https://example.test"):
        press(page, "Tab", log)
        page.keyboard.type(v)
        log.append(f"type {v!r}")
    for _ in range(3):
        press(page, "Tab", log)
        press(page, "Space", log)
        log.append(f"checked={page.evaluate('document.activeElement.checked')}")
    press(page, "Tab", log)
    page.keyboard.type("Test message, please ignore.")
    log.append("type message")
    a = press(page, "Tab", log)
    print("before submit:")
    dump(state(page))
    press(page, "Enter", log)
    page.wait_for_timeout(800)
    report("submit KEYBOARD", page, log)
    b.close()


# ---------------- Task 2: recover from validation errors ----------------
def errors_mouse(p):
    reset_log()
    b, ctx, page = open_page(p)
    # fill everything except phone and leave 'Phone' checkbox unchecked
    for name, idx, val in TEXT:
        if name == "phone":
            continue
        click_center(page, page.locator(f'#contact-form [name="{name}"]').nth(idx))
        page.keyboard.type(val)
    page.locator("#state").select_option("CA")
    for v in ("emailMe", "mailMe"):
        click_center(page, page.locator(f'input[value="{v}"]'))
    click_center(page, page.locator('textarea[name="message"]'))
    page.keyboard.type("Test message, please ignore.")
    click_center(page, page.locator('button[type=submit]'))
    page.wait_for_timeout(500)
    report("errors MOUSE after first submit", page)
    print("focus after failed submit:", fmt(active(page)))
    click_center(page, page.locator('[name="phone"]'))
    page.keyboard.type("555-0100")
    click_center(page, page.locator('input[value="callMe"]'))
    click_center(page, page.locator('button[type=submit]'))
    page.wait_for_timeout(800)
    report("errors MOUSE after correction", page)
    b.close()


def errors_keyboard(p):
    reset_log()
    b, ctx, page = open_page(p)
    log = []
    n, a = tab_until(page, lambda a: a["name"] == "firstName", log=log)
    page.keyboard.type("Test"); log.append("type")
    press(page, "Tab", log); page.keyboard.type("Person"); log.append("type")
    press(page, "Tab", log); page.keyboard.type("test@example.test"); log.append("type")
    press(page, "Tab", log)  # phone: leave empty
    for v in ("1 Test Street", "Apt 2", "Testville"):
        press(page, "Tab", log); page.keyboard.type(v); log.append("type")
    press(page, "Tab", log); page.keyboard.type("Cal"); log.append("type Cal")
    for v in ("00000", "https://example.test"):
        press(page, "Tab", log); page.keyboard.type(v); log.append("type")
    press(page, "Tab", log); press(page, "Space", log)       # Email
    press(page, "Tab", log)                                  # Phone: leave unchecked
    press(page, "Tab", log); press(page, "Space", log)       # Mail
    press(page, "Tab", log); page.keyboard.type("Test message, please ignore."); log.append("type")
    press(page, "Tab", log)
    press(page, "Enter", log)
    page.wait_for_timeout(500)
    report("errors KEYBOARD after first submit", page, log)
    print("focus after failed submit:", fmt(active(page)))
    log2 = []
    # find the error: Shift+Tab back to phone field
    n, a = tab_until(page, lambda a: a["name"] == "phone", key="Shift+Tab", log=log2)
    print("Shift+Tabs from submit to phone:", n)
    page.keyboard.type("555-0100"); log2.append("type phone")
    n2, a = tab_until(page, lambda a: a["type"] == "checkbox" and a["text"] == "callMe", log=log2)
    print("Tabs from phone to callMe:", n2)
    press(page, "Space", log2)
    n3, a = tab_until(page, lambda a: a["tag"] == "BUTTON", log=log2)
    print("Tabs callMe -> submit:", n3)
    press(page, "Enter", log2)
    page.wait_for_timeout(800)
    report("errors KEYBOARD after correction", page, log2)
    b.close()


# ---------------- Task 3: navigate to another bootcamp demo via the navbar ----------------
def nav_mouse(p):
    reset_log()
    b, ctx, page = open_page(p)
    click_center(page, page.get_by_role("link", name="Contact After WAI-ARIA"))
    page.wait_for_timeout(500)
    report("nav MOUSE", page)
    b.close()


def nav_keyboard(p):
    reset_log()
    b, ctx, page = open_page(p)
    log = []
    n, a = tab_until(page, lambda a: a["text"] == "Contact After WAI-ARIA", log=log)
    print("Tabs to link:", n)
    press(page, "Enter", log)
    page.wait_for_timeout(500)
    report("nav KEYBOARD", page, log)
    b.close()


with sync_playwright() as p:
    which = sys.argv[1:] or ["submit", "errors", "nav"]
    if "submit" in which:
        submit_mouse(p); submit_keyboard(p)
    if "errors" in which:
        errors_mouse(p); errors_keyboard(p)
    if "nav" in which:
        nav_mouse(p); nav_keyboard(p)
