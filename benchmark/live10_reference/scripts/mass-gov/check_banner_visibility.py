"""Supplementary check: is the state-banner panel actually rendered only when <details> is open? (keyboard only)"""
import asyncio
from playwright.async_api import async_playwright
from safety import Safety, new_context, redact
async def main():
    s = Safety("www.mass.gov", log=lambda x: None)
    async with async_playwright() as pw:
        b, ctx = await new_context(pw, s)
        p = await ctx.new_page()
        await s.load_robots(p)
        await p.goto("https://www.mass.gov/", wait_until="load"); await p.wait_for_timeout(2500)
        q = "() => { const p=document.getElementById('mds-state-banner-panel'); return [document.querySelector('details.mds-state-banner__details').open, p.checkVisibility({contentVisibilityAuto:true, visibilityProperty:true}), document.elementFromPoint(300, 70) && document.elementFromPoint(300,70).closest('#mds-state-banner-panel') !== null]; }"
        print("closed:", await p.evaluate(q))
        await p.keyboard.press("Tab"); await p.keyboard.press("Enter"); await p.wait_for_timeout(500)
        print("after Tab, Enter:", await p.evaluate(q))
        await p.screenshot(path="banner_open_keyboard.png", clip={"x":0,"y":0,"width":1280,"height":260})
        await b.close()
asyncio.run(main())
