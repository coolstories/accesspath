"""Reference keyboard audit of https://www.tpgarcdemo.com/ (kind: demo, Wix "Awesome Store").

Each task runs (a) MOUSE on a fresh page with real page.mouse actions and (b) KEYBOARD on a fresh page with keys
only. No element.focus()/click()/dispatchEvent is used; page.evaluate is used only to observe state.
Usage: audit.py [task-id ...]  (default: all)
"""
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety
from playwright.sync_api import sync_playwright

START = "https://www.tpgarcdemo.com/"
HERE = os.path.dirname(os.path.abspath(__file__))
SHOT = os.path.join(HERE, "shots")
os.makedirs(SHOT, exist_ok=True)

ACTIVE = """() => { let e=document.activeElement; if(!e) return null; const t=(e.innerText||e.value||e.getAttribute('aria-label')||'').trim().replace(/\\s+/g,' ').slice(0,45);
  return e.tagName+(e.id?'#'+e.id.slice(0,28):'')+(e.getAttribute('role')?'[role='+e.getAttribute('role')+']':'')+(e.getAttribute('href')?'[href='+e.getAttribute('href').replace('https://www.tpgarcdemo.com','')+']':'')+(t?' "'+t+'"':''); }"""
SUBVIS = """() => [...document.querySelectorAll('wix-dropdown-menu a')].filter(e=>{const r=e.getBoundingClientRect();return r.top>55&&r.width>0&&r.height>0&&getComputedStyle(e).visibility!=='hidden'&&getComputedStyle(e).opacity!=='0'}).map(e=>e.innerText.trim())"""
EXPANDED = "document.querySelector('wix-dropdown-menu [role=button]').getAttribute('aria-expanded')"
DIALOGS = """() => [...document.querySelectorAll('[role=dialog],[aria-modal=true]')].filter(d=>{const r=d.getBoundingClientRect();return r.width>0&&r.height>0&&getComputedStyle(d).visibility!=='hidden'}).map(d=>(d.getAttribute('aria-label')||'')+': '+d.innerText.slice(0,70).replace(/\\n/g,' | '))"""
VISPROD = """() => { const nb=document.querySelector('button[aria-label="Next Product"]'); if(!nb) return 'no-slider'; let c=nb.parentElement; while(c && !c.querySelector('a[href*=product-page]')) c=c.parentElement; const cr=nb.closest('section').getBoundingClientRect(); return [...c.querySelectorAll('a[href*=product-page]')].filter(a=>{const r=a.getBoundingClientRect();return r.width>0&&r.width<260&&r.left>=-1&&r.right<=1281}).map(a=>a.href.split('/').pop().slice(0,30))}"""


def out(*a):
    print(*a, flush=True)


def fresh(ctx):
    page = ctx.new_page()
    resp = safety.goto(page, START)
    if resp and resp.status != 200:
        out("  load status", resp.status)
    page.wait_for_timeout(6500)
    return page


def active(page):
    return page.evaluate(ACTIVE)


def tab_to(page, pred, n=70, key="Tab"):
    trail = []
    for i in range(n):
        page.keyboard.press(key)
        a = active(page)
        trail.append(a)
        if a and pred(a):
            return a, trail
    return None, trail


def has(text):
    return lambda a: text in a


def center(page, loc):
    loc.scroll_into_view_if_needed()
    page.wait_for_timeout(400)
    bb = loc.bounding_box()
    return bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2


def mclick(page, loc):
    x, y = center(page, loc)
    page.mouse.move(x, y, steps=4)
    page.wait_for_timeout(250)
    page.mouse.click(x, y)
    return round(x), round(y)


def hover(page, loc):
    x, y = center(page, loc)
    page.mouse.move(x, y, steps=6)
    page.wait_for_timeout(900)
    return round(x), round(y)


def shop_item(page):
    return page.locator("wix-dropdown-menu [role=button]", has_text="Shop").first


def more_item(page):
    return page.locator("wix-dropdown-menu div[aria-haspopup]", has_text="More").last


