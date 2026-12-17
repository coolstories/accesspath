"""ssa-gov reference audit: mouse vs keyboard-only, hand-written per task.

Run: <venv python> audit.py > audit_output.txt
Every browser context goes through safety.Safety (non-GET aborted, WebSockets closed, out-of-scope or
robots-disallowed top-level navigation aborted, >=2 s pacing of document loads, 429 logging).
Keyboard runs use only page.keyboard; no element.focus()/click() via script. page.evaluate is used
only to READ state (activeElement, aria-expanded, URLs).
"""
import asyncio, json, sys, time, datetime
from playwright.async_api import async_playwright
from safety import Safety, new_context, redact

HOST = "www.ssa.gov"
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


async def key(page, k, note=True):
    await page.keyboard.press(k)
    await page.wait_for_timeout(250)
    a = await active(page)
    if note:
        log(f"    key {k:10s} -> focus: {a}")
    return a


async def tab_until(page, pred_js, max_tabs=60, shift=False, label=""):
    """Press Tab (or Shift+Tab) until document.activeElement satisfies pred_js. Returns count or None."""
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


RESULTS = {}


def res(tid, **kw):
    RESULTS.setdefault(tid, {}).update(kw)
    log(f"  RESULT {tid}: {kw}")


# ---------------------------------------------------------------- tasks

async def t_banner(ctx, safety):
    tid = "gov-banner-expand"
    log(f"\n=== {tid}: open the 'Here's how you know' official-site banner ===")
    sel = "button.usa-banner__button"
    st = "() => [document.querySelector('button.usa-banner__button').getAttribute('aria-expanded'), !document.getElementById('gov-banner-default').hidden, document.getElementById('gov-banner-default').getBoundingClientRect().height]"
    # mouse
    page = await fresh(ctx, safety)
    log("  MOUSE: state before", await page.evaluate(st))
    await page.hover(sel); await page.mouse.down(); await page.mouse.up()
    await page.wait_for_timeout(500)
    m_open = await page.evaluate(st)
    log("  MOUSE: after click", m_open)
    await page.click(sel); await page.wait_for_timeout(500)
    m_close = await page.evaluate(st)
    log("  MOUSE: after second click", m_close)
    await page.close()
    # keyboard
    page = await fresh(ctx, safety)
    n = await tab_until(page, "e.classList.contains('usa-banner__button')", 10, label="banner button")
    await key(page, "Enter")
    k_open = await page.evaluate(st)
    log("  KEY: after Enter", k_open)
    await key(page, "Space")
    k_close = await page.evaluate(st)
    log("  KEY: after Space", k_close)
    await page.close()
    res(tid, mouse_open=m_open, mouse_close=m_close, tabs=n, key_open=k_open, key_close=k_close)


async def t_nav_open(ctx, safety):
    tid = "main-nav-benefits-menu"
    log(f"\n=== {tid}: open the Benefits dropdown in the main navigation ===")
    st = "() => { const b=[...document.querySelectorAll('button.usa-nav__link')].find(x=>x.innerText.trim()==='Benefits'); const m=document.getElementById(b.getAttribute('aria-controls')); return [b.getAttribute('aria-expanded'), !m.hidden, Math.round(m.getBoundingClientRect().height)]; }"
    page = await fresh(ctx, safety)
    btn = page.locator("button.usa-nav__link", has_text="Benefits").first
    log("  MOUSE: before", await page.evaluate(st))
    await btn.hover(); await page.wait_for_timeout(600)
    log("  MOUSE: hover only", await page.evaluate(st))
    await btn.click(); await page.wait_for_timeout(500)
    m_open = await page.evaluate(st)
    log("  MOUSE: after click", m_open)
    await page.mouse.click(1200, 600); await page.wait_for_timeout(500)
    m_close = await page.evaluate(st)
    log("  MOUSE: after click elsewhere", m_close)
    await page.close()
    page = await fresh(ctx, safety)
    n = await tab_until(page, "e.matches('button.usa-nav__link') && e.innerText.trim()==='Benefits'", 15, label="Benefits")
    await key(page, "Enter")
    k_open = await page.evaluate(st)
    log("  KEY: after Enter", k_open)
    await key(page, "Escape")
    k_esc = await page.evaluate(st)
    log("  KEY: after Escape", k_esc)
    await key(page, "Space")
    k_space = await page.evaluate(st)
    log("  KEY: after Space (reopen)", k_space)
    await page.close()
    res(tid, mouse_open=m_open, mouse_close=m_close, tabs=n, key_open=k_open, key_escape=k_esc, key_space=k_space)


