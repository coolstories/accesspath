import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
import safety

HERE = os.path.dirname(os.path.abspath(__file__))
URL = sys.argv[1]
TAG = sys.argv[2]

JS = r"""
() => {
  const out = [];
  const main = document.querySelector('main,[role=main],#content') || document.body;
  for (const el of document.querySelectorAll('button,[role=button],[role=tab],[aria-expanded],summary,details,select,input:not([type=hidden]),[class*=carousel],[class*=slick],[class*=swiper],[class*=accordion],[class*=tab],[class*=slider],iframe,[onclick],[tabindex]')) {
    if (el.closest('header') ) continue;
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    const vis = r.width>0 && r.height>0 && cs.visibility!=='hidden' && cs.display!=='none';
    out.push({tag: el.tagName, id: el.id, cls: (typeof el.className==='string'?el.className:'').slice(0,70),
      role: el.getAttribute('role'), ti: el.getAttribute('tabindex'), exp: el.getAttribute('aria-expanded'),
      ctrl: el.getAttribute('aria-controls'), src: (el.getAttribute('src')||'').slice(0,80),
      text: (el.innerText||el.value||el.getAttribute('aria-label')||'').trim().replace(/\s+/g,' ').slice(0,60),
      vis, y: Math.round(r.y+scrollY), x: Math.round(r.x)});
  }
  const h = [...document.querySelectorAll('h1,h2,h3')].map(e=>e.tagName+':'+e.innerText.trim().slice(0,50));
  return {out, h, H: document.body.scrollHeight};
}
"""

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = safety.new_context(b)
    page = ctx.new_page()
    r = safety.goto(page, URL)
    print("status", r.status if r else None)
    if r is not None:
        open(os.path.join(HERE, "source", f"{TAG}_served.html"), "w").write(r.text())
    page.wait_for_timeout(5000)
    open(os.path.join(HERE, "source", f"{TAG}_rendered.html"), "w").write(page.content())
    page.screenshot(path=f"/private/tmp/claude-501/s/661368763829/scratchpad/{os.path.basename(HERE)}_{TAG}_full.png", full_page=True)
    d = page.evaluate(JS)
    print("height", d["H"])
    for x in d["h"]:
        print("H", x)
    for e in d["out"]:
        print(e["tag"], e["id"][:25], "|", e["cls"], "|r=", e["role"], "ti=", e["ti"], "exp=", e["exp"], "ctrl=", (e["ctrl"] or "")[:30], "|", e["src"], "|", e["text"][:50], "|", "vis" if e["vis"] else "hid", e["y"], e["x"])
    b.close()
