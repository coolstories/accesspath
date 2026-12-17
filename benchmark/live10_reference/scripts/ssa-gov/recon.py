"""Recon: load robots.txt and the start page, save served HTML, list interactive controls."""
import asyncio, json, re, sys, pathlib
from playwright.async_api import async_playwright
from safety import Safety, new_context

HERE = pathlib.Path(__file__).parent
SRC = HERE / "source"
HOST = sys.argv[1] if len(sys.argv) > 1 else "www.ssa.gov"
START = f"https://{HOST}/"

REDACT = [(re.compile(r"G-[A-Z0-9]{6,12}"), "G-REDACTED"), (re.compile(r"GTM-[A-Z0-9]{4,10}"), "GTM-REDACTED"),
          (re.compile(r"AIza[0-9A-Za-z_\-]{20,}"), "AIza-REDACTED"), (re.compile(r"UA-\d{4,10}-\d{1,4}"), "UA-REDACTED")]

def redact(s):
    for r, t in REDACT:
        s = r.sub(t, s)
    return s

LIST_JS = r"""
() => {
  const out = [];
  const sel = 'a[href],button,input,select,textarea,summary,[tabindex],[role=button],[role=tab],[role=menuitem],[aria-expanded],[onclick],details';
  for (const el of document.querySelectorAll(sel)) {
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    const vis = r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none';
    const a = {};
    for (const k of ['id','class','href','type','role','aria-expanded','aria-controls','aria-haspopup','tabindex','aria-label','name','action','hidden']) {
      const v = el.getAttribute(k); if (v !== null) a[k] = v.slice(0,90);
    }
    out.push({tag: el.tagName.toLowerCase(), vis, y: Math.round(r.top + scrollY), text: (el.innerText||el.value||'').trim().replace(/\s+/g,' ').slice(0,60), a});
  }
  return out;
}
"""

async def main():
    safety = Safety(HOST)
    async with async_playwright() as pw:
        browser, ctx = await new_context(pw, safety)
        page = await ctx.new_page()
        st, txt = await safety.load_robots(page)
        (SRC / "robots.txt").write_text(txt)
        print("robots status", st)
        print("robots allows start:", safety.robots_allowed(START))
        resp = await page.goto(START, wait_until="load")
        print("start status", resp.status, page.url)
        await page.wait_for_timeout(3000)
        html = await resp.text()
        (SRC / "index.served.html").write_text(redact(html))
        dom = await page.content()
        (SRC / "index.rendered.html").write_text(redact(dom))
        items = await page.evaluate(LIST_JS)
        for it in items:
            print(json.dumps(it))
        scripts = await page.evaluate("Array.from(document.scripts).map(s=>s.src).filter(Boolean)")
        print("SCRIPTS", json.dumps(scripts, indent=0))
        await page.screenshot(path=str(HERE / "recon_start.png"), full_page=False)
        await browser.close()
    print("EVENTS", safety.events)

asyncio.run(main())
