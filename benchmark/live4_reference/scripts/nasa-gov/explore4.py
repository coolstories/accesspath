"""Exploration (pre-audit): event listeners on the Explore-menu link chain, and whether default is prevented."""
import sys, time, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from safety import new_context, active
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = new_context(b, ["www.nasa.gov"])
    pg = ctx.new_page()
    pg.goto("https://www.nasa.gov/", wait_until="domcontentloaded", timeout=60000)
    try: pg.wait_for_load_state("networkidle", timeout=15000)
    except Exception: pass
    time.sleep(2)
    pg.locator("#global-navigation-trigger").click(); time.sleep(1)
    # observe defaultPrevented on click (read-only listener added at window, bubbling phase last)
    pg.evaluate("""() => { window.__clicks=[]; window.addEventListener('click', e => { window.__clicks.push({t: (e.target.closest('a')||e.target).outerHTML.slice(0,80), prevented: e.defaultPrevented}); }, false); }""")
    cdp = ctx.new_cdp_session(pg)
    doc = cdp.send("DOM.getDocument", {"depth": -1})
    res = cdp.send("Runtime.evaluate", {"expression": "document.querySelector('#global-navigation a[href=\"https://www.nasa.gov/humans-in-space/\"]')"})
    oid = res["result"]["objectId"]
    chain = cdp.send("Runtime.callFunctionOn", {"objectId": oid, "functionDeclaration": "function(){ const a=[]; let e=this; while(e){a.push(e); e=e.parentNode||e.host;} a.push(window); return a; }", "returnByValue": False})
    props = cdp.send("Runtime.getProperties", {"objectId": chain["result"]["objectId"], "ownProperties": True})
    for pr in props["result"]:
        if not pr["name"].isdigit(): continue
        o = pr["value"].get("objectId")
        if not o: continue
        ls = cdp.send("DOMDebugger.getEventListeners", {"objectId": o})["listeners"]
        ls = [l for l in ls if l["type"] in ("click", "mousedown", "mouseup", "keydown", "pointerdown", "touchstart")]
        if ls:
            print(pr["name"], pr["value"].get("description", "")[:60], [(l["type"], l.get("scriptId"), l.get("lineNumber"), l.get("columnNumber")) for l in ls])
            for l in ls:
                if l.get("handler"):
                    pass
                try:
                    src = cdp.send("Debugger.getScriptSource", {"scriptId": l["scriptId"]})
                except Exception:
                    cdp.send("Debugger.enable")
                    src = cdp.send("Debugger.getScriptSource", {"scriptId": l["scriptId"]})
                lines = src["scriptSource"].split("\n")
                ln = lines[l["lineNumber"]] if l["lineNumber"] < len(lines) else ""
                print("     ", l["type"], ln[max(0, l["columnNumber"]-80): l["columnNumber"]+400].replace("\n", " "))
    pg.locator("#global-navigation a[href='https://www.nasa.gov/humans-in-space/']").first.click()
    time.sleep(1.5)
    print("clicks:", pg.evaluate("() => window.__clicks"), pg.url)
    b.close()
