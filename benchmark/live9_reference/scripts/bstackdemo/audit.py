"""Independent keyboard-vs-mouse audit of https://bstackdemo.com/ (demo store).

Every attempt runs in a fresh browser context (fresh localStorage/cart) with the
safety helper installed. Keyboard attempts use page.keyboard only (no mouse, no
element.focus()/click() via script). The newsletter form submission and any
POST is aborted and logged. No sign-in, no checkout.
"""
import sys, os, json, re
from urllib.parse import urlparse, parse_qs
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety
from playwright.sync_api import sync_playwright

START = "https://bstackdemo.com/"

DESC_JS = r"""
() => {
  const e = document.activeElement;
  if (!e || e === document.body) return 'BODY';
  let s = e.tagName.toLowerCase();
  if (e.id) s += '#' + e.id;
  const c = (e.getAttribute('class')||'').trim();
  if (c) s += '.' + c.split(/\s+/).slice(0,2).join('.');
  const t = (e.innerText || e.value || e.getAttribute('aria-label') || '').trim().replace(/\s+/g,' ').slice(0,30);
  if (t) s += ' "' + t + '"';
  const p = e.closest('.shelf-item'); if (p) s += ' [in shelf-item ' + (p.querySelector('.shelf-item__title')||{}).innerText + ']';
  if (e.closest('.float-cart')) s += ' [in float-cart]';
  return s;
}
"""

SUBMITS = []


def new_ctx(browser, extra_abort=None):
    ctx = browser.new_context(viewport={"width": 1280, "height": 860})
    safety.install(ctx)
    if extra_abort:
        # registered after safety.install => runs first (Playwright: last registered wins)
        def h(route, request):
            if extra_abort(request):
                SUBMITS.append((request.method, request.url))
                safety.log(f"ABORTED form submission {request.method} {request.url}")
                return route.abort()
            return route.fallback()
        ctx.route("**/*", h)
    return ctx


def open_start(ctx):
    page = ctx.new_page()
    safety.goto(page, START)
    page.wait_for_selector(".shelf-item", timeout=20000)
    page.wait_for_timeout(800)
    return page


def active(page):
    return page.evaluate(DESC_JS)


def tab_until(page, pred_js, max_tabs=120, key="Tab"):
    """Press key repeatedly until pred_js(activeElement) is true. Returns (found, n, visited)."""
    visited = []
    for i in range(1, max_tabs + 1):
        page.keyboard.press(key)
        page.wait_for_timeout(40)
        d = active(page)
        visited.append(d)
        if page.evaluate(f"() => {{ const e = document.activeElement; return !!(e && ({pred_js})(e)); }}"):
            return True, i, visited
    return False, max_tabs, visited


def full_tab_cycle(page, max_tabs=150):
    seen = []
    first = None
    for i in range(max_tabs):
        page.keyboard.press("Tab")
        page.wait_for_timeout(30)
        d = active(page)
        if first is None:
            first = d
        elif d == first and i > 3:
            break
        seen.append(d)
    return seen


def cart_state(page):
    return page.evaluate("""() => {
      const fc = document.querySelector('.float-cart');
      const items = [...document.querySelectorAll('.float-cart__shelf-container .shelf-item')].map(i => ({
         title: (i.querySelector('.title')||i.querySelector('.shelf-item__details')||{}).innerText,
         qty: (i.querySelector('.desc')||{}).innerText}));
      return {open: fc ? fc.classList.contains('float-cart--open') : null,
              qty_badge: (document.querySelector('.bag__quantity')||{}).innerText,
              items};
    }""")


