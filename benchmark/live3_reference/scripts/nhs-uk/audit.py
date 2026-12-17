"""nhs.uk reference audit: each task done with the mouse, then keyboard-only.

Every run uses a brand-new browser context (no cookies), so the cookie banner
appears each time; keyboard runs deal with it by keyboard.
Run: <venv python> audit.py > audit_output.txt
"""
import time, traceback
from playwright.sync_api import sync_playwright
from kb import *

SCOPE = ["https://www.nhs.uk/"]
HOME = "https://www.nhs.uk/"
H1 = "()=>{const h=document.querySelector('h1'); return h? h.innerText.trim().slice(0,90):''}"


JS_0 = '()=>{const c=document.querySelector("#nhsuk-cookie-confirmation-banner"); return c? getComputedStyle(c).display+" "+c.innerText.trim().slice(0,90):"none"}'
JS_1 = '()=>{const c=document.querySelector("#nhsuk-cookie-confirmation-banner"); return c? getComputedStyle(c).display+" "+c.innerText.trim().slice(0,90):"none"}'
JS_2 = '()=>[...document.querySelectorAll("#search-field__listbox li")].map(l=>l.innerText.trim()).slice(0,6)'
JS_3 = '()=>document.querySelector("#nhsuk-bmit_form-field_select-ethnic-background-7").checked'
JS_4 = '()=>{const r=document.querySelector("input[name=ethnicBackground]:checked"); return r? r.value:null}'


def where(page):
    out(f"   -> URL {page.url} | h1 {ev(page, H1)!r}")


def new_page(b, url):
    ctx = make_context(b, SCOPE)
    page = ctx.new_page()
    safe_goto(page, url)
    out(f"   cookie banner: {visible_text(page, '#cookiebanner')}")
    return page


def done(page):
    page.context.close()


def kb_reject_cookies(page):
    """Keyboard: Tab to 'Reject analytics cookies' and press Enter."""
    n = tab_until(page, lambda d: "Reject analytics cookies" in d, max_tabs=6)
    page.keyboard.press("Enter"); time.sleep(0.8)
    out(f"   cookie banner handled by keyboard: Tab x{n} + Enter -> banner {visible_text(page, '#cookiebanner')}; focus now {active(page)}")
    return n


def mouse_reject_cookies(page):
    mouse_click(page, page.locator("#nhsuk-cookie-banner__link_accept"), "Reject analytics cookies")
    time.sleep(0.8)


def wait_h1_change(page, old, timeout=40):
    t0 = time.time()
    while time.time() - t0 < timeout:
        h = ev(page, H1)
        if h and h != old and not str(h).startswith("<eval"):
            page.wait_for_timeout(1500)
            return h
        page.wait_for_timeout(400)
    return None


# ---------------------------------------------------------------- tasks
def task_cookies(b):
    out("\n=== TASK cookie-banner-reject ===")
    out("-- MOUSE --")
    page = new_page(b, HOME)
    mouse_reject_cookies(page)
    out(f"   banner after click: {visible_text(page, '#cookiebanner')}; confirmation: {ev(page, JS_0)}")
    done(page)
    out("-- KEYBOARD (Enter) --")
    page = new_page(b, HOME)
    kb_reject_cookies(page)
    out(f"   confirmation: {ev(page, JS_1)}")
    key(page, "Tab", 2)
    done(page)
    out("-- KEYBOARD (Space) --")
    page = new_page(b, HOME)
    n = tab_until(page, lambda d: "Reject analytics cookies" in d, max_tabs=6, show=False)
    page.keyboard.press("Space"); time.sleep(0.8)
    out(f"   Tab x{n} + Space -> banner {visible_text(page, '#cookiebanner')}")
    done(page)


