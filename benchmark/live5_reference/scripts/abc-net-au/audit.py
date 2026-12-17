"""Reference keyboard audit for https://www.abc.net.au/ (hand-written).

Each task: (a) mouse on a fresh page, (b) keyboard-only on a fresh page.
Keyboard runs use only page.keyboard.press / keyboard.type. No element.focus()
or element.click() via script. Safety routing in safety.py.
"""
import sys, datetime, time
from urllib.parse import urlparse, parse_qs
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import safety
from playwright.sync_api import sync_playwright

URL = "https://www.abc.net.au/"

AE = """() => {let e=document.activeElement; if(!e) return null; const r=e.getBoundingClientRect();
 return {tag:e.tagName, id:e.id, cls:(e.className||'').toString().slice(0,80), role:e.getAttribute('role'), exp:e.getAttribute('aria-expanded'),
 text:(e.innerText||e.value||e.getAttribute('aria-label')||'').trim().replace(/\\s+/g,' ').slice(0,60), href:e.getAttribute('href'),
 x:Math.round(r.x), y:Math.round(r.y), inDialog: !!e.closest('[role=dialog]'), checked: e.checked===undefined? null : e.checked}}"""


def P(*a):
    print(*a, flush=True)


def fresh(browser, url=URL):
    """Every run gets its own new browser context (no shared cookies/localStorage)."""
    ctx = safety.new_context(browser)
    pg = ctx.new_page()
    pg.goto(url, wait_until="domcontentloaded", timeout=60000)
    pg.wait_for_timeout(5000)
    return pg


def ae(pg):
    try:
        return pg.evaluate(AE)
    except Exception as e:
        return {"err": str(e)[:100]}


def press_until(pg, key, pred, n=60, wait=90, label=""):
    for i in range(1, n + 1):
        pg.keyboard.press(key)
        pg.wait_for_timeout(wait)
        a = ae(pg)
        if isinstance(a, dict) and "err" not in a and pred(a):
            P(f"    [{label}] {key} x{i} -> focus {a}")
            return i
    P(f"    [{label}] {key} x{n}: target never focused; last focus {ae(pg)}")
    return None


def wait_nav(pg, old, ms=15000):
    t0 = time.time()
    while time.time() - t0 < ms / 1000:
        if pg.url != old:
            try:
                pg.wait_for_load_state("domcontentloaded", timeout=15000)
            except Exception:
                pass
            return pg.url
        pg.wait_for_timeout(200)
    return pg.url


def mclick(pg, loc):
    loc.scroll_into_view_if_needed()
    bb = loc.bounding_box()
    pg.mouse.click(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)


