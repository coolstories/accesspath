"""mass-gov reference audit: mouse vs keyboard-only, hand-written per task.

Run: <venv python> audit.py > audit_output.txt
Every browser context goes through safety.Safety (non-GET aborted, WebSockets closed, out-of-scope or
robots-disallowed top-level navigation aborted, >=2 s pacing of document loads, 429 logging).
Keyboard runs use only page.keyboard; no element.focus()/click() via script. page.evaluate is used
only to READ state (activeElement, aria-expanded, classes, URLs, cookies).
"""
import asyncio, json, time, datetime
from playwright.async_api import async_playwright
from safety import Safety, new_context, redact

HOST = "www.mass.gov"
START = f"https://{HOST}/"


def log(*a):
    print(redact(" ".join(str(x) for x in a)), flush=True)


ACTIVE_JS = r"""
() => { const e = document.activeElement; if (!e) return 'null';
  const t = (e.innerText || e.value || e.getAttribute('aria-label') || '').trim().replace(/\s+/g,' ').slice(0,50);
  const at = [];
  for (const k of ['id','class','href','aria-expanded','aria-controls','type','name']) { const v = e.getAttribute(k); if (v) at.push(k+'='+v.slice(0,60)); }
  return e.tagName.toLowerCase() + ' "' + t + '" ' + at.join(' ');
}"""


async def active(page):
    try:
        return await page.evaluate(ACTIVE_JS)
    except Exception as ex:
        return f"<eval failed: {ex.__class__.__name__}>"


async def key(page, k, note=True, wait=300):
    await page.keyboard.press(k)
    await page.wait_for_timeout(wait)
    a = await active(page)
    if note:
        log(f"    key {k:10s} -> focus: {a}")
    return a


async def tab_until(page, pred_js, max_tabs=60, shift=False, label=""):
    k = "Shift+Tab" if shift else "Tab"
    for i in range(1, max_tabs + 1):
        await page.keyboard.press(k)
        await page.wait_for_timeout(120)
        ok = await page.evaluate(f"() => {{ const e = document.activeElement; return !!(e && ({pred_js})); }}")
        if ok:
            log(f"    {k} x{i} -> focus: {await active(page)}  [{label}]")
            return i
    log(f"    {k} x{max_tabs}: target [{label}] never focused; last focus: {await active(page)}")
    return None


async def fresh(ctx, safety, url=START):
    page = await ctx.new_page()
    resp = await page.goto(url, wait_until="load")
    await page.wait_for_timeout(2500)
    log(f"  loaded {page.url} status={resp.status if resp else None}")
    return page


async def wait_nav(page, before, timeout=8000):
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout / 1000:
        if page.url != before:
            try:
                await page.wait_for_load_state("domcontentloaded", timeout=5000)
            except Exception:
                pass
            return page.url
        await page.wait_for_timeout(200)
    return page.url


def out_of_scope_since(safety, i0):
    return [d for (k, d) in safety.events[i0:] if k == "ABORTED_OUT_OF_SCOPE_NAV"]


RESULTS = {}


def res(tid, **kw):
    RESULTS.setdefault(tid, {}).update(kw)
    log(f"  RESULT {tid}: {kw}")


# ---------------------------------------------------------------- tasks

BANNER = "() => { const d=document.querySelector('details.mds-state-banner__details'); const p=document.getElementById('mds-state-banner-panel'); return [d.open, Math.round(p.getBoundingClientRect().height)]; }"


async def t_banner(ctx, safety):
    tid = "state-banner-expand"
    log(f"\n=== {tid}: open the 'Here's how you know' official-website banner (details/summary) ===")
    page = await fresh(ctx, safety)
    log("  MOUSE: before", await page.evaluate(BANNER))
    await page.click("summary.mds-state-banner__summary"); await page.wait_for_timeout(500)
    m_open = await page.evaluate(BANNER); log("  MOUSE: after click", m_open)
    await page.click("summary.mds-state-banner__summary"); await page.wait_for_timeout(500)
    m_close = await page.evaluate(BANNER); log("  MOUSE: after 2nd click", m_close)
    await page.close()
    page = await fresh(ctx, safety)
    n = await tab_until(page, "e.matches('summary.mds-state-banner__summary')", 6, label="banner summary")
    await key(page, "Enter")
    k_open = await page.evaluate(BANNER); log("  KEY: after Enter", k_open)
    await key(page, "Space")
    k_close = await page.evaluate(BANNER); log("  KEY: after Space", k_close)
    await page.close()
    res(tid, mouse_open=m_open, mouse_close=m_close, tabs=n, key_open=k_open, key_close=k_close)


