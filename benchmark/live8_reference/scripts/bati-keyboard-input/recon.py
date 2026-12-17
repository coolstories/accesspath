import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    print("chromium", b.version)
    ctx, page = safety.new_page(b)
    reqs = []
    page.on("request", lambda r: reqs.append((r.resource_type, r.url)))
    st = safety.goto(page)
    print("status", st)
    open(os.path.join(HERE, "source", "page_rendered.html"), "w").write(page.content())
    for t, u in reqs:
        if t in ("script", "document", "stylesheet"):
            print("REQ", t, u)
    info = page.evaluate("""() => {
      const out = [];
      const sel = 'a,button,input,select,textarea,summary,details,[tabindex],[onclick],[role],[contenteditable],[onkeydown],[onmouseover],[onmouseenter]';
      document.querySelectorAll(sel).forEach(e => {
        const r = e.getBoundingClientRect();
        out.push({tag: e.tagName, id: e.id, cls: String(e.className).slice(0,60), role: e.getAttribute('role'),
          tabindex: e.getAttribute('tabindex'), href: e.getAttribute('href'), onclick: e.getAttribute('onclick'),
          aria: [...e.attributes].filter(a=>a.name.startsWith('aria-')).map(a=>a.name+'='+a.value).join(' '),
          text: (e.innerText||e.value||'').trim().replace(/\\s+/g,' ').slice(0,60), vis: r.width>0&&r.height>0, y: Math.round(r.top+scrollY)});
      });
      return out;
    }""")
    for i in info:
        print(json.dumps(i))
    ctx.close(); b.close()
