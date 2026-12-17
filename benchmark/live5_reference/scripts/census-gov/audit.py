"""Reference keyboard audit for https://www.census.gov/ (hand-written).

Each task: (a) mouse on a fresh page, (b) keyboard-only on a fresh page.
Keyboard runs use only page.keyboard.press / keyboard.type. No element.focus()
or element.click() via script. Safety routing in safety.py.
"""
import sys, datetime, time
from urllib.parse import urlparse, parse_qs
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import safety
from playwright.sync_api import sync_playwright

URL = "https://www.census.gov/"
VIEWPORT = {"width": 1366, "height": 900}

AE = """() => {let e=document.activeElement; if(!e) return null; const r=e.getBoundingClientRect();
 return {tag:e.tagName, cls:(e.className||'').toString().slice(0,140), text:(e.innerText||e.value||e.getAttribute('aria-label')||'').trim().replace(/\\s+/g,' ').slice(0,50), href:e.getAttribute('href'), y:Math.round(r.y)}}"""
OV = """() => {const w=document.querySelector('.uscb-header-overlay-wrapper'); if(!w) return 'no-overlay';
 const shown=[...document.querySelectorAll('.uscb-header-overlay-item')].map((i,k)=>!i.className.includes('uscb-hide')?k:null).filter(x=>x!==null);
 return (w.className.includes('uscb-hide')?'wrapper-hidden':'wrapper-shown')+' items='+JSON.stringify(shown)}"""
SC = """() => {const c=document.querySelector('.uscb-header-search-container'); const i=document.querySelector('#data-uscb-header-input');
 return {container_display: c?getComputedStyle(c).display:null, input_visible: i? (i.offsetParent!==null):null}}"""


def P(*a):
    print(*a, flush=True)


def fresh(ctx, url=URL):
    pg = ctx.new_page()
    pg.goto(url, wait_until="domcontentloaded", timeout=60000)
    pg.wait_for_timeout(5000)
    return pg


def ae(pg):
    try:
        return pg.evaluate(AE)
    except Exception as e:
        return f"<eval error {e}>"


def press_until(pg, key, pred, n=60, wait=90, label=""):
    """Press key up to n times until pred(activeElement) is true; return count or None."""
    for i in range(1, n + 1):
        pg.keyboard.press(key)
        pg.wait_for_timeout(wait)
        a = ae(pg)
        if isinstance(a, dict) and pred(a):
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


