"""Recon: crawl in-scope pages (GET only), save served HTML + same-site JS, list controls."""
import asyncio, json, os, re, sys
from urllib.parse import urljoin, urlparse, urldefrag
from playwright.async_api import async_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import safety  # noqa

START = sys.argv[1]
MAXPAGES = int(sys.argv[2]) if len(sys.argv) > 2 else 30
SRC = os.path.join(HERE, "source")

CONTROLS_JS = r"""
() => {
  const out = [];
  const sel = 'a[href], button, input, select, textarea, summary, details, [role], [tabindex], [onclick], [aria-expanded], [aria-controls], iframe, video, audio, dialog, form, [contenteditable]';
  for (const el of document.querySelectorAll(sel)) {
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    const a = {};
    for (const at of el.attributes) if (at.name !== 'class' && at.name !== 'style' || true) a[at.name] = at.value.slice(0,120);
    out.push({tag: el.tagName.toLowerCase(), text: (el.innerText||el.value||'').trim().slice(0,80), attrs: a,
      visible: r.width>0 && r.height>0 && cs.visibility!=='hidden' && cs.display!=='none',
      inMain: !!el.closest('main, #main, [role=main], .main-content, #content')});
  }
  return out;
}
"""

async def main():
    s = safety.Safety()
    seen, queue, pages = set(), [START], []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 1280, "height": 900})
        await s.install(ctx)
        jsfiles = set()
        while queue and len(pages) < MAXPAGES:
            url = urldefrag(queue.pop(0))[0]
            if url in seen or not safety.in_scope(url):
                continue
            seen.add(url)
            page = await ctx.new_page()
            scripts = []
            page.on("response", lambda r: scripts.append(r.url) if r.request.resource_type == "script" else None)
            try:
                resp = await page.goto(url, wait_until="networkidle", timeout=45000)
            except Exception as e:
                print("ERR", url, e); await page.close(); continue
            status = resp.status if resp else None
            html = await page.content()
            raw = await resp.text() if resp else ""
            name = re.sub(r"[^a-zA-Z0-9]+", "_", urlparse(url).path.strip("/")) or "root"
            open(os.path.join(SRC, name + ".served.html"), "w").write(raw)
            open(os.path.join(SRC, name + ".dom.html"), "w").write(html)
            title = await page.title()
            ctrls = await page.evaluate(CONTROLS_JS)
            links = await page.eval_on_selector_all("a[href]", "els=>els.map(e=>e.href)")
            inscope = sorted({urldefrag(l)[0] for l in links if safety.in_scope(l)})
            for l in inscope:
                if l not in seen:
                    queue.append(l)
            pages.append({"url": url, "status": status, "title": title, "inscope_links": inscope})
            print("=" * 100); print("PAGE", url, status, title)
            print("in-scope links:", inscope)
            for c in ctrls:
                if c["inMain"] or c["tag"] not in ("a",):
                    print("  ", json.dumps(c)[:400])
            for sc in scripts:
                if urlparse(sc).hostname == urlparse(START).hostname:
                    jsfiles.add(sc)
            await page.close()
        print("JS same-host:", sorted(jsfiles))
        for js in sorted(jsfiles):
            try:
                r = await ctx.request.get(js)
                fn = re.sub(r"[^a-zA-Z0-9.]+", "_", urlparse(js).path.strip("/"))[-120:]
                open(os.path.join(SRC, "js_" + fn), "w").write(await r.text())
            except Exception as e:
                print("JSERR", js, e)
        print("SAFETY aborted:", s.drain())
        json.dump(pages, open(os.path.join(SRC, "pages.json"), "w"), indent=1)
        await b.close()

asyncio.run(main())
