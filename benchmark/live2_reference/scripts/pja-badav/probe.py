"""Probe the media element state after load: does the video load and autoplay, which source is used."""
from common import Session, dump

URL = "https://pauljadam.com/demos/badav.html"
STATE = """() => { const v = document.querySelector('video'); return {
  paused: v.paused, currentTime: v.currentTime, readyState: v.readyState, networkState: v.networkState,
  error: v.error && v.error.code, currentSrc: v.currentSrc, duration: v.duration, muted: v.muted, volume: v.volume,
  autoplay: v.autoplay, loop: v.loop, controls: v.controls, w: v.offsetWidth, h: v.offsetHeight }; }"""

with Session(URL, "/demos/badav") as s:
    reqs = []
    s.page.on("requestfinished", lambda r: reqs.append((r.url, r.response().status if r.response() else None)))
    s.page.on("requestfailed", lambda r: reqs.append((r.url, "FAILED " + str(r.failure))))
    out = {"t1": s.page.evaluate(STATE)}
    s.page.wait_for_timeout(5000)
    out["t6"] = s.page.evaluate(STATE)
    out["requests_after_load"] = reqs
    out["aborted"] = s.aborted
    dump(out)
