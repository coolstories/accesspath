"""Map the native video controls: screenshot with controls shown, and Tab stops inside the video's controls."""
from common import Session, dump

URL = "https://pauljadam.com/demos/badav.html"
with Session(URL, "/demos/badav") as s:
    p = s.page
    b = p.locator("video").bounding_box()
    p.mouse.move(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2)
    p.wait_for_timeout(500)
    p.screenshot(path="video_controls.png", clip={"x": b["x"], "y": b["y"], "width": b["width"], "height": b["height"]})
    print("video box", b)
    log = []
    p.mouse.move(900, 800)
    p.evaluate("() => document.activeElement && document.activeElement.blur()")
    for i in range(12):
        s.key("Tab", log)
    dump(log)