# ---------------------------------------------------------------- search
def task_search(ctx):
    P("\n=== TASK site-search: header 'Search the ABC' combobox -> results for 'bushfire' ===")
    pg = fresh(ctx)
    P("  MOUSE:")
    inp = pg.locator("#abc-search-input")
    mclick(pg, inp)
    pg.wait_for_timeout(400)
    pg.keyboard.type("bushfire", delay=50)
    pg.wait_for_timeout(2000)
    sugg = pg.evaluate("""() => [...document.querySelectorAll('[role=listbox] [role=option], [role=option]')].filter(o=>o.getBoundingClientRect().width>0).map(o=>o.innerText.trim().replace(/\\s+/g,' ').slice(0,60))""")
    P("   suggestions after typing:", sugg[:8], "combobox aria-expanded:", inp.get_attribute("aria-expanded"))
    btns = pg.evaluate("""() => [...document.querySelectorAll('form[role=search] button, [data-component=AutoCompleteSearchBoxNext] button')].map(b=>[b.innerText.trim()||b.getAttribute('aria-label'), b.getBoundingClientRect().width>0])""")
    P("   search-related buttons (text, visible):", btns)
    old = pg.url
    # no visible submit button at this width: a mouse user picks the 'search for' option if present, otherwise presses Enter
    opt = pg.locator("[role=option]:visible").filter(has_text="bushfire")
    used = None
    if opt.count():
        first_txt = opt.first.inner_text().strip().replace("\n", " ")[:60]
        mclick(pg, opt.first)
        used = f"clicked suggestion {first_txt!r}"
    else:
        pg.keyboard.press("Enter")
        used = "Enter (no clickable suggestion/submit button visible)"
    url = wait_nav(pg, old)
    pg.wait_for_timeout(2500)
    P(f"   submit via {used}: url={url} params={parse_qs(urlparse(url).query)} title={pg.title()!r}")
    murl = url
    mouse_ok = urlparse(url).hostname == "www.abc.net.au" and url != URL
    P("   MOUSE RESULT:", "completed" if mouse_ok else "failed")
    pg.context.close()

    pg = fresh(ctx)
    P("  KEYBOARD:")
    P("   initial focus:", ae(pg))
    n = press_until(pg, "Tab", lambda a: a["id"] == "abc-search-input", label="reach search input")
    pg.keyboard.type("bushfire", delay=50)
    pg.wait_for_timeout(2000)
    P("   after typing, aria-expanded:", pg.evaluate("document.querySelector('#abc-search-input').getAttribute('aria-expanded')"))
    old = pg.url
    pg.keyboard.press("Enter")
    url = wait_nav(pg, old)
    pg.wait_for_timeout(2500)
    P(f"   after Enter: url={url} params={parse_qs(urlparse(url).query)} title={pg.title()!r}")
    pg.wait_for_timeout(2000)
    P("   results page text sample:", pg.evaluate("(document.querySelector('main')||document.body).innerText.replace(/\\s+/g,' ').slice(0,300)"))
    P("   KEYBOARD RESULT:", "passable" if urlparse(url).hostname == "www.abc.net.au" and "bushfire" in url else "failed")
    # second keyboard variant: arrow into the suggestion list
    pg.context.close()
    pg = fresh(ctx)
    P("   keyboard variant: ArrowDown into suggestions")
    press_until(pg, "Tab", lambda a: a["id"] == "abc-search-input", label="reach search input")
    pg.keyboard.type("bushfire", delay=50)
    pg.wait_for_timeout(2000)
    pg.keyboard.press("ArrowDown")
    pg.wait_for_timeout(300)
    P("   after ArrowDown focus:", ae(pg), "aria-activedescendant:", pg.evaluate("document.querySelector('#abc-search-input').getAttribute('aria-activedescendant')"))
    old = pg.url
    pg.keyboard.press("Enter")
    url = wait_nav(pg, old)
    P(f"   Enter on highlighted suggestion -> url={url}")
    pg.context.close()


# ---------------------------------------------------------------- More menu
MENU_VIS = """() => {const m=document.querySelector('[data-component=MastheadMenu]'); if(!m) return 'none'; const r=m.getBoundingClientRect(); const cs=getComputedStyle(m); return {h:Math.round(r.height), vis:cs.visibility, disp:cs.display, toggle:(document.querySelector('[data-testid=toggleButton]')||{}).innerText}}"""


