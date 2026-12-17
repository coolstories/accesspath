"""mozilla.org/en-US reference audit: each task with the mouse, then keyboard-only.

Every run uses a fresh browser context. Navigations outside /en-US/ (e.g. the
language switcher going to /fr/) are aborted and recorded by kb.make_context.
Run: <venv python> audit.py > audit_output.txt
"""
import time, traceback
from playwright.sync_api import sync_playwright
from kb import *

SCOPE = ["https://www.mozilla.org/en-US/"]
HOME = "https://www.mozilla.org/en-US/"
H1 = "()=>{const h=document.querySelector('h1'); return h? h.innerText.trim().replace(/\\s+/g,' ').slice(0,90):''}"


JS_0 = '()=>document.querySelector("#id_location").value'
JS_1 = '()=>document.querySelector("#id_location").value'
JS_2 = '()=>{const s=document.querySelector("#page-language-select"); return s? s.value:"(page changed)"}'
JS_3 = '()=>{const s=document.querySelector("#page-language-select"); return s? s.value:"(page changed)"}'


def where(page):
    out(f"   -> URL {page.url} | h1 {ev(page, H1)!r}")


def new_page(b, url=HOME):
    ctx = make_context(b, SCOPE)
    page = ctx.new_page()
    page.on("framenavigated", lambda f: out(f"   [framenavigated main] {f.url[:120]}") if f.parent_frame is None else None)
    safe_goto(page, url)
    out(f"   consent banner: {visible_text(page, '#moz-consent-banner')}")
    return page


def done(page):
    page.context.close()


def panel(page, pid):
    return ev(page, "(id)=>{const p=document.getElementById(id); const a=document.querySelector(`[aria-controls=${id}].m24-c-menu-title`); const r=p.getBoundingClientRect(); return `panel display=${getComputedStyle(p).display} h=${Math.round(r.height)} aria-expanded=${a.getAttribute('aria-expanded')}`}", pid)


def menu_task(b, tid, title_text, pid, target_href):
    out(f"\n=== TASK {tid} ===")
    out("-- MOUSE --")
    page = new_page(b)
    top = page.locator(f"a.m24-c-menu-title[aria-controls={pid}]")
    bx = top.bounding_box()
    page.mouse.move(bx["x"] + bx["width"] / 2, bx["y"] + bx["height"] / 2, steps=5)
    page.wait_for_timeout(800)
    out(f"   after hover: {panel(page, pid)}")
    link = page.locator(f"#{pid} a[href='{target_href}']").first
    if not link.is_visible():
        out("   panel not open on hover; clicking the menu title")
        page.mouse.click(bx["x"] + bx["width"] / 2, bx["y"] + bx["height"] / 2)
        page.wait_for_timeout(800)
        out(f"   after click: {panel(page, pid)} url={page.url}")
    if link.is_visible():
        lb = link.bounding_box()
        page.mouse.move(bx["x"] + bx["width"] / 2, lb["y"] + lb["height"] / 2, steps=8)
        page.mouse.move(lb["x"] + lb["width"] / 2, lb["y"] + lb["height"] / 2, steps=5)
        u0 = page.url
        page.mouse.click(lb["x"] + lb["width"] / 2, lb["y"] + lb["height"] / 2)
        out(f"   MOUSE click '{target_href}'")
        settle(page, u0)
    where(page)
    done(page)

    out("-- KEYBOARD --")
    page = new_page(b)
    n = tab_until(page, lambda d: f'"{title_text}"' in d and "aria-haspopup" in d, max_tabs=15)
    out(f"   on focus: {panel(page, pid)}")
    for k in ["ArrowDown", "Space"]:
        page.keyboard.press(k); page.wait_for_timeout(600)
        out(f"   {k}: focus={active(page)} {panel(page, pid)} url={page.url} scrollY={ev(page, '()=>Math.round(scrollY)')}")
    u0 = page.url
    page.keyboard.press("Enter")
    page.wait_for_timeout(1500)
    if page.url == u0:
        out(f"   Enter: stayed on page; {panel(page, pid)}; focus={active(page)}")
        m = tab_until(page, lambda d: f"href={target_href}" in d, max_tabs=25)
        if m:
            u0 = page.url; page.keyboard.press("Enter"); settle(page, u0)
            out(f"   keyboard summary: Tab x{n}, Enter (opens panel), Tab x{m}, Enter")
        else:
            out("   target link not reached inside panel")
    else:
        settle(page, u0)
        out("   Enter navigated (menu title is a link):"); where(page)
        out(f"   panel never opened by keyboard. Looking for an equivalent link to {target_href} on this page")
        m = tab_until(page, lambda d: f"href={target_href}" in d, max_tabs=80, show=False)
        out(f"   Tab x{m} -> {active(page)}")
        if m:
            u0 = page.url; page.keyboard.press("Enter"); settle(page, u0)
            out(f"   keyboard summary: Tab x{n}, Enter on '{title_text}' (navigates), Tab x{m}, Enter")
    where(page)
    # Escape check inside open panel (if any)
    done(page)

    out("-- KEYBOARD: does focus open the panel when tabbing past? (fresh page) --")
    page = new_page(b)
    tab_until(page, lambda d: f'"{title_text}"' in d and "aria-haspopup" in d, max_tabs=15, show=False)
    page.keyboard.press("Tab"); page.wait_for_timeout(400)
    out(f"   next Tab after '{title_text}': {active(page)}; {panel(page, pid)}")
    done(page)