def form_posts(page):
    posts = []

    def on_req(r):
        if r.method != "GET" and not any(k in r.url for k in ("sentry", "panorama", "cdn-cgi", "engage.wixapps", "currencyconverter", "bolt-performance")):
            posts.append((r.method, r.url[:160], (r.post_data or "")[:700]))
    page.on("request", on_req)
    return posts


# ------------------------------------------------------------------ tasks
def t_shop_open(ctx):
    out("\n=== shop-submenu-open")
    page = fresh(ctx)
    out("MOUSE hover Shop at", hover(page, shop_item(page)), "-> submenu:", page.evaluate(SUBVIS), "aria-expanded:", page.evaluate(EXPANDED))
    page.screenshot(path=os.path.join(SHOT, "a_shop_hover.png"))
    page.close()
    page = fresh(ctx)
    a, trail = tab_to(page, has('"Shop"'))
    out("KEYBOARD Tab x%d -> %s" % (len(trail), a), "trail:", trail)
    page.keyboard.press("Enter"); page.wait_for_timeout(700)
    out("  Enter on Shop -> submenu:", page.evaluate(SUBVIS), "expanded:", page.evaluate(EXPANDED), "active:", active(page))
    page.keyboard.press("Space"); page.wait_for_timeout(700)
    out("  Space on Shop -> submenu:", page.evaluate(SUBVIS), "expanded:", page.evaluate(EXPANDED), "scrollY:", page.evaluate("scrollY"))
    page.close()
    page = fresh(ctx)
    a, trail = tab_to(page, has("More Shop pages"))
    out("KEYBOARD Tab x%d -> %s" % (len(trail), a))
    page.keyboard.press("Enter"); page.wait_for_timeout(700)
    out("  Enter on 'More Shop pages' button -> submenu:", page.evaluate(SUBVIS), "expanded:", page.evaluate(EXPANDED))
    page.screenshot(path=os.path.join(SHOT, "k_shop_open.png"))
    page.close()


def t_shop_link(ctx):
    out("\n=== shop-submenu-link")
    page = fresh(ctx)
    hover(page, shop_item(page))
    women = page.locator("wix-dropdown-menu a[href$='/women']:visible").first
    xy = mclick(page, women)
    page.wait_for_timeout(3000)
    out("MOUSE hover Shop, click 'Women' at", xy, "-> url:", page.url, "title:", page.title())
    page.close()
    page = fresh(ctx)
    a, trail = tab_to(page, has("More Shop pages"))
    page.keyboard.press("Enter"); page.wait_for_timeout(700)
    a2, trail2 = tab_to(page, has('"Women"'), n=5)
    out("KEYBOARD Tab to 'More Shop pages', Enter, Tab x%d ->" % len(trail2), a2, trail2)
    page.keyboard.press("Enter"); page.wait_for_timeout(3000)
    out("  Enter -> url:", page.url, "title:", page.title())
    page.close()


def t_shop_close(ctx):
    out("\n=== shop-submenu-close")
    page = fresh(ctx)
    hover(page, shop_item(page))
    out("MOUSE hover Shop -> submenu:", len(page.evaluate(SUBVIS)))
    page.mouse.move(300, 600, steps=6); page.wait_for_timeout(1200)
    out("  move pointer away to (300,600) -> submenu:", page.evaluate(SUBVIS), "expanded:", page.evaluate(EXPANDED))
    page.close()
    page = fresh(ctx)
    tab_to(page, has("More Shop pages"))
    page.keyboard.press("Enter"); page.wait_for_timeout(700)
    out("KEYBOARD open via 'More Shop pages' + Enter -> submenu:", len(page.evaluate(SUBVIS)))
    page.keyboard.press("Escape"); page.wait_for_timeout(700)
    out("  Escape -> submenu:", page.evaluate(SUBVIS), "expanded:", page.evaluate(EXPANDED), "active:", active(page))
    page.keyboard.press("Enter"); page.wait_for_timeout(700)
    out("  Enter again on", active(page), "-> submenu:", len(page.evaluate(SUBVIS)), "expanded:", page.evaluate(EXPANDED))
    page.keyboard.press("Enter"); page.wait_for_timeout(700)
    out("  Enter again (toggle) -> submenu:", len(page.evaluate(SUBVIS)), "expanded:", page.evaluate(EXPANDED))
    page.keyboard.press("Enter"); page.wait_for_timeout(700)
    out("  Enter (reopen) -> submenu:", len(page.evaluate(SUBVIS)))
    trail = []
    for i in range(12):
        page.keyboard.press("Tab"); trail.append(active(page))
    page.wait_for_timeout(600)
    out("  Tab x12 out through the submenu:", trail, "-> submenu:", page.evaluate(SUBVIS), "expanded:", page.evaluate(EXPANDED))
    page.close()


