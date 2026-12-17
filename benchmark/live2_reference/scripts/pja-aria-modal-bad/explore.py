"""Load the page, save its served HTML and the external scripts it loads, and list focusable/interactive elements."""
import sys
from pathlib import Path

from common import Session, dump

URL = sys.argv[1]
PREFIX = sys.argv[2]
OUT = Path(sys.argv[3]) if len(sys.argv) > 3 else Path("source")
OUT.mkdir(exist_ok=True)

with Session(URL, PREFIX) as s:
    p = s.page
    (OUT / "page.html").write_text(p.content())
    scripts = p.evaluate("() => [...document.scripts].map(x => x.src || ('inline:' + x.textContent.length))")
    for src in scripts:
        if src.startswith("http"):
            try:
                body = s.ctx.request.get(src).text()
                (OUT / (src.rsplit("/", 1)[-1].split("?")[0] or "script.js")).write_text(body)
            except Exception as e:
                print("fetch fail", src, e)
    els = p.evaluate("""() => [...document.querySelectorAll('a,button,input,select,textarea,video,audio,[tabindex],[role],[onclick],summary,details')].map(e => ({
        tag: e.tagName, id: e.id, role: e.getAttribute('role'), tabindex: e.getAttribute('tabindex'), tabIndex: e.tabIndex,
        text: (e.getAttribute('aria-label') || e.innerText || e.value || '').trim().replace(/\\s+/g,' ').slice(0,60),
        onclick: e.getAttribute('onclick'), visible: !!(e.offsetWidth || e.offsetHeight)}))""")
    dump({"title": p.title(), "url": p.url, "scripts": scripts, "elements": els, "aborted": s.aborted, "navs": s.navs})
