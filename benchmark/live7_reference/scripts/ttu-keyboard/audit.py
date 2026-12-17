"""ttu-keyboard reference audit.

Every attempt runs in a fresh browser context (fresh localStorage, so the cookie banner
appears each time). Cookie choice made every time: "Reject non-essential"
(mouse runs: mouse click; keyboard runs: Tab + Enter from the banner's initial focus).
Keyboard runs use only page.keyboard (no mouse, no element.focus()/click() from script);
page.evaluate is used only to READ state.
"""
import sys, os, json, datetime
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety

START = "https://www.ttu.edu/accessibility/digital-accessibility/accessibility-topics/keyboard-accessibility.php"

DESC = """() => { const e = document.activeElement; if (!e || e === document.body) return 'BODY'; const r = e.getBoundingClientRect();
  return `${e.tagName}${e.id?'#'+e.id:''}.${String(e.className).slice(0,30)} "${(e.innerText||e.getAttribute('aria-label')||e.value||'').trim().replace(/\\s+/g,' ').slice(0,40)}" href=${e.getAttribute('href')} rect=${Math.round(r.x)},${Math.round(r.y)},${Math.round(r.width)}x${Math.round(r.height)}`; }"""

MENU_STATE = """(name) => { const a=[...document.querySelectorAll('.ttu-primary-nav > li.has-children > a')].find(x=>x.innerText.trim()===name);
  const ul=a.parentElement.querySelector(':scope > ul'); const cs=getComputedStyle(ul);
  const links=[...ul.querySelectorAll(':scope > li:not(.go-back) > a')];
  const vis = links.filter(l=>{const s=getComputedStyle(l); const r=l.getBoundingClientRect(); return s.visibility==='visible' && r.width>0 && r.height>0;}).map(l=>l.innerText.trim());
  return {cls: ul.className, visibility: cs.visibility, opacity: cs.opacity, aSelected: a.classList.contains('selected'), visibleLinks: vis}; }"""

SEARCH_STATE = """() => { const s=document.querySelector('#ttu-search'); const i=document.querySelector('#ttu-search input.gsc-input');
  const r=i?i.getBoundingClientRect():null; return {open: s.classList.contains('is-visible'), searchVisibility: getComputedStyle(s).visibility,
  inputBox: r?[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]:null, inputValue: i?i.value:null,
  inputFocused: document.activeElement===i}; }"""

ACC_STATE = """(idx) => { const h=document.querySelectorAll('.accordion-header')[idx]; const c=h.nextElementSibling; const r=c.getBoundingClientRect();
  return {header: h.innerText.trim(), headerActive: h.classList.contains('active'), contentActive: c.classList.contains('active'),
  contentHeight: Math.round(r.height), contentDisplay: getComputedStyle(c).display, ariaExpanded: h.getAttribute('aria-expanded'),
  anyOtherOpen: [...document.querySelectorAll('.accordion-content.active')].length}; }"""

OUT = []
def log(*a):
    s = " ".join(str(x) for x in a)
    OUT.append(s); print(s, flush=True)


def fresh(browser, mode):
    ctx = safety.new_context(browser)
    page = ctx.new_page()
    page.goto(START, wait_until="load", timeout=60000)
    page.wait_for_timeout(2500)
    if mode == "mouse":
        page.click("#stcm-banner button.stcm-reject-all")  # real mouse click via Playwright
    else:
        f0 = page.evaluate(DESC)
        page.keyboard.press("Tab")
        f1 = page.evaluate(DESC)
        page.keyboard.press("Enter")
        log(f"  [cookie] initial focus {f0}; Tab -> {f1}; Enter (Reject non-essential)")
    page.wait_for_timeout(700)
    return ctx, page


def tab_until(page, js_pred, maxn=60, key="Tab"):
    """Press Tab until activeElement satisfies js_pred; returns count or None."""
    for n in range(1, maxn + 1):
        page.keyboard.press(key)
        if page.evaluate(f"() => {{ const e=document.activeElement; return !!(e && ({js_pred})); }}"):
            return n
    return None


def menu_pred(name):
    return f"e.matches('.ttu-primary-nav > li.has-children > a') && e.innerText.trim()==={json.dumps(name)}"


def task(tid):
    log("")
    log("=" * 70)
    log("TASK", tid)