def anim_state(page):
    return ev(page, "()=>{const b=document.querySelector('.js-animation-button'); const anims=document.getAnimations().filter(a=>a.playState=='running').length; return `button=${JSON.stringify(b.innerText.trim())} class=${b.className.split(' ').filter(c=>/pause|play|active/.test(c)).join(',')} runningAnimations=${anims} pausedAnimations=${document.getAnimations().filter(a=>a.playState=='paused').length}`}")


def task_pause(b):
    out("\n=== TASK pause-hero-animation ===")
    out("-- MOUSE --")
    page = new_page(b)
    out(f"   before: {anim_state(page)}")
    mouse_click(page, page.locator(".js-animation-button"), "Pause animation")
    page.wait_for_timeout(800)
    out(f"   after click: {anim_state(page)}")
    done(page)
    out("-- KEYBOARD --")
    page = new_page(b)
    n = tab_until(page, lambda d: "animation" in d.lower() and "<button" in d, max_tabs=15)
    out(f"   before: {anim_state(page)}")
    page.keyboard.press("Enter"); page.wait_for_timeout(800)
    out(f"   Enter: {anim_state(page)} focus={active(page)}")
    page.keyboard.press("Space"); page.wait_for_timeout(800)
    out(f"   Space: {anim_state(page)} focus={active(page)}")
    out(f"   keyboard summary: Tab x{n}, Enter")
    done(page)


def rows(page):
    return ev(page, "()=>{const r=[...document.querySelectorAll('tr.position, table tbody tr')]; const vis=r.filter(x=>x.offsetParent!==null); return `rows total=${r.length} visible=${vis.length} firstVisible=${JSON.stringify(vis[0]? vis[0].innerText.replace(/\\s+/g,' ').slice(0,80):'')}`}")