def t_more_open(ctx):
    out("\n=== more-submenu-open")
    page = fresh(ctx)
    out("MOUSE hover More at", hover(page, more_item(page)), "-> submenu:", page.evaluate(SUBVIS))
    page.screenshot(path=os.path.join(SHOT, "a_more_hover.png"))
    xy = mclick(page, more_item(page)); page.wait_for_timeout(600)
    out("  click on More ->", page.url, "submenu:", len(page.evaluate(SUBVIS)))
    page.close()
    page = fresh(ctx)
    a, trail = tab_to(page, has('"More"'))
    out("KEYBOARD Tab x%d -> %s" % (len(trail), a))
    out("  More element:", page.evaluate("document.activeElement.outerHTML.slice(0,200)"))
    for k in ["Enter", "Space", "ArrowDown", "ArrowRight", "ArrowUp"]:
        page.keyboard.press(k); page.wait_for_timeout(600)
        out(f"  {k} -> submenu: {page.evaluate(SUBVIS)} active: {active(page)} url: {page.url}")
    nxt = []
    for i in range(4):
        page.keyboard.press("Tab"); nxt.append(active(page))
    out("  next Tabs:", nxt, "submenu:", page.evaluate(SUBVIS))
    page.close()


def t_more_link(ctx):
    out("\n=== more-submenu-link")
    page = fresh(ctx)
    hover(page, more_item(page))
    cs = page.locator("wix-dropdown-menu a[href$='/customer-service']:visible")
    out("  customer-service links after hover (all / visible):", page.locator("a[href$='/customer-service']").count(), cs.count(),
        page.evaluate("[...document.querySelectorAll('a[href$=\\'/customer-service\\']')].map(a=>JSON.stringify(a.getBoundingClientRect())+' ti='+a.getAttribute('tabindex')+' hidden-ancestor='+!!a.closest('[aria-hidden=true]'))"))
    xy = mclick(page, cs.first); page.wait_for_timeout(3000)
    out("MOUSE hover More, click 'Customer Service' at", xy, "-> url:", page.url, "title:", page.title())
    page.close()
    page = fresh(ctx)
    out("KEYBOARD: links to /customer-service in DOM before any interaction:",
        page.evaluate("document.querySelectorAll('a[href$=\"/customer-service\"]').length"))
    seq = []
    for i in range(70):
        page.keyboard.press("Tab"); seq.append(active(page))
    hit = [s for s in seq if s and ("customer-service" in s or "Customer Service" in s)]
    out("  full Tab pass (70 presses) stops naming Customer Service:", hit)
    page.close()
    page = fresh(ctx)
    tab_to(page, has('"More"'))
    page.keyboard.press("Enter"); page.wait_for_timeout(600)
    page.keyboard.press("Tab")
    out("  Tab to More, Enter, Tab ->", active(page), "url:", page.url)
    page.close()


def t_about(ctx):
    out("\n=== nav-about-link")
    page = fresh(ctx)
    xy = mclick(page, page.locator("wix-dropdown-menu a[href$='/about-as']").first); page.wait_for_timeout(3000)
    out("MOUSE click 'About AS' at", xy, "-> url:", page.url, "title:", page.title())
    page.close()
    page = fresh(ctx)
    a, trail = tab_to(page, lambda s: "about-as" in s and "About AS" in s)
    page.keyboard.press("Enter"); page.wait_for_timeout(3000)
    out("KEYBOARD Tab x%d -> %s, Enter -> url: %s title: %s" % (len(trail), a, page.url, page.title()))
    page.close()


