"""Recon of a tpgarcdemo page: visible interactive elements, Tab order, headings, page text outline.
Usage: recon.py <path> [<path> ...]   (output to stdout)
"""
import json
import os
import sys
from urllib.parse import urljoin

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety
from playwright.sync_api import sync_playwright

START = "https://www.tpgarcdemo.com/"
paths = sys.argv[1:] or [""]

JS = """() => {
  const out=[];
  const sel='a,button,input,select,textarea,summary,details,iframe,[tabindex],[onclick],[role=button],[role=link],[role=tab],[role=menuitem],[role=checkbox],[role=radio],[role=combobox],[role=slider],[role=switch],[aria-expanded],[aria-haspopup],[contenteditable=true]';
  for (const el of document.querySelectorAll(sel)) {
    const r=el.getBoundingClientRect(); const cs=getComputedStyle(el);
    if (!(r.width>0&&r.height>0) || cs.visibility==='hidden') continue;
    out.push({tag:el.tagName, id:el.id.slice(0,40), role:el.getAttribute('role'), tabindex:el.getAttribute('tabindex'),
      href:el.getAttribute('href'), type:el.getAttribute('type'), name:el.getAttribute('name'),
      text:(el.innerText||el.value||el.getAttribute('aria-label')||el.getAttribute('title')||'').trim().replace(/\\s+/g,' ').slice(0,60),
      aria:[...el.attributes].filter(a=>a.name.startsWith('aria-')).map(a=>a.name+'='+a.value.slice(0,40)).join(' '),
      cursor:cs.cursor, box:[Math.round(r.x),Math.round(r.y+scrollY),Math.round(r.width),Math.round(r.height)]});
  }
  return out;}"""

ACTIVE = """() => { const e=document.activeElement; if(!e) return null; const t=(e.innerText||e.value||e.getAttribute('aria-label')||'').trim().replace(/\\s+/g,' ').slice(0,50);
  return e.tagName+(e.id?'#'+e.id.slice(0,30):'')+(e.getAttribute('role')?'[role='+e.getAttribute('role')+']':'')+(e.getAttribute('href')?'[href='+e.getAttribute('href')+']':'')+(t?' "'+t+'"':''); }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    safety.install(ctx)
    page = ctx.new_page()
    for path in paths:
        url = urljoin(START, path)
        resp = safety.goto(page, url)
        page.wait_for_timeout(3000)
        print("\n##### URL", url, "status", resp.status if resp else None, "final", page.url, "title", page.title())
        print("TEXT:", page.inner_text("body")[:3000].replace("\n", " | "))
        for i in page.evaluate(JS):
            print(json.dumps(i))
        print("TAB ORDER:")
        seen = []
        for k in range(int(os.environ.get('NTABS','90'))):
            page.keyboard.press("Tab")
            d = page.evaluate(ACTIVE)
            print(f"  {k+1}: {d}")
            seen.append(d)
    b.close()
print("\nSAFETY LOG (non-beacon):")
for l in safety.LOG:
    if "frog.wix.com" in l or "panorama" in l or "collect" in l:
        continue
    print(" ", l[:250])
print("beacons aborted:", sum(1 for l in safety.LOG if ("frog.wix.com" in l or "panorama" in l or "collect" in l)))
