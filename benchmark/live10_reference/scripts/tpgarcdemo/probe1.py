"""Exploratory probe 1: screenshots + outerHTML of key home-page widgets; hover on Shop / More."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
SHOT = os.path.join(HERE, "shots")
os.makedirs(SHOT, exist_ok=True)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    safety.install(ctx)
    page = ctx.new_page()
    safety.goto(page, "https://www.tpgarcdemo.com/")
    page.wait_for_timeout(4000)
    page.screenshot(path=os.path.join(SHOT, "home_full.png"), full_page=True)
    def oh(sel, n=1500):
        try:
            print("----", sel)
            print(page.locator(sel).first.evaluate(f"e=>e.outerHTML.slice(0,{n})"))
        except Exception as e:
            print("ERR", e)
    oh("wix-dropdown-menu", 4000)
    oh("a[role=button][href*=cart-page]", 800)
    oh("section#comp-l5ibrvwp", 3000)
    oh("section#comp-l5ibrvwp1", 3000)
    oh("iframe[title='Currency Converter']", 600)
    oh("iframe[title='Wix Chat']", 600)
    print("iframes:", page.evaluate("[...document.querySelectorAll('iframe')].map(f=>[f.title,f.src.slice(0,80),JSON.stringify(f.getBoundingClientRect())])"))
    # hover Shop
    shop = page.locator("[role=button]", has_text="Shop").first
    bb = shop.bounding_box()
    page.mouse.move(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2, steps=4)
    page.wait_for_timeout(1000)
    print("after hover Shop aria-expanded:", shop.get_attribute("aria-expanded"))
    page.screenshot(path=os.path.join(SHOT, "hover_shop.png"))
    print("visible submenu links:", page.evaluate("[...document.querySelectorAll('wix-dropdown-menu a, wix-dropdown-menu [role]')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&getComputedStyle(e).visibility!=='hidden'}).map(e=>e.tagName+' '+(e.getAttribute('href')||'')+' '+e.innerText.trim().slice(0,30))"))
    more = page.locator("wix-dropdown-menu div[aria-haspopup]", has_text="More").last
    bb = more.bounding_box()
    page.mouse.move(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2, steps=4)
    page.wait_for_timeout(1000)
    page.screenshot(path=os.path.join(SHOT, "hover_more.png"))
    print("after hover More visible:", page.evaluate("[...document.querySelectorAll('wix-dropdown-menu a, wix-dropdown-menu [role]')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&getComputedStyle(e).visibility!=='hidden'}).map(e=>e.tagName+' '+(e.getAttribute('href')||'')+' '+e.innerText.trim().slice(0,30))"))
    b.close()
