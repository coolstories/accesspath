"""Identify each of the 7 Tab stops reported as VIDEO: screenshot the focus ring at each stop, and in a fresh session
press Enter at each stop and record the effect on the media state. Autoplay allowed, so 'pause' is observable."""
from common import Session, dump

URL = "https://pauljadam.com/demos/badav.html"
AUTOPLAY = ["--autoplay-policy=no-user-gesture-required"]
STATE = """() => { const v = document.querySelector('video'); return {paused: v.paused, t: Math.round(v.currentTime * 10) / 10,
  muted: v.muted, volume: v.volume, fullscreen: !!document.fullscreenElement}; }"""
res = {}
with Session(URL, "/demos/badav", AUTOPLAY) as s:
    p = s.page
    p.evaluate("() => document.activeElement && document.activeElement.blur()")
    b = p.locator("video").bounding_box()
    for i in range(1, 8):
        p.keyboard.press("Tab")
        p.wait_for_timeout(300)
        p.screenshot(path=f"stop{i}.png", clip={"x": b["x"] - 4, "y": b["y"] - 4, "width": b["width"] + 8, "height": b["height"] + 8})

for i in range(1, 8):
    with Session(URL, "/demos/badav", AUTOPLAY) as s:
        p = s.page
        p.wait_for_timeout(800)
        p.evaluate("() => document.activeElement && document.activeElement.blur()")
        for _ in range(i):
            p.keyboard.press("Tab")
            p.wait_for_timeout(150)
        before = p.evaluate(STATE)
        p.keyboard.press("Enter")
        p.wait_for_timeout(800)
        after = p.evaluate(STATE)
        p.screenshot(path=f"stop{i}_after_enter.png")
        res[f"stop{i}"] = {"active": s.active(), "before": before, "after_enter": after}
dump(res)