def task_careers(b):
    out("\n=== TASK careers-filter-by-location ===")
    out("-- MOUSE --")
    page = new_page(b)
    u0 = page.url; mouse_click(page, page.locator("footer a[href='/en-US/careers/']").first, "footer Careers"); settle(page, u0); where(page)
    links = ev(page, "()=>[...document.querySelectorAll('a[href*=\"/careers/listings\"]')].map(a=>a.innerText.trim().slice(0,40)+'->'+a.getAttribute('href'))")
    out(f"   listings links: {links}")
    u0 = page.url; mouse_click(page, page.locator("a[href*='/careers/listings']").first, "open positions link"); settle(page, u0); where(page)
    opts = ev(page, "()=>[...document.querySelectorAll('#id_location option')].map(o=>o.value)")
    out(f"   location options: {opts}")
    target = next((o for o in opts if o and o != "Remote"), None)
    out(f"   chosen location: {target!r}; before: {rows(page)}")
    mouse_click(page, page.locator("#id_location"), "Location select (opens native popup)")
    page.wait_for_timeout(500)
    # Native popup items cannot be clicked through page.mouse in headless Chromium; pick the option as the popup would.
    page.locator("#id_location").select_option(target)
    page.wait_for_timeout(1000)
    out(f"   after choosing {target!r} (popup choice emulated with select_option): {rows(page)} url={page.url}")
    done(page)

    out("-- KEYBOARD --")
    page = new_page(b)
    n1 = tab_until(page, lambda d: "href=/en-US/careers/" in d, max_tabs=80, show=False)
    out(f"   Tab x{n1} -> {active(page)}")
    u0 = page.url; page.keyboard.press("Enter"); settle(page, u0); where(page)
    n2 = tab_until(page, lambda d: "/careers/listings" in d, max_tabs=60, show=False)
    out(f"   Tab x{n2} -> {active(page)}")
    u0 = page.url; page.keyboard.press("Enter"); settle(page, u0); where(page)
    n3 = tab_until(page, lambda d: "id=id_location" in d, max_tabs=40, show=False)
    out(f"   Tab x{n3} -> {active(page)}; before: {rows(page)}")
    page.keyboard.type(target[:9], delay=60)
    page.wait_for_timeout(1000)
    out(f"   typed {target[:9]!r} on the closed select: value={ev(page, JS_0)!r}; {rows(page)}")
    if ev(page, '()=>document.querySelector("#id_location").value') != target:
        page.keyboard.press("Alt+ArrowDown"); page.wait_for_timeout(500)
        for i in range(len(opts)):
            if ev(page, '()=>document.querySelector("#id_location").value') == target:
                break
            page.keyboard.press("ArrowDown"); page.wait_for_timeout(120)
        page.keyboard.press("Enter"); page.wait_for_timeout(1000)
        out(f"   after Alt+ArrowDown/ArrowDown/Enter: value={ev(page, JS_1)!r}; {rows(page)}")
    m = tab_until(page, lambda d: "/careers/position/" in d, max_tabs=20)
    out(f"   Tab x{m} reaches first visible listing link: {active(page)}")
    out(f"   keyboard summary: Tab x{n1}+Enter (footer Careers), Tab x{n2}+Enter, Tab x{n3}, type option name")
    done(page)


def task_language(b):
    out("\n=== TASK change-language ===")
    out("-- MOUSE --")
    n0 = len(LOG)
    page = new_page(b)
    mouse_click(page, page.locator("#page-language-select"), "footer language select (opens native popup)")
    page.wait_for_timeout(500)
    page.locator("#page-language-select").select_option("fr")
    page.wait_for_timeout(4000)
    out(f"   after choosing Français (popup choice emulated): url={page.url}")
    out(f"   navigations aborted (out of scope): {[l for l in LOG[n0:] if 'navigation' in l]}")
    done(page)
    out("-- KEYBOARD --")
    n0 = len(LOG)
    page = new_page(b)
    n = tab_until(page, lambda d: "id=page-language-select" in d, max_tabs=90, show=False)
    out(f"   Tab x{n} -> {active(page)}")
    page.keyboard.type("Fran", delay=80)
    page.wait_for_timeout(4000)
    out(f"   typed 'Fran': value={ev(page, JS_2)!r} url={page.url}")
    out(f"   navigations aborted (out of scope): {[l for l in LOG[n0:] if 'navigation' in l]}")
    done(page)
    out("-- KEYBOARD: single ArrowDown on the closed select (does it switch language immediately?) --")
    n0 = len(LOG)
    page = new_page(b)
    n = tab_until(page, lambda d: "id=page-language-select" in d, max_tabs=90, show=False)
    page.keyboard.press("ArrowDown"); page.wait_for_timeout(3000)
    out(f"   ArrowDown: value={ev(page, JS_3)!r} url={page.url}")
    out(f"   navigations aborted: {[l for l in LOG[n0:] if 'navigation' in l]}")
    page.keyboard.press("Escape"); page.wait_for_timeout(300)
    done(page)


with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    out("audit start", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    tasks = [lambda b: menu_task(b, "products-menu-vpn", "Products", "m24-c-menu-panel-products", "/en-US/products/vpn/"),
             lambda b: menu_task(b, "about-menu-manifesto", "About us", "m24-c-menu-panel-about", "/en-US/about/manifesto/"),
             task_pause, task_careers, task_language]
    for t in tasks:
        try:
            t(b)
        except Exception:
            out("   ERROR", traceback.format_exc()[-1500:])
    dump_log()
    b.close()
