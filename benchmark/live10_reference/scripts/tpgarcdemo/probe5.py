"""Exploratory probe 5: product slider link state; keyboard Enter on contact Submit, observed over time."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety
from audit import fresh, active, tab_to, ACTIVE, DIALOGS, SHOT, CONTACT
from playwright.sync_api import sync_playwright

SL = """() => { const nb=document.querySelector('button[aria-label="Next Product"]'); let c=nb.parentElement; while(c && !c.querySelector('a[href*=product-page]')) c=c.parentElement;
 return [...c.querySelectorAll('a[href*=product-page]')].map(a=>{const r=a.getBoundingClientRect(); return a.href.split('/').pop().slice(0,18)+' ti='+a.getAttribute('tabindex')+' x='+Math.round(r.left)+' w='+Math.round(r.width)+' y='+Math.round(r.top)}) }"""

RC = "[...document.querySelectorAll('iframe')].filter(f=>/recaptcha/.test(f.src)).length"
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    safety.install(ctx)
    page = fresh(ctx)
    page.locator("button[aria-label='Next Product']").scroll_into_view_if_needed()
    page.wait_for_timeout(800)
    print("slider links:", page.evaluate(SL))
    print("product-page links total:", page.evaluate("document.querySelectorAll('a[href*=product-page]').length"))
    page.close()

    page = fresh(ctx)
    a, trail = tab_to(page, lambda s: s.startswith("INPUT") and "comp-jtsl39nu" in s)
    for val, _ in CONTACT:
        page.keyboard.type(val)
        page.keyboard.press("Tab")
    print("focus before Enter:", active(page), "scrollY", page.evaluate("scrollY"))
    page.keyboard.press("Enter")
    for t in [300, 1000, 2500]:
        page.wait_for_timeout(t)
        print(f" +{t}ms active={active(page)} dialogs={page.evaluate(DIALOGS)} scrollY={page.evaluate('scrollY')} recaptcha iframes={page.evaluate(RC)}")
    page.screenshot(path=os.path.join(SHOT, "k_contact_probe.png"))
    page.close()

    page = fresh(ctx)
    a, trail = tab_to(page, lambda s: s.startswith("INPUT") and "comp-jtsl39nu" in s)
    for val, _ in CONTACT:
        page.keyboard.type(val)
        page.keyboard.press("Tab")
    print("route Space: focus", active(page))
    page.keyboard.press("Space")
    page.wait_for_timeout(2500)
    print(f" Space -> active={active(page)} dialogs={page.evaluate(DIALOGS)} scrollY={page.evaluate('scrollY')}")
    page.screenshot(path=os.path.join(SHOT, "k_contact_probe_space.png"))
    page.close()
    b.close()
