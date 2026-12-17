"""Save the served HTML and same-site JS as received by the audit browser itself
(plain curl GETs were refused with Akamai 'Access Denied'; we do not work around that)."""
import os, sys, re
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import safety

SRC = os.path.join(HERE, "source")
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = b.new_context(viewport={"width": 1280, "height": 860})
    safety.install(ctx)
    page = ctx.new_page()
    bodies = []

    def on_resp(r):
        u = urlparse(r.url)
        if u.hostname == "www.cdc.gov" and r.request.resource_type in ("document", "script") and r.status == 200:
            try:
                bodies.append((r.url, r.request.resource_type, r.body()))
            except Exception as e:
                print("body fail", r.url, e)
    page.on("response", on_resp)
    safety.goto(page, "https://www.cdc.gov/", wait_until="load")
    page.wait_for_timeout(4000)
    for url, kind, body in bodies:
        name = re.sub(r"[^A-Za-z0-9._-]", "_", urlparse(url).path.strip("/") or "index")[:90]
        fn = os.path.join(SRC, ("served_" if kind == "document" else "js_") + name + ("" if name.endswith((".js", ".html")) else ".txt"))
        open(fn, "wb").write(body)
        print(kind, len(body), url, "->", os.path.basename(fn))
    b.close()