def task_more_menu(ctx):
    P("\n=== TASK more-menu: 'More' toggle in news nav -> 'Health' section (/news/health) ===")
    pg = fresh(ctx)
    P("  MOUSE:")
    P("   menu before:", pg.evaluate(MENU_VIS))
    tb = pg.locator("[data-testid=toggleButton]").first
    mclick(pg, tb)
    pg.wait_for_timeout(900)
    P("   menu after click 'More':", pg.evaluate(MENU_VIS))
    link = pg.locator("[data-component=MastheadMenu] a[href='/news/health']").first
    P("   Health link visible:", link.is_visible())
    old = pg.url
    mclick(pg, link)
    url = wait_nav(pg, old)
    P(f"   after click Health: url={url} title={pg.title()!r}")
    P("   MOUSE RESULT:", "completed" if urlparse(url).path.rstrip('/') == "/news/health" else "failed")
    pg.context.close()

    pg = fresh(ctx)
    P("  KEYBOARD:")
    press_until(pg, "Tab", lambda a: a.get("text") == "More" and a["tag"] == "BUTTON" and "toggle" in a["cls"].lower() or (a.get("text") == "More" and a["tag"] == "BUTTON" and a["x"] < 960), label="reach More toggle")
    P("   toggle attrs:", pg.evaluate("(() => {const b=document.querySelector('[data-testid=toggleButton]'); return [b.getAttribute('aria-expanded'), b.getAttribute('aria-controls'), b.getAttribute('role')]})()"))
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(900)
    P("   after Enter:", pg.evaluate(MENU_VIS), "focus:", ae(pg))
    m = press_until(pg, "Tab", lambda a: a["href"] == "/news/health", n=40, label="Tab to Health")
    if m:
        old = pg.url
        pg.keyboard.press("Enter")
        url = wait_nav(pg, old)
        P(f"   after Enter on Health: url={url} title={pg.title()!r}")
        P("   KEYBOARD RESULT:", "passable" if urlparse(url).path.rstrip('/') == "/news/health" else "failed")
    pg.context.close()
    # Escape diagnostic
    pg = fresh(ctx)
    press_until(pg, "Tab", lambda a: a.get("text") == "More" and a["tag"] == "BUTTON" and a["x"] < 960, label="reach More toggle (Esc test)")
    pg.keyboard.press("Space")
    pg.wait_for_timeout(700)
    P("   Space opens:", pg.evaluate(MENU_VIS))
    pg.keyboard.press("Tab"); pg.keyboard.press("Tab")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(700)
    P("   after Tab,Tab,Escape:", pg.evaluate(MENU_VIS), "focus:", ae(pg))
    pg.context.close()


# ---------------------------------------------------------------- colour scheme listbox (inside More panel)
THEME = """() => ({bodyScheme: document.body.getAttribute('data-scheme'), colorScheme: getComputedStyle(document.body).colorScheme,
 stored: localStorage.getItem('abc:news:preferences:scheme'), sel:((document.querySelector('[aria-controls=darkModeControl-menu]')||{}).innerText||'').replace(/\\s+/g,' ')})"""


def task_theme(ctx):
    P("\n=== TASK colour-scheme: More panel 'Follow system settings' listbox -> 'Always dark' ===")
    pg = fresh(ctx)
    P("  MOUSE:")
    P("   theme before:", pg.evaluate(THEME))
    mclick(pg, pg.locator("[data-testid=toggleButton]").first)
    pg.wait_for_timeout(900)
    cb = pg.locator("[aria-controls=darkModeControl-menu]").first
    P("   combobox:", cb.evaluate("e=>e.outerHTML.replace(/<svg.*?<\\/svg>/gs,'').slice(0,500)"))
    mclick(pg, cb)
    pg.wait_for_timeout(600)
    P("   listbox options:", pg.evaluate("""() => [...document.querySelectorAll('#darkModeControl-menu [role=option], #darkModeControl-menu li')].map(o=>[o.innerText.trim(), o.getAttribute('aria-selected'), o.getBoundingClientRect().width>0])"""))
    opt = pg.locator("#darkModeControl-menu").get_by_text("Always dark").first
    mclick(pg, opt)
    pg.wait_for_timeout(1000)
    after = pg.evaluate(THEME)
    P("   theme after click 'Always dark':", after)
    P("   MOUSE RESULT:", "completed" if after["bodyScheme"] == "dark" else "failed")
    pg.context.close()

    pg = fresh(ctx)
    P("  KEYBOARD:")
    press_until(pg, "Tab", lambda a: a.get("text") == "More" and a["tag"] == "BUTTON" and a["x"] < 960, label="reach More toggle")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(900)
    n = press_until(pg, "Tab", lambda a: "Follow system settings" in a["text"] or a["role"] == "combobox" and "darkMode" in str(a), n=80, wait=60, label="Tab to colour-scheme combobox")
    if n:
        for k in ["Enter"]:
            pg.keyboard.press(k)
            pg.wait_for_timeout(600)
            P(f"   after {k}: focus {ae(pg)}; options:", pg.evaluate("""() => [...document.querySelectorAll('#darkModeControl-menu [role=option]')].map(o=>[o.innerText.trim(), o.getAttribute('aria-selected'), o.className.slice(0,40), o.getBoundingClientRect().width>0])"""),
              "activedesc:", pg.evaluate("(document.activeElement.getAttribute('aria-activedescendant'))"))
        for i in range(4):
            pg.keyboard.press("ArrowDown" if i < 2 else "ArrowUp")
            pg.wait_for_timeout(250)
            P(f"   arrow {i}: focus {ae(pg)} activedesc:", pg.evaluate("document.activeElement.getAttribute('aria-activedescendant')"))
        # navigate to Always dark: press Home then ArrowDown as needed until focused/active option text is 'Always dark'
        def cur():
            return pg.evaluate("""() => {const a=document.activeElement; const id=a.getAttribute('aria-activedescendant'); const o=id?document.getElementById(id):a; return o? o.innerText.trim():null}""")
        for i in range(6):
            if cur() == "Always dark":
                break
            pg.keyboard.press("ArrowDown")
            pg.wait_for_timeout(250)
        P("   current option before select:", cur())
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(1000)
        after = pg.evaluate(THEME)
        P("   theme after Enter:", after, "focus:", ae(pg))
        P("   KEYBOARD RESULT:", "passable" if after["bodyScheme"] == "dark" else "failed")
    pg.context.close()


