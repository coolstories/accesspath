"""Tasks on the bad audio/video page (native <video autoplay controls loop>):
  A. pause the video (it autoplays when the browser allows autoplay) and start it again;
  B. mute its sound.
Mouse runs click the browser's native control bar at measured positions (see video_controls.png).
Keyboard runs use only page.keyboard; focus inside the native controls (user-agent shadow DOM) is identified through the
accessibility tree (CDP Accessibility.getFullAXTree, focused node), since document.activeElement only reports VIDEO.
Two browser set-ups: default headless Chromium (autoplay is blocked: the video loads paused) and Chromium launched with
--autoplay-policy=no-user-gesture-required (the video autoplays, as for a visitor whose browser allows it)."""
from common import Session, dump

URL = "https://pauljadam.com/demos/badav.html"
PREFIX = "/demos/badav"
AUTOPLAY = ["--autoplay-policy=no-user-gesture-required"]
STATE = """() => { const v = document.querySelector('video'); return {paused: v.paused, t: Math.round(v.currentTime * 10) / 10,
  muted: v.muted, volume: v.volume, fullscreen: !!document.fullscreenElement}; }"""


def focused_ax(s):
    cdp = s.ctx.new_cdp_session(s.page)
    nodes = cdp.send("Accessibility.getFullAXTree")["nodes"]
    for n in nodes:
        for prop in n.get("properties", []):
            if prop["name"] == "focused" and prop["value"].get("value"):
                return f'{n.get("role", {}).get("value")} "{n.get("name", {}).get("value", "")}"'
    return None


def tab_log(s, log, key="Tab"):
    s.page.keyboard.press(key)
    s.page.wait_for_timeout(200)
    log.append(f"{key} -> {s.active()} / AX focus: {focused_ax(s)}")


def ctrl(s, x, y, wait=1200):
    b = s.page.locator("video").bounding_box()
    s.page.mouse.move(b["x"] + 240, b["y"] + 135)
    s.page.wait_for_timeout(300)
    s.page.mouse.click(b["x"] + x, b["y"] + y)
    s.page.wait_for_timeout(wait)


res = {}

# ---- Map the keyboard Tab stops (default set-up) ----
with Session(URL, PREFIX) as s:
    log = []
    s.page.evaluate("() => document.activeElement && document.activeElement.blur()")
    for i in range(9):
        tab_log(s, log)
    res["tab_stops"] = log

for label, args in [("autoplay_allowed", AUTOPLAY), ("autoplay_blocked_default", [])]:
    r = {}
    # ---- Mouse: pause / play ----
    with Session(URL, PREFIX, args) as s:
        p = s.page
        p.wait_for_timeout(2000)
        r["load_state_after_3s"] = p.evaluate(STATE)
        steps = []
        ctrl(s, 24, 222)  # play/pause button
        steps.append(("click play/pause button", p.evaluate(STATE)))
        ctrl(s, 24, 222, wait=2500)
        steps.append(("click play/pause button again (+2.5 s)", p.evaluate(STATE)))
        ctrl(s, 24, 222)
        steps.append(("click play/pause button a third time", p.evaluate(STATE)))
        r["mouse_play_pause"] = steps
    # ---- Mouse: mute ----
    with Session(URL, PREFIX, args) as s:
        p = s.page
        p.wait_for_timeout(1000)
        ctrl(s, 360, 222)  # volume/mute button
        r["mouse_mute"] = p.evaluate(STATE)
        ctrl(s, 360, 222)
        r["mouse_unmute"] = p.evaluate(STATE)
    # ---- Keyboard: pause / play (video element itself) ----
    with Session(URL, PREFIX, args) as s:
        p = s.page
        p.wait_for_timeout(1000)
        log = []
        p.evaluate("() => document.activeElement && document.activeElement.blur()")
        tab_log(s, log)
        log.append(f"   state: {p.evaluate(STATE)}")
        for k in ["Space", "Space", "Enter", "k"]:
            p.keyboard.press(k)
            p.wait_for_timeout(1500)
            log.append(f"{k} -> {s.active()} / state: {p.evaluate(STATE)}")
        r["keyboard_video_element"] = log
    # ---- Keyboard: Tab to the inner play/pause button and press Enter / Space ----
    with Session(URL, PREFIX, args) as s:
        p = s.page
        p.wait_for_timeout(1000)
        log = []
        p.evaluate("() => document.activeElement && document.activeElement.blur()")
        tab_log(s, log)
        tab_log(s, log)
        for k in ["Enter", "Enter", "Space"]:
            p.keyboard.press(k)
            p.wait_for_timeout(1500)
            log.append(f"{k} -> AX focus: {focused_ax(s)} / state: {p.evaluate(STATE)}")
        r["keyboard_inner_play_button"] = log
    # ---- Keyboard: mute (inner mute button, and 'm' on the video) ----
    with Session(URL, PREFIX, args) as s:
        p = s.page
        p.wait_for_timeout(1000)
        log = []
        p.evaluate("() => document.activeElement && document.activeElement.blur()")
        for i in range(7):
            tab_log(s, log)
            ax = focused_ax(s) or ""
            if "mute" in ax.lower():
                for k in ["Enter", "Enter", "Space"]:
                    p.keyboard.press(k)
                    p.wait_for_timeout(400)
                    log.append(f"{k} -> AX focus: {focused_ax(s)} / state: {p.evaluate(STATE)}")
                break
        r["keyboard_mute_button"] = log
    with Session(URL, PREFIX, args) as s:
        p = s.page
        log = []
        p.evaluate("() => document.activeElement && document.activeElement.blur()")
        tab_log(s, log)
        for k in ["m", "ArrowDown", "ArrowDown"]:
            p.keyboard.press(k)
            p.wait_for_timeout(400)
            log.append(f"{k} -> {s.active()} / state: {p.evaluate(STATE)}")
        r["keyboard_shortcuts_on_video"] = log
        r["aborted"], r["navs"] = s.aborted, s.navs
    res[label] = r

dump(res)
