import asyncio
from playwright.async_api import async_playwright
JS = """() => { const v = (s) => { const e=document.querySelector(s); if(!e) return 'absent'; const r=e.getBoundingClientRect(); const cs=getComputedStyle(e); return (cs.display!=='none' && cs.visibility!=='hidden' && r.width>0 && r.height>0) ? 'visible' : 'hidden'; };
 return {div: v('div.uscb-header-search-input'), button: v('button.uscb-header-search-icon')}; }"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w,h in [(1280,860),(1366,900)]:
            pg = await b.new_page(viewport={"width":w,"height":h})
            await pg.goto("https://www.census.gov/", wait_until="domcontentloaded", timeout=45000); await pg.wait_for_timeout(2500)
            print(w, h, await pg.evaluate(JS)); await pg.close()
        await b.close()
asyncio.run(main())