async def t_nav_link(ctx, safety):
    tid = "main-nav-follow-retirement"
    log(f"\n=== {tid}: follow 'Retirement' from the Benefits dropdown ===")
    page = await fresh(ctx, safety)
    await page.locator("button.usa-nav__link", has_text="Benefits").first.click()
    await page.wait_for_timeout(500)
    before = page.url
    # The <a> reports a 271 px wide box although its visible text 'Retirement' is ~83 px wide; on mousedown its
    # :focus style turns it inline-flex and the box shrinks to the text, so a click at the box centre (blank space
    # right of the text) ends on the <li> and does nothing. A mouse user clicks the visible text: aim 25 px in.
    lk = page.locator("#basic-nav-section-1 a[href='/retirement']")
    box = await lk.bounding_box()
    log("  MOUSE: link box", box)
    await page.mouse.move(box["x"] + 25, box["y"] + box["height"] / 2)
    await page.mouse.down(); await page.mouse.up()
    m_url = await wait_nav(page, before)
    m_title = await page.title()
    log("  MOUSE: landed", m_url, m_title)
    await page.close()
    page = await fresh(ctx, safety)
    await tab_until(page, "e.matches('button.usa-nav__link') && e.innerText.trim()==='Benefits'", 15, label="Benefits")
    await key(page, "Enter")
    n = await tab_until(page, "e.getAttribute('href')==='/retirement'", 12, label="Retirement link")
    before = page.url
    await key(page, "Enter")
    k_url = await wait_nav(page, before)
    k_title = await page.title()
    log("  KEY: landed", k_url, k_title)
    await page.close()
    res(tid, mouse_url=m_url, mouse_title=m_title, tabs_in_menu=n, key_url=k_url, key_title=k_title)


async def t_search(ctx, safety):
    tid = "site-search"
    log(f"\n=== {tid}: search the site for 'retirement' (header search form, method=post target=_blank) ===")
    def last_post():
        posts = [d for (k, d) in safety.events if k == "ABORTED_NON_GET" and "www.ssa.gov/ " not in d and d.startswith("POST https://www.ssa.gov/ ") is False]
        return posts
    def search_posts(start_idx):
        return [d for (k, d) in safety.events[start_idx:] if k == "ABORTED_NON_GET" and d.startswith("POST https://www.ssa.gov/") and "query=" in d]
    popups = []
    ctx.on("page", lambda p: popups.append(p))
    page = await fresh(ctx, safety)
    i0 = len(safety.events); popups.clear()
    await page.click("#edit-query")
    await page.keyboard.type("retirement")  # typing is how a mouse user fills a text box too
    await page.click("#edit-submit")
    await page.wait_for_timeout(3000)
    m_posts = search_posts(i0)
    m_pop = [p.url for p in popups if p != page]
    log("  MOUSE: search POSTs aborted:", m_posts)
    log("  MOUSE: popup pages:", m_pop, " page url:", page.url)
    for p in popups:
        if p != page:
            await p.close()
    await page.close()
    page = await fresh(ctx, safety)
    i0 = len(safety.events); popups.clear()
    n = await tab_until(page, "e.id==='edit-query'", 20, label="search input")
    await page.keyboard.type("retirement")
    log("    typed 'retirement'")
    await key(page, "Enter")
    await page.wait_for_timeout(3000)
    k_posts = search_posts(i0)
    k_pop = [p.url for p in popups if p != page]
    log("  KEY (Enter in field): search POSTs aborted:", k_posts, "popups:", k_pop)
    for p in popups:
        if p != page:
            await p.close()
    # also via the Search button
    await page.close()
    page = await fresh(ctx, safety)
    i0 = len(safety.events); popups.clear()
    await tab_until(page, "e.id==='edit-query'", 20, label="search input")
    await page.keyboard.type("retirement")
    await key(page, "Tab")
    await key(page, "Enter")
    await page.wait_for_timeout(3000)
    k2_posts = search_posts(i0)
    log("  KEY (Tab to Search button, Enter): search POSTs aborted:", k2_posts)
    for p in popups:
        if p != page:
            await p.close()
    await page.close()
    res(tid, mouse_posts=len(m_posts), key_posts=len(k_posts), key_button_posts=len(k2_posts), tabs=n)
    return m_posts, k_posts, k2_posts


