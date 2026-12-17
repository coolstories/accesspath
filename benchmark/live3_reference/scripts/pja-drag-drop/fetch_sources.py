"""Save served HTML and same-origin scripts/CSS for the four pja pages (GET only)."""
import sys, os, re
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
BASE = "/Users/nirvaangoel/Desktop/Hackathons/GenHacks/benchmark/live3_reference/scripts"
SITES = {
 "pja-drag-drop": "https://pauljadam.com/demos/drag-drop.html",
 "pja-hamburger-menu": "https://pauljadam.com/demos/hamburger-menu.html",
 "pja-obstacle-course": "https://pauljadam.com/demos/obstacle-course.html",
 "pja-keyboard-focus-only": "https://pauljadam.com/demos/keyboard-focus-only.html",
}
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    for site, url in SITES.items():
        log = []
        ctx = b.new_context(viewport={"width":1280,"height":900})
        saved = {}
        def mk(url, log):
          def route(r):
            req = r.request
            if req.method in {"POST","PUT","PATCH","DELETE"}:
                log.append(f"ABORTED {req.method} {req.url}"); return r.abort()
            if req.is_navigation_request() and req.frame.parent_frame is None and urlparse(req.url).path != urlparse(url).path:
                log.append(f"ABORTED nav {req.url}"); return r.abort()
            return r.continue_()
          return route
        ctx.route("**/*", mk(url, log))
        page = ctx.new_page()
        def on_resp(resp):
            rt = resp.request.resource_type
            if rt in ("document","script","stylesheet"):
                try: saved[resp.url] = (rt, resp.body())
                except Exception as e: pass
        page.on("response", on_resp)
        page.goto(url, wait_until="networkidle")
        outdir = os.path.join(BASE, site, "source")
        for u,(rt,body) in saved.items():
            name = urlparse(u).netloc + urlparse(u).path
            name = re.sub(r"[^A-Za-z0-9._-]", "_", name)[-120:]
            open(os.path.join(outdir, name), "wb").write(body)
            print(site, rt, len(body), u)
        print(site, "log", log)
        ctx.close()
    b.close()
