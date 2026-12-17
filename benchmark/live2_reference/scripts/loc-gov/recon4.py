"""Recon 4: which loc.gov pages load for a plain headless browser (bot wall check). GET only, a few pages."""
import time
from playwright.sync_api import sync_playwright
from common import Session, make_logger

log = make_logger("recon4.log")
urls = ["https://www.loc.gov/visit/", "https://www.loc.gov/resource/highsm.23612/",
        "https://www.loc.gov/collections/", "https://www.loc.gov/search/?in=&q=abraham+lincoln"]
with sync_playwright() as pw:
    s = Session(pw, log)
    p = s.page
    s.goto("https://www.loc.gov/")
    time.sleep(2)
    for u in urls:
        try:
            r = p.goto(u, wait_until="domcontentloaded", timeout=45000)
            time.sleep(6)
            log(f"{u} -> status {r.status if r else None} title {p.title()!r} url {p.url}")
        except Exception as e:
            log(f"{u} -> error {e}")
        time.sleep(2)
    log(f"ua {p.evaluate('navigator.userAgent')}")
    log(f"aborted {[(m, u[:80]) for m, u in s.aborted]} nav_aborted {s.nav_aborted}")
    s.close()
