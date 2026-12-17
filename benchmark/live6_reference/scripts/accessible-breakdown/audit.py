"""Reference audit for accessible-breakdown (https://practice.accessible.org/keyboard-breakdown).

Goal of this script: establish which interactive functions exist on the in-scope page
(prefix /keyboard-breakdown) that a mouse user can operate with an observable result,
and record keyboard behaviour of every focusable element.
JS evaluation is used only to observe state; all interaction is page.mouse / page.keyboard.
Safety routing via safety.py (own copy).
"""
import asyncio, os, sys, json
from urllib.parse import urljoin
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety
from playwright.async_api import async_playwright

URL = "https://practice.accessible.org/keyboard-breakdown"
SHOTS = "/private/tmp/claude-501/s/661368763829/scratchpad/p9/breakdown"
os.makedirs(SHOTS, exist_ok=True)

ACTIVE = """() => { const a=document.activeElement; if(!a||a===document.body) return 'BODY';
 const r=a.getBoundingClientRect();
 const t=(a.innerText||a.getAttribute('aria-label')||'').replace(/\\s+/g,' ').trim().slice(0,45);
 return `${a.tagName}${a.className?'.'+String(a.className).split(' ')[0]:''} "${t}" href=${a.getAttribute('href')} at ${Math.round(r.x)},${Math.round(r.y)} ${Math.round(r.width)}x${Math.round(r.height)}`; }"""

SNAP = """() => document.body.innerHTML.length + ':' + [...document.querySelectorAll('[aria-expanded],[aria-pressed],[hidden],[data-open]')].map(e=>e.outerHTML.slice(0,80)).join('|')"""


def log(*a):
    print(" ".join(str(x) for x in a), flush=True)


