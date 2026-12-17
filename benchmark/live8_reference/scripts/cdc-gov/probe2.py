"""Probe: carousel pause button behaviour and footer collapse visibility."""
import os, sys
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import safety

CAR = """() => { const items = [...document.querySelectorAll('#hero-carousel .carousel-item')];
  return {active: items.findIndex(i => i.classList.contains('active')), pressed: document.getElementById('animation-toggle').getAttribute('aria-pressed'),
   disable: document.body.classList.contains('disable-animations'), pref: localStorage.getItem('animationPreference'),
   hpScripts: [...document.scripts].filter(s => (s.src||'').includes('cdc-hp-2024')).length}; }"""
FOOT = """() => { const d = document.getElementById('contactUs'); const cs = getComputedStyle(d); const r = d.getBoundingClientRect();
  const inner = d.querySelector('a'); const ir = inner.getBoundingClientRect();
  const hit = document.elementFromPoint(ir.x + 5, ir.y + 5);
  return {cls: d.className, display: cs.display, vis: cs.visibility, opacity: cs.opacity, pos: cs.position, clip: cs.clip, clipPath: cs.clipPath, maxH: cs.maxHeight, overflow: cs.overflow, h: d.offsetHeight,
    rect: [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)], innerRect: [Math.round(ir.x), Math.round(ir.y)], hitIsInner: hit === inner || inner.contains(hit), hit: hit && hit.outerHTML.slice(0,80)}; }"""

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = b.new_context(viewport={"width": 1280, "height": 860})
    safety.install(ctx)
    page = ctx.new_page()
    page.on("console", lambda m: print("console:", m.text[:200]))
    safety.goto(page, "https://www.cdc.gov/", wait_until="load")
    page.wait_for_timeout(3000)
    print("initial", page.evaluate(CAR))
    for i in range(3):
        page.click("#animation-toggle")
        page.wait_for_timeout(100)
        print(f"click {i+1} +100ms", page.evaluate(CAR))
        page.wait_for_timeout(1500)
        print(f"click {i+1} +1.6s", page.evaluate(CAR))
    page.mouse.move(640, 800)
    seen = set()
    for _ in range(16):
        seen.add(page.evaluate(CAR)["active"]); page.wait_for_timeout(500)
    print("rotation after 3 clicks, pointer off:", sorted(seen), page.evaluate(CAR))
    # footer
    page.evaluate("() => document.getElementById('contactUs-btn').scrollIntoView({block:'center'})")
    page.wait_for_timeout(500)
    print("footer before", page.evaluate(FOOT))
    page.screenshot(path=os.path.join(HERE, "source", "probe2_footer_before.png"))
    page.click("#contactUs-btn"); page.wait_for_timeout(1000)
    print("footer after click", page.evaluate(FOOT))
    page.screenshot(path=os.path.join(HERE, "source", "probe2_footer_after.png"))
    b.close()
