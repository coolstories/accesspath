"""Recon: gutenberg.org home page: forms, menus, banners, Tab sequence; one search results page structure."""
import json
import time
from playwright.sync_api import sync_playwright
from common import Session, make_logger, focus, fstr

log = make_logger("recon.log")
with sync_playwright() as pw:
    s = Session(pw, log)
    p = s.page
    r = s.goto("https://www.gutenberg.org/")
    time.sleep(2)
    log(f"status {r.status if r else None} title {p.title()} url {p.url}")
    p.screenshot(path="recon_home.png")
    info = p.evaluate("""() => ({
      forms: [...document.forms].map(f => ({action: f.action, method: f.method, id: f.id,
         fields: [...f.elements].map(e => ({tag: e.tagName, name: e.name, id: e.id, type: e.type,
            label: e.labels && e.labels[0] ? e.labels[0].innerText.trim() : e.getAttribute('aria-label') || e.placeholder}))})),
      buttons: [...document.querySelectorAll('button,[role=button],[aria-expanded],details>summary')].map(e => ({tag:e.tagName,id:e.id,cls:e.className.toString().slice(0,60),
         text:(e.innerText||'').trim().slice(0,40), al:e.getAttribute('aria-label'), exp:e.getAttribute('aria-expanded'), ti:e.tabIndex, vis: !!e.getBoundingClientRect().width})),
      clickables: [...document.querySelectorAll('[onclick],[class*=dropdown],[class*=menu],[class*=carousel],[class*=slide]')].slice(0,30).map(e=>({tag:e.tagName,id:e.id,cls:e.className.toString().slice(0,60),ti:e.tabIndex,vis:!!e.getBoundingClientRect().width,text:(e.innerText||'').trim().slice(0,50)})),
      banners: [...document.querySelectorAll('[class*=cookie],[id*=cookie],[class*=consent],[role=dialog],dialog,[class*=banner],[class*=donat]')].map(e=>({tag:e.tagName,id:e.id,cls:e.className.toString().slice(0,60),vis:!!e.getBoundingClientRect().width}))
    })""")
    log(json.dumps(info, indent=1))
    log("--- Tab sequence ---")
    for i in range(1, 70):
        p.keyboard.press("Tab")
        time.sleep(0.08)
        log(f"Tab {i}: {fstr(focus(p))}")
    log(f"aborted {s.aborted} nav_aborted {s.nav_aborted}")
    s.close()
