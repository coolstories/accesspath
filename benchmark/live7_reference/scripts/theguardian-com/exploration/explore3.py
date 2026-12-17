import sys, json, os
sys.path.insert(0, os.path.dirname(__file__))
from playwright.sync_api import sync_playwright
import safety

HERE = os.path.dirname(__file__)
START = "https://www.theguardian.com/international"

AE = """() => { let e=document.activeElement; while (e && e.shadowRoot && e.shadowRoot.activeElement) e=e.shadowRoot.activeElement;
 if(!e) return null; if (e.tagName==='IFRAME') return 'IFRAME '+(e.id||e.title||e.src.slice(0,60));
 return [e.tagName, e.id, (e.getAttribute('aria-label')||e.innerText||e.value||'').trim().slice(0,40), e.getAttribute('href')]; }"""

def consent_present(pg):
    return pg.evaluate("() => !!document.querySelector('[id^=sp_message_container]') && getComputedStyle(document.querySelector('[id^=sp_message_container]')).display!=='none'")

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    # Keyboard consent
    ctx = safety.new_context(b)
    pg = ctx.new_page()
    pg.goto(START, wait_until="domcontentloaded", timeout=60000)
    pg.wait_for_timeout(5000)
    print("consent present", consent_present(pg))
    for i in range(12):
        pg.keyboard.press("Tab")
        pg.wait_for_timeout(150)
        ae = pg.evaluate(AE)
        fr = None
        for f in pg.frames:
            if "sourcepoint" in f.url:
                try:
                    fr = f.evaluate("() => document.hasFocus() ? [document.activeElement.tagName, (document.activeElement.innerText||'').slice(0,30)] : null")
                except Exception as e:
                    fr = str(e)[:60]
        print("tab", i, ae, fr)
        if fr and fr[0] == 'BUTTON':
            pg.keyboard.press("Enter")
            pg.wait_for_timeout(1500)
            print("after Enter consent present", consent_present(pg))
            break
    pg.screenshot(path=os.path.join(HERE, "explore_after_consent_kb.png"))
    # hide buttons visibility
    print(pg.evaluate("""() => [...document.querySelectorAll('button[data-link-name=Hide]')].slice(0,3).map(b=>{const s=getComputedStyle(b); let p=b; const chain=[]; while(p && p!==document.body){const cs=getComputedStyle(p); if(cs.display==='none'||cs.visibility==='hidden') chain.push([p.tagName,p.className.slice(0,30),cs.display,cs.visibility]); p=p.parentElement;} return [s.display,s.visibility,chain.slice(0,3)]})"""))
    ctx.close()
    b.close()