def t_login_open_close(ctx):
    out("\n=== login-dialog-open / login-dialog-close")
    page = fresh(ctx)
    xy = mclick(page, page.locator("button", has_text="Log In").first); page.wait_for_timeout(2500)
    out("MOUSE click 'Log In' at", xy, "-> dialogs:", page.evaluate(DIALOGS), "active:", active(page))
    page.screenshot(path=os.path.join(SHOT, "a_login.png"))
    close = page.locator("[role=dialog] button[aria-label*='lose'], [aria-modal=true] button[aria-label*='lose']").first
    out("  close button:", close.evaluate("e=>e.outerHTML.slice(0,200)") if close.count() else None)
    if close.count():
        xy = mclick(page, close); page.wait_for_timeout(1200)
        out("MOUSE click close (X) at", xy, "-> dialogs:", page.evaluate(DIALOGS))
    page.close()
    page = fresh(ctx)
    a, trail = tab_to(page, has('"Log In"'))
    page.keyboard.press("Enter"); page.wait_for_timeout(2500)
    out("KEYBOARD Tab x%d -> %s, Enter -> dialogs: %s active: %s" % (len(trail), a, page.evaluate(DIALOGS), active(page)))
    trail = []
    for i in range(12):
        page.keyboard.press("Tab"); trail.append(active(page))
    out("  Tab x12 inside dialog:", trail)
    page.keyboard.press("Escape"); page.wait_for_timeout(1200)
    out("  Escape -> dialogs:", page.evaluate(DIALOGS), "active:", active(page))
    page.close()
    page = fresh(ctx)
    tab_to(page, has('"Log In"'))
    page.keyboard.press("Enter"); page.wait_for_timeout(2500)
    a, trail = tab_to(page, lambda s: "lose" in s, n=15, key="Shift+Tab")
    out("KEYBOARD (route 2) open, Shift+Tab x%d -> %s" % (len(trail), a))
    if a:
        page.keyboard.press("Enter"); page.wait_for_timeout(1200)
        out("  Enter on close -> dialogs:", page.evaluate(DIALOGS), "active:", active(page))
    page.close()


def t_cart_open_close(ctx):
    out("\n=== cart-panel-open / cart-panel-close")
    page = fresh(ctx)
    xy = mclick(page, page.locator("a[data-hook=cart-icon-button]")); page.wait_for_timeout(2500)
    out("MOUSE click cart icon at", xy, "-> dialogs:", page.evaluate(DIALOGS), "url:", page.url, "active:", active(page))
    page.screenshot(path=os.path.join(SHOT, "a_cart.png"))
    closers = page.evaluate("[...document.querySelectorAll('button')].filter(b=>{const r=b.getBoundingClientRect();return r.width>0&&/close|back|continue/i.test((b.getAttribute('aria-label')||'')+b.innerText)}).map(b=>b.outerHTML.slice(0,160))")
    out("  visible close-like buttons:", closers)
    close = page.locator("button[aria-label*='lose' i]:visible, button[data-hook*='close' i]:visible").first
    if close.count():
        xy = mclick(page, close); page.wait_for_timeout(1500)
        out("MOUSE click close at", xy, "-> dialogs:", page.evaluate(DIALOGS))
    page.close()
    page = fresh(ctx)
    a, trail = tab_to(page, has("cart-page"), n=90)
    page.keyboard.press("Enter"); page.wait_for_timeout(2500)
    out("KEYBOARD Tab x%d -> %s, Enter -> dialogs: %s url: %s active: %s" % (len(trail), a, page.evaluate(DIALOGS), page.url, active(page)))
    trail = []
    for i in range(8):
        page.keyboard.press("Tab"); trail.append(active(page))
    out("  Tab x8 inside panel:", trail)
    page.keyboard.press("Escape"); page.wait_for_timeout(1500)
    out("  Escape -> dialogs:", page.evaluate(DIALOGS), "active:", active(page))
    page.close()
    page = fresh(ctx)
    tab_to(page, has("cart-page"))
    page.keyboard.press("Enter"); page.wait_for_timeout(2500)
    a, trail = tab_to(page, lambda s: "lose" in s or "Back" in s or "Continue" in s, n=10)
    out("KEYBOARD (route 2) open, Tab x%d -> %s" % (len(trail), a))
    if a:
        page.keyboard.press("Enter"); page.wait_for_timeout(1500)
        out("  Enter -> dialogs:", page.evaluate(DIALOGS), "active:", active(page))
    page.close()


