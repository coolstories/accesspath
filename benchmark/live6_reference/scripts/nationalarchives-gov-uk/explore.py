import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
import safety

HERE = os.path.dirname(os.path.abspath(__file__))
HOST, PREFIX, START = "www.nationalarchives.gov.uk", "/", "https://www.nationalarchives.gov.uk/"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = safety.new_context(b, HOST, PREFIX)
    page = ctx.new_page()
    page.goto(START, wait_until="load", timeout=60000)
    page.wait_for_timeout(1500)
    page.get_by_role("button", name="Reject cookies").click()
    page.wait_for_timeout(1000)
    print("cookies", ctx.cookies())
    resp = page.goto("https://www.nationalarchives.gov.uk/search/", wait_until="load", timeout=60000)
    page.wait_for_timeout(3000)
    print("search status", resp.status, page.url, page.title())
    open(os.path.join(HERE, "source", "search.html.rendered"), "w").write(page.content())
    try:
        open(os.path.join(HERE, "source", "search.html.served"), "w").write(resp.text())
    except Exception as e:
        print("served err", e)
    page.screenshot(path=os.path.join(HERE, "source", "search.png"))
    print(page.evaluate("""() => [...document.querySelectorAll('form')].map(f => f.outerHTML.slice(0,2500))"""))
    b.close()
