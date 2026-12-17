"""Recon: load in-scope pages, save served HTML + same-site JS/CSS, list links."""
import sys, os, json
from urllib.parse import urlparse, urljoin
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "source")
START = "https://googlechromelabs.github.io/friendpurr/"

def save(url, body):
    p = urlparse(url).path
    name = p.replace("/friendpurr/", "", 1).strip("/") or "index.html"
    if name.endswith("/"):
        name += "index.html"
    if "." not in os.path.basename(name):
        name = name + "/index.html"
    dest = os.path.join(SRC, name)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "wb") as f:
        f.write(body)
    return dest

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    safety.install(ctx, "recon")
    seen, queue = set(), [START] + sys.argv[1:]
    resources = {}
    while queue:
        url = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        page = ctx.new_page()
        def on_resp(r):
            if safety.in_scope(r.url) and r.request.resource_type in ("document", "script", "stylesheet", "fetch", "xhr"):
                try:
                    resources[r.url] = r.body()
                except Exception:
                    pass
        page.on("response", on_resp)
        resp = page.goto(url, wait_until="networkidle")
        print("PAGE", url, resp.status if resp else None, page.title())
        links = page.eval_on_selector_all("a[href]", "els => els.map(e => [e.getAttribute('href'), e.href, e.innerText.trim().slice(0,60)])")
        for raw, absu, txt in links:
            print("   link", raw, "->", absu, "|", txt, "| inscope" if safety.in_scope(absu) else "")
            u = absu.split("#")[0]
            if safety.in_scope(u) and u not in seen:
                queue.append(u)
        page.close()
    for u, body in resources.items():
        print("saved", u, "->", save(u, body))
    b.close()
print("\n".join(safety.LOG))
