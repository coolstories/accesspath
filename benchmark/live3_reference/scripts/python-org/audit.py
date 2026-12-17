"""python.org reference audit: each task done with the mouse and then keyboard-only.

Run: ../../../../backend/.venv/bin/python audit.py > audit_output.txt
"""
import time, traceback
from playwright.sync_api import sync_playwright
from kb import *

SCOPE = ["https://www.python.org/"]
HOME = "https://www.python.org/"


def h1(page):
    try:
        return page.evaluate("()=>{const h=document.querySelector('h1.page-title, #content h1, h1'); return h? h.innerText.trim().slice(0,80):''}")
    except Exception:
        return "?"


def settle(page, old_url, timeout=30):
    t0 = time.time()
    while time.time() - t0 < timeout and page.url == old_url:
        page.wait_for_timeout(250)  # pumps Playwright events so page.url updates
    try:
        page.wait_for_load_state("load", timeout=20000)
    except Exception:
        pass
    time.sleep(1.0)


def subnav_state(page, tier_text):
    return page.evaluate("""(t)=>{const a=[...document.querySelectorAll('#mainnav li.tier-1 > a')].find(x=>x.innerText.trim()==t);
      const s=a && a.parentElement.querySelector(':scope > .subnav'); if(!s) return 'NONE';
      const r=s.getBoundingClientRect(); return `display=${getComputedStyle(s).display} h=${Math.round(r.height)}`}""", tier_text)


def where(page):
    out(f"   -> URL {page.url} | h1 {h1(page)!r}")


def fresh(ctx):
    page = ctx.new_page()
    safe_goto(page, HOME)
    return page


def menu_mouse(ctx, tier_text, sub_href):
    page = fresh(ctx)
    top = page.locator("#mainnav li.tier-1 > a", has_text=tier_text).first
    box = top.bounding_box()
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2, steps=5)
    time.sleep(0.6)
    sub = page.locator(f"#mainnav li.tier-1 > a:text-is('{tier_text}') ~ .subnav a[href='{sub_href}']").first
    out(f"   subnav after hover: visible={sub.is_visible()}")
    sb = sub.bounding_box()
    page.mouse.move(box["x"] + box["width"] / 2, sb["y"] + sb["height"] / 2, steps=8)
    page.mouse.move(sb["x"] + sb["width"] / 2, sb["y"] + sb["height"] / 2, steps=5)
    time.sleep(0.3)
    u0 = page.url
    page.mouse.click(sb["x"] + sb["width"] / 2, sb["y"] + sb["height"] / 2)
    settle(page, u0)
    where(page)
    ok = sub_href.rstrip("/") in page.url
    page.close()
    return ok


def probe_menu_keyboard(page, tier_text):
    """Tab to a tier-1 link and try to open its submenu by keyboard."""
    n = tab_until(page, lambda d: f'"{tier_text}"' in d and "<a " in d, max_tabs=40, show=False)
    out(f"   Tab x{n} -> {active(page)}")
    out(f"   subnav on focus: {subnav_state(page, tier_text)}")
    for k in ["ArrowDown", "ArrowRight"]:
        page.keyboard.press(k); time.sleep(0.3)
        out(f"   {k}: focus={active(page)} subnav={subnav_state(page, tier_text)} url={page.url}")
    page.keyboard.press("Tab"); time.sleep(0.2)
    out(f"   next Tab goes to: {active(page)} (submenu links skipped if this is the next top-level item)")
    return n


