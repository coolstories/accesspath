"""Load each page once (with safety routing) and save served HTML + scripts."""
import os, sys
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(__file__))
from common import make_context

SITES = {
    "pja-fake-button": "https://pauljadam.com/demos/fake-button.html",
    "pja-custom-select": "https://pauljadam.com/demos/custom-select.html",
    "pja-customcontrols": "https://pauljadam.com/demos/customcontrols.html",
}
HERE = os.path.dirname(os.path.abspath(__file__))

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    for site, url in SITES.items():
        log = []
        ctx = make_context(b, url, log)
        page = ctx.new_page()
        saved = []

        def on_resp(resp, site=site, saved=saved):
            ct = resp.headers.get("content-type", "")
            if any(k in ct for k in ("html", "javascript", "css")) or resp.url.endswith((".js", ".css")):
                try:
                    body = resp.body()
                except Exception:
                    return
                name = os.path.basename(urlparse(resp.url).path) or "index.html"
                d = os.path.join(HERE, site, "source")
                path = os.path.join(d, name)
                with open(path, "wb") as f:
                    f.write(body)
                saved.append((resp.url, name, len(body)))

        page.on("response", on_resp)
        page.goto(url, wait_until="networkidle")
        print(site, url)
        for s in saved:
            print("  saved", s)
        for l in log:
            print("  ", l)
        ctx.close()
    b.close()
