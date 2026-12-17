import sys, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
START = "https://broken-workshop.dequelabs.com/"

LIST_JS = r"""
() => {
  const out = [];
  const sel = 'a,button,input,select,textarea,[tabindex],[onclick],[role],summary,label,span,div';
  for (const el of document.querySelectorAll(sel)) {
    const cs = getComputedStyle(el);
    const clickable = el.matches('a,button,input,select,textarea,summary,[tabindex],[onclick],[role=button],[role=link]') || cs.cursor === 'pointer';
    if (!clickable) continue;
    const r = el.getBoundingClientRect();
    out.push({tag: el.tagName, id: el.id, cls: el.className && el.className.toString().slice(0,80),
      text: (el.innerText||el.value||'').trim().slice(0,60), href: el.getAttribute('href'),
      tabindex: el.getAttribute('tabindex'), role: el.getAttribute('role'), cursor: cs.cursor,
      vis: r.width>0 && r.height>0, x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height),
      tabIndexProp: el.tabIndex});
  }
  return out;
}
"""

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    print("browser", b.version)
    ctx = b.new_context(viewport={"width": 1280, "height": 860})
    safety.install(ctx)
    page = ctx.new_page()
    reqs = []
    page.on("request", lambda r: reqs.append((r.method, r.resource_type, r.url)))
    resp = safety.goto(page, START)
    print("status", resp.status, page.url)
    page.wait_for_timeout(4000)
    html = page.content()
    open(os.path.join(HERE, "source", "rendered_start.html"), "w").write(html)
    print("title", page.title())
    items = page.evaluate(LIST_JS)
    for it in items:
        print(json.dumps(it))
    print("---- requests")
    for r in reqs:
        print(r)
    page.screenshot(path=os.path.join(HERE, "source", "start.png"))
    b.close()
