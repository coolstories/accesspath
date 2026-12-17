import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
import safety

HERE = os.path.dirname(os.path.abspath(__file__))
URL = sys.argv[1] if len(sys.argv) > 1 else "https://www.who.int/"
TAG = sys.argv[2] if len(sys.argv) > 2 else "home"

JS = r"""
() => {
  const out = [];
  const sel = 'a,button,input,select,textarea,summary,[role],[tabindex],[aria-expanded],[aria-controls],[onclick]';
  for (const el of document.querySelectorAll(sel)) {
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    const vis = r.width>0 && r.height>0 && cs.visibility!=='hidden' && cs.display!=='none';
    if (el.tagName==='A' && !el.hasAttribute('aria-expanded') && !el.hasAttribute('role') && !el.closest('header,nav,[role=navigation],form')) continue;
    out.push({tag: el.tagName, id: el.id, cls: (el.className&&el.className.baseVal===undefined?el.className:'').slice(0,80),
      role: el.getAttribute('role'), ti: el.getAttribute('tabindex'), exp: el.getAttribute('aria-expanded'),
      ctrl: el.getAttribute('aria-controls'), href: el.getAttribute('href'), type: el.getAttribute('type'),
      text: (el.innerText||el.value||el.getAttribute('aria-label')||el.getAttribute('placeholder')||'').trim().replace(/\s+/g,' ').slice(0,60),
      vis, y: Math.round(r.y), x: Math.round(r.x)});
  }
  return out;
}
"""

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    print("browser", b.version)
    ctx = safety.new_context(b)
    page = ctx.new_page()
    r = safety.goto(page, URL)
    print("status", r.status if r else None)
    open(os.path.join(HERE, "source", f"{TAG}_served.html"), "w").write(r.text() if r else "")
    page.wait_for_timeout(5000)
    open(os.path.join(HERE, "source", f"{TAG}_rendered.html"), "w").write(page.content())
    page.screenshot(path=f"/private/tmp/claude-501/s/661368763829/scratchpad/{os.path.basename(HERE)}_{TAG}.png")
    print("title", page.title())
    els = page.evaluate(JS)
    for e in els:
        print(json.dumps(e))
    b.close()
