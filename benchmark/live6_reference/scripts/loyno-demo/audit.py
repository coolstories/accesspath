"""Reference audit for loyno-demo (https://library.loyno.edu/accessibility-demo).

Each task runs twice on a fresh browser context: (a) mouse only, (b) keyboard only
(page.keyboard.press / type; no element.focus()/click() by script). JS evaluation is
used only to OBSERVE state (activeElement, computed visibility, scroll position).
Safety routing (safety.py, own copy) aborts non-GET requests, websockets and
out-of-scope top-level navigations, and logs them.
"""
import asyncio, os, sys, json, collections
from urllib.parse import urlparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety
from playwright.async_api import async_playwright

URL = "https://library.loyno.edu/accessibility-demo"
SHOTS = "/private/tmp/claude-501/s/661368763829/scratchpad/p9/loyno"
os.makedirs(SHOTS, exist_ok=True)

ACTIVE = """() => { const a=document.activeElement; if(!a||a===document.body) return 'BODY';
 const t=(a.innerText||a.value||a.getAttribute('aria-label')||'').replace(/\\s+/g,' ').trim().slice(0,45);
 return `${a.tagName}${a.id?'#'+a.id:''} "${t}" href=${(a.getAttribute('href')||'').split('?')[0]}`; }"""

# visibility of an element (walks ancestors for display/visibility/opacity)
VIS_FN = """(e) => { if(!e) return {exists:false};
 const r=e.getBoundingClientRect(); let shown=r.width>0&&r.height>0; let x=e;
 while(x&&x!==document.documentElement){const s=getComputedStyle(x);
   if(s.display==='none'||s.visibility==='hidden'||parseFloat(s.opacity)===0){shown=false;break;} x=x.parentElement;}
 const s=getComputedStyle(e);
 return {exists:true, shown, display:s.display, visibility:s.visibility, opacity:s.opacity,
         box:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]}; }"""