async def fresh(b):
    ctx = await b.new_context(viewport={"width": 1280, "height": 860})
    await safety.setup(ctx)
    nav = []
    ctx.on("request", lambda r: nav.append(r.url) if r.is_navigation_request() and safety._is_top(r) else None)
    page = await ctx.new_page()
    resp = await page.goto(URL, wait_until="load")
    await page.wait_for_timeout(1000)
    nav.clear()
    return ctx, page, nav, resp


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        log("browser", b.version, "viewport 1280x860 headless")
        ctx, page, nav, resp = await fresh(b)
        log("status", resp.status, "final url", page.url, "title", await page.title())
        await page.screenshot(path=f"{SHOTS}/top.png")
        await page.screenshot(path=f"{SHOTS}/full.png", full_page=True)

        # 1. inventory of potentially interactive elements
        inv = await page.evaluate("""() => [...document.querySelectorAll('a,button,input,select,textarea,summary,[tabindex],[onclick],[role=button],[role=tab],[role=menuitem],[contenteditable]')].map(e => {
            const r=e.getBoundingClientRect(); const s=getComputedStyle(e);
            let hiddenAnc=null, x=e; while(x){ if(x.getAttribute && x.getAttribute('aria-hidden')==='true'){hiddenAnc=x.className; break;} x=x.parentElement; }
            return {tag:e.tagName, text:(e.innerText||e.getAttribute('aria-label')||'').replace(/\\s+/g,' ').trim().slice(0,40),
              href:e.getAttribute('href'), tabindex:e.getAttribute('tabindex'), display:s.display,
              box:[Math.round(r.x),Math.round(r.y+scrollY),Math.round(r.width),Math.round(r.height)], ariaHiddenAncestor:hiddenAnc}; })""")
        log("\n=== INVENTORY of a/button/input/[tabindex]/[onclick] ===")
        for e in inv:
            absu = urljoin(page.url, e["href"]) if e["href"] else None
            e["in_scope"] = safety.in_scope(absu) if absu else None
            e["same_page_fragment"] = bool(e["href"] and e["href"].startswith("#"))
            log(json.dumps(e))

        # 2. JS event listeners (CDP)
        log("\n=== EVENT LISTENERS (CDP DOMDebugger) ===")
        cdp = await ctx.new_cdp_session(page)
        res = await cdp.send("Runtime.evaluate", {"expression": "Array.from(document.querySelectorAll('*'))", "returnByValue": False})
        props = await cdp.send("Runtime.getProperties", {"objectId": res["result"]["objectId"], "ownProperties": True})
        count = 0
        for pr in props["result"]:
            if not pr["name"].isdigit():
                continue
            oid = pr["value"]["objectId"]
            ls = await cdp.send("DOMDebugger.getEventListeners", {"objectId": oid})
            if ls["listeners"]:
                desc = pr["value"].get("description")
                log(desc, [l["type"] for l in ls["listeners"]])
                count += 1
        for tgt in ["document", "window"]:
            r2 = await cdp.send("Runtime.evaluate", {"expression": tgt})
            ls = await cdp.send("DOMDebugger.getEventListeners", {"objectId": r2["result"]["objectId"]})
            log(tgt, [l["type"] for l in ls["listeners"]])
        log("elements with listeners:", count)

        # 3. nav toggle state at this viewport
        log("\n=== NAV TOGGLE at 1280 ===")
        log(await page.evaluate("() => { const b=document.querySelector('.nav-toggle'); const n=document.getElementById('primary-nav'); return {toggleDisplay:getComputedStyle(b).display, navDisplay:getComputedStyle(n).display}; }"))

        # 4. mouse: click every visual 'control' in the preview panels; check DOM/URL change
        log("\n=== MOUSE: click preview controls (aria-hidden demos) ===")
        targets = await page.evaluate("""() => [...document.querySelectorAll('.pv-body .btn, .pv-body .tgl span, .pv-body .menu-list button')].map(e => { e.scrollIntoView({block:'center'}); const r=e.getBoundingClientRect(); return {text:e.textContent.trim(), y:Math.round(r.y+scrollY), x:Math.round(r.x+r.width/2), h:r.height}; })""")
        await page.evaluate("() => scrollTo(0,0)")
        for t in targets:
            before = await page.evaluate(SNAP)
            await page.evaluate(f"() => scrollTo(0, {t['y']} - 400)")  # scrolling only, to bring target under pointer
            await page.wait_for_timeout(150)
            sy = await page.evaluate("scrollY")
            await page.mouse.click(t["x"], t["y"] - sy + t["h"] / 2)
            await page.wait_for_timeout(300)
            after = await page.evaluate(SNAP)
            log(f"click '{t['text']}' -> DOM changed: {before != after}; url {page.url}; nav attempts {nav}; active {await page.evaluate(ACTIVE)}")
        await ctx.close()

        # 5. keyboard: full Tab order
        log("\n=== KEYBOARD: Tab order from page load ===")
        ctx, page, nav, resp = await fresh(b)
        seen = []
        for i in range(1, 40):
            await page.keyboard.press("Tab")
            await page.wait_for_timeout(80)
            a = await page.evaluate(ACTIVE)
            log(i, a)
            if a in seen[:1] and i > 2:
                break
            seen.append(a)
        await ctx.close()

        # 6. skip link: visibility to mouse vs keyboard, and activation
        log("\n=== SKIP LINK ===")
        ctx, page, nav, resp = await fresh(b)
        log("unfocused skip link box:", await page.evaluate("() => { const r=document.querySelector('a.skip').getBoundingClientRect(); return [r.x,r.y,r.width,r.height]; }"))
        await page.keyboard.press("Tab")
        log("Tab -> ", await page.evaluate(ACTIVE))
        await page.keyboard.press("Enter")
        await page.wait_for_timeout(500)
        log("Enter -> url", page.url, "active", await page.evaluate(ACTIVE), "scrollY", await page.evaluate("scrollY"))
        await page.keyboard.press("Tab")
        log("next Tab ->", await page.evaluate(ACTIVE))
        await ctx.close()

        # 6b. TASK scroll-overflowing-code-block: any scrollable regions?
        log("\n=== TASK scroll-overflowing-code-block ===")
        ctx, page, nav, resp = await fresh(b)
        scrollers = await page.evaluate("""() => [...document.querySelectorAll('pre, code, div, figure, section')].filter(e => {
            const s=getComputedStyle(e); return (e.scrollWidth>e.clientWidth+1 && /auto|scroll/.test(s.overflowX)) || (e.scrollHeight>e.clientHeight+1 && /auto|scroll/.test(s.overflowY)); })
            .map(e => ({tag:e.tagName, cls:e.className, text:e.textContent.slice(0,60), scrollW:e.scrollWidth, clientW:e.clientWidth, overflowX:getComputedStyle(e).overflowX, tabindex:e.getAttribute('tabindex')}))""")
        log("scrollable regions:", json.dumps(scrollers))
        PRE = "[...document.querySelectorAll('pre')].find(p => p.scrollWidth > p.clientWidth + 1)"
        # mouse: wheel horizontally over the block
        sy_target = await page.evaluate(f"() => {{ const r=({PRE}).getBoundingClientRect(); return r.y + scrollY; }}")
        await page.mouse.move(640, 400)
        await page.mouse.wheel(0, sy_target - 400)
        await page.wait_for_timeout(800)
        box = await page.evaluate(f"() => {{ const r=({PRE}).getBoundingClientRect(); return [r.x,r.y,r.width,r.height]; }}")
        log("mouse: block box after vertical wheel", [round(v) for v in box], "scrollLeft", await page.evaluate(f"() => ({PRE}).scrollLeft"))
        await page.mouse.move(box[0] + box[2] / 2, box[1] + box[3] / 2)
        await page.mouse.wheel(300, 0)
        await page.wait_for_timeout(800)
        log("mouse: horizontal wheel (dx=300) over block -> scrollLeft", await page.evaluate(f"() => ({PRE}).scrollLeft"),
            "max", await page.evaluate(f"() => ({PRE}).scrollWidth - ({PRE}).clientWidth"))
        await page.screenshot(path=f"{SHOTS}/pre_mouse.png")
        await ctx.close()
        # keyboard
        ctx, page, nav, resp = await fresh(b)
        n = 0
        for i in range(1, 30):
            await page.keyboard.press("Tab")
            await page.wait_for_timeout(60)
            if await page.evaluate(f"() => document.activeElement === ({PRE})"):
                n = i
                break
        log("kbd: Tab x", n, "active:", await page.evaluate(ACTIVE), "focus-visible:", await page.evaluate("() => document.activeElement.matches(':focus-visible')"),
            "outline:", await page.evaluate("() => { const s=getComputedStyle(document.activeElement); return s.outlineStyle+' '+s.outlineWidth+' '+s.outlineColor; }"))
        for k in ["ArrowRight", "ArrowRight", "ArrowRight", "ArrowRight", "ArrowRight"]:
            await page.keyboard.press(k)
            await page.wait_for_timeout(150)
        log("kbd: ArrowRight x5 -> scrollLeft", await page.evaluate(f"() => ({PRE}).scrollLeft"), "active:", await page.evaluate(ACTIVE))
        await page.keyboard.press("End")
        await page.wait_for_timeout(500)
        log("kbd: End -> scrollLeft", await page.evaluate(f"() => ({PRE}).scrollLeft"), "window scrollY", await page.evaluate("scrollY"))
        await page.keyboard.press("ArrowLeft")
        await page.keyboard.press("ArrowLeft")
        await page.wait_for_timeout(400)
        log("kbd: ArrowLeft x2 -> scrollLeft", await page.evaluate(f"() => ({PRE}).scrollLeft"))
        await page.screenshot(path=f"{SHOTS}/pre_kbd.png")
        await ctx.close()

        # 7. demonstrate that content links leave the prefix (safety abort)
        log("\n=== OUT-OF-SCOPE LINK CHECK (mouse click, navigation aborted by safety) ===")
        ctx, page, nav, resp = await fresh(b)
        bx = await page.evaluate("() => { const a=[...document.querySelectorAll('a')].find(a=>a.textContent.includes('Back to the practice page')); const r=a.getBoundingClientRect(); return [r.x,r.y,r.width,r.height]; }")
        await page.mouse.click(bx[0] + bx[2] / 2, bx[1] + bx[3] / 2)
        await page.wait_for_timeout(1000)
        log("clicked 'Back to the practice page' -> nav attempts", nav, "page url", page.url)
        await ctx.close()
        await b.close()
    log("\n=== SAFETY LOG ===")
    for e in safety.LOG:
        log(e)

asyncio.run(main())
