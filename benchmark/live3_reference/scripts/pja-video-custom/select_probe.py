import sys
sys.path.insert(0, "/Users/nirvaangoel/Desktop/Hackathons/GenHacks/benchmark/live3_reference/scripts/pja-video-custom")
from safety import make_context, active
from playwright.sync_api import sync_playwright
URL="https://pauljadam.com/demos/video-custom.html"
R="()=>[document.getElementById('speed').value, document.getElementById('video').playbackRate]"
with sync_playwright() as p:
    for ch in [None, "chromium"]:
        b = p.chromium.launch(headless=True, channel=ch) if ch else p.chromium.launch(headless=True)
        print("== channel", ch, b.version)
        log=[]; ctx=make_context(b, URL, log); page=ctx.new_page()
        page.goto(URL, wait_until="networkidle"); page.wait_for_timeout(800)
        for i in range(11): page.keyboard.press("Tab"); page.wait_for_timeout(150)
        print(active(page))
        for k in ["ArrowDown","ArrowDown","Enter","Alt+ArrowDown","ArrowDown","Enter","2","Home","1","End","Escape"]:
            page.keyboard.press(k); page.wait_for_timeout(300); print(" ",k, page.evaluate(R), active(page))
        ctx.close()
        ctx=make_context(b, URL, log); page=ctx.new_page()
        page.goto(URL, wait_until="networkidle"); page.wait_for_timeout(800)
        vb=page.locator('#video').bounding_box(); page.mouse.move(vb['x']+160, vb['y']+280, steps=4); page.wait_for_timeout(200)
        sb=page.locator('#speed').bounding_box(); page.mouse.move(sb['x']+30, sb['y']+10, steps=4)
        page.mouse.click(sb['x']+30, sb['y']+10); page.wait_for_timeout(600)
        pass
        for dy in [30, 50, 70, -30, -50]:
            pass
        print(" mouse after click", page.evaluate(R))
        ctx.close(); b.close()
