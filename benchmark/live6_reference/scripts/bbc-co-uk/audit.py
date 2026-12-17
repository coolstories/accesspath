"""Independent keyboard/mouse audit of https://www.bbc.co.uk/ (prefix /).

Run: backend/.venv/bin/python audit.py > audit_output.txt
Safety: see safety_bbc.py (POST/PUT/PATCH/DELETE aborted, WebSockets close the page,
out-of-scope top-level navigations aborted, geo lookup GET /userinfo aborted so the
client-side international redirect to www.bbc.com does not fire).
Keyboard tests use only page.keyboard.press / type. No element.focus()/click() via script
in keyboard runs; page.evaluate is used only to READ state.
"""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety_bbc as S
from playwright.sync_api import sync_playwright

START = "https://www.bbc.co.uk/"

DESC = """() => { let e=document.activeElement; if(!e) return 'null'; let host='';
  while (e && e.shadowRoot && e.shadowRoot.activeElement) { host += e.tagName+'>>'; e = e.shadowRoot.activeElement; }
  const r=e.getBoundingClientRect();
  const vis = e.getClientRects().length>0 && getComputedStyle(e).visibility!=='hidden';
  let t=(e.getAttribute('aria-label')||e.innerText||e.value||'').replace(/\\s+/g,' ').trim().slice(0,70);
  return `${host}${e.tagName}${e.getAttribute('role')?'[role='+e.getAttribute('role')+']':''}${e.getAttribute('data-testid')?'[testid='+e.getAttribute('data-testid')+']':''} "${t}" href=${(e.getAttribute('href')||'').slice(0,60)} vis=${vis} rect=${Math.round(r.x)},${Math.round(r.y)},${Math.round(r.width)}x${Math.round(r.height)}`; }"""


def log(*a):
    print(*a, flush=True)


def fresh(b, label):
    ctx, page = S.new_page(b, label)
    page.goto(START, wait_until="domcontentloaded")
    page.wait_for_timeout(4500)
    return ctx, page


def active(page):
    try:
        return page.evaluate(DESC)
    except Exception as e:
        return f"<eval error {e}>"


def tab_until(page, pred_js, maxn=500, shift=False, show=False):
    seq = []
    for i in range(1, maxn + 1):
        page.keyboard.press("Shift+Tab" if shift else "Tab")
        page.wait_for_timeout(40)
        d = active(page)
        if show:
            seq.append(d)
        if page.evaluate(pred_js):
            return i, d, seq
    return None, active(page), seq


