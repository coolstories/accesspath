"""Recon 2: dismiss the donation modal by keyboard (try Escape first), then log the Tab sequence."""
import json
import time
from playwright.sync_api import sync_playwright
from common import Session, make_logger, focus, fstr

log = make_logger("recon2.log")
with sync_playwright() as pw:
    s = Session(pw, log)
    s.goto("https://www.loc.gov/")
    time.sleep(2)
    p = s.page
    vis = lambda: p.evaluate("() => { const m = document.getElementById('campaign-modal'); return m ? [m.className, getComputedStyle(m).display, !!m.getBoundingClientRect().width] : null }")
    log(f"modal: {vis()} focus: {fstr(focus(p))}")
    p.keyboard.press("Escape"); time.sleep(0.5)
    log(f"after Escape modal: {vis()} focus: {fstr(focus(p))}")
    log("--- Tab sequence ---")
    for i in range(1, 140):
        p.keyboard.press("Tab")
        time.sleep(0.08)
        log(f"Tab {i}: {fstr(focus(p))}")
    log(f"aborted {s.aborted} nav_aborted {s.nav_aborted}")
    s.close()
