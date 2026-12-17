"""Shared helpers for the live3 reference audit (copied into each site folder).

Safety: every context aborts POST/PUT/PATCH/DELETE requests, WebSocket
connections, and top-level navigations that leave the site scope. Everything
aborted is recorded in LOG and printed.
"""
import re
import sys
import time
from playwright.sync_api import sync_playwright

LOG = []


def out(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)


def make_context(browser, scope_prefixes):
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="en-GB",
                              accept_downloads=False)

    def on_route(route):
        req = route.request
        if req.method in ("POST", "PUT", "PATCH", "DELETE"):
            LOG.append(f"attempted and aborted {req.method} {req.url[:120]}")
            return route.abort()
        if req.resource_type == "document" and req.is_navigation_request():
            fr = req.frame
            try:
                is_main = fr.parent_frame is None
            except Exception:
                is_main = True
            if is_main and not any(req.url.startswith(p) for p in scope_prefixes):
                LOG.append(f"attempted and aborted out-of-scope navigation {req.url[:160]}")
                out(f"   [SAFETY] aborted out-of-scope navigation -> {req.url[:160]}")
                return route.abort()
        return route.continue_()

    ctx.route("**/*", on_route)

    def on_ws(ws):
        LOG.append(f"attempted and aborted WebSocket {ws.url[:120]}")
        ws.close()

    try:
        ctx.route_web_socket(re.compile(".*"), on_ws)
    except Exception as e:
        out("route_web_socket unavailable", e)
    return ctx


ACTIVE_JS = r"""() => {
  const e = document.activeElement;
  if (!e) return 'null';
  if (e === document.body) return 'BODY';
  const t = (e.innerText || e.value || e.getAttribute('aria-label') || e.getAttribute('title') || '').replace(/\s+/g,' ').trim().slice(0,60);
  const attrs = [];
  for (const a of ['id','role','type','aria-expanded','aria-haspopup','aria-controls','aria-selected','name']) {
    const v = e.getAttribute(a); if (v !== null && v !== '') attrs.push(a+'='+v.slice(0,40));
  }
  const href = e.getAttribute('href');
  if (href) attrs.push('href='+href.slice(0,80));
  const r = e.getBoundingClientRect();
  const vis = r.width>0 && r.height>0;
  return `<${e.tagName.toLowerCase()} ${attrs.join(' ')}> "${t}"${vis?'':' [ZERO-SIZE]'}`;
}"""


def active(page):
    try:
        return page.evaluate(ACTIVE_JS)
    except Exception as e:
        return f"<eval failed: {e}>"


def key(page, k, n=1, show=True, wait=0.15):
    res = None
    for i in range(n):
        page.keyboard.press(k)
        time.sleep(wait)
        res = active(page)
        if show:
            out(f"   {k}: {res}")
    return res


def tab_until(page, pred, max_tabs=120, key_name="Tab", show=True):
    """Press Tab until pred(active_desc) is true. Returns count or None."""
    for i in range(1, max_tabs + 1):
        page.keyboard.press(key_name)
        time.sleep(0.08)
        d = active(page)
        if show:
            out(f"   {key_name} #{i}: {d}")
        if pred(d):
            return i
    return None


def mouse_click(page, locator, label=""):
    locator.scroll_into_view_if_needed(timeout=5000)
    box = locator.bounding_box()
    if not box:
        out(f"   MOUSE: no bounding box for {label}")
        return False
    x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    page.mouse.move(x, y)
    time.sleep(0.2)
    page.mouse.click(x, y)
    out(f"   MOUSE click {label} at ({x:.0f},{y:.0f})")
    return True


def visible_text(page, sel):
    try:
        return page.evaluate("""(s)=>{const e=document.querySelector(s); if(!e) return 'NONE';
          const r=e.getBoundingClientRect(); const cs=getComputedStyle(e);
          return `display=${cs.display} vis=${cs.visibility} h=${Math.round(r.height)} w=${Math.round(r.width)}`}""", sel)
    except Exception as e:
        return str(e)


def safe_goto(page, url):
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=45000)
    except Exception as e:
        out("   goto error", e)
    try:
        page.wait_for_load_state("load", timeout=15000)
    except Exception:
        pass
    time.sleep(1.5)
    out(f"   loaded: {page.url} title={page.title()!r}")


def dump_log():
    out("\n=== SAFETY LOG (attempted and aborted) ===")
    seen = {}
    for l in LOG:
        seen[l] = seen.get(l, 0) + 1
    for l, c in seen.items():
        out(f"  {c}x {l}")
    if not LOG:
        out("  (none)")


def settle(page, old_url, timeout=45):
    """Wait until the URL differs from old_url (or timeout), then for load."""
    t0 = time.time()
    while time.time() - t0 < timeout and page.url == old_url:
        page.wait_for_timeout(250)  # pumps Playwright events so page.url updates
    for _ in range(3):
        try:
            page.wait_for_load_state("load", timeout=20000)
            break
        except Exception:
            time.sleep(1)
    time.sleep(1.2)


def title(page):
    for _ in range(5):
        try:
            return page.title()
        except Exception:
            time.sleep(1)
    return "?"


def ev(page, js, arg=None):
    for _ in range(5):
        try:
            return page.evaluate(js, arg) if arg is not None else page.evaluate(js)
        except Exception as e:
            err = e
            time.sleep(1)
    return f"<eval failed: {err}>"