# ---------------------------------------------------------------- More from ABC drawer
def task_drawer(ctx):
    P("\n=== TASK abc-drawer: 'More from ABC' drawer -> 'ABC News' accordion -> 'More Topics' (/news/topics) ===")
    pg = fresh(ctx)
    P("  MOUSE:")
    db = pg.locator("button[aria-controls=menu-drawer-content]").first
    mclick(pg, db)
    pg.wait_for_timeout(1000)
    P("   drawer open:", pg.evaluate("(() => {const d=document.querySelector('#menu-drawer'); return d? [d.getAttribute('aria-modal'), d.getBoundingClientRect().width>0]: null})()"))
    acc = pg.locator("#menu-drawer button[aria-expanded]", has_text="ABC News").first
    mclick(pg, acc)
    pg.wait_for_timeout(800)
    P("   accordion expanded:", acc.get_attribute("aria-expanded"))
    link = pg.locator("#menu-drawer a", has_text="More Topics").first
    old = pg.url
    mclick(pg, link)
    url = wait_nav(pg, old)
    P(f"   after click More Topics: url={url} title={pg.title()!r}")
    P("   MOUSE RESULT:", "completed" if urlparse(url).path.rstrip('/') == "/news/topics" else "failed")
    pg.context.close()

    pg = fresh(ctx)
    P("  KEYBOARD:")
    press_until(pg, "Tab", lambda a: a["text"] == "More from ABC", label="reach drawer button")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(1000)
    P("   after Enter: focus", ae(pg), "drawer:", pg.evaluate("(() => {const d=document.querySelector('#menu-drawer'); return d? d.getBoundingClientRect().width>0: null})()"))
    n = press_until(pg, "Tab", lambda a: a["tag"] == "BUTTON" and a["text"] == "ABC News" and a["inDialog"], n=20, label="Tab to 'ABC News' accordion")
    if n:
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(800)
        P("   after Enter on accordion: focus", ae(pg))
        m = press_until(pg, "Tab", lambda a: a["text"] == "More Topics", n=30, label="Tab to More Topics")
        if m:
            old = pg.url
            pg.keyboard.press("Enter")
            url = wait_nav(pg, old)
            P(f"   after Enter: url={url} title={pg.title()!r}")
            P("   KEYBOARD RESULT:", "passable" if urlparse(url).path.rstrip('/') == "/news/topics" else "failed")
    pg.context.close()
    # focus containment / Escape diagnostic
    pg = fresh(ctx)
    press_until(pg, "Tab", lambda a: a["text"] == "More from ABC", label="reach drawer button (Esc test)")
    pg.keyboard.press("Enter"); pg.wait_for_timeout(900)
    outs = 0
    for i in range(40):
        pg.keyboard.press("Tab"); pg.wait_for_timeout(40)
        a = ae(pg)
        if not a.get("inDialog"):
            outs += 1
    P(f"   40 Tabs inside open drawer: focus left the drawer {outs} times")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(1200)
    P("   after Escape: drawer state:", pg.evaluate("(() => {const d=document.querySelector('#menu-drawer'); if(!d) return 'removed'; const r=d.getBoundingClientRect(); const cs=getComputedStyle(d); return {x:Math.round(r.x), right:Math.round(r.right), w:Math.round(r.width), vis:cs.visibility, disp:cs.display, btnExpanded: document.querySelector('button[aria-controls=menu-drawer-content]').getAttribute('aria-expanded')}})()"), "focus:", ae(pg))
    pg.context.close()