def task_search(ctx):
    out("\n=== TASK search-and-open-result ===")
    out("-- MOUSE --")
    page = fresh(ctx)
    mouse_click(page, page.locator("#id-search-field"), "search field")
    page.keyboard.type("decorators", delay=30)
    u0 = page.url; mouse_click(page, page.locator("#submit"), "GO button")
    settle(page, u0)
    where(page)
    first = page.locator("#content ul.list-recent-events li h3 a, #content li h3 a").first
    out(f"   first result: {first.inner_text()!r} href={first.get_attribute('href')}")
    u0 = page.url; mouse_click(page, first, "first result")
    settle(page, u0)
    where(page)
    page.close()
    out("-- KEYBOARD --")
    page = fresh(ctx)
    key(page, "Tab")
    page.keyboard.type("decorators", delay=30)
    out("   typed 'decorators'")
    u0 = page.url; page.keyboard.press("Enter")
    settle(page, u0)
    where(page)
    n = tab_until(page, lambda d: "highlights" in d.lower() or "/downloads/release/" in d, max_tabs=60)
    out(f"   reached first result after Tab x{n}: {active(page)}")
    u0 = page.url; page.keyboard.press("Enter")
    settle(page, u0)
    where(page)
    page.close()


def task_downloads_menu(ctx):
    out("\n=== TASK downloads-menu-windows ===")
    out("-- MOUSE --")
    out(f"   mouse result ok={menu_mouse(ctx, 'Downloads', '/downloads/windows/')}")
    out("-- KEYBOARD: try to open the Downloads submenu --")
    page = fresh(ctx)
    probe_menu_keyboard(page, "Downloads")
    page.close()
    out("-- KEYBOARD: equivalent route via the footer sitemap link 'Windows' --")
    page = fresh(ctx)
    n = tab_until(page, lambda d: "href=/downloads/windows/" in d, max_tabs=250, show=False)
    out(f"   Tab x{n} -> {active(page)}")
    u0 = page.url; page.keyboard.press("Enter"); settle(page, u0)
    where(page)
    page.close()
    out("-- KEYBOARD: equivalent route via Enter on 'Downloads' then Windows link on /downloads/ --")
    page = fresh(ctx)
    n = tab_until(page, lambda d: '"Downloads"' in d, max_tabs=40, show=False)
    u0 = page.url; page.keyboard.press("Enter"); settle(page, u0)
    out(f"   Tab x{n} + Enter ->"); where(page)
    m = tab_until(page, lambda d: "/downloads/windows/" in d, max_tabs=250, show=False)
    out(f"   Tab x{m} -> {active(page)}")
    page.close()


def task_socialize(ctx):
    out("\n=== TASK socialize-menu-irc ===")
    out("-- MOUSE --")
    page = fresh(ctx)
    top = page.locator(".winkwink-nudgenudge a.action-trigger").first
    box = top.bounding_box()
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2, steps=5)
    time.sleep(0.6)
    sub = page.locator(".winkwink-nudgenudge .subnav a[href='/community/irc/']").first
    out(f"   Socialize submenu visible after hover: {sub.is_visible()}")
    sb = sub.bounding_box()
    page.mouse.move(box["x"] + box["width"] / 2, sb["y"] + sb["height"] / 2, steps=8)
    page.mouse.move(sb["x"] + sb["width"] / 2, sb["y"] + sb["height"] / 2, steps=5)
    u0 = page.url
    page.mouse.click(sb["x"] + sb["width"] / 2, sb["y"] + sb["height"] / 2)
    settle(page, u0)
    where(page)
    page.close()
    out("-- KEYBOARD: try to open Socialize --")
    page = fresh(ctx)
    n = tab_until(page, lambda d: '"Socialize"' in d, max_tabs=40, show=False)
    out(f"   Tab x{n} -> {active(page)}")
    sel = ".winkwink-nudgenudge .subnav"
    out(f"   submenu on focus: {visible_text(page, sel)}")
    for k in ["Enter", "Space", "ArrowDown"]:
        page.keyboard.press(k); time.sleep(0.4)
        out(f"   {k}: focus={active(page)} submenu={visible_text(page, sel)} url={page.url}")
    page.keyboard.press("Tab"); time.sleep(0.2)
    out(f"   next Tab: {active(page)}")
    page.close()
    out("-- KEYBOARD: equivalent route via footer 'IRC' link --")
    page = fresh(ctx)
    n = tab_until(page, lambda d: "href=/community/irc/" in d, max_tabs=250, show=False)
    out(f"   Tab x{n} -> {active(page)}")
    u0 = page.url; page.keyboard.press("Enter"); settle(page, u0)
    where(page)
    page.close()