CAR = "() => { const c=document.querySelector('.slick-current'); const dots=[...document.querySelectorAll('.slick-dots li')].map(l=>l.classList.contains('slick-active')?1:0); const act=[...document.querySelectorAll('.slick__slide[aria-hidden=\"false\"] h4')].map(h=>h.innerText.trim().slice(0,40)); return {current: c && c.getAttribute('data-slick-index'), dots, visible: act}; }"


async def t_carousel_next(ctx, safety):
    tid = "promo-carousel-next"
    log(f"\n=== {tid}: advance the promo-card carousel with Next ===")
    page = await fresh(ctx, safety)
    await page.locator("button.slick-next").scroll_into_view_if_needed()
    m0 = await page.evaluate(CAR); log("  MOUSE: before", m0)
    await page.click("button.slick-next"); await page.wait_for_timeout(900)
    m1 = await page.evaluate(CAR); log("  MOUSE: after Next", m1)
    await page.click("button.slick-prev"); await page.wait_for_timeout(900)
    m2 = await page.evaluate(CAR); log("  MOUSE: after Previous", m2)
    await page.close()
    page = await fresh(ctx, safety)
    k0 = await page.evaluate(CAR); log("  KEY: before", k0)
    n = await tab_until(page, "e.classList.contains('slick-next')", 120, label="Next button")
    await key(page, "Enter"); await page.wait_for_timeout(700)
    k1 = await page.evaluate(CAR); log("  KEY: after Enter on Next", k1)
    await key(page, "Space"); await page.wait_for_timeout(700)
    k1b = await page.evaluate(CAR); log("  KEY: after Space on Next", k1b)
    a = await key(page, "ArrowLeft"); await page.wait_for_timeout(700)
    log("  KEY: after ArrowLeft (slick accessibility:false)", await page.evaluate(CAR))
    await tab_until(page, "e.classList.contains('slick-prev')", 10, shift=True, label="Previous button")
    await key(page, "Enter"); await page.wait_for_timeout(700)
    k2 = await page.evaluate(CAR); log("  KEY: after Enter on Previous", k2)
    await page.close()
    res(tid, mouse=[m0, m1, m2], key=[k0, k1, k1b, k2], tabs=n)


async def t_carousel_dot(ctx, safety):
    tid = "promo-carousel-dot-and-link"
    log(f"\n=== {tid}: jump to slide 3 with its dot, then follow that slide's 'Learn more' link ===")
    page = await fresh(ctx, safety)
    dot = page.locator(".slick-dots li button").nth(2)
    await dot.scroll_into_view_if_needed()
    await dot.click(); await page.wait_for_timeout(900)
    m1 = await page.evaluate(CAR); log("  MOUSE: after dot 3", m1)
    link = page.locator(".slick__slide.slick-current .promo_link a, .slick__slide.slick-current a.teaser-card__link").first
    href = await link.get_attribute("href")
    before = page.url
    await link.click()
    m_url = await wait_nav(page, before)
    log("  MOUSE: followed", href, "->", m_url)
    await page.close()
    page = await fresh(ctx, safety)
    n = await tab_until(page, "e.closest('.slick-dots') && /Slide 3/.test(e.innerText)", 120, label="dot 'Slide 3 of 5'")
    await key(page, "Enter"); await page.wait_for_timeout(800)
    k1 = await page.evaluate(CAR); log("  KEY: after Enter on dot 3", k1)
    # where does Tab go now? walk backwards to the current slide's link
    tabi = await page.evaluate("() => [...document.querySelectorAll('.slick__slide a')].map(a=>[a.closest('.slick__slide').getAttribute('data-slick-index'), a.closest('.slick__slide').getAttribute('aria-hidden'), a.getAttribute('tabindex'), a.getAttribute('href')])")
    log("  KEY: slide links [index, aria-hidden, tabindex, href]:", json.dumps(tabi))
    cur = k1["current"]
    m = await tab_until(page, f"e.closest('.slick__slide') && e.closest('.slick__slide').getAttribute('data-slick-index')==='{cur}'", 12, shift=True, label=f"link in current slide {cur}")
    before = page.url
    a = await active(page)
    await key(page, "Enter")
    k_url = await wait_nav(page, before)
    log("  KEY: followed", a, "->", k_url)
    await page.close()
    res(tid, mouse_after_dot=m1, mouse_url=m_url, key_tabs=n, key_after_dot=k1, key_url=k_url)