# ---------------------------------------------------------------- region preference
REGION = """() => {const t=[...document.querySelectorAll('main button')].map(b=>(b.innerText||b.getAttribute('aria-label')||'').trim().replace(/\\s+/g,' ')).filter(x=>x).slice(0,4);
 const nb=document.querySelector('[data-component=NotificationBox]'); const dlg=document.querySelector('[role=dialog][aria-modal=true] input[type=radio]');
 const ls={}; for (const k of Object.keys(localStorage)) if(/region|state|location|pref|topstor/i.test(k)) ls[k]=localStorage.getItem(k).slice(0,80);
 const h=[...document.querySelectorAll('main h3, main h2')].slice(0,3).map(x=>x.innerText.trim().slice(0,60));
 return {mainButtons:t, notificationBox: !!nb, dialogOpen: !!dlg && dlg.getBoundingClientRect().width>=0 && !!dlg.closest('[role=dialog]').getBoundingClientRect().width, ls, headings:h}}"""


def task_region(ctx):
    P("\n=== TASK top-stories-region: 'Select Region' dialog -> Victoria -> Top Stories localised ===")
    pg = fresh(ctx)
    P("  MOUSE:")
    P("   before:", pg.evaluate(REGION))
    mclick(pg, pg.locator("main button", has_text="Select Region").first)
    pg.wait_for_timeout(900)
    P("   dialog radios:", pg.evaluate("""() => [...document.querySelectorAll('[role=dialog] input[type=radio]')].map(r=>[r.value, r.checked, r.labels[0] && r.labels[0].innerText.trim(), getComputedStyle(r).opacity, r.getBoundingClientRect().width])"""))
    P("   save button:", pg.evaluate("""() => [...document.querySelectorAll('[role=dialog] button[type=submit]')].map(b=>[b.innerText.trim(), b.getBoundingClientRect().width, getComputedStyle(b).visibility, b.className.slice(0,60)])"""))
    mclick(pg, pg.locator("[role=dialog] label", has_text="Victoria").first)
    pg.wait_for_timeout(2500)
    after = pg.evaluate(REGION)
    P("   after click 'Victoria':", after)
    mouse_ok = any("VIC" in x for x in after["mainButtons"])
    P("   MOUSE RESULT:", "completed" if mouse_ok else "failed")
    pg.context.close()
    pg = fresh(ctx)
    P("  KEYBOARD:")
    P("   before:", pg.evaluate(REGION))
    press_until(pg, "Tab", lambda a: a["text"] == "Select Region", label="reach Select Region")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(900)
    P("   after Enter: focus", ae(pg))
    n = press_until(pg, "Tab", lambda a: a["tag"] == "INPUT" and a["inDialog"], n=10, label="Tab into radio group")
    log = []
    if n:
        # arrow through the radio group towards 'vic'
        for i in range(10):
            a = ae(pg)
            val = pg.evaluate("document.activeElement.value")
            st = pg.evaluate(REGION)
            log.append((i, val, a.get("checked"), a.get("inDialog"), st["mainButtons"][:2]))
            if val == "vic" or not a.get("inDialog"):
                break
            pg.keyboard.press("ArrowDown")
            pg.wait_for_timeout(1200)
    for l in log:
        P("    radio step", l)
    a = ae(pg)
    P("   focus now:", a)
    P("   (arrow keys move the checked radio but nothing is applied yet; dialog still open:", pg.evaluate(REGION)["dialogOpen"], ")")
    pg.keyboard.press("Space")
    pg.wait_for_timeout(1500)
    P("   after Space on checked 'vic':", pg.evaluate(REGION)["mainButtons"][:2], "dialogOpen:", pg.evaluate(REGION)["dialogOpen"])
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(2000)
    st = pg.evaluate(REGION)
    P("   after Enter on 'vic' radio (implicit form submit):", st, "focus:", ae(pg))
    P("   KEYBOARD RESULT:", "passable" if any("VIC" in x for x in st["mainButtons"]) else "failed")
    pg.context.close()

    pg = fresh(ctx)
    P("  KEYBOARD route 2 (Save preferences button) + Escape diagnostic:")
    press_until(pg, "Tab", lambda a: a["text"] == "Select Region", label="reach Select Region")
    pg.keyboard.press("Enter"); pg.wait_for_timeout(900)
    pg.keyboard.press("Escape"); pg.wait_for_timeout(900)
    P("   Escape in dialog -> dialogOpen:", pg.evaluate(REGION)["dialogOpen"], "focus:", ae(pg))
    press_until(pg, "Tab", lambda a: a["tag"] == "INPUT" and a["inDialog"], n=10, label="Tab into radio group")
    for i in range(6):
        pg.keyboard.press("ArrowDown"); pg.wait_for_timeout(300)
    P("   radio now:", pg.evaluate("document.activeElement.value"))
    press_until(pg, "Tab", lambda a: "Save preferences" in a["text"], n=5, label="Tab to Save preferences")
    P("   Save button geometry/clip:", pg.evaluate("(()=>{const e=document.activeElement; const r=e.getBoundingClientRect(); const cs=getComputedStyle(e.parentElement); return {x:Math.round(r.x), y:Math.round(r.y), w:Math.round(r.width), parentClip:cs.clip, parentPos:cs.position, parentClass:e.parentElement.className}})()"))
    pg.keyboard.press("Enter"); pg.wait_for_timeout(2000)
    st = pg.evaluate(REGION)
    P("   after Enter on Save preferences:", st["mainButtons"][:3], "dialogOpen:", st["dialogOpen"], "ls:", st["ls"])
    pg.context.close()


