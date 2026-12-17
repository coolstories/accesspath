import asyncio
from playwright.async_api import async_playwright
from safety import Safety, new_context, redact
async def main():
    s = Safety("www.ssa.gov", log=lambda x: None)
    async with async_playwright() as pw:
        b, ctx = await new_context(pw, s)
        p = await ctx.new_page()
        await s.load_robots(p)
        await p.goto("https://www.ssa.gov/", wait_until="load"); await p.wait_for_timeout(2500)
        await p.locator("button.usa-nav__link", has_text="Benefits").first.click(); await p.wait_for_timeout(600)
        L = "document.querySelector(\"#basic-nav-section-1 a[href='/retirement']\")"
        geo = f"() => {{ const a={L}; const r=a.getBoundingClientRect(); const s=a.firstElementChild.getBoundingClientRect(); return [Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height),'span',Math.round(s.x),Math.round(s.y),Math.round(s.width),Math.round(s.height), getComputedStyle(a).display, document.getElementById('basic-nav-section-1').getBoundingClientRect().top]; }}"
        print("before hover", await p.evaluate(geo))
        await p.screenshot(path="dbg_menu_open.png")
        sb = await p.evaluate(f"(() => {{ const r={L}.firstElementChild.getBoundingClientRect(); return [r.x+5, r.y+r.height/2]; }})()")
        await p.mouse.move(*sb); await p.wait_for_timeout(300)
        print("hover", await p.evaluate(geo))
        await p.mouse.down(); await p.wait_for_timeout(300)
        print("down", await p.evaluate(geo), await p.evaluate(f"(() => document.elementFromPoint({sb[0]},{sb[1]}).outerHTML.slice(0,60))()"))
        await p.screenshot(path="dbg_menu_down.png")
        await p.mouse.up(); await p.wait_for_timeout(1500)
        print("url", p.url)
        await b.close()
asyncio.run(main())
