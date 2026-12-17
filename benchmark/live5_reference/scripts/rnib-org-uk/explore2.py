import sys, json, os
sys.path.insert(0, os.path.dirname(__file__))
from playwright.sync_api import sync_playwright
import safety

AE = """() => { const e=document.activeElement; if(!e) return null;
 const r=e.getBoundingClientRect();
 return {tag:e.tagName, text:(e.innerText||e.value||'').trim().replace(/\\s+/g,' ').slice(0,60), label:e.getAttribute('aria-label'), href:e.getAttribute('href'), id:e.id, cls:(e.className||'').toString().slice(0,60), exp:e.getAttribute('aria-expanded'), vis: r.width>0&&r.height>0, inCassie: !!e.closest('[id^=cassie], .cassie-cookie-module, [class*=cassie]')}; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1366, "height": 900})
    safety.install(ctx)
    page = ctx.new_page()
    page.goto("https://www.rnib.org.uk/", wait_until="load", timeout=60000)
    page.wait_for_timeout(4000)
    print(page.evaluate("""() => { const c=document.querySelector('.cassie-pre-banner, #cassie-widget, [class*=cassie-pre-banner]');
      const all=[...document.querySelectorAll('[class*=cassie]')].filter(e=>e.offsetWidth).slice(0,5).map(e=>e.tagName+'.'+e.className+' role='+e.getAttribute('role')+' aria-modal='+e.getAttribute('aria-modal'));
      return all; }"""))
    for i in range(45):
        page.keyboard.press("Tab")
        print(i + 1, json.dumps(page.evaluate(AE)))
    # dropdown links of each menu
    info = page.evaluate("""() => [...document.querySelectorAll('[data-desktop-menu] [data-has-subnav]')].map(li => ({top: li.querySelector('[data-open-subnav]').innerText.trim(), links: [...li.querySelectorAll('[data-subnav] a[href]')].slice(0,12).map(a=>a.innerText.trim().replace(/\\s+/g,' ')+' -> '+a.getAttribute('href')), n: li.querySelectorAll('[data-subnav] a[href]').length}))""")
    print(json.dumps(info, indent=1))
    b.close()
print("LOG", safety.LOG)
