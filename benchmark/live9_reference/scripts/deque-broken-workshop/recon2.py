"""Recon: open both modals with the mouse and save their DOM."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = b.new_context(viewport={"width": 1280, "height": 860})
    safety.install(ctx)
    page = ctx.new_page()
    safety.goto(page, "https://broken-workshop.dequelabs.com/")
    page.wait_for_selector("[data-testid=view-button]")
    page.locator("[data-testid=view-button]").first.click()
    page.wait_for_timeout(1000)
    open(os.path.join(HERE, "source", "rendered_cook_modal.html"), "w").write(page.content())
    page.screenshot(path=os.path.join(HERE, "source", "cook_modal.png"))
    print(page.evaluate("() => { const m = document.querySelector('.dqpl-modal.dqpl-dialog-show, .dqpl-modal[aria-hidden=false], [role=dialog]'); return m ? m.outerHTML.slice(0,4000) : 'NO DIALOG'; }"))
    b.close()
