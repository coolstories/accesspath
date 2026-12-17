import sys, os
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety

START = "https://www.usa.gov/"
SP = "/private/tmp/claude-501/s/661368763829/scratchpad/"
DESC = """() => { const e = document.activeElement; if (!e || e === document.body) return 'BODY'; const r = e.getBoundingClientRect();
  return `${e.tagName}${e.id?'#'+e.id:''}.${String(e.className).slice(0,30)} "${(e.innerText||e.getAttribute('aria-label')||e.value||'').trim().replace(/\\s+/g,' ').slice(0,40)}" href=${e.getAttribute('href')} rect=${Math.round(r.x)},${Math.round(r.y)},${Math.round(r.width)}x${Math.round(r.height)}`; }"""

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = safety.new_context(b)
    page = ctx.new_page()
    page.goto(START, wait_until="load", timeout=60000)
    page.wait_for_timeout(4000)
    page.screenshot(path=SP + "usa_top.png")
    print("initial focus", page.evaluate(DESC))
    print("dialogs/overlays:", page.evaluate("""() => [...document.querySelectorAll('[role=dialog],[aria-modal],.QSIWebResponsive,[class*=QSI]')].map(e=>e.tagName+'.'+e.className+' vis='+(e.getBoundingClientRect().width>0)).slice(0,10)"""))
    print("back-to-top:", page.evaluate("""() => { const a=document.getElementById('back-to-top'); const r=a.getBoundingClientRect(); const cs=getComputedStyle(a); return [a.className, cs.display, cs.visibility, cs.opacity, cs.position, Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)].join(' | '); }"""))
    for i in range(1, 32):
        page.keyboard.press("Tab")
        print(i, page.evaluate(DESC))
    # autocomplete
    page.goto(START, wait_until="load", timeout=60000)
    page.wait_for_timeout(3000)
    page.click("#search-field-small")
    page.keyboard.type("passp", delay=120)
    page.wait_for_timeout(2500)
    print("after typing: listbox?", page.evaluate("""() => [...document.querySelectorAll('ul.ui-autocomplete, [role=listbox], .ui-menu')].map(e=>e.tagName+'.'+e.className+' items='+e.children.length+' vis='+(e.getBoundingClientRect().height>0))"""))
    page.screenshot(path=SP + "usa_typed.png")
    page.mouse.wheel(0, 1500); page.wait_for_timeout(1000)
    print("after scroll 1500 back-to-top:", page.evaluate("""() => { const a=document.getElementById('back-to-top'); const r=a.getBoundingClientRect(); const cs=getComputedStyle(a); return [a.className, cs.display, cs.visibility, cs.opacity, cs.position, Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height), scrollY].join(' | '); }"""))
    page.screenshot(path=SP + "usa_scrolled.png")
    print("LOG", [l for l in safety.LOG if 'POST' not in l])
    print("POST count", len([l for l in safety.LOG if 'POST' in l]))
    b.close()
