"""Exploration (pre-audit): hero 'nasa-mag' slideshow on www.nasa.gov."""
import sys, time, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from safety import new_context, active
from playwright.sync_api import sync_playwright

HERO = """() => { const root = document.querySelector('.hds-nasa-mag') || document.querySelector('.hds-nasa-mag-wrapper').closest('[class*=nasa-mag]');
  const slides=[...document.querySelectorAll('.hds-nasa-mag-wrapper')].map(w=>({cls:w.className.split(' ').filter(c=>c.startsWith('slick')).join(' '), hidden:w.getAttribute('aria-hidden'), tabindex:w.getAttribute('tabindex'), h:(w.querySelector('h1,h2,h3')||{}).innerText}));
  const btns=[...document.querySelectorAll('.hds-mag-progress')].map(b=>{const r=b.getBoundingClientRect(); return b.getAttribute('aria-label')+' vis='+(r.width>0&&r.height>0)+' tabindex='+b.getAttribute('tabindex')+' hiddenAnc='+!!b.closest('[aria-hidden=true]')});
  return {root: root ? root.className : null, slides, btns}; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = new_context(b, ["www.nasa.gov"])
    pg = ctx.new_page()
    pg.goto("https://www.nasa.gov/", wait_until="domcontentloaded", timeout=60000)
    try: pg.wait_for_load_state("networkidle", timeout=15000)
    except Exception: pass
    time.sleep(2)
    import json
    print(json.dumps(pg.evaluate(HERO), indent=1))
    time.sleep(10)
    print("after 10s:", json.dumps(pg.evaluate(HERO)["slides"]))
    print(pg.evaluate("() => { const s=[...document.scripts].map(s=>s.src).filter(x=>x.includes('mag')||x.includes('slick')||x.includes('homepage')); return s; }"))
    print(pg.evaluate("() => { const w=document.querySelector('.hds-nasa-mag-wrapper'); let e=w; const chain=[]; while(e && e!==document.body){chain.push(e.tagName+'.'+String(e.className).split(' ').slice(0,3).join('.')); e=e.parentElement;} return chain.join(' < '); }"))
    b.close()
