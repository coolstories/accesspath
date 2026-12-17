import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
import safety, audit
safety.QUIET["on"]=True
HL = """() => { const b=document.querySelector('[data-link-name=\"highlights container right chevron\"]') ; const ul=document.querySelector('a[href*=\"salmon-lice\"]').closest('ul');
 const fwd=document.querySelector('button[aria-label=\"Move highlight stories forwards\"]'); const bk=document.querySelector('button[aria-label=\"Move highlight stories backwards\"]');
 const vis = e => { if(!e) return 'absent'; const r=e.getBoundingClientRect(); const s=getComputedStyle(e); return r.width>0 && s.visibility!=='hidden' && s.display!=='none' ? 'shown':'hidden'; };
 return {sl: Math.round(ul.scrollLeft), max: ul.scrollWidth-ul.clientWidth, n: ul.children.length, fwd: vis(fwd), bk: vis(bk)}; }"""
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx, pg = audit.open_page(b)
    audit.kb_consent(pg, print)
    print("start", pg.evaluate(HL))
    for i in range(16):
        pg.keyboard.press("Tab"); pg.wait_for_timeout(400)
        print(i+1, audit.ae(pg)[:70], pg.evaluate(HL))
    # now shift-tab back
    for i in range(3):
        pg.keyboard.press("Shift+Tab"); pg.wait_for_timeout(400)
        print("S", i+1, audit.ae(pg)[:70], pg.evaluate(HL))
    ctx.close()
    # Arrow key test on first link
    ctx, pg = audit.open_page(b)
    audit.kb_consent(pg, print)
    audit.tab_to(pg, "e=>e.getAttribute('href') && e.getAttribute('href').includes('salmon-lice')", print, label="first highlight link")
    print("at first link", pg.evaluate(HL))
    for k in ["ArrowRight","ArrowRight","ArrowRight","End"]:
        pg.keyboard.press(k); pg.wait_for_timeout(500); print(k, pg.evaluate(HL), "scrollY", pg.evaluate("scrollY"))
    ctx.close()
    b.close()