def cur_slide(page):
    return page.evaluate("()=>{const a=document.querySelector('.slides > li.flex-active-slide h1'); return a? a.innerText.trim():'?'}")


def task_slideshow(ctx):
    out("\n=== TASK slideshow-code-example ===")
    out("-- MOUSE --")
    page = fresh(ctx)
    out(f"   current slide: {cur_slide(page)!r}")
    pager = page.locator(".flex-control-nav li a").nth(2)
    out(f"   pager #3 html: {pager.evaluate('e=>e.outerHTML')}")
    mouse_click(page, pager, "pager dot 3")
    time.sleep(1.2)
    out(f"   current slide after click: {cur_slide(page)!r}")
    page.close()
    out("-- KEYBOARD --")
    page = fresh(ctx)
    js = "()=>[...document.querySelectorAll('.flex-control-nav a')].map(a=>({href:a.getAttribute('href'),tabindex:a.tabIndex,role:a.getAttribute('role')}))"
    out(f"   pager anchors: {page.evaluate(js)}")
    reached = False
    seen_slide_links = []
    for i in range(1, 400):
        page.keyboard.press("Tab"); time.sleep(0.03)
        d = active(page)
        if page.evaluate("()=>!!(document.activeElement && document.activeElement.closest && document.activeElement.closest('.flex-control-nav'))"):
            reached = True
            out(f"   Tab #{i} reached pager: {d}")
            break
        if d == "BODY" and i > 5:
            out(f"   Tab #{i}: focus left the document (wrapped) without ever reaching a pager control")
            break
    out(f"   pager reached by Tab: {reached}")
    page.close()
    page = fresh(ctx)
    n = tab_until(page, lambda d: "More about" in d, max_tabs=40, show=False)
    out(f"   Tab x{n} -> {active(page)} ; slide={cur_slide(page)!r}")
    for k in ["Tab", "ArrowRight", "ArrowRight", "ArrowLeft"]:
        page.keyboard.press(k); time.sleep(0.8)
        out(f"   {k}: focus={active(page)} slide={cur_slide(page)!r}")
    out("   waiting for auto-rotation with no input (focus stays on slide link):")
    seq = []
    t0 = time.time()
    while time.time() - t0 < 40:
        s = cur_slide(page)
        if not seq or seq[-1][1] != s:
            seq.append((round(time.time() - t0, 1), s))
        time.sleep(0.5)
    out(f"   slide sequence (seconds, title): {seq}")
    page.close()


def task_success_stories(ctx):
    out("\n=== TASK success-stories-category ===")
    out("-- MOUSE --")
    out(f"   mouse result ok={menu_mouse(ctx, 'Success Stories', '/success-stories/category/education/')}")
    out("-- KEYBOARD: try submenu --")
    page = fresh(ctx)
    probe_menu_keyboard(page, "Success Stories")
    page.close()
    out("-- KEYBOARD: Enter on 'Success Stories' then 'See All' for Education --")
    page = fresh(ctx)
    n = tab_until(page, lambda d: '"Success Stories"' in d, max_tabs=40, show=False)
    out(f"   Tab x{n} -> {active(page)}")
    u0 = page.url; page.keyboard.press("Enter"); settle(page, u0)
    where(page)
    m = tab_until(page, lambda d: "href=/success-stories/category/education/" in d, max_tabs=200, show=False)
    out(f"   Tab x{m} -> {active(page)}")
    u0 = page.url; page.keyboard.press("Enter"); settle(page, u0)
    where(page)
    page.close()


with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = make_context(b, SCOPE)
    out("audit start", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    for t in [task_search, task_downloads_menu, task_socialize, task_slideshow, task_success_stories]:
        try:
            t(ctx)
        except Exception:
            out("   ERROR", traceback.format_exc()[-1500:])
    dump_log()
    b.close()
