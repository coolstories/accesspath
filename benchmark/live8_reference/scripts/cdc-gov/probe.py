import os, sys, json
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import safety

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = b.new_context(viewport={"width": 1280, "height": 860})
    safety.install(ctx)
    page = ctx.new_page()
    reqs = []
    page.on("request", lambda r: reqs.append(r.url) if "search.cdc.gov" in r.url else None)
    safety.goto(page, "https://www.cdc.gov/", wait_until="load")
    page.wait_for_timeout(3000)
    print("gov-notice", page.evaluate("() => { const a = document.querySelector('a[href=\"#gov-notice\"]'); const d = document.getElementById('gov-notice'); return [a.getAttribute('aria-expanded'), d.className, getComputedStyle(d).display]; }"))
    # footer visibility
    print("footer btns", page.evaluate("""() => [...document.querySelectorAll('.cdc-footer__nav-link')].map(a => [a.innerText.trim(), getComputedStyle(a).display, a.offsetWidth, getComputedStyle(a.closest('div')).display])"""))
    page.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
    page.wait_for_timeout(800)
    page.screenshot(path=os.path.join(HERE, "source", "probe_footer.png"))
    page.evaluate("() => window.scrollTo(0, 0)")
    page.wait_for_timeout(500)
    page.click("#cdc-desktop-search-toggle")
    page.wait_for_timeout(500)
    page.keyboard.type("measles", delay=80)
    page.wait_for_timeout(2500)
    page.screenshot(path=os.path.join(HERE, "source", "probe_search.png"))
    print("complete", page.evaluate("() => { const c = document.querySelector('#cdc-desktop-search-form .cdc-search-complete'); return [c.className, c.innerHTML.slice(0,1500)]; }"))
    print("reqs", reqs)
    print("survey", page.evaluate("() => { const m = document.getElementById('redcap-survey-modal'); return m ? [getComputedStyle(m).display, m.className] : null }"))
    b.close()
print("\n".join(safety.LOG))