def task_search(b):
    out("\n=== TASK search-and-open-result ===")
    out("-- MOUSE --")
    page = new_page(b, HOME)
    mouse_reject_cookies(page)
    mouse_click(page, page.locator("#search-field"), "search field")
    page.keyboard.type("asthma", delay=60)
    page.wait_for_timeout(2500)
    out(f"   autocomplete options: {ev(page, JS_2)}")
    u0 = page.url
    mouse_click(page, page.locator("#search button[type=submit]"), "Search button")
    settle(page, u0); where(page)
    first = page.locator("a[href*='/search/click']").first
    out(f"   first result: {first.inner_text()!r}")
    u0 = page.url
    mouse_click(page, first, "first result")
    settle(page, u0); where(page)
    done(page)
    out("-- KEYBOARD --")
    page = new_page(b, HOME)
    kb_reject_cookies(page)
    n = tab_until(page, lambda d: "id=search-field" in d, max_tabs=10)
    page.keyboard.type("asthma", delay=60)
    page.wait_for_timeout(2500)
    opts = ev(page, '()=>[...document.querySelectorAll("#search-field__listbox li")].map(l=>l.innerText.trim()).slice(0,6)')
    out(f"   typed 'asthma'; autocomplete options: {opts}")
    if opts:
        page.keyboard.press("ArrowDown"); page.wait_for_timeout(400)
        out(f"   ArrowDown: {active(page)}")
        page.keyboard.press("Escape"); page.wait_for_timeout(300)
        out(f"   Escape: {active(page)}; listbox: {visible_text(page, '#search-field__listbox')}")
        page.focus  # no-op; focus stays where keyboard left it
    if "search-field" not in active(page):
        page.keyboard.press("Shift+Tab"); page.wait_for_timeout(200)
        out(f"   Shift+Tab back: {active(page)}")
    u0 = page.url
    page.keyboard.press("Enter")
    settle(page, u0); where(page)
    out(f"   focus after results load: {active(page)}")
    m = tab_until(page, lambda d: "/search/click" in d, max_tabs=40)
    u0 = page.url
    page.keyboard.press("Enter")
    settle(page, u0); where(page)
    out(f"   keyboard summary: cookie Tab+Enter, Tab x{n} to search, type, Enter, Tab x{m} to first result, Enter")
    done(page)
    out("-- KEYBOARD: choose an autocomplete suggestion with arrows --")
    page = new_page(b, HOME)
    kb_reject_cookies(page)
    tab_until(page, lambda d: "id=search-field" in d, max_tabs=10, show=False)
    page.keyboard.type("asthm", delay=80)
    page.wait_for_timeout(3000)
    opts = ev(page, '()=>[...document.querySelectorAll("#search-field__listbox li")].map(l=>l.innerText.trim()).slice(0,6)')
    out(f"   options: {opts}")
    if opts:
        page.keyboard.press("ArrowDown"); page.wait_for_timeout(400)
        out(f"   ArrowDown: {active(page)}")
        u0 = page.url
        page.keyboard.press("Enter")
        settle(page, u0, timeout=15); where(page)
    done(page)


