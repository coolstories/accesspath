"""Control experiment (no network): does a plain native <select onchange> respond to keyboard in this headless
Chromium? Separates a browser/harness artefact from a site problem for the sort-results task."""
from playwright.sync_api import sync_playwright

HTML = """<!doctype html><button id=b>before</button>
<select id=s onchange="document.title='changed:'+this.value"><option value=relevance>Relevance</option>
<option value=title>Title (A-Z)</option><option value=popularity>Popularity</option>
<option value=last_harvested_date>Last Published Date</option></select>"""

with sync_playwright() as pw:
    for channel in (None, "chromium"):
        for seq in (["ArrowDown"], ["Alt+ArrowDown", "ArrowDown", "ArrowDown", "ArrowDown", "Enter"],
                    ["Space", "ArrowDown", "ArrowDown", "ArrowDown", "Enter"], ["l"]):
            kw = {"headless": True}
            if channel:
                kw["channel"] = channel
            b = pw.chromium.launch(**kw)
            p = b.new_page(viewport={"width": 1280, "height": 900})
            p.set_content(HTML)
            p.keyboard.press("Tab")
            p.keyboard.press("Tab")
            act = p.evaluate("document.activeElement.id")
            for k in seq:
                p.keyboard.press(k)
                p.wait_for_timeout(300)
            print(channel or "headless-shell", seq, "focused", act, "value", p.evaluate("document.getElementById('s').value"), "title", p.title())
            b.close()