def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        log("browser", browser.version, "viewport 1280x860 headless chromium; started", datetime.datetime.utcnow().isoformat() + "Z")

        # ---------------- skip link ----------------
        task("skip-to-main-content")
        ctx, page = fresh(browser, "mouse")
        page.mouse.move(0, 0)
        box = page.locator("a.skip-btn").bounding_box()
        log("  [mouse] skip link box", box)
        page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        page.wait_for_timeout(800)
        log("  [mouse] focus after click", page.evaluate(DESC))
        log("  [mouse] url", page.url, "scrollY", page.evaluate("scrollY"),
            "main top", page.evaluate("Math.round(document.querySelector('#ttu_main_content').getBoundingClientRect().top)"))
        ctx.close()
        ctx, page = fresh(browser, "keyboard")
        n = tab_until(page, "e.classList.contains('skip-btn')", 10)
        log(f"  [kbd] Tab x{n} -> {page.evaluate(DESC)}")
        page.keyboard.press("Enter"); page.wait_for_timeout(800)
        log("  [kbd] focus after Enter", page.evaluate(DESC))
        log("  [kbd] Enter -> url", page.url, "scrollY", page.evaluate("scrollY"),
            "main top", page.evaluate("Math.round(document.querySelector('#ttu_main_content').getBoundingClientRect().top)"))
        page.keyboard.press("Tab")
        log("  [kbd] next Tab ->", page.evaluate(DESC))
        ctx.close()

        # ---------------- search open ----------------
        task("open-search")
        ctx, page = fresh(browser, "mouse")
        log("  [mouse] before", page.evaluate(SEARCH_STATE))
        page.locator("a.ttu-search-trigger").first.click()
        page.wait_for_timeout(800)
        log("  [mouse] after click search icon", page.evaluate(SEARCH_STATE))
        ctx.close()
        ctx, page = fresh(browser, "keyboard")
        n = tab_until(page, "e.matches('a.ttu-search-trigger')", 20)
        log(f"  [kbd] Tab x{n} -> {page.evaluate(DESC)}")
        page.keyboard.press("Enter"); page.wait_for_timeout(800)
        log("  [kbd] Enter ->", page.evaluate(SEARCH_STATE), "focus", page.evaluate(DESC))
        ctx.close()

        # ---------------- search close ----------------
        task("close-search")
        ctx, page = fresh(browser, "mouse")
        page.locator("a.ttu-search-trigger").first.click(); page.wait_for_timeout(800)
        log("  [mouse] opened", page.evaluate(SEARCH_STATE))
        page.locator("a.ttu-search-trigger").first.click(); page.wait_for_timeout(800)
        log("  [mouse] click search icon again ->", page.evaluate(SEARCH_STATE))
        ctx.close()
        ctx, page = fresh(browser, "keyboard")
        n = tab_until(page, "e.matches('a.ttu-search-trigger')", 20)
        page.keyboard.press("Enter"); page.wait_for_timeout(800)
        log(f"  [kbd] Tab x{n}, Enter -> opened", page.evaluate(SEARCH_STATE))
        page.keyboard.press("Escape"); page.wait_for_timeout(600)
        log("  [kbd] Escape ->", page.evaluate(SEARCH_STATE), "focus", page.evaluate(DESC))
        ctx.close()
        ctx, page = fresh(browser, "keyboard")
        n = tab_until(page, "e.matches('a.ttu-search-trigger')", 20)
        page.keyboard.press("Enter"); page.wait_for_timeout(800)
        page.keyboard.press("Tab"); page.wait_for_timeout(600)
        log("  [kbd alt] open then Tab from input ->", page.evaluate(SEARCH_STATE), "focus", page.evaluate(DESC))
        ctx.close()

        # ---------------- search submit ----------------
        task("submit-search")
        ctx, page = fresh(browser, "mouse")
        page.locator("a.ttu-search-trigger").first.click(); page.wait_for_timeout(800)
        page.locator("#ttu-search input.gsc-input").click()
        page.keyboard.type("library", delay=60); page.wait_for_timeout(800)
        mark = len(safety.LOG)
        btn = page.locator("#ttu-search button.gsc-search-button")
        log("  [mouse] search button visible:", btn.is_visible(), "state", page.evaluate(SEARCH_STATE))
        log("  [mouse] no visible submit button (Google CSE button.gsc-search-button has display:none); submitting with Enter in the field, the only submit route")
        page.keyboard.press("Enter"); page.wait_for_timeout(2500)
        log("  [mouse] after Enter: url", page.url)
        log("  [mouse] safety log entries:", [l for l in safety.LOG[mark:] if "POST" not in l])
        ctx.close()
        ctx, page = fresh(browser, "keyboard")
        n = tab_until(page, "e.matches('a.ttu-search-trigger')", 20)
        page.keyboard.press("Enter"); page.wait_for_timeout(800)
        page.keyboard.type("library", delay=60); page.wait_for_timeout(800)
        log(f"  [kbd] Tab x{n}, Enter, type 'library' ->", page.evaluate(SEARCH_STATE))
        mark = len(safety.LOG)
        page.keyboard.press("Enter"); page.wait_for_timeout(2500)
        log("  [kbd] Enter: url", page.url)
        log("  [kbd] safety log entries:", [l for l in safety.LOG[mark:] if "POST" not in l])
        ctx.close()
        # observation: clear-search 'x' button (Google CSE a.gsst_a) by keyboard and mouse
        ctx, page = fresh(browser, "keyboard")
        n = tab_until(page, "e.matches('a.ttu-search-trigger')", 20)
        page.keyboard.press("Enter"); page.wait_for_timeout(800)
        page.keyboard.type("library", delay=60); page.wait_for_timeout(800)
        page.keyboard.press("Tab"); page.wait_for_timeout(400)
        log("  [kbd obs] typed, Tab ->", page.evaluate(DESC), page.evaluate(SEARCH_STATE))
        page.keyboard.press("Enter"); page.wait_for_timeout(600)
        log("  [kbd obs] Enter on it ->", page.evaluate(DESC), page.evaluate(SEARCH_STATE))
        ctx.close()
        ctx, page = fresh(browser, "mouse")
        page.locator("a.ttu-search-trigger").first.click(); page.wait_for_timeout(800)
        page.locator("#ttu-search input.gsc-input").click()
        page.keyboard.type("library", delay=60); page.wait_for_timeout(800)
        page.locator("#ttu-search a.gsst_a").click(); page.wait_for_timeout(600)
        log("  [mouse obs] click clear x ->", page.evaluate(SEARCH_STATE))
        ctx.close()

        # ---------------- nav menus ----------------
        for name, tid in [("About", "open-about-menu"), ("Training & Events", "open-training-events-menu"),
                          ("Guides & Tools", "open-guides-tools-menu"), ("Vendors/VPAT", "open-vendors-vpat-menu"),
                          ("Additional Resources", "open-additional-resources-menu")]:
            task(tid)
            ctx, page = fresh(browser, "mouse")
            log("  [mouse] before", page.evaluate(MENU_STATE, name))
            page.locator(".ttu-primary-nav > li.has-children > a", has_text=name).first.hover()
            page.wait_for_timeout(600)
            log("  [mouse] hover only ->", page.evaluate(MENU_STATE, name))
            page.locator(".ttu-primary-nav > li.has-children > a", has_text=name).first.click()
            page.wait_for_timeout(800)
            log("  [mouse] click ->", page.evaluate(MENU_STATE, name), "url", page.url)
            ctx.close()
            ctx, page = fresh(browser, "keyboard")
            n = tab_until(page, menu_pred(name), 30)
            log(f"  [kbd] Tab x{n} -> {page.evaluate(DESC)}; state", page.evaluate(MENU_STATE, name))
            page.keyboard.press("Enter"); page.wait_for_timeout(800)
            log("  [kbd] Enter ->", page.evaluate(MENU_STATE, name), "url", page.url)
            seq = []
            for i in range(4):
                page.keyboard.press("Tab")
                seq.append(page.evaluate(DESC))
            log("  [kbd] next 4 Tabs ->", seq)
            ctx.close()

        # ---------------- close menu ----------------
        task("close-nav-menu")
        ctx, page = fresh(browser, "mouse")
        a = page.locator(".ttu-primary-nav > li.has-children > a", has_text="About").first
        a.click(); page.wait_for_timeout(800)
        log("  [mouse] opened About ->", page.evaluate(MENU_STATE, "About"))
        a.click(); page.wait_for_timeout(800)
        log("  [mouse] click About again ->", page.evaluate(MENU_STATE, "About"))
        ctx.close()
        ctx, page = fresh(browser, "keyboard")
        n = tab_until(page, menu_pred("About"), 30)
        page.keyboard.press("Enter"); page.wait_for_timeout(800)
        log(f"  [kbd] Tab x{n}, Enter -> {page.evaluate(MENU_STATE, 'About')}")
        page.keyboard.press("Escape"); page.wait_for_timeout(600)
        log("  [kbd] Escape ->", page.evaluate(MENU_STATE, "About"), "focus", page.evaluate(DESC))
        page.keyboard.press("Enter"); page.wait_for_timeout(800)
        log("  [kbd] Enter again on About ->", page.evaluate(MENU_STATE, "About"), "focus", page.evaluate(DESC))
        ctx.close()
        # alt: open, tab into the menu and back out with Shift+Tab, then Enter
        ctx, page = fresh(browser, "keyboard")
        n = tab_until(page, menu_pred("About"), 30)
        page.keyboard.press("Enter"); page.wait_for_timeout(800)
        page.keyboard.press("Tab"); f1 = page.evaluate(DESC)
        page.keyboard.press("Shift+Tab"); f2 = page.evaluate(DESC)
        page.keyboard.press("Enter"); page.wait_for_timeout(800)
        log(f"  [kbd alt] open; Tab -> {f1}; Shift+Tab -> {f2}; Enter ->", page.evaluate(MENU_STATE, "About"))
        ctx.close()
        # alt: open, Tab through the whole menu and past it: does the menu stay open?
        ctx, page = fresh(browser, "keyboard")
        n = tab_until(page, menu_pred("About"), 30)
        page.keyboard.press("Enter"); page.wait_for_timeout(800)
        for i in range(5):
            page.keyboard.press("Tab")
        page.wait_for_timeout(400)
        log("  [kbd alt2] open About, Tab x5 ->", page.evaluate(DESC), page.evaluate(MENU_STATE, "About"))
        ctx.close()

        # ---------------- accordions ----------------
        acc = [(0, "expand-visual-focus-indicators"), (1, "expand-logical-tab-order"),
               (2, "expand-interactive-elements"), (3, "expand-keyboard-traps")]
        for idx, tid in acc:
            task(tid)
            ctx, page = fresh(browser, "mouse")
            log("  [mouse] before", page.evaluate(ACC_STATE, idx))
            page.locator(".accordion-header").nth(idx).click(); page.wait_for_timeout(700)
            log("  [mouse] click ->", page.evaluate(ACC_STATE, idx))
            ctx.close()
            ctx, page = fresh(browser, "keyboard")
            n = tab_until(page, f"e === document.querySelectorAll('.accordion-header')[{idx}]", 40)
            log(f"  [kbd] Tab x{n} -> {page.evaluate(DESC)}")
            page.keyboard.press("Enter"); page.wait_for_timeout(700)
            log("  [kbd] Enter ->", page.evaluate(ACC_STATE, idx))
            ctx.close()
            ctx, page = fresh(browser, "keyboard")
            n = tab_until(page, f"e === document.querySelectorAll('.accordion-header')[{idx}]", 40)
            page.keyboard.press("Space"); page.wait_for_timeout(700)
            log(f"  [kbd alt] Tab x{n}, Space ->", page.evaluate(ACC_STATE, idx), "scrollY", page.evaluate("scrollY"))
            ctx.close()

        task("collapse-accordion")
        ctx, page = fresh(browser, "mouse")
        h = page.locator(".accordion-header").nth(1)
        h.click(); page.wait_for_timeout(700)
        log("  [mouse] click 'Logical Tab Order' ->", page.evaluate(ACC_STATE, 1))
        h.click(); page.wait_for_timeout(700)
        log("  [mouse] click again ->", page.evaluate(ACC_STATE, 1))
        ctx.close()
        ctx, page = fresh(browser, "keyboard")
        n = tab_until(page, "e === document.querySelectorAll('.accordion-header')[1]", 40)
        page.keyboard.press("Enter"); page.wait_for_timeout(700)
        log(f"  [kbd] Tab x{n}, Enter ->", page.evaluate(ACC_STATE, 1))
        page.keyboard.press("Enter"); page.wait_for_timeout(700)
        log("  [kbd] Enter again ->", page.evaluate(ACC_STATE, 1), "focus", page.evaluate(DESC))
        page.keyboard.press("Space"); page.wait_for_timeout(700)
        log("  [kbd] Space ->", page.evaluate(ACC_STATE, 1))
        page.keyboard.press("Space"); page.wait_for_timeout(700)
        log("  [kbd] Space again ->", page.evaluate(ACC_STATE, 1))
        ctx.close()

        browser.close()
    log("")
    log("SAFETY LOG (non-analytics entries):")
    for l in safety.LOG:
        if "POST" not in l:
            log("  ", l)
    posts = [l for l in safety.LOG if "POST" in l]
    log(f"  aborted POST requests (analytics beacons) total: {len(posts)}; hosts:",
        sorted(set(l.split('/')[2] for l in posts)))


if __name__ == "__main__":
    run()
