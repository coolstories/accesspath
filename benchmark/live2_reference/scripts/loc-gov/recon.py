"""Recon: load the loc.gov home page, list interactive controls and the first Tab sequence."""
import json
import time
from playwright.sync_api import sync_playwright
from common import Session, make_logger, focus, fstr

log = make_logger("recon.log")
with sync_playwright() as pw:
    s = Session(pw, log)
    r = s.goto("https://www.loc.gov/")
    log(f"status {r.status if r else None} title {s.page.title()} url {s.page.url}")
    time.sleep(2)
    s.page.screenshot(path="recon_home.png")
    info = s.page.evaluate("""() => {
      const out = {};
      out.forms = [...document.forms].map(f => ({action: f.action, method: f.method, id: f.id,
         fields: [...f.elements].map(e => ({tag: e.tagName, name: e.name, id: e.id, type: e.type,
            label: e.labels && e.labels[0] ? e.labels[0].innerText.trim() : e.getAttribute('aria-label'),
            options: e.tagName==='SELECT' ? [...e.options].map(o=>o.value+'|'+o.text.trim()).slice(0,30) : undefined}))}));
      out.carousels = [...document.querySelectorAll('[class*=carousel],[class*=slick],[class*=slider],[class*=swiper],[aria-roledescription]')]
        .slice(0,30).map(e => ({tag:e.tagName, id:e.id, cls:e.className.toString().slice(0,100), ard:e.getAttribute('aria-roledescription'), label:e.getAttribute('aria-label')}));
      out.buttons = [...document.querySelectorAll('button,[role=button]')].map(e => ({tag:e.tagName,id:e.id,cls:e.className.toString().slice(0,80),
         text:(e.innerText||'').trim().slice(0,40), al:e.getAttribute('aria-label'), exp:e.getAttribute('aria-expanded'), ti:e.tabIndex,
         vis: !!(e.getBoundingClientRect().width)}));
      out.dialogs = [...document.querySelectorAll('[role=dialog],dialog,[class*=cookie],[class*=consent],[id*=cookie]')].map(e=>({tag:e.tagName,id:e.id,cls:e.className.toString().slice(0,80),vis:!!e.getBoundingClientRect().width}));
      return out;
    }""")
    log(json.dumps(info, indent=1))
    log("--- Tab sequence ---")
    for i in range(1, 90):
        s.page.keyboard.press("Tab")
        time.sleep(0.08)
        log(f"Tab {i}: {fstr(focus(s.page))}")
    log(f"aborted {s.aborted} nav_aborted {s.nav_aborted}")
    s.close()
