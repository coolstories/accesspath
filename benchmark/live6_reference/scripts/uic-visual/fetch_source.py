import sys, os, json
sys.path.insert(0, sys.argv[1])
from safety import Safety
from playwright.sync_api import sync_playwright
site_dir, url, prefix = sys.argv[1], sys.argv[2], sys.argv[3]
S = Safety(prefix)
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width":1280,"height":860})
    S.attach(ctx)
    pg = ctx.new_page()
    resp = pg.goto(url, wait_until="networkidle")
    open(os.path.join(site_dir,"source","served.html"),"w").write(resp.text())
    open(os.path.join(site_dir,"source","rendered_dom.html"),"w").write(pg.content())
    scripts = pg.eval_on_selector_all("script[src]", "els=>els.map(e=>e.src)")
    print("title", pg.title()); print("scripts", scripts)
    for s in scripts:
        if "a11y4developers.uic.edu" in s:
            r = ctx.request.get(s)
            fn = s.split("/")[-1].split("?")[0]
            open(os.path.join(site_dir,"source",fn),"w").write(r.text())
    print("version", b.version); print("safety", S.log)
    b.close()