out_lines = []
def log(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    out_lines.append(s)


async def new_page(p_browser):
    ctx = await p_browser.new_context(viewport={"width": 1280, "height": 860})
    await safety.setup(ctx)
    nav_attempts = []
    popups = []
    page = await ctx.new_page()

    def on_req(r):
        if r.is_navigation_request() and safety._is_top(r):
            nav_attempts.append(r.url)
    ctx.on("request", on_req)
    ctx.on("page", lambda pg: popups.append(pg))
    # 'load' can hang on third-party trackers; wait for DOM + scripts, then settle
    await page.goto(URL, wait_until="domcontentloaded", timeout=60000)
    try:
        await page.wait_for_load_state("load", timeout=15000)
    except Exception:
        log("  (note: load event not reached within 15s; continuing after DOMContentLoaded)")
    await page.wait_for_timeout(3000)
    return ctx, page, nav_attempts, popups


async def vis(page, selector_js):
    return await page.evaluate(f"() => ({VIS_FN})({selector_js})")


async def active(page):
    return await page.evaluate(ACTIVE)


async def tab_until(page, pred_js, max_tabs=140, key="Tab"):
    """Press Tab (or Shift+Tab) until predicate(activeElement) is true. Returns count or None."""
    for i in range(1, max_tabs + 1):
        await page.keyboard.press(key)
        await page.wait_for_timeout(60)
        ok = await page.evaluate(f"() => {{ const a=document.activeElement; return !!(a && ({pred_js})); }}")
        if ok:
            return i
    return None


def safety_summary(start_idx):
    entries = safety.LOG[start_idx:]
    hosts = collections.Counter()
    important = []
    for e in entries:
        parts = e.split()
        url = next((x for x in parts if x.startswith("http")), "")
        h = urlparse(url).netloc
        if "out-of-scope" in e or "WEBSOCKET" in e or h.endswith("loyno.edu") and "mtc/event" not in e:
            important.append(e[:220])
        else:
            hosts[(parts[1], h)] += 1
    return dict(hosts), important


def li_js(text, scope):
    # find the <li> whose first link's visible text equals text inside scope selector
    return (f"[...document.querySelectorAll('{scope} li.dropdown')].find(li => "
            f"li.querySelector(':scope > a').innerText.replace(/\\s+/g,' ').trim().toUpperCase() === '{text.upper()}')")


# ---------------------------------------------------------------- tasks

async def t_raffle_tooltip(b):
    log("\n=== TASK raffle-title-tooltip ===")
    sel = "[...document.querySelectorAll('a')].find(a=>a.textContent.trim()==='Enter the raffle')"
    # mouse
    ctx, page, nav, pops = await new_page(b)
    await page.mouse.move(640, 400)
    for _ in range(6):
        box = await page.evaluate(f"() => {{const r=({sel}).getBoundingClientRect(); return [r.x,r.y,r.width,r.height];}}")
        if 150 < box[1] < 550:
            break
        await page.mouse.wheel(0, box[1] - 350)
        await page.wait_for_timeout(1000)
    log("mouse: raffle link box after wheel", [round(v) for v in box])
    await page.mouse.move(box[0] + box[2] / 2, box[1] + box[3] / 2)
    await page.wait_for_timeout(1500)
    st = await page.evaluate(f"""() => {{ const a=({sel}); return {{hovered: a.matches(':hover'), title: a.getAttribute('title'),
          topElementAtPointer: document.elementFromPoint({box[0] + box[2] / 2},{box[1] + box[3] / 2}).textContent.trim().slice(0,30)}}; }}""")
    log("mouse: hover state", st)
    dom_tip = await page.evaluate("() => [...document.querySelectorAll('body *')].filter(e=>e.children.length===0 && e.textContent.includes('Louisiana Lottery Homepage')).length")
    log("mouse: DOM elements rendering the title text:", dom_tip, "(tooltip, if any, is native browser UI)")
    await page.screenshot(path=f"{SHOTS}/raffle_hover.png")
    await ctx.close()
    # keyboard
    ctx, page, nav, pops = await new_page(b)
    n = await tab_until(page, "a.textContent.trim()==='Enter the raffle'")
    log("kbd: Tab presses to reach raffle link:", n, "active:", await active(page))
    await page.wait_for_timeout(1500)
    st = await page.evaluate(f"""() => {{ const a=({sel}); return {{focused: document.activeElement===a, focusVisible: a.matches(':focus-visible'),
          hovered: a.matches(':hover'), title: a.getAttribute('title'), describedby: a.getAttribute('aria-describedby')}}; }}""")
    log("kbd: focus state", st)
    dom_tip = await page.evaluate("() => [...document.querySelectorAll('body *')].filter(e=>e.children.length===0 && e.textContent.includes('Louisiana Lottery Homepage')).length")
    log("kbd: DOM elements rendering the title text:", dom_tip)
    # other keys a keyboard user might try
    for k in ["Shift+F10", "ContextMenu"]:
        try:
            await page.keyboard.press(k)
            await page.wait_for_timeout(300)
        except Exception as e:
            log("kbd:", k, "error", e)
    await page.keyboard.press("Escape")
    log("kbd: after Shift+F10/ContextMenu/Escape, active:", await active(page))
    await page.screenshot(path=f"{SHOTS}/raffle_focus.png")
    await ctx.close()


async def t_utility_menu(b, label, task_id):
    log(f"\n=== TASK {task_id} ===")
    li = li_js(label, ".header__utility")
    menu = f"({li}).querySelector(':scope > .dropdown-menu')"
    # mouse
    ctx, page, nav, pops = await new_page(b)
    log("mouse: menu before hover", await vis(page, menu))
    tb = await page.evaluate(f"() => {{const r=({li}).querySelector(':scope > a').getBoundingClientRect(); return [r.x,r.y,r.width,r.height];}}")
    await page.mouse.move(tb[0] + tb[2] / 2, tb[1] + tb[3] / 2)
    await page.wait_for_timeout(700)
    v = await vis(page, menu)
    log("mouse: hover toggle at", [round(x) for x in tb], "-> menu", v)
    items = await page.evaluate(f"() => [...({menu}).querySelectorAll('a')].map(a=>a.innerText.trim())")
    log("mouse: menu items", items)
    await page.screenshot(path=f"{SHOTS}/{task_id}_mouse.png")
    await ctx.close()
    # keyboard
    ctx, page, nav, pops = await new_page(b)
    n = await tab_until(page, f"a === ({li}).querySelector(':scope > a')")
    await page.wait_for_timeout(700)
    log("kbd: Tab x", n, "active:", await active(page), "-> menu", await vis(page, menu))
    await page.keyboard.press("Tab")
    await page.wait_for_timeout(500)
    log("kbd: Tab -> active:", await active(page), "menu", (await vis(page, menu))["shown"])
    await page.screenshot(path=f"{SHOTS}/{task_id}_kbd.png")
    await ctx.close()


async def t_utility_close(b):
    task_id = "close-utility-menu"
    log(f"\n=== TASK {task_id} ===")
    li = li_js("Log in to", ".header__utility")
    menu = f"({li}).querySelector(':scope > .dropdown-menu')"
    ctx, page, nav, pops = await new_page(b)
    tb = await page.evaluate(f"() => {{const r=({li}).querySelector(':scope > a').getBoundingClientRect(); return [r.x,r.y,r.width,r.height];}}")
    await page.mouse.move(tb[0] + tb[2] / 2, tb[1] + tb[3] / 2)
    await page.wait_for_timeout(700)
    log("mouse: opened ->", (await vis(page, menu))["shown"])
    await page.mouse.move(640, 500)
    await page.wait_for_timeout(800)
    log("mouse: moved pointer away (640,500) -> menu", await vis(page, menu))
    await ctx.close()
    ctx, page, nav, pops = await new_page(b)
    n = await tab_until(page, f"a === ({li}).querySelector(':scope > a')")
    await page.wait_for_timeout(600)
    log("kbd: Tab x", n, "active:", await active(page), "menu shown", (await vis(page, menu))["shown"])
    await page.keyboard.press("Escape")
    await page.wait_for_timeout(600)
    log("kbd: Escape -> active:", await active(page), "menu shown", (await vis(page, menu))["shown"])
    await page.keyboard.press("Shift+Tab")
    await page.wait_for_timeout(700)
    log("kbd: Shift+Tab -> active:", await active(page), "menu", await vis(page, menu))
    # also: tab forward through all items and out
    await page.keyboard.press("Tab")
    await page.wait_for_timeout(300)
    for i in range(7):
        await page.keyboard.press("Tab")
        await page.wait_for_timeout(200)
    await page.wait_for_timeout(600)
    log("kbd: Tab back onto toggle then Tab x7 (past last item) -> active:", await active(page), "menu shown", (await vis(page, menu))["shown"])
    await ctx.close()


async def t_main_menu(b, label, task_id):
    log(f"\n=== TASK {task_id} ===")
    li = li_js(label, ".header__navigation")
    menu = f"({li}).querySelector(':scope > .dropdown-menu')"
    ctx, page, nav, pops = await new_page(b)
    log("mouse: menu before hover", await vis(page, menu))
    tb = await page.evaluate(f"() => {{const r=({li}).querySelector(':scope > a').getBoundingClientRect(); return [r.x,r.y,r.width,r.height];}}")
    await page.mouse.move(tb[0] + tb[2] / 2, tb[1] + tb[3] / 2)
    await page.wait_for_timeout(700)
    log("mouse: hover", label, "at", [round(x) for x in tb], "-> menu", await vis(page, menu))
    items = await page.evaluate(f"() => [...({menu}).querySelectorAll(':scope > ul > li > a')].map(a=>a.innerText.trim())")
    log("mouse: first-level items", items)
    await page.screenshot(path=f"{SHOTS}/{task_id}_mouse.png")
    await ctx.close()
    ctx, page, nav, pops = await new_page(b)
    n = await tab_until(page, f"a === ({li}).querySelector(':scope > a')")
    await page.wait_for_timeout(700)
    log("kbd: Tab x", n, "active:", await active(page), "-> menu", await vis(page, menu))
    await page.keyboard.press("Tab")
    await page.wait_for_timeout(400)
    inside = await page.evaluate(f"() => ({li}).contains(document.activeElement)")
    log("kbd: Tab -> active:", await active(page), "inside this dropdown:", inside, "menu shown", (await vis(page, menu))["shown"])
    await page.screenshot(path=f"{SHOTS}/{task_id}_kbd.png")
    await ctx.close()


async def t_flyout(b):
    task_id = "open-secondary-flyout"
    log(f"\n=== TASK {task_id} ===")
    li0 = li_js("Resources", ".header__navigation")
    li1 = li_js("Online Support", ".header__navigation")
    fly = f"({li1}).querySelector(':scope > .dropdown-menu')"
    ctx, page, nav, pops = await new_page(b)
    tb = await page.evaluate(f"() => {{const r=({li0}).querySelector(':scope > a').getBoundingClientRect(); return [r.x,r.y,r.width,r.height];}}")
    await page.mouse.move(tb[0] + tb[2] / 2, tb[1] + tb[3] / 2)
    await page.wait_for_timeout(600)
    log("mouse: hover main RESOURCES; flyout before", await vis(page, fly))
    sb = await page.evaluate(f"() => {{const r=({li1}).querySelector(':scope > a').getBoundingClientRect(); return [r.x,r.y,r.width,r.height];}}")
    # move straight down into the panel, then onto Online Support
    await page.mouse.move(tb[0] + tb[2] / 2, sb[1] + sb[3] / 2, steps=5)
    await page.mouse.move(sb[0] + sb[2] / 2, sb[1] + sb[3] / 2, steps=5)
    await page.wait_for_timeout(700)
    log("mouse: hover 'Online Support' at", [round(x) for x in sb], "-> flyout", await vis(page, fly))
    items = await page.evaluate(f"() => [...({fly}).querySelectorAll('a')].map(a=>a.innerText.trim())")
    log("mouse: flyout items", items)
    await page.screenshot(path=f"{SHOTS}/{task_id}_mouse.png")
    # third level probe (People and Places > Special Collections > Collections)
    lip = li_js("People and Places", ".header__navigation")
    lis = li_js("Special Collections & Archives", ".header__navigation")
    coll = f"[...document.querySelectorAll('.header__navigation li.navlevel--2.dropdown')].find(li=>li.querySelector('a').innerText.trim()==='Collections')"
    await page.mouse.move(5, 400)
    await page.wait_for_timeout(500)
    pb = await page.evaluate(f"() => {{const r=({lip}).querySelector(':scope > a').getBoundingClientRect(); return [r.x,r.y,r.width,r.height];}}")
    await page.mouse.move(pb[0] + pb[2] / 2, pb[1] + pb[3] / 2)
    await page.wait_for_timeout(500)
    sp = await page.evaluate(f"() => {{const r=({lis}).querySelector(':scope > a').getBoundingClientRect(); return [r.x,r.y,r.width,r.height];}}")
    await page.mouse.move(pb[0] + pb[2] / 2, sp[1] + sp[3] / 2, steps=5)
    await page.mouse.move(sp[0] + sp[2] / 2, sp[1] + sp[3] / 2, steps=5)
    await page.wait_for_timeout(500)
    cb = await page.evaluate(f"() => {{const r=({coll}).querySelector('a').getBoundingClientRect(); return [r.x,r.y,r.width,r.height];}}")
    await page.mouse.move(sp[0] + sp[2] - 5, sp[1] + sp[3] / 2, steps=3)
    await page.mouse.move(cb[0] + 5, sp[1] + sp[3] / 2, steps=3)
    await page.mouse.move(cb[0] + cb[2] / 2, cb[1] + cb[3] / 2, steps=5)
    await page.wait_for_timeout(700)
    log("mouse probe: hover People and Places > Special Collections > 'Collections' at", [round(x) for x in cb],
        "hovered:", await page.evaluate(f"() => ({coll}).matches(':hover')"),
        "-> third-level menu", await vis(page, f"({coll}).querySelector('.dropdown-menu')"))
    await page.screenshot(path=f"{SHOTS}/third_level_probe.png")
    await ctx.close()
    # keyboard
    ctx, page, nav, pops = await new_page(b)
    n = await tab_until(page, f"a === ({li1}).querySelector(':scope > a')")
    await page.wait_for_timeout(700)
    log("kbd: Tab x", n, "active:", await active(page), "-> flyout", await vis(page, fly))
    await page.keyboard.press("Tab")
    await page.wait_for_timeout(400)
    log("kbd: Tab -> active:", await active(page), "flyout shown", (await vis(page, fly))["shown"])
    await page.screenshot(path=f"{SHOTS}/{task_id}_kbd.png")
    # keyboard third level probe
    n = await tab_until(page, "a.innerText.trim()==='Collections'")
    log("kbd probe: Tab x", n, "to 'Collections'; third-level menu", await vis(page, f"({coll}).querySelector('.dropdown-menu')"))
    await page.keyboard.press("Tab")
    log("kbd probe: next Tab ->", await active(page))
    await ctx.close()


async def t_main_close(b):
    task_id = "close-main-menu"
    log(f"\n=== TASK {task_id} ===")
    li = li_js("Services", ".header__navigation")
    menu = f"({li}).querySelector(':scope > .dropdown-menu')"
    ctx, page, nav, pops = await new_page(b)
    tb = await page.evaluate(f"() => {{const r=({li}).querySelector(':scope > a').getBoundingClientRect(); return [r.x,r.y,r.width,r.height];}}")
    await page.mouse.move(tb[0] + tb[2] / 2, tb[1] + tb[3] / 2)
    await page.wait_for_timeout(600)
    log("mouse: hover SERVICES -> shown", (await vis(page, menu))["shown"])
    await page.mouse.move(1000, 600)
    await page.wait_for_timeout(700)
    log("mouse: pointer moved to (1000,600) -> menu", await vis(page, menu))
    await ctx.close()
    ctx, page, nav, pops = await new_page(b)
    n = await tab_until(page, f"a === ({li}).querySelector(':scope > a')")
    await page.wait_for_timeout(600)
    log("kbd: Tab x", n, "active:", await active(page), "shown", (await vis(page, menu))["shown"])
    await page.keyboard.press("Tab")
    await page.wait_for_timeout(300)
    log("kbd: Tab -> active:", await active(page))
    await page.keyboard.press("Escape")
    await page.wait_for_timeout(600)
    log("kbd: Escape -> active:", await active(page), "menu shown", (await vis(page, menu))["shown"])
    await page.keyboard.press("Shift+Tab")
    await page.keyboard.press("Shift+Tab")
    await page.wait_for_timeout(700)
    log("kbd: Shift+Tab x2 -> active:", await active(page), "menu", await vis(page, menu))
    await ctx.close()


async def t_search(b):
    task_id = "site-search"
    log(f"\n=== TASK {task_id} ===")
    start = len(safety.LOG)
    ctx, page, nav, pops = await new_page(b)
    nav.clear()
    ib = await page.evaluate("() => {const r=document.querySelector('#edit-keys').getBoundingClientRect(); return [r.x,r.y,r.width,r.height];}")
    await page.mouse.click(ib[0] + ib[2] / 2, ib[1] + ib[3] / 2)
    await page.wait_for_timeout(300)
    log("mouse: clicked search input; active:", await active(page))
    await page.keyboard.type("books")
    bb = await page.evaluate("() => {const r=document.querySelector('#search-block-form button[type=submit]').getBoundingClientRect(); return [r.x,r.y,r.width,r.height];}")
    log("mouse: submit button box", [round(x) for x in bb])
    await page.mouse.click(bb[0] + bb[2] / 2, bb[1] + bb[3] / 2)
    await page.wait_for_timeout(2000)
    log("mouse: top-level navigation requests:", nav, "page url now", page.url)
    await ctx.close()
    ctx, page, nav, pops = await new_page(b)
    nav.clear()
    n = await tab_until(page, "a.id==='edit-keys'")
    log("kbd: Tab x", n, "active:", await active(page))
    await page.keyboard.type("books")
    await page.keyboard.press("Enter")
    await page.wait_for_timeout(2000)
    log("kbd: Enter -> top-level navigation requests:", nav, "page url now", page.url)
    # alternative: Tab to the submit button and press Space
    await ctx.close()
    ctx, page, nav, pops = await new_page(b)
    nav.clear()
    n = await tab_until(page, "a.id==='edit-keys'")
    await page.keyboard.type("books")
    await page.keyboard.press("Tab")
    log("kbd alt: Tab -> active:", await active(page))
    await page.keyboard.press("Space")
    await page.wait_for_timeout(2000)
    log("kbd alt: Space on submit button -> navigation requests:", nav)
    await ctx.close()
    hosts, imp = safety_summary(start)
    log("safety (this task):", imp)


async def t_chat(b):
    task_id = "open-library-chat"
    log(f"\n=== TASK {task_id} ===")
    start = len(safety.LOG)
    link = "[...document.querySelectorAll('.libraryh3lp a.btn')].find(a=>a.offsetParent!==null)"
    ctx, page, nav, pops = await new_page(b)
    shown = await page.evaluate("() => [...document.querySelectorAll('.libraryh3lp')].map(d=>[d.getAttribute('jid'), getComputedStyle(d).display])")
    log("chat variants (jid, display):", shown)
    lb = await page.evaluate(f"() => {{const a={link}; if(!a) return null; const r=a.getBoundingClientRect(); return [r.x,r.y,r.width,r.height];}}")
    log("mouse: visible chat button box", lb)
    if lb:
        await page.mouse.click(lb[0] + lb[2] / 2, lb[1] + lb[3] / 2)
        await page.wait_for_timeout(2000)
        log("mouse: popups opened:", len(pops), [pp.url for pp in pops], "| top-level nav requests:", [u[:120] for u in nav])
        log("mouse: opener page url still", page.url)
    await ctx.close()
    ctx, page, nav, pops = await new_page(b)
    n = await tab_until(page, "a.matches('.libraryh3lp a.btn')")
    log("kbd: Tab x", n, "active:", await active(page))
    await page.keyboard.press("Enter")
    await page.wait_for_timeout(2000)
    log("kbd: Enter -> popups opened:", len(pops), [pp.url for pp in pops], "| top-level nav requests:", [u[:120] for u in nav])
    await ctx.close()
    hosts, imp = safety_summary(start)
    log("safety (this task, out-of-scope/ws):", [e for e in imp if "out-of-scope" in e or "WEBSOCKET" in e])


async def t_back_to_top(b):
    task_id = "back-to-top"
    log(f"\n=== TASK {task_id} ===")
    btn = "document.querySelector('.back-to-top__button')"
    ctx, page, nav, pops = await new_page(b)
    log("mouse: at load scrollY", await page.evaluate("scrollY"), "button", await vis(page, btn))
    await page.mouse.move(640, 400)
    await page.mouse.wheel(0, 2000)
    await page.wait_for_timeout(1200)
    log("mouse: after wheel scrollY", await page.evaluate("scrollY"), "button", await vis(page, btn))
    bb = (await vis(page, btn))["box"]
    await page.mouse.click(bb[0] + bb[2] / 2, bb[1] + bb[3] / 2)
    await page.wait_for_timeout(2000)
    log("mouse: clicked Top -> scrollY", await page.evaluate("scrollY"), "url", page.url)
    await ctx.close()
    ctx, page, nav, pops = await new_page(b)
    n = await tab_until(page, "a.classList.contains('back-to-top__button')")
    log("kbd: Tab x", n, "active:", await active(page), "button", await vis(page, btn))
    await page.keyboard.press("End")
    await page.wait_for_timeout(1500)
    log("kbd: End -> scrollY", await page.evaluate("scrollY"), "active:", await active(page), "button", await vis(page, btn))
    await page.keyboard.press("Enter")
    await page.wait_for_timeout(2000)
    log("kbd: Enter -> scrollY", await page.evaluate("scrollY"), "url", page.url, "active:", await active(page))
    await ctx.close()


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        log("browser", b.version, "viewport 1280x860, headless chromium")
        await t_raffle_tooltip(b)
        await t_utility_menu(b, "Apply", "open-utility-apply-menu")
        await t_utility_menu(b, "Resources", "open-utility-resources-menu")
        await t_utility_menu(b, "Log in to", "open-utility-login-menu")
        await t_utility_close(b)
        await t_main_menu(b, "Resources", "open-main-resources-menu")
        await t_main_menu(b, "Services", "open-main-services-menu")
        await t_main_menu(b, "People and Places", "open-main-people-places-menu")
        await t_main_menu(b, "About", "open-main-about-menu")
        await t_main_menu(b, "News & Events", "open-main-news-events-menu")
        await t_flyout(b)
        await t_main_close(b)
        await t_search(b)
        await t_chat(b)
        await t_back_to_top(b)
        await b.close()
    hosts, imp = safety_summary(0)
    log("\n=== SAFETY LOG SUMMARY (whole run) ===")
    log("aborted non-GET requests by (method, host):", json.dumps({f"{k[0]} {k[1]}": v for k, v in hosts.items()}))
    for e in imp:
        log("  ", e)
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "safety_log_full.txt"), "w") as f:
        f.write("\n".join(safety.LOG))

asyncio.run(main())
