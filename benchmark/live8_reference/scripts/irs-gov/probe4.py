"""Probe: status/title of destination pages in the browser (exploration only)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety as S
from playwright.sync_api import sync_playwright

URLS = ["https://www.irs.gov/filing/individuals/how-to-file",
        "https://www.irs.gov/site-index-search?search=1040"]
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    for u in URLS:
        ctx = b.new_context(viewport=S.VIEWPORT)
        S.install(ctx)
        pg = ctx.new_page()
        st = S.goto(pg, u)
        S.log(f"{u} status={st} title={pg.title()!r}")
        S.log("  body: " + pg.evaluate("() => document.body.innerText.slice(0,400)").replace("\n", " | "))
        ctx.close()
    b.close()
