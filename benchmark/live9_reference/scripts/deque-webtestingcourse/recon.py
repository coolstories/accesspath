"""Recon: load start page, save served HTML + same-site JS/CSS, list interactive elements and tab order."""
import json
import os
import sys
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import safety  # noqa: E402

START = sys.argv[1]
SRC = os.path.join(HERE, "source")
os.makedirs(SRC, exist_ok=True)

saved = {}


def fname(url):
    u = urlparse(url)
    p = (u.path.strip("/") or "index").replace("/", "__")
    return p if "." in p.split("__")[-1] else p + ".html"


with sync_playwright() as pw:
    b = pw.chromium.launch(headless=True)
    ctx = b.new_context(viewport=safety.VIEWPORT)
    safety.install(ctx)
    page = ctx.new_page()

    def on_resp(r):
        try:
            if urlparse(r.url).hostname == safety.SCOPE_HOST and r.request.resource_type in ("document", "script", "stylesheet"):
                body = r.body()
                fn = fname(r.url)
                with open(os.path.join(SRC, fn), "wb") as f:
                    f.write(body)
                saved[r.url] = (fn, r.status, len(body))
        except Exception as e:
            print("save err", r.url, e)

    page.on("response", on_resp)
    resp = safety.goto(page, START)
    print("status", resp.status if resp else None, "final url", page.url)
    page.wait_for_timeout(2500)
    print("title", page.title())
    with open(os.path.join(SRC, "rendered_dom.html"), "w") as f:
        f.write(page.content())
    print("saved:", json.dumps(saved, indent=1))
    # all scripts referenced
    print("scripts:", page.eval_on_selector_all("script", "els=>els.map(e=>e.src||('inline:'+e.textContent.length))"))
    info = page.evaluate("""() => {
      const out=[];
      const sel='a,button,input,select,textarea,summary,details,[tabindex],[onclick],[role],[onmouseover],[onmouseenter],[contenteditable],label,video,audio,iframe';
      for (const e of document.querySelectorAll(sel)) {
        const r=e.getBoundingClientRect();
        out.push({tag:e.tagName, id:e.id, cls:e.className && e.className.baseVal===undefined ? e.className : '', role:e.getAttribute('role'),
          tabindex:e.getAttribute('tabindex'), href:e.getAttribute('href'), type:e.getAttribute('type'),
          onclick:e.getAttribute('onclick'), aria:[...e.attributes].filter(a=>a.name.startsWith('aria')).map(a=>a.name+'='+a.value).join(' '),
          text:(e.innerText||e.value||e.getAttribute('aria-label')||'').trim().slice(0,60), vis: r.width>0&&r.height>0, x:Math.round(r.x), y:Math.round(r.y)});
      }
      return out;}""")
    for i in info:
        print(json.dumps(i))
    # cursor:pointer elements that are not natively interactive
    ptr = page.evaluate("""() => {
      const out=[]; const nat=new Set(['A','BUTTON','INPUT','SELECT','TEXTAREA','SUMMARY','LABEL']);
      for (const e of document.querySelectorAll('body *')) {
        if (nat.has(e.tagName)) continue;
        const cs=getComputedStyle(e);
        if (cs.cursor==='pointer' && !(e.parentElement && getComputedStyle(e.parentElement).cursor==='pointer')) {
          const r=e.getBoundingClientRect();
          out.push({tag:e.tagName,id:e.id,cls:String(e.className),tabindex:e.getAttribute('tabindex'),text:(e.innerText||'').trim().slice(0,50),x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height)});
        }
      }
      return out;}""")
    print("cursor:pointer non-native:")
    for i in ptr:
        print(json.dumps(i))
    # tab order
    print("TAB ORDER:")
    prev = None
    for n in range(80):
        page.keyboard.press("Tab")
        a = page.evaluate("""() => {const e=document.activeElement; if(!e) return null; const r=e.getBoundingClientRect();
          return {tag:e.tagName,id:e.id,cls:String(e.className).slice(0,40),text:(e.innerText||e.value||e.getAttribute('aria-label')||'').trim().slice(0,40),href:e.getAttribute('href'),x:Math.round(r.x),y:Math.round(r.y)}}""")
        print(n + 1, json.dumps(a))
        if a and a["tag"] == "BODY" and n > 2:
            break
    page.screenshot(path=os.path.join(HERE, "recon.png"), full_page=True)
    print("SAFETY LOG:", safety.LOG)
    b.close()
