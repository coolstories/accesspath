"""Probe: settings panel, search expand, accordions on the start page."""
from playwright.sync_api import sync_playwright
from common import Run
VIS = """() => Array.from(document.querySelectorAll('input,select,button,a,[role=radio],[role=switch],[tabindex]')).filter(e=>{const b=e.getBoundingClientRect(); const s=getComputedStyle(e); return b.width>0&&b.height>0&&s.visibility!=='hidden'&&b.top<900&&b.bottom>0}).map(e=>[e.tagName,e.id,e.type||'',e.name||'',(e.getAttribute('aria-label')||e.innerText||e.value||'').trim().replace(/\\s+/g,' ').slice(0,40),e.checked, e.getAttribute('aria-expanded')])"""
with sync_playwright() as pw:
    r = Run(pw, "misc")
    r.goto("https://www.metoffice.gov.uk/")
    pg = r.page
    r.click_center(pg.locator("#ccc-reject-settings"))
    pg.wait_for_timeout(800)
    r.click_center(pg.locator("#large-screen-settings-button"))
    pg.wait_for_timeout(1200)
    pg.screenshot(path="probe_settings.png")
    print("SETTINGS visible:", pg.evaluate(VIS))
    print(pg.evaluate("() => { const e = document.querySelector('[id*=settings-menu],[class*=settings-menu],[class*=settings-panel],#settings'); return e? e.outerHTML.replace(/\\s+/g,' ').slice(0,4000):'none'; }"))
    r.close()
with sync_playwright() as pw:
    r = Run(pw, "misc2")
    r.goto("https://www.metoffice.gov.uk/")
    pg = r.page
    r.click_center(pg.locator("#ccc-reject-settings"))
    pg.wait_for_timeout(800)
    print(pg.evaluate("""() => { const h = Array.from(document.querySelectorAll('h2')).find(x=>x.innerText.includes('long range')); return h ? h.parentElement.outerHTML.replace(/\\s+/g,' ').slice(0,3000) : 'none'; }"""))
    print(pg.evaluate("""() => { const h = Array.from(document.querySelectorAll('h2')).find(x=>x.innerText.includes('5 day')); return h ? h.parentElement.outerHTML.replace(/\\s+/g,' ').slice(0,1500) : 'none'; }"""))
    r.close()
