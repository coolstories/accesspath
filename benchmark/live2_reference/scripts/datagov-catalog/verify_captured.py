"""Load each captured (aborted, outside /dataset) result URL once as a fresh first page load, only to record what
the person would have been shown. Pauses between loads because the site answers HTTP 429 to bursts."""
import time
from playwright.sync_api import sync_playwright
from common import verify_url

URLS = [
    "https://catalog.data.gov/?sort=relevance&q=&org_slug=epa",
    "https://catalog.data.gov/?sort=relevance&q=&org_type=State%20Government",
    "https://catalog.data.gov/?sort=last_harvested_date&q=",
]
with sync_playwright() as pw:
    for u in URLS:
        time.sleep(40)
        verify_url(pw, u)