def t_search(ctx):
    out("\n=== site-search")
    page = fresh(ctx)
    inp = page.locator("input[name=q]")
    xy = mclick(page, inp)
    page.keyboard.type("shoe", delay=80); page.wait_for_timeout(1500)
    out("MOUSE click search box at", xy, "typed 'shoe' -> value:", inp.input_value(), "active:", active(page))
    btn = page.locator("button[type=submit][aria-label='Search...']")
    xy = mclick(page, btn); page.wait_for_timeout(3500)
    out("MOUSE click search button at", xy, "-> url:", page.url, "title:", page.title())
    page.close()
    page = fresh(ctx)
    a, trail = tab_to(page, lambda s: s.startswith("INPUT") and "Search" in s)
    page.keyboard.type("shoe", delay=80); page.wait_for_timeout(1500)
    out("KEYBOARD Tab x%d -> %s, typed 'shoe' -> value: %s" % (len(trail), a, page.locator("input[name=q]").input_value()))
    page.keyboard.press("Enter"); page.wait_for_timeout(3500)
    out("  Enter -> url:", page.url, "title:", page.title())
    page.close()
    page = fresh(ctx)
    tab_to(page, lambda s: s.startswith("INPUT") and "Search" in s)
    page.keyboard.type("shoe", delay=80); page.wait_for_timeout(1000)
    a, trail = tab_to(page, lambda s: s.startswith("BUTTON") and '"Search..."' in s, n=4)
    out("KEYBOARD (route 2) Tab x%d ->" % len(trail), trail)
    page.keyboard.press("Enter"); page.wait_for_timeout(3500)
    out("  Enter on search button -> url:", page.url)
    page.close()