NAV = "() => { const b=document.getElementById('button1'); const li=b.parentElement; const c=li.querySelector('.js-main-nav-content'); const r=c.getBoundingClientRect(); return [b.getAttribute('aria-expanded'), c.classList.contains('is-open'), Math.round(r.height), getComputedStyle(c).visibility]; }"


async def t_nav_open(ctx, safety):
    tid = "main-nav-living-menu"
    log(f"\n=== {tid}: open the LIVING dropdown in the main navigation ===")
    page = await fresh(ctx, safety)
    log("  MOUSE: before", await page.evaluate(NAV))
    await page.hover("#button1"); await page.wait_for_timeout(700)
    m_hover = await page.evaluate(NAV); log("  MOUSE: hover", m_hover)
    await page.mouse.down(); await page.mouse.up(); await page.wait_for_timeout(700)
    m_click = await page.evaluate(NAV); log("  MOUSE: click while hovering (handler toggles)", m_click)
    await page.mouse.down(); await page.mouse.up(); await page.wait_for_timeout(700)
    m_click2 = await page.evaluate(NAV); log("  MOUSE: second click", m_click2)
    await page.mouse.move(640, 700); await page.wait_for_timeout(700)
    m_leave = await page.evaluate(NAV); log("  MOUSE: pointer moved away from nav item", m_leave)
    await page.close()
    page = await fresh(ctx, safety)
    n = await tab_until(page, "e.id==='button1'", 15, label="LIVING")
    await key(page, "Enter")
    k_enter = await page.evaluate(NAV); log("  KEY: after Enter", k_enter)
    await key(page, "Escape")
    k_esc = await page.evaluate(NAV); log("  KEY: after Escape", k_esc)
    await key(page, "Space")
    k_space = await page.evaluate(NAV); log("  KEY: after Space", k_space)
    await key(page, "Space")
    log("  KEY: after Space again", await page.evaluate(NAV))
    await key(page, "ArrowDown")
    k_down = await page.evaluate(NAV); log("  KEY: after ArrowDown", k_down)
    await page.close()
    res(tid, mouse_hover=m_hover, mouse_click=m_click, mouse_click2=m_click2, mouse_leave=m_leave, tabs=n, key_enter=k_enter, key_escape=k_esc, key_space=k_space, key_down=k_down)


async def t_nav_link(ctx, safety):
    tid = "main-nav-follow-health"
    log(f"\n=== {tid}: follow 'Health & Social Services' from the LIVING dropdown ===")
    page = await fresh(ctx, safety)
    await page.hover("#button1"); await page.wait_for_timeout(700)
    lk = page.locator("#button1 ~ .js-main-nav-content a[href='/topics/health-social-services']")
    box = await lk.bounding_box(); log("  MOUSE: link box", box)
    before = page.url
    await page.mouse.move(box["x"] + 20, box["y"] + box["height"] / 2, steps=5)
    await page.mouse.down(); await page.mouse.up()
    m_url = await wait_nav(page, before)
    log("  MOUSE: landed", m_url, await page.title())
    await page.close()
    page = await fresh(ctx, safety)
    await tab_until(page, "e.id==='button1'", 15, label="LIVING")
    await key(page, "Enter")
    n = await tab_until(page, "e.getAttribute('href')==='/topics/health-social-services' && e.closest('.ma__main-nav')", 5, label="Health & Social Services")
    before = page.url
    await key(page, "Enter")
    k_url = await wait_nav(page, before)
    log("  KEY: landed", k_url, await page.title())
    await page.close()
    res(tid, mouse_url=m_url, key_url=k_url, tabs_in_menu=n)


async def t_search(ctx, safety):
    tid = "site-search"
    log(f"\n=== {tid}: search Mass.gov for 'parking' from the homepage search banner (GET form to search.mass.gov) ===")
    page = await fresh(ctx, safety)
    i0 = len(safety.events)
    await page.click("#banner-search")
    await page.keyboard.type("parking")
    await page.click("button.ma__search-banner__button")
    await page.wait_for_timeout(2500)
    m = out_of_scope_since(safety, i0)
    log("  MOUSE: out-of-scope navigation attempts (aborted):", m)
    await page.close()
    page = await fresh(ctx, safety)
    i0 = len(safety.events)
    n = await tab_until(page, "e.id==='banner-search'", 25, label="banner search input")
    await page.keyboard.type("parking"); log("    typed 'parking'")
    await key(page, "Enter")
    await page.wait_for_timeout(2500)
    k = out_of_scope_since(safety, i0)
    log("  KEY (Enter in field): out-of-scope navigation attempts (aborted):", k)
    await page.close()
    page = await fresh(ctx, safety)
    i0 = len(safety.events)
    await tab_until(page, "e.id==='banner-search'", 25, label="banner search input")
    await page.keyboard.type("parking")
    await key(page, "Tab")
    await key(page, "Enter")
    await page.wait_for_timeout(2500)
    k2 = out_of_scope_since(safety, i0)
    log("  KEY (Tab to SEARCH button, Enter): out-of-scope navigation attempts (aborted):", k2)
    await page.close()
    res(tid, mouse=m, key=k, key_button=k2, tabs=n)


