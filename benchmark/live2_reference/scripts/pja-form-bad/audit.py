"""Task: fill the "Contact Us" form completely and submit it (the POST is aborted). Mouse run and keyboard-only run.
Also: submit it empty once to see the page's own validation feedback."""
from common import Session, dump

URL = "https://pauljadam.com/csunmobile/form-bad.html"
PREFIX = "/csunmobile/form-bad"

TEXT = [  # (placeholder, value)
    ("First Name *", "Test"),
    ("Last Name *", "Person"),
    ("Email Address *", "test@example.test"),
    ("Phone # *", "5550100"),
    ("Street Address *", "1 Test Street"),
    ("Apt, Suite or Floor (Optional)", "Apt 1"),
    ("City *", "Testville"),
    ("Zip Code *", "00000"),
    ("Website *", "https://example.test"),
]
STATE_JS = """() => {
  const f = document.querySelector('#contact-form');
  return {
    inputs: [...f.querySelectorAll('input:not([type=checkbox])')].map(i => i.placeholder + '=' + i.value),
    checkboxes: [...f.querySelectorAll('input[type=checkbox]')].map(c => c.value + ':' + c.checked),
    state: document.querySelector('#state').value,
    message: f.querySelector('textarea').value,
    errors: document.querySelectorAll('b.errorMessage').length,
  };
}"""
HOOK = """() => { window.__submitEvents = 0; window.__defaultPrevented = null;
  document.querySelector('#contact-form').addEventListener('submit', e => { window.__submitEvents++; sessionStorage.setItem('submitEvents', window.__submitEvents);
    setTimeout(() => { window.__defaultPrevented = e.defaultPrevented; }, 0); }); }"""
res = {}
SEL = "() => document.querySelector('#state').value"


def outcome(s):
    s.page.wait_for_timeout(800)
    out = {"aborted": list(s.aborted), "navs": list(s.navs), "url_after": s.page.url}
    try:
        out.update({"submit_events": s.page.evaluate("() => window.__submitEvents"),
                    "defaultPrevented": s.page.evaluate("() => window.__defaultPrevented"),
                    "state": s.page.evaluate(STATE_JS)})
    except Exception as e:  # the aborted POST navigation replaces the document with an error page
        out["document_replaced"] = str(e).splitlines()[0][:120]
    return out


# Mouse run: empty submit first, then fill everything and submit
with Session(URL, PREFIX) as s:
    p = s.page
    p.evaluate(HOOK)
    s.click_center("button[type=submit]")
    m = {"empty_submit": outcome(s)}
    for ph, val in TEXT:
        s.click_center(f'input[placeholder="{ph}"]', wait=100)
        p.keyboard.type(val)  # typing after a mouse click into the field
    s.click_center("#state", wait=300)  # opens the native popup; headless cannot click inside it
    p.locator("#state").select_option("CA")  # stands in for clicking the "California" option in the popup
    for v in ["emailMe", "callMe", "mailMe"]:
        s.click_center(f'input[value="{v}"]', wait=100)
    s.click_center("textarea", wait=100)
    p.keyboard.type("Test message")
    m["before_submit"] = p.evaluate(STATE_JS)
    s.click_center("button[type=submit]")
    m["full_submit"] = outcome(s)
    res["mouse"] = m

# Keyboard-only run
with Session(URL, PREFIX) as s:
    p = s.page
    p.evaluate(HOOK)
    log = []
    p.evaluate("() => document.activeElement && document.activeElement.blur()")
    # Tab to the first field
    n = 0
    while True:
        n += 1
        a = s.key("Tab", log)
        if '"firstName"' in a or n > 20:
            break
    k = {"tabs_to_first_field": n}
    # Empty submit first, by keyboard: Enter in the first field submits the form (implicit submission)
    s.key("Enter", log)
    k["empty_submit_via_enter"] = outcome(s)
    # Error messages were inserted; keep going from the first field
    for i, (ph, val) in enumerate(TEXT):
        log.append(f"(field placeholder: {p.evaluate('() => document.activeElement.placeholder')})")
        p.keyboard.type(val)
        log.append(f"type {val!r}")
        a = s.key("Tab", log)
        if ph == "City *":
            break
    # now on the select
    log.append(f"select value before: {p.evaluate(SEL)}")
    s.key("ArrowDown", log)
    log.append(f"select value after ArrowDown: {p.evaluate(SEL)}")
    if p.evaluate(SEL) == "State *":
        # popup may have opened (macOS behaviour); close and type instead
        s.key("Escape", log)
    p.keyboard.type("Cal")
    log.append("type 'Cal'")
    p.wait_for_timeout(200)
    log.append(f"select value: {p.evaluate(SEL)}")
    s.key("Tab", log)
    p.keyboard.type("00000"); log.append("type '00000'")
    s.key("Tab", log)
    p.keyboard.type("https://example.test"); log.append("type 'https://example.test'")
    for i in range(3):
        s.key("Tab", log)
        s.key("Space", log)
    s.key("Tab", log)
    p.keyboard.type("Test message"); log.append("type 'Test message'")
    s.key("Tab", log)
    k["before_submit"] = p.evaluate(STATE_JS)
    s.key("Enter", log)
    k["full_submit"] = outcome(s)
    k["log"] = log
    res["keyboard"] = k

dump(res)