def task_az(b):
    out("\n=== TASK conditions-a-to-z ===")
    out("-- MOUSE --")
    page = new_page(b, HOME)
    mouse_reject_cookies(page)
    for loc, label in [(page.locator("#header-navigation a[href='/health-a-to-z/']"), "nav Health A to Z")]:
        u0 = page.url; mouse_click(page, loc, label); settle(page, u0); where(page)
    u0 = page.url; mouse_click(page, page.locator("#maincontent a", has_text="Conditions A to Z").first, "Conditions A to Z"); settle(page, u0); where(page)
    mouse_click(page, page.locator("#nhsuk-nav-a-z a[href$='#m']").first, "letter M"); page.wait_for_timeout(800)
    out(f"   url after M: {page.url}; scrollY={ev(page, '()=>Math.round(scrollY)')}")
    mig = page.locator("a[href$='/conditions/migraine/']")
    if mig.count() == 0:
        out("   Migraine not among common M topics; clicking 'View all M topics'")
        u0 = page.url; mouse_click(page, page.locator("a", has_text="View all M topics").first, "View all M topics"); settle(page, u0); where(page)
        mig = page.locator("a[href$='/conditions/migraine/']")
    u0 = page.url; mouse_click(page, mig.first, "Migraine"); settle(page, u0); where(page)
    done(page)
    out("-- KEYBOARD --")
    page = new_page(b, HOME)
    kb_reject_cookies(page)
    n1 = tab_until(page, lambda d: "href=/health-a-to-z/" in d, max_tabs=20, show=False)
    out(f"   Tab x{n1} -> {active(page)}")
    u0 = page.url; page.keyboard.press("Enter"); settle(page, u0); where(page)
    n2 = tab_until(page, lambda d: '"Conditions A to Z"' in d, max_tabs=40, show=False)
    out(f"   Tab x{n2} -> {active(page)}")
    u0 = page.url; page.keyboard.press("Enter"); settle(page, u0); where(page)
    n3 = tab_until(page, lambda d: d.endswith('"M"') and "#m" in d, max_tabs=40, show=False)
    out(f"   Tab x{n3} -> {active(page)}")
    page.keyboard.press("Enter"); page.wait_for_timeout(800)
    out(f"   Enter on M: url={page.url} scrollY={ev(page, '()=>Math.round(scrollY)')} focus={active(page)}")
    n4 = tab_until(page, lambda d: "conditions/migraine/" in d or "View all M topics" in d, max_tabs=80)
    out(f"   Tab x{n4} after the M jump -> {active(page)} (Tab continues from the #m target)")
    if "View all M topics" in active(page):
        u0 = page.url; page.keyboard.press("Enter"); settle(page, u0); where(page)
        out(f"   focus after jump to /conditions/#m: {active(page)}")
        n5 = tab_until(page, lambda d: "conditions/migraine/" in d, max_tabs=80, show=False)
        out(f"   Tab x{n5} -> {active(page)}")
        n4 = f"{n4}+Enter, Tab x{n5}"
    u0 = page.url; page.keyboard.press("Enter"); settle(page, u0); where(page)
    out(f"   keyboard summary: cookie, Tab x{n1}+Enter, Tab x{n2}+Enter, Tab x{n3}+Enter (letter M), Tab x{n4}+Enter")
    done(page)


SUMMARY_TXT = "500mg or 1g tablets and capsules"


def details_state(page):
    return ev(page, "(t)=>{const d=[...document.querySelectorAll('details')].find(x=>x.querySelector('summary').innerText.trim()==t); if(!d) return 'none'; const c=d.querySelector('.nhsuk-details__text'); return 'open='+d.open+' textVisible='+(c.getBoundingClientRect().height>0)+' text='+JSON.stringify(c.innerText.trim().slice(0,90))}", SUMMARY_TXT)


def task_details(b):
    url = "https://www.nhs.uk/medicines/paracetamol-for-adults/"
    out("\n=== TASK medicine-dose-expander ===")
    out("-- MOUSE --")
    page = new_page(b, url)
    mouse_reject_cookies(page)
    out(f"   before: {details_state(page)}")
    mouse_click(page, page.locator("summary", has_text=SUMMARY_TXT).first, "summary")
    page.wait_for_timeout(500)
    out(f"   after click: {details_state(page)}")
    done(page)
    out("-- KEYBOARD --")
    page = new_page(b, url)
    kb_reject_cookies(page)
    n = tab_until(page, lambda d: "<summary" in d and SUMMARY_TXT in d, max_tabs=80, show=False)
    out(f"   Tab x{n} -> {active(page)}; {details_state(page)}")
    page.keyboard.press("Enter"); page.wait_for_timeout(500)
    out(f"   Enter: {details_state(page)}")
    page.keyboard.press("Space"); page.wait_for_timeout(500)
    out(f"   Space: {details_state(page)}")
    page.keyboard.press("Space"); page.wait_for_timeout(500)
    out(f"   Space again: {details_state(page)}")
    done(page)


BMI_START = "https://www.nhs.uk/health-assessment-tools/calculate-your-body-mass-index/calculate-bmi-for-adults/"


