"""Exploratory probe 4: one key per fresh page on Shop / More Shop pages / More."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety
from playwright.sync_api import sync_playwright

START = "https://www.tpgarcdemo.com/"
ACTIVE = """() => { const e=document.activeElement; if(!e) return null; const t=(e.innerText||e.value||e.getAttribute('aria-label')||'').trim().replace(/\\s+/g,' ').slice(0,40);
  return e.tagName+(e.getAttribute('role')?'[role='+e.getAttribute('role')+']':'')+(e.getAttribute('href')?'[href='+e.getAttribute('href')+']':'')+(t?' "'+t+'"':''); }"""
SUBVIS = """() => [...document.querySelectorAll('wix-dropdown-menu a')].filter(e=>{const r=e.getBoundingClientRect();return r.y>60&&r.width>0&&r.height>0&&getComputedStyle(e).visibility!=='hidden'}).map(e=>e.innerText.trim()+'(ti='+e.getAttribute('tabindex')+')')"""


def tab_to(page, text, n=20):
    for i in range(n):
        page.keyboard.press("Tab")
        a = page.evaluate(ACTIVE)
        if a and text in a:
            return a
    return None


EXP = "document.querySelector('wix-dropdown-menu [role=button]').getAttribute('aria-expanded')"
cases = [("\"Shop\"", "Enter"), ("\"Shop\"", "Space"), ("More Shop pages", "Enter"), ("More Shop pages", "Space"), ("\"More\"", "Enter"), ("\"More\"", "Space")]
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    safety.install(ctx)
    for target, key in cases:
        page = ctx.new_page()
        safety.goto(page, START)
        page.wait_for_timeout(3500)
        a = tab_to(page, target)
        page.keyboard.press(key)
        page.wait_for_timeout(700)
        sub = page.evaluate(SUBVIS)
        print(f"{target} + {key}: focused={a} -> submenu={sub} expanded={page.evaluate(EXP)} active={page.evaluate(ACTIVE)} url={page.url} scrollY={page.evaluate('scrollY')}")
        if sub:
            trail = []
            for i in range(4):
                page.keyboard.press("Tab")
                trail.append(page.evaluate(ACTIVE))
            print("   Tab x4:", trail, "submenu still:", len(page.evaluate(SUBVIS)))
        page.close()
    b.close()