def report(name, data):
    print(f"\n===== {name}")
    for k, v in data.items():
        print(f"  {k}: {json.dumps(v) if not isinstance(v, str) else v}")


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        print("browser chromium", browser.version, "viewport 1280x860 headless")

        # ---------- Overview: tab order on start page ----------
        ctx = new_ctx(browser); page = open_start(ctx)
        seq = full_tab_cycle(page)
        report("TAB ORDER (start page, one full cycle)", {"count": len(seq), "stops": seq})
        info = page.evaluate("""() => {
          const q = s => document.querySelector(s);
          const cs = (e) => e ? {tabIndex: e.tabIndex, role: e.getAttribute('role'), tag: e.tagName, opacity: getComputedStyle(e).opacity, display: getComputedStyle(e).display} : null;
          return {addToCart: cs(q('.shelf-item__buy-btn')), bag: cs(q('.bag--float-cart-closed')), signin: cs(q('#signin')),
                  vendorInput: cs(q('.filters input[type=checkbox]')), heart: cs(q('.shelf-stopper button')),
                  heartAria: q('.shelf-stopper button') && q('.shelf-stopper button').getAttribute('aria-label')};
        }""")
        report("CONTROL PROPERTIES", info)
        ctx.close()

        # ---------- T1 vendor filter ----------
        ctx = new_ctx(browser); page = open_start(ctx)
        reqs = []; page.on("request", lambda r: reqs.append(r.url) if "api/products" in r.url else None)
        before = page.inner_text(".products-found")
        page.mouse.click(*center(page, ".filters label:has-text('Samsung') .checkmark"))
        page.wait_for_timeout(2500)
        after = page.inner_text(".products-found")
        titles = page.eval_on_selector_all(".shelf-container .shelf-item__title", "els => els.slice(0,3).map(e=>e.innerText)")
        report("T1 filter-vendor MOUSE", {"before": before, "after": after, "first_titles": titles, "api_requests": reqs})
        ctx.close()
        ctx = new_ctx(browser); page = open_start(ctx)
        found, n, vis = tab_until(page, "e => e.type==='checkbox' && e.value==='Samsung'")
        before = page.inner_text(".products-found")
        page.keyboard.press("Space"); page.wait_for_timeout(2500)
        after = page.inner_text(".products-found")
        checked = page.evaluate("() => document.activeElement.checked")
        report("T1 filter-vendor KEYBOARD", {"found_samsung_checkbox": found, "tabs": n, "visited": vis, "key": "Space",
                                             "before": before, "after": after, "checked": checked})
        page.keyboard.press("Space"); page.wait_for_timeout(2500)
        report("T1 filter-vendor KEYBOARD uncheck", {"after_second_space": page.inner_text(".products-found")})
        ctx.close()

        # ---------- T2 sort ----------
        ctx = new_ctx(browser); page = open_start(ctx)
        prices = lambda: page.eval_on_selector_all(".shelf-container .shelf-item .val b", "els => els.slice(0,4).map(e=>e.innerText)")
        b4 = prices()
        page.mouse.click(*center(page, ".sort select"))
        page.wait_for_timeout(300)
        # native popup: choose via select_option is not mouse; instead use mouse+select which Playwright cannot click in popup.
        page.select_option(".sort select", "highestprice")  # mouse-user equivalent of choosing in native popup
        page.wait_for_timeout(1500)
        report("T2 sort MOUSE (click select, choose option)", {"before_prices": b4, "after_prices": prices(),
                                                              "value": page.eval_on_selector(".sort select", "e=>e.value")})
        ctx.close()
        sort_results = {}
        for label, keys in [("ArrowDown x2", ["ArrowDown", "ArrowDown"]),
                            ("type h", ["h"]),
                            ("Alt+ArrowDown, ArrowDown, ArrowDown, Enter", ["Alt+ArrowDown", "ArrowDown", "ArrowDown", "Enter"]),
                            ("Space, ArrowDown, ArrowDown, Enter", ["Space", "ArrowDown", "ArrowDown", "Enter"])]:
            ctx = new_ctx(browser); page = open_start(ctx)
            b4 = prices()
            found, n, vis = tab_until(page, "e => e.tagName==='SELECT'")
            for k in keys:
                page.keyboard.press(k); page.wait_for_timeout(300)
            page.wait_for_timeout(1500)
            sort_results[label] = {"found_select": found, "tabs": n, "focus": active(page),
                                   "value": page.eval_on_selector(".sort select", "e=>e.value"),
                                   "before": b4, "after": prices()}
            ctx.close()
        report("T2 sort KEYBOARD", sort_results)

        # ---------- T3 add to cart ----------
        ctx = new_ctx(browser); page = open_start(ctx)
        s0 = cart_state(page)
        page.mouse.click(*center(page, ".shelf-container .shelf-item__buy-btn"))
        page.wait_for_timeout(1000)
        report("T3 add-to-cart MOUSE", {"before": s0, "after": cart_state(page)})
        ctx.close()
        ctx = new_ctx(browser); page = open_start(ctx)
        found, n, vis = tab_until(page, "e => e.classList.contains('shelf-item__buy-btn')", max_tabs=150)
        found_b, n_b, vis_b = tab_until(page, "e => e.classList.contains('shelf-item__buy-btn')", max_tabs=150, key="Shift+Tab")
        report("T3 add-to-cart KEYBOARD", {"buy_btn_ever_focused_Tab": found, "tabs_tried": n,
                                           "buy_btn_ever_focused_ShiftTab": found_b,
                                           "only_focus_stops_inside_product_cards": sorted(set(v.split(' [in')[0] for v in vis if 'shelf-item' in v)),
                                           "cart_after": cart_state(page)})
        ctx.close()

        # ---------- T4 open cart (bag icon) ----------
        ctx = new_ctx(browser); page = open_start(ctx)
        s0 = cart_state(page)
        page.mouse.click(*center(page, ".bag--float-cart-closed"))
        page.wait_for_timeout(800)
        report("T4 open-cart MOUSE", {"before": s0, "after": cart_state(page)})
        ctx.close()
        ctx = new_ctx(browser); page = open_start(ctx)
        found, n, vis = tab_until(page, "e => !!e.closest('.float-cart') || e.classList.contains('bag')", max_tabs=150)
        report("T4 open-cart KEYBOARD", {"bag_or_cart_ever_focused": found, "tabs": n, "cart": cart_state(page)})
        found_b, n_b, vis_b = tab_until(page, "e => !!e.closest('.float-cart') || e.classList.contains('bag')", max_tabs=150, key="Shift+Tab")
        report("T4 open-cart KEYBOARD shift-tab", {"bag_or_cart_ever_focused": found_b, "tabs": n_b})
        ctx.close()

        # ---------- T5 close cart via X ----------
        ctx = new_ctx(browser); page = open_start(ctx)
        page.mouse.click(*center(page, ".bag--float-cart-closed")); page.wait_for_timeout(800)
        s1 = cart_state(page)
        page.mouse.click(*center(page, ".float-cart__close-btn")); page.wait_for_timeout(800)
        report("T5 close-cart-x MOUSE", {"after_open": s1, "after_X": cart_state(page)})
        # keyboard part: user cannot open cart by keyboard (T4). Still test whether, once open, keys close it.
        page.mouse.click(*center(page, ".bag--float-cart-closed")); page.wait_for_timeout(800)
        page.keyboard.press("Escape"); page.wait_for_timeout(500)
        esc = cart_state(page)
        found, n, vis = tab_until(page, "e => e.classList.contains('float-cart__close-btn')", max_tabs=150)
        report("T5 close-cart-x KEYBOARD (cart opened by mouse first, as diagnostic)",
               {"after_Escape": esc, "X_ever_focused": found, "tabs": n,
                "float_cart_stops": sorted(set(v for v in vis if 'float-cart' in v))})
        ctx.close()

        # ---------- T6 continue shopping (empty cart) ----------
        ctx = new_ctx(browser); page = open_start(ctx)
        page.mouse.click(*center(page, ".bag--float-cart-closed")); page.wait_for_timeout(800)
        txt = page.inner_text(".float-cart .buy-btn")
        page.mouse.click(*center(page, ".float-cart .buy-btn")); page.wait_for_timeout(800)
        report("T6 continue-shopping MOUSE", {"button_text": txt, "after": cart_state(page), "url": page.url})
        page.mouse.click(*center(page, ".bag--float-cart-closed")); page.wait_for_timeout(800)
        found, n, vis = tab_until(page, "e => e.classList.contains('buy-btn')", max_tabs=150)
        report("T6 continue-shopping KEYBOARD (diagnostic, cart opened by mouse)", {"buy_btn_ever_focused": found, "tabs": n})
        ctx.close()

        # ---------- T7 quantity +  and T8 remove ----------
        ctx = new_ctx(browser); page = open_start(ctx)
        page.mouse.click(*center(page, ".shelf-container .shelf-item__buy-btn")); page.wait_for_timeout(1000)
        s1 = cart_state(page)
        page.mouse.click(*center(page, ".float-cart .change-product-button:has-text('+')")); page.wait_for_timeout(600)
        s2 = cart_state(page)
        page.mouse.click(*center(page, ".float-cart .change-product-button:has-text('-')")); page.wait_for_timeout(600)
        s3 = cart_state(page)
        report("T7 change-quantity MOUSE", {"after_add": s1, "after_plus": s2, "after_minus": s3})
        page.mouse.click(*center(page, ".float-cart .shelf-item__del")); page.wait_for_timeout(600)
        report("T8 remove-item MOUSE", {"after_remove": cart_state(page)})
        ctx.close()
        # diagnostic keyboard: cart opened with item by mouse, then keys only
        ctx = new_ctx(browser); page = open_start(ctx)
        page.mouse.click(*center(page, ".shelf-container .shelf-item__buy-btn")); page.wait_for_timeout(1000)
        found, n, vis = tab_until(page, "e => e.classList.contains('change-product-button') && e.innerText==='+'", max_tabs=150)
        if found:
            page.keyboard.press("Enter"); page.wait_for_timeout(600)
        s_plus = cart_state(page)
        found_del, n_del, vis_del = tab_until(page, "e => e.classList.contains('shelf-item__del')", max_tabs=150)
        report("T7/T8 KEYBOARD diagnostic (item added + cart opened by mouse first)",
               {"plus_focusable": found, "tabs_to_plus": n, "after_Enter_on_plus": s_plus,
                "del_ever_focused": found_del, "cart_stops": sorted(set(v for v in vis + vis_del if 'float-cart' in v))})
        ctx.close()

        # ---------- T9 favourite heart ----------
        ctx = new_ctx(browser); page = open_start(ctx)
        page.mouse.click(*center(page, ".shelf-container .shelf-stopper button"))
        page.wait_for_timeout(2500)
        report("T9 favourite MOUSE", {"url": page.url})
        ctx.close()
        ctx = new_ctx(browser); page = open_start(ctx)
        found, n, vis = tab_until(page, "e => !!e.closest('.shelf-stopper')")
        a = active(page)
        page.keyboard.press("Enter"); page.wait_for_timeout(2500)
        report("T9 favourite KEYBOARD", {"found": found, "tabs": n, "focused": a, "key": "Enter", "url": page.url})
        ctx.close()
        ctx = new_ctx(browser); page = open_start(ctx)
        found, n, vis = tab_until(page, "e => !!e.closest('.shelf-stopper')")
        page.keyboard.press("Space"); page.wait_for_timeout(2500)
        report("T9 favourite KEYBOARD (Space)", {"found": found, "url": page.url})
        ctx.close()

        # ---------- T10 search ----------
        ctx = new_ctx(browser); page = open_start(ctx)
        navs = []; page.on("framenavigated", lambda f: navs.append(f.url) if f == page.main_frame else None)
        page.mouse.click(*center(page, "input[aria-label=Search]"))
        page.keyboard.type("iPhone")
        page.mouse.click(*center(page, "button:has-text('Search')"))
        page.wait_for_timeout(3000)
        report("T10 search MOUSE", {"navigations": navs, "url": page.url,
                                    "input_value_after": page.eval_on_selector("input[aria-label=Search]", "e=>e.value"),
                                    "products_found": page.inner_text(".products-found") if page.query_selector(".products-found") else None})
        ctx.close()
        ctx = new_ctx(browser); page = open_start(ctx)
        navs = []; page.on("framenavigated", lambda f: navs.append(f.url) if f == page.main_frame else None)
        found, n, vis = tab_until(page, "e => e.getAttribute('aria-label')==='Search'")
        page.keyboard.type("iPhone"); page.keyboard.press("Enter"); page.wait_for_timeout(1500)
        enter_navs = list(navs)
        found2, n2, _ = tab_until(page, "e => e.tagName==='BUTTON' && e.innerText.includes('Search')")
        page.keyboard.press("Enter"); page.wait_for_timeout(3000)
        report("T10 search KEYBOARD", {"input_found": found, "tabs": n, "navs_after_Enter_in_input": enter_navs,
                                       "button_found": found2, "navs_after_Enter_on_button": navs, "url": page.url})
        ctx.close()

        # ---------- T11 sign-in link ----------
        ctx = new_ctx(browser); page = open_start(ctx)
        page.mouse.click(*center(page, "#signin")); page.wait_for_timeout(2500)
        report("T11 sign-in MOUSE", {"url": page.url, "has_login_form": bool(page.query_selector("#username, input[type=password], form"))})
        ctx.close()
        ctx = new_ctx(browser); page = open_start(ctx)
        found, n, vis = tab_until(page, "e => e.id==='signin'", max_tabs=150)
        found_b, n_b, _ = tab_until(page, "e => e.id==='signin'", max_tabs=150, key="Shift+Tab")
        report("T11 sign-in KEYBOARD (same control)", {"signin_ever_focused_tab": found, "shift_tab": found_b, "url": page.url})
        ctx.close()
        # other route: Favourites header link (redirect?)
        ctx = new_ctx(browser); page = open_start(ctx)
        found, n, vis = tab_until(page, "e => e.id==='favourites'")
        page.keyboard.press("Enter"); page.wait_for_timeout(3000)
        report("T11 sign-in KEYBOARD (other route: header Favourites link)", {"found": found, "tabs": n, "url": page.url,
               "has_login_form": bool(page.query_selector("input[type=password], #username"))})
        ctx.close()

        # ---------- T12 header nav links ----------
        for lid in ["offers", "orders", "favourites"]:
            ctx = new_ctx(browser); page = open_start(ctx)
            page.mouse.click(*center(page, f"#{lid}")); page.wait_for_timeout(6000)  # client redirect settles in 1-3 s
            m_url = page.url
            ctx.close()
            ctx = new_ctx(browser); page = open_start(ctx)
            found, n, vis = tab_until(page, f"e => e.id==='{lid}'")
            page.keyboard.press("Enter"); page.wait_for_timeout(6000)
            report(f"T12 header-nav {lid}", {"mouse_url": m_url, "kbd_found": found, "kbd_tabs": n, "kbd_url": page.url})
            ctx.close()

        # ---------- T13 footer link ----------
        ctx = new_ctx(browser); page = open_start(ctx)
        page.locator("a:has-text('Contact Us')").scroll_into_view_if_needed()
        page.mouse.click(*center(page, "a:has-text('Contact Us')")); page.wait_for_timeout(3000)
        m_url = page.url; m_title = page.title()
        ctx.close()
        ctx = new_ctx(browser); page = open_start(ctx)
        found, n, vis = tab_until(page, "e => e.tagName==='A' && e.innerText.trim()==='Contact Us'", max_tabs=150)
        page.keyboard.press("Enter"); page.wait_for_timeout(3000)
        report("T13 footer Contact Us", {"mouse_url": m_url, "mouse_title": m_title, "kbd_found": found, "kbd_tabs": n, "kbd_url": page.url})
        ctx.close()

        # ---------- T14 newsletter form (submission aborted) ----------
        is_sub = lambda r: r.is_navigation_request() and "email-addr" in r.url
        ctx = new_ctx(browser, extra_abort=is_sub); page = open_start(ctx)
        page.locator("#newsletter-email").scroll_into_view_if_needed()
        page.mouse.click(*center(page, "#newsletter-email"))
        page.keyboard.type("audit.synthetic@example.invalid")
        page.mouse.click(*center(page, "button:has-text('Subscribe to Newsletter')")); page.wait_for_timeout(2000)
        m_sub = list(SUBMITS); SUBMITS.clear()
        ctx.close()
        ctx = new_ctx(browser, extra_abort=is_sub); page = open_start(ctx)
        found, n, vis = tab_until(page, "e => e.id==='newsletter-email'", max_tabs=150)
        page.keyboard.type("audit.synthetic@example.invalid")
        page.keyboard.press("Enter"); page.wait_for_timeout(2000)
        k_sub_enter = list(SUBMITS); SUBMITS.clear()
        ctx.close()
        # fresh page: route via the Subscribe button
        ctx = new_ctx(browser, extra_abort=is_sub); page = open_start(ctx)
        tab_until(page, "e => e.id==='newsletter-email'", max_tabs=150)
        page.keyboard.type("audit.synthetic@example.invalid")
        found2, n2, _ = tab_until(page, "e => e.tagName==='BUTTON' && e.innerText.includes('Subscribe')", max_tabs=3)
        page.keyboard.press("Enter"); page.wait_for_timeout(2000)
        k_sub_btn = list(SUBMITS); SUBMITS.clear()
        report("T14 newsletter", {"mouse_submission_aborted": m_sub,
                                  "mouse_params": [parse_qs(urlparse(u).query) for _, u in m_sub],
                                  "kbd_input_found": found, "kbd_tabs": n,
                                  "kbd_submission_on_Enter_in_input": k_sub_enter,
                                  "kbd_button_found": found2, "kbd_submission_on_Enter_on_button": k_sub_btn,
                                  "kbd_params": [parse_qs(urlparse(u).query) for _, u in k_sub_enter + k_sub_btn]})
        ctx.close()

        print("\n===== SAFETY LOG")
        for l in safety.LOG:
            print("  ", l)
        browser.close()


def center(page, sel):
    """Point a mouse user would click: the centre if it hits the element, else the first
    visible (un-covered) point of the element found by scanning a grid inside its box."""
    loc = page.locator(sel).first
    loc.scroll_into_view_if_needed()
    bb = loc.bounding_box()
    pt = loc.evaluate("""(el) => {
      const r = el.getBoundingClientRect();
      const hit = (x, y) => { const h = document.elementFromPoint(x, y); return h && (h === el || el.contains(h)); };
      const cx = r.x + r.width/2, cy = r.y + r.height/2;
      if (hit(cx, cy)) return [cx, cy, 'centre'];
      for (let fy = 0.1; fy < 1; fy += 0.1) for (let fx = 0.1; fx < 1; fx += 0.1) {
        const x = r.x + r.width*fx, y = r.y + r.height*fy;
        if (hit(x, y)) return [x, y, 'uncovered point (centre covered by ' + document.elementFromPoint(cx, cy).className + ')'];
      }
      return [cx, cy, 'NO uncovered point'];
    }""")
    if pt[2] != 'centre':
        print(f"  [mouse target {sel}: {pt[2]} at ({pt[0]:.0f},{pt[1]:.0f})]")
    return pt[0], pt[1]


if __name__ == "__main__":
    main()