async def t_card(ctx, safety):
    tid = "hero-card-benefits-estimate"
    log(f"\n=== {tid}: open 'Get a benefits estimate' from the hero task cards ===")
    page = await fresh(ctx, safety)
    box = await page.locator(".homepage-hero__cta-cards-desktop li.basic-card").first.bounding_box()
    before = page.url
    # click the card body (not the link text) - card is 'parent-clickable'
    await page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] - 15)
    m_url = await wait_nav(page, before)
    log("  MOUSE: click on card body ->", m_url)
    await page.close()
    page = await fresh(ctx, safety)
    n = await tab_until(page, "e.matches('a.basic-card__link') && e.getAttribute('href')==='/prepare/get-benefits-estimate'", 40, label="card link")
    before = page.url
    await key(page, "Enter")
    k_url = await wait_nav(page, before)
    log("  KEY: ->", k_url, await page.title())
    await page.close()
    res(tid, mouse_url=m_url, key_url=k_url, tabs=n)


async def t_lang(ctx, safety):
    tid = "language-espanol"
    log(f"\n=== {tid}: switch to the Spanish site with the header 'Español' link ===")
    page = await fresh(ctx, safety)
    before = page.url
    await page.locator("#block-languageswitchercontent a.language-link").click()
    m_url = await wait_nav(page, before)
    m_lang = await page.evaluate("document.documentElement.lang")
    log("  MOUSE: ->", m_url, "lang=", m_lang)
    await page.close()
    page = await fresh(ctx, safety)
    n = await tab_until(page, "e.matches('a.language-link') && e.offsetParent !== null", 25, label="Español")
    before = page.url
    await key(page, "Enter")
    k_url = await wait_nav(page, before)
    k_lang = await page.evaluate("document.documentElement.lang")
    log("  KEY: ->", k_url, "lang=", k_lang)
    await page.close()
    res(tid, mouse_url=m_url, mouse_lang=m_lang, key_url=k_url, key_lang=k_lang, tabs=n)


async def tab_order(ctx, safety):
    log("\n=== tab order survey of the start page (first 75 stops) ===")
    page = await fresh(ctx, safety)
    for i in range(75):
        await page.keyboard.press("Tab"); await page.wait_for_timeout(80)
        log(f"    {i+1:2d}: {await active(page)}")
    await page.close()


async def main():
    log("audit start", datetime.datetime.now(datetime.timezone.utc).isoformat())
    safety = Safety(HOST, log=log)
    async with async_playwright() as pw:
        browser, ctx = await new_context(pw, safety)
        log("browser", browser.version, "viewport 1280x900")
        p = await ctx.new_page()
        st, txt = await safety.load_robots(p)
        await p.close()
        for path in ["/", "/retirement", "/es", "/prepare/get-benefits-estimate", "/news/en/cola/"]:
            log("  robots allows", path, safety.robots_allowed(f"https://{HOST}{path}"))
        await tab_order(ctx, safety)
        for t in [t_banner, t_nav_open, t_nav_link, t_search, t_carousel_next, t_carousel_dot, t_card, t_lang]:
            try:
                await t(ctx, safety)
            except Exception as ex:
                log(f"  TASK ERROR {t.__name__}: {ex!r}"[:600])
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