# ---------------------------------------------------------------- Video Shorts carousel
VS = """() => {const ul=document.querySelector('#videoShorts ul'); const cards=[...document.querySelectorAll('#videoShorts li button')];
 const ur=ul.getBoundingClientRect(); const inView=cards.map((c,i)=>{const r=c.getBoundingClientRect(); return (r.left>=ur.left-2 && r.right<=ur.right+2)?i:null}).filter(x=>x!==null);
 const dlg=[...document.querySelectorAll('[role=dialog][aria-modal=true]')].filter(d=>d.getBoundingClientRect().width>0 && /Close video/.test(d.innerText));
 const playing=[...document.querySelectorAll('video')].filter(v=>!v.paused).length;
 return {scrollLeft:Math.round(ul.scrollLeft), inView, videoDialog: dlg.length>0, dialogText: dlg.length? dlg[0].innerText.replace(/\\s+/g,' ').slice(0,160):'', playing}}"""


def task_video(ctx):
    P("\n=== TASK video-shorts: scroll 'Video Shorts' carousel to the 4th video and play it ===")
    pg = fresh(ctx)
    P("  MOUSE:")
    sec = pg.locator("#videoShorts")
    sec.scroll_into_view_if_needed()
    pg.wait_for_timeout(800)
    s0 = pg.evaluate(VS)
    P("   initial:", s0)
    titles = pg.evaluate("[...document.querySelectorAll('#videoShorts li button h3')].map(h=>h.innerText.trim())")
    target = 3
    P("   target card #4 title:", titles[target])
    right = pg.locator("#videoShorts button[title='Move right']").first
    for i in range(3):
        if target in pg.evaluate(VS)["inView"]:
            break
        mclick(pg, right)
        pg.wait_for_timeout(900)
        P(f"   after click 'Move right' #{i+1}:", pg.evaluate(VS))
    mclick(pg, pg.locator("#videoShorts li button").nth(target))
    pg.wait_for_timeout(2500)
    s = pg.evaluate(VS)
    P("   after click card #4:", s)
    mouse_ok = s["videoDialog"] and s["playing"] > 0
    P("   MOUSE RESULT:", "completed" if mouse_ok else "failed")
    pg.context.close()

    pg = fresh(ctx)
    P("  KEYBOARD:")
    P("   carousel arrow buttons:", pg.evaluate("""() => [...document.querySelectorAll('#videoShorts button[title]')].map(b=>[b.title, b.tabIndex, b.disabled, b.parentElement.getAttribute('aria-hidden')])"""))
    n = press_until(pg, "Tab", lambda a: a["tag"] == "BUTTON" and a["cls"].startswith("VerticalVideoCard_button"), n=300, wait=30, label="reach first Video Shorts card")
    if n:
        P("   carousel:", pg.evaluate(VS))
        for i in range(target):
            pg.keyboard.press("Tab")
            pg.wait_for_timeout(500)
            P(f"   Tab {i+1}: focus {ae(pg).get('text')!r} carousel {pg.evaluate(VS)}")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(2500)
        s = pg.evaluate(VS)
        P("   after Enter on card #4:", s, "focus:", ae(pg))
        P("   KEYBOARD RESULT:", "passable" if s["videoDialog"] and s["playing"] > 0 else "failed")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(800)
        P("   after Escape:", pg.evaluate(VS), "focus:", ae(pg))
    pg.context.close()