def header_task(ctx, idx, tab_label, target_text, target_path):
    P(f"\n=== TASK menu-{idx}: '{tab_label}' mega-menu -> '{target_text}' ({target_path}) ===")
    # ---- mouse
    pg = fresh(ctx)
    P("  MOUSE:")
    P("   before hover:", pg.evaluate(OV))
    tab = pg.locator(".uscb-header-mainnav-tab-title", has_text=tab_label).first
    box = tab.bounding_box()
    pg.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    pg.wait_for_timeout(900)
    P("   after hover on tab title:", pg.evaluate(OV))
    link = pg.locator(f".uscb-header-overlay-item-{idx} a", has_text=target_text).first
    P("   target link visible:", link.is_visible())
    lb = link.bounding_box()
    old = pg.url
    pg.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] + 20)
    pg.wait_for_timeout(200)
    pg.mouse.move(lb["x"] + lb["width"] / 2, lb["y"] + lb["height"] / 2, steps=8)
    pg.wait_for_timeout(200)
    pg.mouse.click(lb["x"] + lb["width"] / 2, lb["y"] + lb["height"] / 2)
    url = wait_nav(pg, old)
    P(f"   after click: url={url} title={pg.title()!r}")
    mouse_ok = urlparse(url).path == target_path
    P("   MOUSE RESULT:", "completed" if mouse_ok else "failed")
    pg.close()

    # ---- keyboard
    pg = fresh(ctx)
    P("  KEYBOARD:")
    P("   initial focus after load:", ae(pg))
    n = press_until(pg, "Shift+Tab", lambda a: a["text"] == tab_label and "mainnav-tab-title" in a["cls"], label="reach tab")
    if n is None:
        P("   KEYBOARD RESULT: tab title not reachable")
        pg.close()
        return
    # Tab alone: does focus enter the overlay?
    P("   overlay state while tab title focused:", pg.evaluate(OV))
    pg.keyboard.press("ArrowDown")
    P("   ArrowDown #1 immediately:", ae(pg), pg.evaluate(OV))
    pg.wait_for_timeout(700)
    P("   ArrowDown #1 +700ms:", ae(pg), pg.evaluate(OV))
    a = ae(pg)
    if not (a.get("cls", "").startswith("uscb-header-overlay-item-link")):
        pg.keyboard.press("ArrowDown")
        pg.wait_for_timeout(400)
        P("   ArrowDown #2:", ae(pg), pg.evaluate(OV))
    m = press_until(pg, "Tab", lambda a: a["text"] == target_text and a["href"] and a["href"].endswith(target_path), n=40, label="tab to target")
    if m is None:
        P("   KEYBOARD RESULT: target link not reached in menu")
    else:
        P("   overlay while target focused:", pg.evaluate(OV))
        old = pg.url
        pg.keyboard.press("Enter")
        url = wait_nav(pg, old)
        P(f"   after Enter: url={url} title={pg.title()!r}")
        P("   KEYBOARD RESULT (same control, ArrowDown route):", "passable" if urlparse(url).path == target_path else "failed")
    pg.close()

    # keyboard: Escape behaviour + Tab-only behaviour (diagnostic)
    pg = fresh(ctx)
    P("  KEYBOARD diagnostic (Tab only, no ArrowDown):")
    press_until(pg, "Shift+Tab", lambda a: a["text"] == tab_label and "mainnav-tab-title" in a["cls"], label="reach tab")
    pg.keyboard.press("Tab")
    pg.wait_for_timeout(500)
    P("   Tab from tab title ->", ae(pg), pg.evaluate(OV))
    pg.keyboard.press("Shift+Tab")
    pg.wait_for_timeout(100)
    pg.keyboard.press("ArrowDown"); pg.wait_for_timeout(600); pg.keyboard.press("ArrowDown"); pg.wait_for_timeout(300)
    P("   reopened, focus:", ae(pg), pg.evaluate(OV))
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(600)
    P("   after Escape:", ae(pg), pg.evaluate(OV))
    pg.close()


