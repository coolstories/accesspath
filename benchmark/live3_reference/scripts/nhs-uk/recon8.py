"""Recon 8: walk BMI steps waiting on h1 changes; print each step's controls."""
import time
from playwright.sync_api import sync_playwright
from kb import *

SCOPE = ["https://www.nhs.uk/"]
FIELDS = "()=>[...document.querySelectorAll('#maincontent input:not([type=hidden]), #maincontent select, #maincontent button, #maincontent label, #maincontent legend, #maincontent a.nhsuk-button, #maincontent [role=button]')].map(e=>e.outerHTML.replace(/\\s+/g,' ').slice(0,260)).join('\\n')"
H1 = "()=>{const h=document.querySelector('h1'); return h? h.innerText.trim():''}"

def wait_h1_change(page, old, timeout=40):
    t0 = time.time()
    while time.time() - t0 < timeout:
        h = ev(page, H1)
        if h and h != old and not str(h).startswith('<eval'):
            time.sleep(1.5)
            return h
        time.sleep(0.5)
    return None

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = make_context(b, SCOPE)
    page = ctx.new_page()
    safe_goto(page, "https://www.nhs.uk/health-assessment-tools/calculate-your-body-mass-index/calculate-bmi-for-adults/confirm-consent")
    page.click("#nhsuk-cookie-banner__link_accept")
    h = ev(page, H1)
    for step in range(8):
        out(f"\n--- STEP {step}: {page.url} | h1={h!r}")
        out(ev(page, FIELDS))
        for sel, val in [("#maincontent input[type=number], #maincontent input[type=text], #maincontent input[inputmode]", None)]:
            locs = page.locator(sel)
            for i in range(locs.count()):
                e = locs.nth(i)
                if e.is_visible():
                    nm = (e.get_attribute("name") or e.get_attribute("id") or "").lower()
                    v = "170" if "cm" in nm or "height" in nm else "70" if "kg" in nm or "weight" in nm else "40" if "age" in nm else "5"
                    e.fill(v); out("filled", nm, v)
        radios = page.locator("#maincontent input[type=radio]")
        if radios.count():
            radios.first.check(force=True); out("checked first radio", radios.first.get_attribute("value"))
        btn = page.locator("#maincontent button.nhsuk-button").first
        if btn.count() == 0:
            break
        out("click", btn.inner_text())
        btn.click()
        h2 = wait_h1_change(page, h)
        if not h2:
            out("h1 did not change"); out(ev(page, "()=>document.body.innerText.slice(0,600)")); break
        h = h2
    out(ev(page, "()=>(document.querySelector('#maincontent')||document.body).innerText.slice(0,1200)"))
    dump_log()
    b.close()