def task_bmi(b):
    out("\n=== TASK bmi-calculator ===")
    out("-- MOUSE --")
    n_before = len(LOG)
    page = new_page(b, BMI_START)
    mouse_reject_cookies(page)
    h = ev(page, H1)
    mouse_click(page, page.locator("#maincontent a.nhsuk-button", has_text="Start").first, "Start now")
    h = wait_h1_change(page, h); out(f"   step: {h!r} {page.url}")
    mouse_click(page, page.locator("#nhsuk-bmit_consent_submit"), "Yes, I am 18 or over")
    h = wait_h1_change(page, h); out(f"   step: {h!r}")
    mouse_click(page, page.locator("#nhsuk-bmit_form-field_height_display_cm"), "cm field"); page.keyboard.type("170")
    mouse_click(page, page.locator("#nhsuk-bmit_height_submit"), "Continue")
    h = wait_h1_change(page, h); out(f"   step: {h!r}")
    mouse_click(page, page.locator("#nhsuk-bmit_form-field_weight_display_kg"), "kg field"); page.keyboard.type("70")
    mouse_click(page, page.locator("#nhsuk-bmit_weight_submit"), "Continue")
    h = wait_h1_change(page, h); out(f"   step: {h!r}")
    mouse_click(page, page.locator("label[for=nhsuk-bmit_form-field_select-ethnic-background-7]"), "label 'Prefer not to say'")
    out(f"   radio checked: {ev(page, JS_3)}")
    mouse_click(page, page.locator("#nhsuk-bmit_ethnic-background_submit"), "Calculate")
    h = wait_h1_change(page, h); out(f"   step after Calculate: {h!r} {page.url}")
    out(f"   requests aborted by safety rules during mouse run: {[l for l in LOG[n_before:] if 'api.nhs.uk' in l]}")
    done(page)
    out("-- KEYBOARD --")
    n_before = len(LOG)
    page = new_page(b, BMI_START)
    kb_reject_cookies(page)
    h = ev(page, H1)
    n1 = tab_until(page, lambda d: "Start" in d and "role=button" in d, max_tabs=40, show=False)
    out(f"   Tab x{n1} -> {active(page)}")
    page.keyboard.press("Enter")
    h = wait_h1_change(page, h); out(f"   Enter -> step {h!r}; focus {active(page)}")
    n2 = tab_until(page, lambda d: "nhsuk-bmit_consent_submit" in d, max_tabs=40, show=False)
    out(f"   Tab x{n2} -> {active(page)}")
    page.keyboard.press("Enter")
    h = wait_h1_change(page, h); out(f"   Enter -> step {h!r}; focus {active(page)}")
    n3 = tab_until(page, lambda d: "height_display_cm" in d, max_tabs=40, show=False)
    page.keyboard.type("170")
    out(f"   Tab x{n3} -> cm field, typed 170")
    n3b = tab_until(page, lambda d: "nhsuk-bmit_height_submit" in d, max_tabs=5)
    page.keyboard.press("Enter")
    h = wait_h1_change(page, h); out(f"   Tab x{n3b} + Enter -> step {h!r}; focus {active(page)}")
    n4 = tab_until(page, lambda d: "weight_display_kg" in d, max_tabs=40, show=False)
    page.keyboard.type("70")
    out(f"   Tab x{n4} -> kg field, typed 70")
    n4b = tab_until(page, lambda d: "nhsuk-bmit_weight_submit" in d, max_tabs=5)
    page.keyboard.press("Enter")
    h = wait_h1_change(page, h); out(f"   Tab x{n4b} + Enter -> step {h!r}; focus {active(page)}")
    n5 = tab_until(page, lambda d: "type=radio" in d, max_tabs=40)
    out(f"   Tab x{n5} -> {active(page)}")
    for i in range(6):
        page.keyboard.press("ArrowDown"); page.wait_for_timeout(150)
    out(f"   ArrowDown x6 -> {active(page)}; checked={ev(page, JS_4)}")
    n6 = tab_until(page, lambda d: "ethnic-background_submit" in d, max_tabs=5)
    page.keyboard.press("Enter")
    h = wait_h1_change(page, h); out(f"   Tab x{n6} + Enter (Calculate) -> step {h!r} {page.url}")
    out(f"   requests aborted by safety rules during keyboard run: {[l for l in LOG[n_before:] if 'api.nhs.uk' in l]}")
    done(page)


with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    out("audit start", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    for t in [task_cookies, task_search, task_az, task_details, task_bmi]:
        try:
            t(b)
        except Exception:
            out("   ERROR", traceback.format_exc()[-1500:])
    dump_log()
    b.close()
