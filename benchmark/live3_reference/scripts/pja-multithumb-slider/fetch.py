"""Load the page once (with safety routing) and save served HTML/JS/CSS under ./source."""
import os, sys
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from safety import make_context

URL = sys.argv[1]
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    log = []
    ctx = make_context(b, URL, log)
    page = ctx.new_page()
    saved = []
    def on_resp(resp):
        ct = resp.headers.get("content-type", "")
        print("  response", resp.status, ct, resp.url)
        if any(k in ct for k in ("html", "javascript", "css")) or resp.url.endswith((".js", ".css")):
            try:
                body = resp.body()
            except Exception:
                return
            name = os.path.basename(urlparse(resp.url).path) or "index.html"
            with open(os.path.join(HERE, "source", name), "wb") as f:
                f.write(body)
            saved.append((resp.url, name, len(body)))
    page.on("response", on_resp)
    page.goto(URL, wait_until="networkidle")
    page.wait_for_timeout(1500)
    for s in saved: print("  saved", s)
    for l in log: print("  ", l)
    with open(os.path.join(HERE, "source", "rendered_dom.html"), "w") as f:
        f.write(page.content())
    ctx.close(); b.close()