def t_carousel(ctx):
    out("\n=== products-carousel-next / products-carousel-previous")
    page = fresh(ctx)
    nxt = page.locator("button[aria-label='Next Product']")
    prv = page.locator("button[aria-label='Previous Product']")
    nxt.scroll_into_view_if_needed(); page.wait_for_timeout(500)
    out("MOUSE visible products before:", page.evaluate(VISPROD))
    mclick(page, nxt); page.wait_for_timeout(1500)
    out("  click Next Product -> visible:", page.evaluate(VISPROD))
    mclick(page, prv); page.wait_for_timeout(1500)
    out("  click Previous Product -> visible:", page.evaluate(VISPROD))
    out("  buttons:", nxt.evaluate("e=>e.outerHTML.slice(0,160)"), prv.evaluate("e=>e.outerHTML.slice(0,160)"))
    page.close()
    # KEYBOARD route A: reverse Tab from page start reaches Next Product without passing the product links
    page = fresh(ctx)
    a, trail = tab_to(page, has("Next Product"), n=45, key="Shift+Tab")
    out("KEYBOARD Shift+Tab x%d from page start -> %s" % (len(trail), a))
    out("  stops:", trail)
    if a:
        out("  visible products before:", page.evaluate(VISPROD))
        page.keyboard.press("Enter"); page.wait_for_timeout(1500)
        out("  Enter on Next Product -> visible:", page.evaluate(VISPROD), "active:", active(page))
        page.keyboard.press("Space"); page.wait_for_timeout(1500)
        out("  Space on Next Product -> visible:", page.evaluate(VISPROD), "active:", active(page))
        b2, trail2 = tab_to(page, has("Previous Product"), n=60, key="Shift+Tab")
        out("  Shift+Tab x%d -> %s (stops: %s)" % (len(trail2), b2, trail2))
        if b2:
            out("  visible products now:", page.evaluate(VISPROD))
            page.keyboard.press("Enter"); page.wait_for_timeout(1500)
            out("  Enter on Previous Product -> visible:", page.evaluate(VISPROD), "active:", active(page))
            page.keyboard.press("Enter"); page.wait_for_timeout(1500)
            out("  Enter again -> visible:", page.evaluate(VISPROD))
    page.close()
    # KEYBOARD route B: forward Tab (passes the product links, which scroll the strip)
    page = fresh(ctx)
    a, trail = tab_to(page, has("Next Product"), n=130)
    out("KEYBOARD forward Tab x%d -> %s" % (len(trail), a))
    out("  stops inside slider:", [t for t in trail if "product-page" in (t or "") or "Product" in (t or "")])
    out("  visible products at this point:", page.evaluate(VISPROD))
    if a:
        page.keyboard.press("Enter"); page.wait_for_timeout(1500)
        out("  Enter on Next Product -> visible:", page.evaluate(VISPROD), "active:", active(page))
    page.close()
    # KEYBOARD route C: arrow keys on the focusable group
    page = fresh(ctx)
    a, trail = tab_to(page, lambda s: s.startswith("DIV[role=group]"))
    out("KEYBOARD (arrow route) Tab x%d -> %s; visible %s" % (len(trail), a, page.evaluate(VISPROD)))
    if a:
        page.keyboard.press("ArrowRight"); page.wait_for_timeout(1500)
        out("  ArrowRight -> visible:", page.evaluate(VISPROD), "active:", active(page))
        page.keyboard.press("ArrowLeft"); page.wait_for_timeout(1500)
        out("  ArrowLeft -> visible:", page.evaluate(VISPROD), "active:", active(page))
    page.close()


def t_product(ctx):
    out("\n=== product-link")
    page = fresh(ctx)
    link = page.locator("a[href$='/recycled-ocean-plastic-transparent-phone-case']").nth(1)
    out("  product name link:", link.evaluate("e=>e.outerHTML.slice(0,200)"))
    xy = mclick(page, link); page.wait_for_timeout(3500)
    out("MOUSE click product name 'Recycled Ocean Plastic...' at", xy, "-> url:", page.url, "title:", page.title())
    page.close()
    page = fresh(ctx)
    a, trail = tab_to(page, lambda s: "recycled-ocean" in s and '"Recycled' in s)
    page.keyboard.press("Enter"); page.wait_for_timeout(3500)
    out("KEYBOARD Tab x%d -> %s, Enter -> url: %s title: %s" % (len(trail), a, page.url, page.title()))
    page.close()


CONTACT = [("Test User", "input[name=name]"), ("test.user@example.com", "footer input[name=email] >> nth=0"),
           ("5550100", "input[name=phone]"), ("Synthetic test message", "footer textarea")]


