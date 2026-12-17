"""Exploratory probe 2: what real mouse clicks on home-page widgets do (one fresh page each)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
SHOT = os.path.join(HERE, "shots")
START = "https://www.tpgarcdemo.com/"


def click_center(page, loc):
    loc.scroll_into_view_if_needed()
    page.wait_for_timeout(500)
    bb = loc.bounding_box()
    page.mouse.click(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)


CASES = {
    "login": lambda pg: pg.locator("button", has_text="Log In").first,
    "cart": lambda pg: pg.locator("a[data-hook=cart-icon-button]"),
    "gallery_women": lambda pg: pg.locator("section#comp-l5ibrvwp").get_by_text("WOMEN COLLECTION").first,
    "next_product": lambda pg: pg.locator("button[aria-label='Next Product']"),
    "shop_now_btn": lambda pg: pg.locator("button[aria-label='Shop Now']"),
    "chat": lambda pg: pg.frame_locator("iframe[title='Wix Chat']").locator("body"),
}

which = sys.argv[1:] or list(CASES)
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    safety.install(ctx)
    for name in which:
        page = ctx.new_page()
        safety.goto(page, START)
        page.wait_for_timeout(3500)
        print("=====", name)
        if name == "chat":
            fr = page.locator("iframe[title='Wix Chat']")
            bb = fr.bounding_box()
            print("chat iframe box", bb)
            page.mouse.click(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
        elif name == "next_product":
            loc = CASES[name](page)
            first_vis = page.evaluate("[...document.querySelectorAll('[role=group] a[href*=product-page]')].filter(a=>{const r=a.getBoundingClientRect();return r.left>=0&&r.right<=1280}).map(a=>a.href.split('/').pop()).slice(0,8)")
            print("visible products before", first_vis)
            click_center(page, loc)
            page.wait_for_timeout(1200)
            print("visible products after", page.evaluate("[...document.querySelectorAll('[role=group] a[href*=product-page]')].filter(a=>{const r=a.getBoundingClientRect();return r.left>=0&&r.right<=1280}).map(a=>a.href.split('/').pop()).slice(0,8)"))
        elif name == "gallery_women":
            print(page.evaluate("[...document.querySelectorAll('section#comp-l5ibrvwp [role=link], section#comp-l5ibrvwp a')].map(e=>e.outerHTML.slice(0,300))"))
            loc = CASES[name](page)
            click_center(page, loc)
        else:
            click_center(page, CASES[name](page))
        page.wait_for_timeout(2500)
        print("url after:", page.url)
        print("dialogs:", page.evaluate("[...document.querySelectorAll('[role=dialog],[aria-modal=true]')].map(d=>d.tagName+' '+(d.getAttribute('aria-label')||'')+' vis='+(d.getBoundingClientRect().width>0)+' '+d.innerText.slice(0,120).replace(/\\n/g,' | '))"))
        print("active:", page.evaluate("(()=>{const e=document.activeElement;return e.tagName+' '+(e.getAttribute('aria-label')||e.innerText||'').slice(0,60)})()"))
        page.screenshot(path=os.path.join(SHOT, f"mouse_{name}.png"))
        page.close()
    b.close()
print("non-beacon safety log:")
for l in safety.LOG:
    if any(k in l for k in ("frog.wix", "panorama", "collect", "sentry")):
        continue
    print(" ", l[:220])
