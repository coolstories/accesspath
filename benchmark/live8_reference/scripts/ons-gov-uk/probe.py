"""Probe: tab order on the home page and a few key behaviours (exploration only)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety as S
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = b.new_context(viewport=S.VIEWPORT)
    S.install(ctx)
    pg = ctx.new_page()
    S.goto(pg, "https://www.ons.gov.uk/")
    seq = []
    for i in range(int(sys.argv[1]) if len(sys.argv) > 1 else 40):
        pg.keyboard.press("Tab")
        pg.wait_for_timeout(120)
        seq.append(f"{i+1}: {S.active(pg)}")
    print("\n".join(seq))
    b.close()
