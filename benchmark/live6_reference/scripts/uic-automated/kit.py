"""Audit kit (own copy for this site folder): fresh-page factory, focus probes, key helpers."""
import sys, json, datetime
from playwright.sync_api import sync_playwright
from safety import Safety

VIEWPORT = {"width": 1280, "height": 860}

FOCUS_JS = """()=>{const a=document.activeElement; if(!a||a===document.body) return 'BODY';
 let s=a.tagName.toLowerCase(); if(a.id) s+='#'+a.id;
 if(typeof a.className==='string'&&a.className) s+='.'+a.className.trim().split(/\\s+/).join('.');
 const t=(a.getAttribute('aria-label')||a.innerText||a.value||a.getAttribute('href')||'').trim().replace(/\\s+/g,' ').slice(0,40);
 return s+' "'+t+'"'+(a.closest('main')?' [main]':'');}"""

class Kit:
    def __init__(self, url, prefix, out):
        self.url, self.prefix, self.out = url, prefix, out
        self.p = sync_playwright().start()
        self.b = self.p.chromium.launch()
        self.all_safety = []
        self.log(f"browser chromium {self.b.version}, viewport {VIEWPORT}")

    def log(self, *a):
        s = " ".join(str(x) for x in a)
        print(s); self.out.append(s)

    def fresh(self):
        ctx = self.b.new_context(viewport=VIEWPORT)
        S = Safety(self.prefix); S.attach(ctx)
        self.all_safety.append(S)
        pg = ctx.new_page()
        for attempt in range(3):
            try:
                pg.goto(self.url, wait_until="load", timeout=45000); break
            except Exception as e:
                self.log(f"  (goto retry {attempt+1}: {str(e).splitlines()[0][:120]})")
        try:
            pg.wait_for_load_state("networkidle", timeout=10000)
        except Exception:
            pass
        pg.wait_for_timeout(1200)
        return ctx, pg, S

    def close(self, ctx, S, label):
        if S.log:
            self.log(f"  [safety:{label}] " + " ; ".join(sorted(set(
                l.split('?')[0] for l in S.log))))
        ctx.close()

    def focus(self, pg):
        return pg.evaluate(FOCUS_JS)

    def key(self, pg, k, note=True):
        pg.keyboard.press(k); pg.wait_for_timeout(120)
        f = self.focus(pg)
        if note: self.log(f"    key {k} -> focus {f}")
        return f

    # mouse: dismiss cookie banner via its visible 'Close Cookie Notice' button
    def mouse_cookie(self, pg):
        btn = pg.locator('#ilaCookieCloseButton')
        if btn.is_visible():
            btn.click(); pg.wait_for_timeout(300)
            self.log("  mouse: clicked cookie banner 'Close Cookie Notice' (choice recorded: close notice)")

    # keyboard: cookie banner holds focus; Tab to 'Close Cookie Notice' and press Enter
    def key_cookie(self, pg):
        if not pg.locator('#ilaCookieCloseButton').is_visible():
            return
        for i in range(8):
            pg.keyboard.press("Tab"); pg.wait_for_timeout(80)
            if pg.evaluate("()=>document.activeElement&&document.activeElement.id")=="ilaCookieCloseButton":
                pg.keyboard.press("Enter"); pg.wait_for_timeout(400)
                vis = pg.locator('#ilaCookieCloseButton').is_visible()
                self.log(f"  keyboard: Tab x{i+1} to 'Close Cookie Notice' + Enter -> banner visible={vis}; focus now {self.focus(pg)}")
                return
        self.log("  keyboard: could not reach cookie close button")

    def tab_walk(self, pg, n=250, back=False):
        """press Tab (or Shift+Tab) n times, return list of focus descriptors (stops on wrap)."""
        seq = []
        for i in range(n):
            pg.keyboard.press("Shift+Tab" if back else "Tab"); pg.wait_for_timeout(30)
            seq.append(self.focus(pg))
        return seq

    def tab_to(self, pg, pred_js, n=250, label=""):
        """Tab until pred_js(activeElement) true. Returns count or None. Logs main-area stops."""
        stops = []
        for i in range(n):
            pg.keyboard.press("Tab"); pg.wait_for_timeout(30)
            if pg.evaluate("(a)=>{" + pred_js + "}", None):
                self.log(f"    Tab x{i+1} reached {self.focus(pg)} {label}")
                return i + 1
        self.log(f"    Tab x{n}: target {label} never received focus")
        return None

    def finish(self):
        self.b.close(); self.p.stop()

def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
