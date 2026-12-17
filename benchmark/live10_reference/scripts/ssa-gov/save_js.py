"""Load the start page once and save the bodies of same-host JS files the page itself fetched (redacted)."""
import asyncio, re, sys, pathlib, hashlib
from playwright.async_api import async_playwright
from safety import Safety, new_context

HERE = pathlib.Path(__file__).parent
SRC = HERE / "source" / "js"
SRC.mkdir(parents=True, exist_ok=True)
HOST = sys.argv[1]
START = f"https://{HOST}/"
REDACT = [(re.compile(r"G-[A-Z0-9]{6,12}"), "G-REDACTED"), (re.compile(r"GTM-[A-Z0-9]{4,10}"), "GTM-REDACTED"),
          (re.compile(r"AIza[0-9A-Za-z_\-]{20,}"), "AIza-REDACTED")]

async def main():
    safety = Safety(HOST)
    saved = []
    async def on_resp(resp):
        url = resp.url
        if HOST in url.split("/")[2] and (".js" in url) and resp.request.resource_type == "script":
            try:
                body = await resp.text()
            except Exception as e:
                return
            for r, t in REDACT:
                body = r.sub(t, body)
            name = re.sub(r"[^A-Za-z0-9_.-]", "_", url.split("?")[0].split("/")[-1])[:60]
            name = f"{hashlib.md5(url.encode()).hexdigest()[:6]}_{name}"
            (SRC / name).write_text(body)
            saved.append((name, url[:160], len(body)))
    async with async_playwright() as pw:
        browser, ctx = await new_context(pw, safety)
        page = await ctx.new_page()
        page.on("response", lambda r: asyncio.ensure_future(on_resp(r)))
        await page.goto(START, wait_until="load")
        await page.wait_for_timeout(4000)
        await browser.close()
    for s in saved:
        print(s)

asyncio.run(main())
