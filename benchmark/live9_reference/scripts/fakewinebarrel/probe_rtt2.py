"""Probe 2: console errors and jQuery-bound handlers for #return-to-top / window scroll."""
import json, os, sys
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import safety  # noqa
with sync_playwright() as pw:
    b = pw.chromium.launch(headless=True)
    ctx = b.new_context(viewport=safety.VIEWPORT)
    safety.install(ctx)
    p = ctx.new_page()
    errs = []
    p.on("pageerror", lambda e: errs.append("pageerror: " + str(e)[:300]))
    p.on("console", lambda m: m.type in ("error", "warning") and errs.append(m.type + ": " + m.text[:300]))
    safety.goto(p, "https://fakewinebarrel.com/")
    p.wait_for_timeout(2500)
    print("errors:", json.dumps(errs, indent=1))
    print("handlers:", p.evaluate("""() => { const d=(el)=>{const ev=jQuery._data(el,'events'); return ev? Object.keys(ev).map(k=>k+':'+ev[k].length):null};
      return {window:d(window), rtt:d(document.querySelector('#return-to-top')), document:d(document), jquery:jQuery.fn.jquery}}"""))
    b.close()
