"""Explore: settings panel, search icon, nav hover behaviour, accordions, /search?query=Exeter page."""
from playwright.sync_api import sync_playwright
from common import Run

with sync_playwright() as pw:
    r = Run(pw, "explore4")
    r.goto("https://www.metoffice.gov.uk/")
    r.click_center(r.page.locator("#ccc-reject-settings"))
    r.page.wait_for_timeout(800)
    pg = r.page
    # nav hover
    link = pg.locator("nav.main-menu-full-screen li > a[aria-haspopup=menu]", has_text="Maps & charts").first
    print("maps link visible", link.is_visible(), link.bounding_box())
    box = link.bounding_box()
    pg.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    pg.wait_for_timeout(1200)
    print("after hover, UK weather map visible:", pg.locator("#menu0Sub2 a", has_text="UK weather map").is_visible())
    pg.screenshot(path="explore4_hover.png")
    pg.mouse.move(640, 880)
    pg.wait_for_timeout(800)
    # settings
    print("settings html:", pg.evaluate("() => { const e = document.querySelector('#settings-menu, .settings-menu, [id*=settings]:not(button)'); return e ? e.outerHTML.replace(/\\s+/g,' ').slice(0,3000) : 'none'; }"))
    r.click_center(pg.locator("#full-screen-settings-button"))
    pg.wait_for_timeout(1200)
    pg.screenshot(path="explore4_settings.png")
    print("active after settings click", r.active())
    print(pg.evaluate("""() => Array.from(document.querySelectorAll('input,select,button,[role=radio],[role=switch]')).filter(e=>{const b=e.getBoundingClientRect(); return b.width>0&&b.height>0}).map(e=>[e.tagName,e.id,e.type,e.name,(e.getAttribute('aria-label')||e.innerText||e.value||'').trim().slice(0,40),e.checked]).slice(0,40)"""))
    # accordions
    print(pg.evaluate("""() => Array.from(document.querySelectorAll('details, summary, [aria-expanded]')).map(e=>[e.tagName,e.id,e.className.toString().slice(0,40),e.getAttribute('aria-expanded'),e.getAttribute('aria-controls'),e.getAttribute('tabindex'),(e.innerText||'').trim().slice(0,50)])"""))
    r.close()

with sync_playwright() as pw:
    r = Run(pw, "explore4-search")
    resp = r.page.goto("https://www.metoffice.gov.uk/search?query=Exeter", wait_until="domcontentloaded", timeout=60000)
    r.page.wait_for_timeout(4000)
    r.p("status", resp.status, r.page.url, r.page.title())
    print(r.page.evaluate("() => (document.querySelector('main')||document.body).innerText.slice(0,2500)"))
    r.page.screenshot(path="explore4_search.png")
    r.close()
