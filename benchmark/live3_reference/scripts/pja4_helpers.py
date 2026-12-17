"""Helpers for the live3 reference audit of pja-drag-drop, pja-hamburger-menu,
pja-obstacle-course and pja-keyboard-focus-only.

Safety: every context aborts POST/PUT/PATCH/DELETE, WebSocket connections and
any top-level navigation whose host+path differs from the page under audit
(same-document hash changes are allowed). Every aborted attempt is logged.
"""
from urllib.parse import urlparse

PY_BLOCK = {"POST", "PUT", "PATCH", "DELETE"}

# Records every click event (trusted or not) with its target, so that
# activations of href="#" links (which change nothing visible) can be observed.
CLICK_LOGGER = """
window.__clicks = [];
document.addEventListener('click', function(e){
  var t = e.target, a = t.closest ? (t.closest('a,button,input,select,label') || t) : t;
  var s = a.tagName.toLowerCase() + (a.id ? '#'+a.id : '');
  var txt = (a.getAttribute && (a.getAttribute('aria-label') || '')) || '';
  txt = (txt || a.innerText || a.value || '').trim().replace(/\\s+/g,' ').slice(0,40);
  window.__clicks.push(s + ' "' + txt + '" trusted=' + e.isTrusted + ' detail=' + e.detail);
}, true);
"""


def make_context(browser, scope_url, log):
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    scope = urlparse(scope_url)

    def route(r):
        req = r.request
        if req.method in PY_BLOCK:
            log.append(f"ABORTED {req.method} {req.url[:120]} (attempted and aborted)")
            return r.abort()
        if req.is_navigation_request() and req.frame.parent_frame is None:
            u = urlparse(req.url)
            if (u.netloc.lower(), u.path) != (scope.netloc.lower(), scope.path):
                log.append(f"ABORTED top-level navigation to {req.url} (out of scope)")
                return r.abort()
        return r.continue_()

    ctx.route("**/*", route)
    try:
        def ws_handler(ws):
            log.append(f"ABORTED WebSocket {ws.url} (attempted and aborted)")
            ws.close()
        ctx.route_web_socket("**/*", ws_handler)
    except Exception as e:
        log.append(f"note: route_web_socket unavailable: {e}")
    ctx.add_init_script(CLICK_LOGGER)
    return ctx


ACTIVE_JS = """() => {
  function desc(a){
    if (!a) return 'null';
    let s = a.tagName.toLowerCase();
    if (a.id) s += '#' + a.id;
    const role = a.getAttribute('role'); if (role) s += '[role=' + role + ']';
    const ti = a.getAttribute('tabindex'); if (ti !== null) s += '[tabindex=' + ti + ']';
    if (a.type && a.tagName !== 'BUTTON') s += '[type=' + a.type + ']';
    const t = (a.getAttribute('aria-label') || a.innerText || a.value || a.getAttribute('href') || '').trim().replace(/\\s+/g,' ').slice(0,45);
    if (t) s += ' "' + t + '"';
    return s;
  }
  let a = document.activeElement, s = desc(a);
  try {
    while (a && a.tagName === 'IFRAME' && a.contentDocument) {
      a = a.contentDocument.activeElement; s += ' >> ' + desc(a);
    }
  } catch(e) { s += ' >> (cross-origin)'; }
  return s;
}"""


def active(page):
    return page.evaluate(ACTIVE_JS)


def press(page, key, out, label=None, wait=120):
    page.keyboard.press(key)
    page.wait_for_timeout(wait)
    a = active(page)
    out.append(f"  key {label or key:<12} -> {a}")
    return a


def tab_cycle(page, out, max_tabs=80):
    """Press Tab from the current state until focus returns to body or repeats."""
    seq = []
    for i in range(max_tabs):
        page.keyboard.press("Tab")
        page.wait_for_timeout(60)
        a = active(page)
        seq.append(a)
        out.append(f"  Tab {i+1:>2} -> {a}")
        if a.startswith("body") or (len(seq) > 1 and a == seq[0]):
            break
    return seq


def tab_to(page, predicate_js, out, max_tabs=80, key="Tab"):
    """Press Tab until predicate_js (evaluated on document.activeElement chain) is true.
    Returns number of presses, or None."""
    for i in range(1, max_tabs + 1):
        page.keyboard.press(key)
        page.wait_for_timeout(60)
        a = active(page)
        out.append(f"  {key} {i:>2} -> {a}")
        if page.evaluate(predicate_js):
            return i
    return None


def mouse_click_center(page, selector, out, frame=None):
    loc = (frame or page).locator(selector).first
    loc.scroll_into_view_if_needed()
    box = loc.bounding_box()
    if not box:
        out.append(f"  mouse: {selector} has no bounding box (not rendered)")
        return False
    x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    page.mouse.click(x, y)
    out.append(f"  mouse.click({x:.0f},{y:.0f}) on {selector}")
    return True


def clicks(page):
    return page.evaluate("() => window.__clicks.slice()")
