"""Keyboard-accessibility reference audit for wsu-dashboard-sample.

Step 1 (gate): load the in-scope start page in a plain Playwright Chromium
(no stealth, no UA override, no evasion). If the server refuses the automated
browser (HTTP 4xx/5xx or a challenge page), stop: every task is
could_not_determine. Bot protection is never evaded.
Step 2 (only if the gate passes): per-task mouse / keyboard scripts.
"""
import asyncio, datetime, os, sys
from playwright.async_api import async_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import safety  # noqa: E402

START = "https://web.wsu.edu/accessibility-dashboard-sample/"
ATTEMPTS = 3
WAIT_S = 20


async def gate(ctx, s):
    results = []
    for i in range(ATTEMPTS):
        page = await ctx.new_page()
        ts = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
        try:
            resp = await page.goto(START, wait_until="load", timeout=45000)
            status = resp.status if resp else None
            headers = await resp.all_headers() if resp else {}
            title = await page.title()
            body = (await page.inner_text("body"))[:200].replace("\n", " ")
        except Exception as e:  # network error
            status, headers, title, body = None, {}, "", f"EXC {e}"
        ua = await page.evaluate("navigator.userAgent")
        print(f"[{ts}] attempt {i+1}: GET {START} -> status={status} server={headers.get('server')} "
              f"title={title!r} body={body!r}")
        print(f"    navigator.userAgent={ua}")
        results.append(status)
        await page.close()
        if status == 200:
            break
        if i < ATTEMPTS - 1:
            await asyncio.sleep(WAIT_S)
    return results


async def main():
    s = safety.Safety()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        print("browser:", b.version, "viewport 1280x900, headless (Playwright default)")
        ctx = await b.new_context(viewport={"width": 1280, "height": 900})
        await s.install(ctx)
        statuses = await gate(ctx, s)
        print("safety aborted:", s.drain())
        if 200 not in statuses:
            print("GATE FAILED: server refused the automated browser on every attempt "
                  f"(statuses {statuses}). Not evading. All tasks -> could_not_determine.")
        else:
            print("GATE PASSED (unexpected relative to recon): task scripts would run here.")
        await b.close()


if __name__ == "__main__":
    asyncio.run(main())