TR = "() => { const m=document.getElementById('ma__translate'); return {modal_active: m.classList.contains('ma__active'), modal_visible: getComputedStyle(m).display!=='none' && getComputedStyle(m).visibility!=='hidden' && m.getBoundingClientRect().height>0, body_open: document.body.classList.contains('ma__modal-open'), lang: document.documentElement.lang, googtrans: (document.cookie.match(/googtrans=([^;]*)/)||[])[1]||'', status: (document.getElementById('ma__translate-status')||{}).textContent||''}; }"


async def t_language_dialog(ctx, safety):
    tid = "language-dialog-open-close"
    log(f"\n=== {tid}: open the Language dialog and close it again ===")
    page = await fresh(ctx, safety)
    log("  MOUSE: before", await page.evaluate(TR))
    await page.click("button.ma__utility-nav__translate >> visible=true"); await page.wait_for_timeout(800)
    m_open = await page.evaluate(TR); log("  MOUSE: after click Language", m_open)
    await page.click("#ma__translate button.ma__modal-close >> visible=true"); await page.wait_for_timeout(800)
    m_close = await page.evaluate(TR); log("  MOUSE: after click close (X)", m_close)
    await page.close()
    page = await fresh(ctx, safety)
    n = await tab_until(page, "e.matches('button.ma__utility-nav__translate')", 8, label="Language")
    await key(page, "Enter"); await page.wait_for_timeout(500)
    k_open = await page.evaluate(TR); log("  KEY: after Enter", k_open, "focus:", await active(page))
    # focus containment check
    for i in range(6):
        await key(page, "Tab")
    log("  KEY: dialog still open after 6 Tabs?", await page.evaluate(TR))
    await key(page, "Escape"); await page.wait_for_timeout(500)
    k_esc = await page.evaluate(TR); log("  KEY: after Escape", k_esc)
    # reopen and close with the X button by keyboard
    a = await active(page)
    if "translate" not in a:
        await tab_until(page, "e.matches('button.ma__utility-nav__translate')", 8, label="Language (again)")
    await key(page, "Enter"); await page.wait_for_timeout(500)
    log("  KEY: reopened", await page.evaluate(TR))
    m = await tab_until(page, "e.matches('button.ma__modal-close')", 8, shift=True, label="Close dialog X")
    await key(page, "Enter"); await page.wait_for_timeout(500)
    k_x = await page.evaluate(TR); log("  KEY: after Enter on X", k_x)
    await page.close()
    res(tid, mouse_open=m_open, mouse_close=m_close, tabs=n, key_open=k_open, key_escape=k_esc, key_x=k_x)


async def t_translate(ctx, safety):
    tid = "translate-page-spanish"
    log(f"\n=== {tid}: choose Spanish in the Language dialog and apply Translate ===")
    page = await fresh(ctx, safety)
    await page.click("button.ma__utility-nav__translate >> visible=true"); await page.wait_for_timeout(800)
    sel = page.locator("#ma__translate-select >> visible=true")
    await sel.click()  # opens native list
    await page.wait_for_timeout(300)
    # native <select> popups cannot be clicked in headless Chromium; select_option stands in for picking the option
    await sel.select_option("es")
    await page.wait_for_timeout(300)
    i0 = len(safety.events)
    await page.click("#ma__translate-apply >> visible=true")
    await page.wait_for_timeout(10000)
    m_tr = [d[:90] for (k, d) in safety.events[i0:] if k == "ABORTED_NON_GET" and "translateHtml" in d]
    log("  MOUSE: translateHtml POSTs (aborted by safety):", m_tr)
    m = await page.evaluate(TR)
    m_h1 = await page.evaluate("(document.querySelector('h1')||{}).innerText || ''")
    log("  MOUSE: after Translate", m, "url", page.url, "h1:", m_h1)
    log("  MOUSE: safety events during translate:", [e for e in safety.events[i0:] if e[0] != "NAV"][:12])
    await ctx.clear_cookies()
    await page.close()
    page = await fresh(ctx, safety)
    log("  KEY: fresh state", await page.evaluate(TR))
    await tab_until(page, "e.matches('button.ma__utility-nav__translate')", 8, label="Language")
    await key(page, "Enter"); await page.wait_for_timeout(500)
    n = await tab_until(page, "e.id==='ma__translate-select'", 6, label="language select")
    await page.keyboard.type("Spanish"); await page.wait_for_timeout(400)
    v = await page.evaluate("document.activeElement.value")
    log("    typed 'Spanish' on the select -> value", v)
    await key(page, "Tab")
    i0 = len(safety.events)
    await key(page, "Enter")
    await page.wait_for_timeout(10000)
    k_tr = [d[:90] for (k_, d) in safety.events[i0:] if k_ == "ABORTED_NON_GET" and "translateHtml" in d]
    log("  KEY: translateHtml POSTs (aborted by safety):", k_tr)
    k = await page.evaluate(TR)
    k_h1 = await page.evaluate("(document.querySelector('h1')||{}).innerText || ''")
    log("  KEY: after Enter on Translate", k, "url", page.url, "h1:", k_h1)
    log("  KEY: safety events during translate:", [e for e in safety.events[i0:] if e[0] != "NAV"][:12])
    await ctx.clear_cookies()
    await page.close()
    res(tid, mouse=m, mouse_h1=m_h1, mouse_translate_posts=len(m_tr), key_select_value=v, key=k, key_h1=k_h1, key_translate_posts=len(k_tr), tabs_to_select=n)