if __name__ == "__main__":
    P("audit start", datetime.datetime.now(datetime.timezone.utc).isoformat())
    with sync_playwright() as p:
        browser = p.chromium.launch()
        P("chromium", browser.version, "viewport 1366x900")
        ctx = browser
        pg = fresh(ctx)
        t = pg.evaluate("document.body.innerText").lower()
        P("home title:", pg.title(), "| bot-challenge text visible:", any(x in t for x in ["verify you are human", "are you a robot", "access denied", "checking your browser"]))
        pg.context.close()
        only = sys.argv[1:] or ["search", "more", "theme", "drawer", "region", "video"]
        fns = {"search": task_search, "more": task_more_menu, "theme": task_theme, "drawer": task_drawer, "region": task_region, "video": task_video}
        for k in only:
            try:
                fns[k](ctx)
            except Exception as e:
                P(f"   !! exception in task {k}: {e!r}"[:600])
        P("\n--- safety log (aborted requests) ---")
        kinds = {}
        for k, d in safety.LOG:
            kinds.setdefault(k, []).append(d)
        for k, v in kinds.items():
            P(f"  {k}: {len(v)}")
            grp = {}
            for x in v:
                m, _, u = x.partition(" ") if k == "ABORT_METHOD" else ("", "", x)
                pu = urlparse(u)
                key = f"{m} {pu.scheme}://{pu.netloc}/{'/'.join(pu.path.split('/')[1:3])}"
                grp[key] = grp.get(key, 0) + 1
            for g, c in sorted(grp.items()):
                P(f"      {c:4d} x {g}")
        browser.close()
    P("audit end", datetime.datetime.now(datetime.timezone.utc).isoformat())