def t_contact(ctx):
    out("\n=== contact-form-submit")
    page = fresh(ctx)
    posts = form_posts(page)
    for val, sel in CONTACT:
        loc = page.locator(sel).first
        mclick(page, loc)
        page.keyboard.type(val)
    out("MOUSE filled values:", [page.locator(s).first.input_value() for _, s in CONTACT])
    page.screenshot(path=os.path.join(SHOT, "a_contact.png"))
    n0 = len(safety.LOG); posts.clear()
    xy = mclick(page, page.locator("footer button", has_text="Submit").first); page.wait_for_timeout(3000)
    page.screenshot(path=os.path.join(SHOT, "a_contact_after.png"))
    out("  dialogs after click:", page.evaluate(DIALOGS), "active:", active(page))
    out("MOUSE click Submit at", xy, "-> non-GET requests (all aborted) during submit:", posts)
    out("  field aria-invalid after:", page.evaluate("[...document.querySelectorAll('footer input, footer textarea')].map(e=>e.name+':'+e.getAttribute('aria-invalid'))"))
    out("  safety aborts during submit:", [l[:200] for l in safety.LOG[n0:] if "tpgarcdemo" in l])
    out("  visible messages:", page.evaluate("[...document.querySelectorAll('footer [role=alert], footer [aria-live]')].map(e=>e.innerText.slice(0,80))"))
    page.close()
    page = fresh(ctx)
    posts = form_posts(page)
    a, trail = tab_to(page, lambda s: s.startswith("INPUT") and "comp-jtsl39nu" in s)
    out("KEYBOARD Tab x%d -> %s" % (len(trail), a))
    order = []
    for val, _ in CONTACT:
        order.append(active(page))
        page.keyboard.type(val)
        page.keyboard.press("Tab")
    out("  fields in order:", order, "then:", active(page))
    out("  values:", [page.locator(s).first.input_value() for _, s in CONTACT])
    n0 = len(safety.LOG); posts.clear()
    page.keyboard.press("Enter")
    for t in (300, 1000, 1700):
        page.wait_for_timeout(t)
        out(f"  +{t}ms after Enter: dialogs={page.evaluate(DIALOGS)} active={active(page)} scrollY={page.evaluate('scrollY')}")
    page.screenshot(path=os.path.join(SHOT, "k_contact_after.png"))
    out("  dialogs after Enter:", page.evaluate(DIALOGS), "active:", active(page))
    out("  Enter on Submit -> non-GET requests (all aborted) during submit:", posts)
    out("  field aria-invalid after:", page.evaluate("[...document.querySelectorAll('footer input, footer textarea')].map(e=>e.name+':'+e.getAttribute('aria-invalid'))"))
    out("  safety aborts during submit:", [l[:200] for l in safety.LOG[n0:] if "tpgarcdemo" in l])
    page.close()
    for attempt, key in ((2, "Enter"), (3, "Space")):
        page = fresh(ctx)
        a, trail = tab_to(page, lambda s: s.startswith("INPUT") and "comp-jtsl39nu" in s)
        for val, _ in CONTACT:
            page.keyboard.type(val)
            page.keyboard.press("Tab")
        out(f"KEYBOARD attempt {attempt}: Tab x{len(trail)} to Name, filled 4 fields, focus on {active(page)}; press {key}")
        page.keyboard.press(key)
        for t in (300, 1000, 1700):
            page.wait_for_timeout(t)
            out(f"  +{t}ms: dialogs={page.evaluate(DIALOGS)} active={active(page)} scrollY={page.evaluate('scrollY')}")
        page.close()


TASKS = {"shop-open": t_shop_open, "shop-link": t_shop_link, "shop-close": t_shop_close, "more-open": t_more_open,
         "more-link": t_more_link, "about": t_about, "login": t_login_open_close, "cart": t_cart_open_close,
         "search": t_search, "carousel": t_carousel, "product": t_product, "contact": t_contact}


def main():
    which = sys.argv[1:] or list(TASKS)
    with sync_playwright() as p:
        b = p.chromium.launch()
        out("browser chromium", b.version, "| playwright 1.58.0 | viewport 1280x900 | headless")
        ctx = b.new_context(viewport={"width": 1280, "height": 900})
        safety.install(ctx)
        for t in which:
            try:
                TASKS[t](ctx)
            except Exception as e:
                out("  ERROR in", t, type(e).__name__, str(e).split("\n")[0][:300])
        b.close()
    out("\nSAFETY LOG (beacons/telemetry counted, others listed):")
    beacon = ("frog.wix", "panorama", "collect", "sentry", "cdn-cgi/rum")
    out("  aborted telemetry/beacons:", sum(1 for l in safety.LOG if any(k in l for k in beacon)))
    seen = set()
    for l in safety.LOG:
        if any(k in l for k in beacon):
            continue
        key = l.split("?")[0][:120]
        if key in seen:
            continue
        seen.add(key)
        out("  ", l[:220])
    out("audited_at", datetime.datetime.utcnow().isoformat() + "Z")


if __name__ == "__main__":
    main()