async def t_link(ctx, safety, tid, desc, sel, pred_js, max_tabs):
    log(f"\n=== {tid}: {desc} ===")
    page = await fresh(ctx, safety)
    lk = page.locator(sel).first
    await lk.scroll_into_view_if_needed()
    box = await lk.bounding_box()
    before = page.url
    await page.mouse.move(box["x"] + min(20, box["width"] / 2), box["y"] + box["height"] / 2, steps=4)
    await page.mouse.down(); await page.mouse.up()
    m_url = await wait_nav(page, before)
    log("  MOUSE: ->", m_url, await page.title())
    await page.close()
    page = await fresh(ctx, safety)
    n = await tab_until(page, pred_js, max_tabs, label=desc)
    before = page.url
    await key(page, "Enter")
    k_url = await wait_nav(page, before)
    log("  KEY: ->", k_url, await page.title())
    await page.close()
    res(tid, mouse_url=m_url, key_url=k_url, tabs=n)


async def tab_order(ctx, safety):
    log("\n=== tab order survey of the start page (first 40 stops) ===")
    page = await fresh(ctx, safety)
    for i in range(40):
        await page.keyboard.press("Tab"); await page.wait_for_timeout(100)
        log(f"    {i+1:2d}: {await active(page)}")
    await page.close()


async def main():
    log("audit start", datetime.datetime.now(datetime.timezone.utc).isoformat())
    safety = Safety(HOST, log=log)
    async with async_playwright() as pw:
        browser, ctx = await new_context(pw, safety)
        log("browser", browser.version, "viewport 1280x900")
        p = await ctx.new_page()
        await safety.load_robots(p)
        await p.close()
        for path in ["/", "/topics/health-social-services", "/how-to/apply-for-unemployment-insurance-benefits", "/real-id", "/massachusetts-state-organizations"]:
            log("  robots allows", path, safety.robots_allowed(f"https://{HOST}{path}"))
        await tab_order(ctx, safety)
        tasks = [
            t_banner, t_nav_open, t_nav_link, t_search, t_language_dialog, t_translate,
            lambda c, s: t_link(c, s, "popular-search-unemployment", "follow the 'Apply for unemployment benefits' popular-search link",
                                "a[href='/how-to/apply-for-unemployment-insurance-benefits']",
                                "e.getAttribute('href')==='/how-to/apply-for-unemployment-insurance-benefits'", 40),
            lambda c, s: t_link(c, s, "featured-real-id", "open the 'REAL ID' featured callout",
                                "a.ma__callout-link[href='/real-id']", "e.getAttribute('href')==='/real-id'", 50),
            lambda c, s: t_link(c, s, "utility-state-organizations", "open 'State Organizations' from the utility bar",
                                ".js-utility-nav--wide a.direct-link[href='/massachusetts-state-organizations']",
                                "e.matches('a.direct-link') && e.getAttribute('href')==='/massachusetts-state-organizations' && e.offsetParent!==null", 10),
        ]
        for t in tasks:
            try:
                await t(ctx, safety)
            except Exception as ex:
                log(f"  TASK ERROR: {ex!r}"[:700])
        await browser.close()
    log("\n=== safety events summary ===")
    kinds = {}
    for k, d in safety.events:
        kinds[k] = kinds.get(k, 0) + 1
    log(json.dumps(kinds))
    for k, d in safety.events:
        if k in ("ABORTED_OUT_OF_SCOPE_NAV", "ABORTED_ROBOTS_DISALLOWED_NAV", "WEBSOCKET_CLOSED", "HTTP_429"):
            log(" ", k, d)
    log("audit end", datetime.datetime.now(datetime.timezone.utc).isoformat())

asyncio.run(main())