def mouse_click_box(page, loc):
    loc.scroll_into_view_if_needed()
    page.wait_for_timeout(400)
    bb = loc.bounding_box()
    page.mouse.move(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
    page.mouse.click(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)


MORE_STATE = """() => { const a=[...document.querySelectorAll('[aria-controls=global-navigation-menu]')];
 const m=document.getElementById('global-navigation-more-menu'); const r=m.getBoundingClientRect();
 const vis=[...m.querySelectorAll('a')].filter(x=>x.getClientRects().length && getComputedStyle(x).visibility!=='hidden').map(x=>x.innerText);
 return {expanded:a.map(x=>x.getAttribute('aria-expanded')), menu_h:Math.round(r.height), visible_links:vis}; }"""

IS_MORE = "() => document.activeElement && document.activeElement.getAttribute('aria-controls')==='global-navigation-menu'"
IS_TV_IN_DRAWER = "() => { const e=document.activeElement; return !!(e && e.closest('#global-navigation-more-menu') && e.innerText.trim()==='TV'); }"
IS_SEARCH = "() => { const e=document.activeElement; return !!(e && e.closest('[role=search]')); }"
IS_NEXT = "() => document.activeElement && document.activeElement.getAttribute('data-testid')==='carousel-next-button'"
IS_PREV = "() => document.activeElement && document.activeElement.getAttribute('data-testid')==='carousel-previous-button'"
IS_VIDEO1 = "() => { const e=document.activeElement; return !!(e && e.tagName==='BUTTON' && /play video/.test(e.innerText||'') && e.closest('ul') ); }"
IS_WATCHLIST = "() => document.activeElement && document.activeElement.getAttribute('data-testid')==='uas-button'"
CAROUSEL_STATE = """() => { const n=document.querySelector('[data-testid=carousel-next-button]'), p=document.querySelector('[data-testid=carousel-previous-button]');
 const first=[...document.querySelectorAll('button')].find(b=>/play video/.test(b.innerText||''));
 return {next:n.innerText.trim(), prev:p.innerText.trim(), prev_disabled:p.disabled, first_card_x:Math.round(first.getBoundingClientRect().x)}; }"""
MODAL_STATE = """() => { const c=document.querySelector('[data-testid=close-modal]');
 const nx=[...document.querySelectorAll('button')].find(b=>/^Play next item/.test(b.getAttribute('aria-label')||b.innerText||''));
 const pv=[...document.querySelectorAll('button')].find(b=>/^Play previous item/.test(b.getAttribute('aria-label')||b.innerText||''));
 return {modal_open: !!(c && c.getClientRects().length), root_inert: !!document.querySelector('#root[inert]'),
   next_label: nx ? (nx.getAttribute('aria-label')||nx.innerText).trim() : null,
   prev_label: pv ? (pv.getAttribute('aria-label')||pv.innerText).trim() : null}; }"""
SIGNIN_STATE = """() => { const d=document.querySelector('[role=dialog][aria-labelledby=modal-heading]');
 return {dialog_open: !!(d && d.getClientRects().length), heading: d ? (d.querySelector('#modal-heading')||{}).innerText : null}; }"""


def logs_for(label):
    return [l for l in S.LOG if l.startswith(f"[{label}]") and "geo lookup" not in l]


def run():
    with sync_playwright() as p:
        b = p.chromium.launch()
        log("chromium", b.version, "viewport 1280x860", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))

        # ---------- T1/T2/T3 More menu: MOUSE ----------
        log("\n=== MOUSE more-menu open / follow TV / close ===")
        ctx, page = fresh(b, "m-more")
        log("before", page.evaluate(MORE_STATE))
        mouse_click_box(page, page.locator("#more-menu-button ~ * a[role=button], a[role=button][aria-controls=global-navigation-menu]").locator("visible=true").first)
        page.wait_for_timeout(800)
        log("after click More", page.evaluate(MORE_STATE))
        mouse_click_box(page, page.locator("#global-navigation-more-menu button", has_text="Close menu"))
        page.wait_for_timeout(800)
        log("after click Close menu", page.evaluate(MORE_STATE))
        mouse_click_box(page, page.locator("a[role=button][aria-controls=global-navigation-menu]").locator("visible=true").first)
        page.wait_for_timeout(800)
        mouse_click_box(page, page.locator("#global-navigation-more-menu a", has_text="TV").locator("visible=true").first)
        page.wait_for_load_state("domcontentloaded"); page.wait_for_timeout(2500)
        log("after click TV: url", page.url, "title", page.title())
        log("safety log", logs_for("m-more"))
        ctx.close()

        # ---------- More menu: KEYBOARD ----------
        log("\n=== KEYBOARD more-menu open (Tab..Enter), follow TV, close (Escape / Close button) ===")
        ctx, page = fresh(b, "k-more")
        n, d, seq = tab_until(page, IS_MORE, 60, show=True)
        log(f"Tab x{n} -> {d}")
        for i, s in enumerate(seq, 1):
            log(f"   tab {i}: {s}")
        page.keyboard.press("Enter"); page.wait_for_timeout(800)
        log("Enter ->", page.evaluate(MORE_STATE), "| focus:", active(page))
        n2, d2, seq2 = tab_until(page, IS_TV_IN_DRAWER, 40, show=True)
        log(f"Tab x{n2} more -> {d2}")
        for i, s in enumerate(seq2, 1):
            log(f"   tab {i}: {s}")
        if n2:
            page.keyboard.press("Enter")
            page.wait_for_load_state("domcontentloaded"); page.wait_for_timeout(2500)
            log("Enter on TV: url", page.url, "title", page.title())
        log("safety log", logs_for("k-more"))
        ctx.close()

        ctx, page = fresh(b, "k-more-esc")
        n, d, _ = tab_until(page, IS_MORE, 60)
        page.keyboard.press("Space"); page.wait_for_timeout(800)
        log(f"Tab x{n}, Space -> {page.evaluate(MORE_STATE)} | focus: {active(page)} | scrollY={page.evaluate('()=>scrollY')}")
        n, d, _ = tab_until(page, IS_MORE, 3, shift=True)
        if not n:
            n, d, _ = tab_until(page, IS_MORE, 60)
        log(f"refocus More menu -> {d}")
        page.keyboard.press("Enter"); page.wait_for_timeout(800)
        log("Enter ->", page.evaluate(MORE_STATE), "| focus:", active(page))
        page.keyboard.press("Escape"); page.wait_for_timeout(800)
        log("Escape (menu open, focus on Culture) ->", page.evaluate(MORE_STATE), "| focus:", active(page))
        page.keyboard.press("Enter"); page.wait_for_timeout(800)
        log("Enter again (reopen) ->", page.evaluate(MORE_STATE), "| focus:", active(page))
        nc, dc, seqc = tab_until(page, "() => /Close menu/.test(document.activeElement && document.activeElement.innerText || '')", 40, show=True)
        log(f"Tab x{nc} -> {dc}")
        if nc:
            page.keyboard.press("Enter"); page.wait_for_timeout(800)
            log("Enter on Close menu ->", page.evaluate(MORE_STATE), "| focus:", active(page))
        log("safety log", logs_for("k-more-esc"))
        ctx.close()

        # ---------- T4 Search ----------
        log("\n=== MOUSE search ===")
        ctx, page = fresh(b, "m-search")
        log("search control:", page.locator("[role=search] a").evaluate("e=>e.outerHTML.replace(/<svg.*?<\\/svg>/g,'').slice(0,300)"))
        mouse_click_box(page, page.locator("[role=search] a"))
        page.wait_for_timeout(2500)
        log("url after click", page.url, "| safety log", logs_for("m-search"))
        ctx.close()
        log("=== KEYBOARD search ===")
        ctx, page = fresh(b, "k-search")
        n, d, _ = tab_until(page, IS_SEARCH, 60)
        log(f"Tab x{n} -> {d}")
        page.keyboard.press("Enter"); page.wait_for_timeout(2500)
        log("url after Enter", page.url, "| safety log", logs_for("k-search"))
        ctx.close()

        # ---------- T5/T6 Carousel ----------
        log("\n=== MOUSE carousel next / previous ===")
        ctx, page = fresh(b, "m-car")
        page.locator("[data-testid=carousel-next-button]").scroll_into_view_if_needed(); page.wait_for_timeout(800)
        log("before", page.evaluate(CAROUSEL_STATE))
        mouse_click_box(page, page.locator("[data-testid=carousel-next-button]")); page.wait_for_timeout(1200)
        log("after click Next", page.evaluate(CAROUSEL_STATE))
        mouse_click_box(page, page.locator("[data-testid=carousel-previous-button]")); page.wait_for_timeout(1200)
        log("after click Previous", page.evaluate(CAROUSEL_STATE))
        ctx.close()
        log("=== KEYBOARD carousel ===")
        ctx, page = fresh(b, "k-car")
        n, d, seq = tab_until(page, IS_NEXT, 600, show=True)
        log(f"Tab x{n} -> {d}")
        # show the stops around the carousel
        for i, s in enumerate(seq[-24:], max(1, (n or 0) - 23)):
            log(f"   tab {i}: {s}")
        log("before", page.evaluate(CAROUSEL_STATE))
        page.keyboard.press("Enter"); page.wait_for_timeout(1200)
        log("Enter on Next ->", page.evaluate(CAROUSEL_STATE), "| focus:", active(page))
        page.keyboard.press("Space"); page.wait_for_timeout(1200)
        log("Space on Next ->", page.evaluate(CAROUSEL_STATE), "| focus:", active(page))
        page.keyboard.press("Shift+Tab"); page.wait_for_timeout(200)
        log("Shift+Tab ->", active(page))
        if page.evaluate(IS_PREV):
            page.keyboard.press("Enter"); page.wait_for_timeout(1200)
            log("Enter on Previous ->", page.evaluate(CAROUSEL_STATE), "| focus:", active(page))
        # Does tabbing into off-screen cards scroll the carousel?
        ctx.close()
        ctx, page = fresh(b, "k-car2")
        n, d, _ = tab_until(page, IS_VIDEO1, 600)
        log(f"[k-car2] Tab x{n} -> first video card {d}")
        for k in range(8):
            page.keyboard.press("Tab"); page.wait_for_timeout(250)
            log(f"   +Tab {k+1}: {active(page)} | {page.evaluate(CAROUSEL_STATE)}")
        ctx.close()

        # ---------- T7/T8/T9 Portrait video modal ----------
        log("\n=== MOUSE portrait video open / next / close ===")
        ctx, page = fresh(b, "m-pv")
        first = page.locator("button", has_text="play video").first
        log("card:", first.evaluate("e=>e.innerText.replace(/\\s+/g,' ').slice(0,120)"))
        mouse_click_box(page, first); page.wait_for_timeout(3000)
        log("after click card", page.evaluate(MODAL_STATE), "| focus:", active(page))
        nxt = page.locator("button[aria-label^='Play next item']")
        if nxt.count() == 0:
            nxt = page.locator("button", has_text="Play next item")
        mouse_click_box(page, nxt.first); page.wait_for_timeout(2500)
        log("after click Play next item", page.evaluate(MODAL_STATE))
        mouse_click_box(page, page.locator("[data-testid=close-modal]")); page.wait_for_timeout(1500)
        log("after click Close", page.evaluate(MODAL_STATE), "| focus:", active(page))
        log("safety log", logs_for("m-pv"))
        ctx.close()
        log("=== KEYBOARD portrait video ===")
        ctx, page = fresh(b, "k-pv")
        n, d, _ = tab_until(page, IS_VIDEO1, 600)
        log(f"Tab x{n} -> {d}")
        page.keyboard.press("Enter"); page.wait_for_timeout(3000)
        log("Enter ->", page.evaluate(MODAL_STATE), "| focus:", active(page))
        seq = []
        for k in range(6):
            page.keyboard.press("Tab"); page.wait_for_timeout(150)
            seq.append(active(page))
        log("Tab cycle inside modal:"); [log("   ", s) for s in seq]
        # move to next-item button
        nn, dn, _ = tab_until(page, "() => /^Play next item/.test((document.activeElement.getAttribute('aria-label')||document.activeElement.innerText||''))", 10)
        log(f"Tab x{nn} -> {dn}")
        if nn:
            page.keyboard.press("Enter"); page.wait_for_timeout(2500)
            log("Enter on Play next item ->", page.evaluate(MODAL_STATE), "| focus:", active(page))
        page.keyboard.press("ArrowDown"); page.wait_for_timeout(2000)
        log("ArrowDown ->", page.evaluate(MODAL_STATE))
        page.keyboard.press("Escape"); page.wait_for_timeout(1500)
        log("Escape ->", page.evaluate(MODAL_STATE), "| focus:", active(page))
        log("safety log", logs_for("k-pv"))
        ctx.close()
        ctx, page = fresh(b, "k-pv2")
        n, d, _ = tab_until(page, IS_VIDEO1, 600)
        page.keyboard.press("Space"); page.wait_for_timeout(3000)
        log(f"[k-pv2] Tab x{n}, Space ->", page.evaluate(MODAL_STATE), "| focus:", active(page))
        page.keyboard.press("Enter"); page.wait_for_timeout(1500)
        log("Enter on focused Close ->", page.evaluate(MODAL_STATE), "| focus:", active(page))
        ctx.close()

        # ---------- T10 Watchlist sign-in prompt ----------
        log("\n=== MOUSE watchlist prompt ===")
        ctx, page = fresh(b, "m-wl")
        w = page.locator("[data-testid=uas-button]").first
        log("button:", w.evaluate("e=>e.innerText.replace(/\\s+/g,' ').slice(0,80)+' aria-expanded='+e.getAttribute('aria-expanded')"))
        mouse_click_box(page, w); page.wait_for_timeout(2500)
        log("after click Watchlist", page.evaluate(SIGNIN_STATE), "| focus:", active(page))
        mouse_click_box(page, page.locator("[role=dialog] >> text=Maybe later").first); page.wait_for_timeout(1500)
        log("after click Maybe later", page.evaluate(SIGNIN_STATE), "| focus:", active(page))
        log("safety log", logs_for("m-wl"))
        ctx.close()
        log("=== KEYBOARD watchlist prompt ===")
        ctx, page = fresh(b, "k-wl")
        n, d, _ = tab_until(page, IS_WATCHLIST, 700)
        log(f"Tab x{n} -> {d}")
        page.keyboard.press("Enter"); page.wait_for_timeout(2500)
        log("Enter ->", page.evaluate(SIGNIN_STATE), "| focus:", active(page))
        seq = []
        for k in range(6):
            page.keyboard.press("Tab"); page.wait_for_timeout(150)
            seq.append(active(page))
        log("Tab cycle inside dialog:"); [log("   ", s) for s in seq]
        nm, dm, _ = tab_until(page, "() => /Maybe later/.test(document.activeElement.innerText||'')", 10)
        log(f"Tab x{nm} -> {dm}")
        if nm:
            page.keyboard.press("Enter"); page.wait_for_timeout(1500)
            log("Enter on Maybe later ->", page.evaluate(SIGNIN_STATE), "| focus:", active(page))
        log("safety log", logs_for("k-wl"))
        ctx.close()
        ctx, page = fresh(b, "k-wl2")
        n, d, _ = tab_until(page, IS_WATCHLIST, 700)
        page.keyboard.press("Space"); page.wait_for_timeout(2500)
        log(f"[k-wl2] Tab x{n}, Space ->", page.evaluate(SIGNIN_STATE), "| focus:", active(page))
        page.keyboard.press("Escape"); page.wait_for_timeout(1500)
        log("Escape ->", page.evaluate(SIGNIN_STATE), "| focus:", active(page))
        log("safety log", logs_for("k-wl2"))
        ctx.close()

        log("\n=== FULL SAFETY LOG ===")
        for l in S.LOG:
            log(l)
        b.close()


if __name__ == "__main__":
    run()