def search_task(ctx):
    P("\n=== TASK site-search: header 'Search census.gov' -> search results for 'population' ===")
    pg = fresh(ctx)
    P("  MOUSE:")
    P("   search container before:", pg.evaluate(SC))
    d = pg.locator("div.uscb-header-search-input").first
    b = d.bounding_box()
    pg.mouse.click(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2)
    pg.wait_for_timeout(800)
    P("   after click on div:", pg.evaluate(SC), "focus:", ae(pg))
    pg.keyboard.type("population", delay=40)
    pg.wait_for_timeout(1200)
    btn = pg.locator("button.uscb-header-search-input-button-search").first
    bb = btn.bounding_box()
    old = pg.url
    pg.mouse.click(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
    url = wait_nav(pg, old)
    pg.wait_for_timeout(2500)
    q = parse_qs(urlparse(url).query)
    P(f"   after clicking Search button: url={url}")
    P(f"   submitted GET params: {q}")
    P(f"   title={pg.title()!r}")
    mouse_ok = urlparse(url).path == "/search-results.html" and q.get("q") == ["population"]
    P("   MOUSE RESULT:", "completed" if mouse_ok else "failed")
    pg.close()

    pg = fresh(ctx)
    P("  KEYBOARD:")
    P("   initial focus after load:", ae(pg))
    n = press_until(pg, "Shift+Tab", lambda a: a["text"] == "Search census.gov", label="reach search div")
    P("   element: div.uscb-header-search-input tabindex=0, onclick only, no role, no key handler")
    for k in ["Enter", "Space", "ArrowDown"]:
        pg.keyboard.press(k)
        pg.wait_for_timeout(800)
        P(f"   after {k}: search UI {pg.evaluate(SC)} focus {ae(pg)} scrollY={pg.evaluate('scrollY')}")
    # typing directly while div focused
    pg.keyboard.press("Home")
    pg.wait_for_timeout(300)
    pg.keyboard.type("population", delay=30)
    pg.wait_for_timeout(500)
    P("   typed 'population' while div focused:", pg.evaluate(SC), "input value:", pg.evaluate("document.querySelector('#data-uscb-header-input').value"))
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(1500)
    P("   Enter -> url", pg.url)
    # Walk the whole tab order forward to see if any census.gov search field is reachable
    pg.close()
    pg = fresh(ctx)
    P("   full forward Tab walk from page start looking for a site-search field:")
    seen = []
    pg.keyboard.press("Shift+Tab"); pg.keyboard.press("Shift+Tab")
    for i in range(140):
        pg.keyboard.press("Tab")
        pg.wait_for_timeout(40)
        a = ae(pg)
        if not isinstance(a, dict):
            continue
        if a["tag"] in ("INPUT", "TEXTAREA", "SELECT", "BUTTON", "IFRAME") or "search" in (a["text"] + a["cls"]).lower():
            seen.append((i, a["tag"], a["cls"][:40], a["text"][:40]))
    for s in dict.fromkeys(seen):
        P("    ", s)
    pg.close()



def search_narrow(browser):
    # Supplementary: narrower viewport (equivalent of zooming the browser) exposes a real <button>
    P("  SUPPLEMENTARY (not the verdict viewport): 1024x768 viewport, like zooming ~133%")
    ctx = browser.new_context(viewport={"width": 1024, "height": 768}, locale="en-US")
    safety.install(ctx)
    pg = fresh(ctx)
    vis = pg.evaluate("""() => [...document.querySelectorAll('.uscb-header-search-icon, div.uscb-header-search-input')].map(e=>[e.tagName,e.className.slice(0,60),e.getAttribute('aria-label'),e.offsetParent!==null])""")
    P("   search controls visibility at 1024:", vis)
    n = press_until(pg, "Shift+Tab", lambda a: a["tag"] == "BUTTON" and "search-icon" in a["cls"], n=60, label="reach Search button @1024")
    if n:
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(800)
        P("   Enter on Search button @1024:", pg.evaluate(SC), "focus", ae(pg))
        pg.keyboard.type("population", delay=30)
        old = pg.url
        pg.keyboard.press("Enter")
        url = wait_nav(pg, old)
        P("   Enter in input @1024 -> url", url, parse_qs(urlparse(url).query))
    pg.close()
    ctx.close()


def calendar_task(ctx):
    P("\n=== TASK month-ahead-calendar: pick a date in 'The Month Ahead' calendar and open one of its events ===")
    DATES = """() => [...document.querySelectorAll('[id^=calendarview-] td a.ui-state-default')].map(a=>[a.innerText.trim(), a.className.includes('ui-state-active'), a.closest('td').className.includes('disabled')])"""
    HEAD = """() => {const h=document.querySelector('.selectedDateHeading'); const ev=[...document.querySelectorAll('[id^=data-calendarview-events-] li a')].map(a=>a.getAttribute('aria-label')); return [h?h.innerText:null, ev]}"""
    pg = fresh(ctx)
    P("  MOUSE:")
    P("   enabled dates:", pg.evaluate(DATES))
    P("   initial heading/events:", pg.evaluate(HEAD))
    dates = [d for d in pg.evaluate(DATES) if not d[2]]
    active = [d[0] for d in dates if d[1]]
    target = next(d[0] for d in dates if not d[1] and int(d[0]) > int(active[0] if active else 0))
    P("   target date:", target)
    a = pg.locator("[id^=calendarview-] td a.ui-state-default", has_text=target).filter(has_text=target)
    a = pg.locator(f"xpath=//div[starts-with(@id,'calendarview-')]//td/a[normalize-space(text())='{target}']").first
    a.scroll_into_view_if_needed()
    bb = a.bounding_box()
    pg.mouse.click(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
    pg.wait_for_timeout(1200)
    h = pg.evaluate(HEAD)
    P("   after click date:", h)
    ev = pg.locator("[id^=data-calendarview-events-] li a").first
    ev.scroll_into_view_if_needed()
    eb = ev.bounding_box()
    old = pg.url
    pg.mouse.click(eb["x"] + eb["width"] / 2, eb["y"] + eb["height"] / 2)
    url = wait_nav(pg, old)
    pg.wait_for_timeout(1500)
    P(f"   after click event: url={url} title={pg.title()!r}")
    mouse_ok = (f" {target}," in (h[0] or "")) and ("viewType=detail" in url)
    P("   MOUSE RESULT:", "completed" if mouse_ok else "failed")
    pg.close()

    pg = fresh(ctx)
    P("  KEYBOARD:")
    P("   initial focus:", ae(pg))
    n = press_until(pg, "Tab", lambda a: a["tag"] == "A" and a["cls"].startswith("ui-state-default"), n=120, wait=60, label="reach first calendar date")
    if n is None:
        P("   KEYBOARD RESULT: no date reachable")
        pg.close()
        return
    m = press_until(pg, "Tab", lambda a: a["tag"] == "A" and a["text"] == target, n=30, label=f"tab to date {target}")
    if m is None:
        P("   trying arrows")
        m = press_until(pg, "ArrowRight", lambda a: a["text"] == target, n=30, label="ArrowRight to date")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(1200)
    h = pg.evaluate(HEAD)
    P("   after Enter on date:", h, "focus:", ae(pg))
    date_ok = f" {target}," in (h[0] or "")
    k = press_until(pg, "Tab", lambda a: a["tag"] == "A" and "uscb-cal-link-list-item" in a["cls"], n=40, label="tab to first event")
    old = pg.url
    if k:
        pg.keyboard.press("Enter")
        url = wait_nav(pg, old)
        pg.wait_for_timeout(1500)
        P(f"   after Enter on event: url={url} title={pg.title()!r}")
        ok = date_ok and ("viewType=detail" in url)
        P("   KEYBOARD RESULT:", "passable" if ok else "failed", f"(date selected={date_ok})")
    pg.close()


def banner_task(ctx):
    P("\n=== (supplementary) gov banner 'Here's how you know' disclosure ===")
    pg = fresh(ctx)
    n = press_until(pg, "Shift+Tab", lambda a: "usa-banner__button" in a["cls"], n=60, label="reach banner button")
    if n:
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(500)
        P("   after Enter:", pg.evaluate("[document.querySelector('.usa-banner__button').getAttribute('aria-expanded'), !document.querySelector('#gov-banner-default').hidden]"))
    pg.close()


b_global = None
if __name__ == "__main__":
    P("audit start", datetime.datetime.now(datetime.timezone.utc).isoformat())
    with sync_playwright() as p:
        browser = p.chromium.launch()
        b_global = browser
        P("chromium", browser.version, "viewport", VIEWPORT)
        ctx = safety.new_context(browser)
        pg = fresh(ctx)
        P("home title:", pg.title(), "status ok; challenge text present:", "challenge" in pg.content().lower() and "verify you are human" in pg.content().lower())
        pg.close()
        search_task(ctx)
        search_narrow(browser)
        header_task(ctx, 0, "Topics", "Housing", "/topics/housing.html")
        header_task(ctx, 1, "Data & Maps", "Tables", "/data/tables.html")
        header_task(ctx, 2, "Surveys & Programs", "American Community Survey (ACS)", "/programs-surveys/acs.html")
        header_task(ctx, 3, "Resource Library", "Publications", "/library/publications.html")
        calendar_task(ctx)
        banner_task(ctx)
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
