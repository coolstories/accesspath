"""Probe: why does clicking the float-cart X not close the cart?"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = b.new_context(viewport={"width": 1280, "height": 860}); safety.install(ctx)
    page = ctx.new_page(); safety.goto(page, "https://bstackdemo.com/")
    page.wait_for_selector(".shelf-item"); page.wait_for_timeout(800)
    bb = page.locator(".bag--float-cart-closed").bounding_box(); print("bag bb", bb)
    page.mouse.click(bb["x"]+bb["width"]/2, bb["y"]+bb["height"]/2); page.wait_for_timeout(800)
    x = page.locator(".float-cart__close-btn"); xb = x.bounding_box(); print("X bb", xb)
    cx, cy = xb["x"]+xb["width"]/2, xb["y"]+xb["height"]/2
    print("elementFromPoint", page.evaluate(f"() => {{ const e=document.elementFromPoint({cx},{cy}); return e.outerHTML.slice(0,200) + ' cls=' + e.className; }}"))
    print("X style", page.evaluate("() => { const e=document.querySelector('.float-cart__close-btn'); const c=getComputedStyle(e); return [c.position,c.zIndex,c.pointerEvents,c.cursor, e.outerHTML]; }"))
    page.mouse.click(cx, cy); page.wait_for_timeout(1000)
    print("open after X click:", page.evaluate("() => document.querySelector('.float-cart').className"))
    page.screenshot(path="source/cart_open.png")
    # Try clicking the 'X' text glyph area more precisely and with mouse down/up
    page.mouse.move(cx, cy); page.mouse.down(); page.mouse.up(); page.wait_for_timeout(1000)
    print("open after 2nd X click:", page.evaluate("() => document.querySelector('.float-cart').className"))
    bt = page.locator(".float-cart .buy-btn").bounding_box(); print("buy-btn bb", bt, page.inner_text(".float-cart .buy-btn"))
    page.mouse.click(bt["x"]+bt["width"]/2, bt["y"]+bt["height"]/2); page.wait_for_timeout(1000)
    print("open after Continue Shopping:", page.evaluate("() => document.querySelector('.float-cart').className"))
    b.close()
