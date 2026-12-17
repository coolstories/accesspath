"""Probe: why does #return-to-top not become visible after a mouse-wheel scroll?"""
import json, os, sys
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import safety  # noqa

ST = """() => {const e=document.querySelector('#return-to-top'); const cs=getComputedStyle(e);
 return {scrollY:Math.round(scrollY), docScroll:document.documentElement.scrollTop, bodyScroll:document.body.scrollTop,
   cls:e.className, vis:cs.visibility, op:cs.opacity, disp:cs.display,
   bodyOverflow:getComputedStyle(document.body).overflow, htmlOverflow:getComputedStyle(document.documentElement).overflow,
   mainOverflow:getComputedStyle(document.querySelector('.main-content')).overflowY, mainScroll:document.querySelector('.main-content').scrollTop,
   jq: typeof jQuery}}"""
with sync_playwright() as pw:
    b = pw.chromium.launch(headless=True)
    ctx = b.new_context(viewport=safety.VIEWPORT)
    safety.install(ctx)
    p = ctx.new_page()
    safety.goto(p, "https://fakewinebarrel.com/")
    p.wait_for_timeout(1500)
    print("load", json.dumps(p.evaluate(ST)))
    p.mouse.move(640, 430)
    p.mouse.wheel(0, 700)
    for t in (300, 1000, 2500):
        p.wait_for_timeout(t)
        print("after wheel +%d" % t, json.dumps(p.evaluate(ST)))
    p.keyboard.press("End")
    p.wait_for_timeout(1500)
    print("after End", json.dumps(p.evaluate(ST)))
    b.close()
print("SAFETY", len(safety.LOG), "entries (analytics POSTs)")
