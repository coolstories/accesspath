"""Exploratory probe 3: keyboard behaviour of the Shop and More menu items (keys only)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety
from playwright.sync_api import sync_playwright

START = "https://www.tpgarcdemo.com/"
ACTIVE = """() => { const e=document.activeElement; if(!e) return null; const t=(e.innerText||e.value||e.getAttribute('aria-label')||'').trim().replace(/\\s+/g,' ').slice(0,40);
  return e.tagName+(e.getAttribute('role')?'[role='+e.getAttribute('role')+']':'')+(e.getAttribute('href')?'[href='+e.getAttribute('href')+']':'')+(t?' "'+t+'"':''); }"""
SUBVIS = """() => [...document.querySelectorAll('wix-dropdown-menu ul ul a')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&getComputedStyle(e).visibility!=='hidden'}).map(e=>e.innerText.trim()+'(ti='+e.getAttribute('tabindex')+')')"""


def tab_to(page, text, n=20):
    for i in range(n):
        page.keyboard.press("Tab")
        a = page.evaluate(ACTIVE)
        if a and text in a:
            return a
    return None


with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    safety.install(ctx)
    page = ctx.new_page()
    safety.goto(page, START)
    page.wait_for_timeout(3500)
    print("Shop:", tab_to(page, '"Shop"'))
    for k in ["Enter", "Space", "ArrowDown"]:
        page.keyboard.press(k)
        page.wait_for_timeout(500)
        print(f"  {k} on Shop -> submenu visible: {page.evaluate(SUBVIS)} active: {page.evaluate(ACTIVE)} url: {page.url}")
    page.keyboard.press("Tab")
    print("  Tab ->", page.evaluate(ACTIVE))
    page.keyboard.press("Enter")
    page.wait_for_timeout(600)
    print("  Enter on More Shop pages -> submenu:", page.evaluate(SUBVIS), "expanded:", page.evaluate("document.querySelector('wix-dropdown-menu [role=button]').getAttribute('aria-expanded')"))
    for i in range(3):
        page.keyboard.press("Tab")
        print("  Tab ->", page.evaluate(ACTIVE), "submenu:", len(page.evaluate(SUBVIS)))
    page.keyboard.press("Escape")
    page.wait_for_timeout(400)
    print("  Escape -> submenu:", len(page.evaluate(SUBVIS)), "active", page.evaluate(ACTIVE))
    page.close()

    page = ctx.new_page()
    safety.goto(page, START)
    page.wait_for_timeout(3500)
    print("More:", tab_to(page, '"More"'))
    for k in ["Enter", "Space", "ArrowDown", "ArrowRight"]:
        page.keyboard.press(k)
        page.wait_for_timeout(500)
        print(f"  {k} on More -> submenu visible: {page.evaluate(SUBVIS)} active: {page.evaluate(ACTIVE)}")
    print("  More outerHTML:", page.evaluate("(()=>{const li=[...document.querySelectorAll('wix-dropdown-menu > nav > ul > li')].pop(); return li.outerHTML.slice(0,1500)})()"))
    for i in range(3):
        page.keyboard.press("Tab")
        print("  Tab ->", page.evaluate(ACTIVE))
    page.close()
    b.close()
print("non-beacon:", [l[:150] for l in safety.LOG if not any(k in l for k in ("frog.wix", "panorama", "collect", "sentry", "currencyconverter", "engage.wixapps"))])
