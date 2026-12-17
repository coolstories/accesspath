"""Recon probe: tab order, listeners, mouse effect on checkbox divs."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety
from playwright.sync_api import sync_playwright

URL = "https://googlechromelabs.github.io/friendpurr/friendpurr.html"
DESC = """() => { const e = document.activeElement; if (!e) return null;
  return e.tagName + (e.id ? '#' + e.id : '') + '.' + (e.className||'') + ' [' + (e.innerText||e.value||e.placeholder||'').trim().slice(0,30) + ']'; }"""

with sync_playwright() as pw:
    b = pw.chromium.launch()
    print("chromium", b.version)
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    safety.install(ctx, "probe")
    page = ctx.new_page()
    page.goto(URL, wait_until="networkidle")
    cdp = ctx.new_cdp_session(page)
    for sel in [".friend1", ".friend2", ".friend3", "document", "button.glyphicon-search", "[data-toggle=modal]", "button.btn-default:has-text('Share')"]:
        if sel == "document":
            r = cdp.send("Runtime.evaluate", {"expression": "document"})
        else:
            r = cdp.send("Runtime.evaluate", {"expression": f"document.querySelector({json.dumps(sel)})"})
        oid = r["result"].get("objectId")
        if not oid:
            print(sel, "not found"); continue
        ls = cdp.send("DOMDebugger.getEventListeners", {"objectId": oid})
        print(sel, [(l["type"], l.get("lineNumber"), l.get("scriptId")) for l in ls["listeners"]])
    # Tab order
    seq = []
    for i in range(30):
        page.keyboard.press("Tab")
        seq.append(page.evaluate(DESC))
    print("TAB ORDER:")
    for i, s in enumerate(seq, 1):
        print(i, s)
    # Mouse on friend2
    page2 = ctx.new_page()
    page2.goto(URL, wait_until="networkidle")
    print("before", page2.eval_on_selector_all("[role=checkbox]", "els=>els.map(e=>e.getAttribute('aria-checked'))"))
    page2.click(".friend2")
    page2.click(".friend1")
    print("after mouse click friend2, friend1", page2.eval_on_selector_all("[role=checkbox]", "els=>els.map(e=>e.getAttribute('aria-checked'))"))
    b.close()
print("\n".join(safety.LOG))
