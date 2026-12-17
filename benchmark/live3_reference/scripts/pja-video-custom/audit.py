"""Reference audit: https://pauljadam.com/demos/video-custom.html

Each task is run twice in a fresh browser context: once with the mouse only
(page.mouse), once with the keyboard only (page.keyboard, from the top of a
freshly loaded page). Media state is read from the <video> element's
properties after each step. Safety routing (POST/PUT/PATCH/DELETE, WebSocket,
out-of-scope top-level navigation aborted and logged) lives in safety.py.
"""
import os, sys, datetime
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from safety import make_context, active

URL = "https://pauljadam.com/demos/video-custom.html"
ST = """()=>{const v=document.getElementById('video');return {paused:v.paused,muted:v.muted,volume:+v.volume.toFixed(2),
t:+v.currentTime.toFixed(2),rate:v.playbackRate,captions:v.textTracks[0].mode,
ccPressed:document.getElementById('captions').getAttribute('aria-pressed'),
controlsHidden:document.querySelector('.custom-controls').hidden,volumeHidden:document.getElementById('volume').hidden,
fullscreen:!!(document.fullscreenElement||document.webkitIsFullScreen),pip:!!document.pictureInPictureElement,
pipPressed:document.getElementById('pip').getAttribute('aria-pressed'),speed:document.getElementById('speed').value,
playLabel:document.getElementById('play').getAttribute('aria-label'),muteLabel:document.getElementById('mute').getAttribute('aria-label')}}"""

SAFETY_LOG = []


def st(page):
    return page.evaluate(ST)


def fresh(browser):
    ctx = make_context(browser, URL, SAFETY_LOG)
    page = ctx.new_page()
    page.on("pageerror", lambda e: print("    [pageerror]", e))
    page.goto(URL, wait_until="networkidle")
    page.wait_for_timeout(800)
    return ctx, page


def centre(page, sel):
    b = page.locator(sel).bounding_box()
    if b is None:
        return None
    return b["x"] + b["width"] / 2, b["y"] + b["height"] / 2


def hover_video(page):
    c = centre(page, "#video")
    page.mouse.move(c[0], c[1], steps=5)
    page.wait_for_timeout(250)


def mclick(page, sel, label=None):
    hover_video(page)
    c = centre(page, sel)
    if c is None:
        print(f"    mouse: {sel} has no box (hidden) -> cannot click")
        return False
    page.mouse.move(c[0], c[1], steps=5)
    page.wait_for_timeout(150)
    page.mouse.click(c[0], c[1])
    page.wait_for_timeout(600)
    print(f"    mouse click {label or sel} at ({c[0]:.0f},{c[1]:.0f}) -> {st(page)}")
    return True


def key(page, k, n=1, wait=250):
    for i in range(n):
        page.keyboard.press(k)
        page.wait_for_timeout(wait)
    print(f"    key {k} x{n} -> active={active(page)} state={st(page)}")


def tab_to(page, css, limit=30):
    """Press Tab until document.activeElement matches css. Returns count."""
    for i in range(1, limit + 1):
        page.keyboard.press("Tab")
        page.wait_for_timeout(250)
        a = active(page)
        hit = page.evaluate("(c)=>document.activeElement && document.activeElement.matches(c)", css)
        print(f"    Tab #{i}: {a}")
        if hit:
            return i
    return None


def header(t):
    print("\n" + "=" * 70 + f"\n{t}\n" + "=" * 70)


def run(p):
    b = p.chromium.launch(headless=True)
    print("Browser: Chromium", b.version, "headless, viewport 1280x900")

    # ---------------------------------------------------------------- tab order
    header("Full keyboard tab order from fresh load (25 Tabs)")
    ctx, page = fresh(b)
    print("    initial state", st(page))
    for i in range(1, 26):
        page.keyboard.press("Tab")
        page.wait_for_timeout(250)
        s = st(page)
        print(f"    Tab #{i}: {active(page)} controlsHidden={s['controlsHidden']} volumeHidden={s['volumeHidden']}")
    ctx.close()

    # ---------------------------------------------------------------- play/pause
    header("TASK play-pause: MOUSE")
    ctx, page = fresh(b)
    print("    initial", st(page))
    hover_video(page)
    print("    after hovering video:", st(page))
    mclick(page, "#play", "Play button")
    page.wait_for_timeout(1500)
    print("    after 1.5s:", st(page))
    mclick(page, "#play", "Pause button")
    # clicking the video surface itself
    c = centre(page, "#video")
    page.mouse.click(c[0], c[1] - 150)
    page.wait_for_timeout(700)
    print("    mouse click on video surface ->", st(page))
    page.mouse.click(c[0], c[1] - 150)
    page.wait_for_timeout(700)
    print("    mouse click on video surface again ->", st(page))
    ctx.close()

    header("TASK play-pause: KEYBOARD (route A: Play button)")
    ctx, page = fresh(b)
    n = tab_to(page, "#play")
    print(f"    reached #play with {n} Tabs")
    key(page, "Enter", wait=1200)
    key(page, "Enter", wait=600)
    key(page, "Space", wait=1200)
    key(page, "Space", wait=600)
    ctx.close()
    header("TASK play-pause: KEYBOARD (route B: focus the <video> element)")
    ctx, page = fresh(b)
    n = tab_to(page, "#video")
    print(f"    reached #video with {n} Tabs")
    key(page, "Space", wait=1200)
    key(page, "Space", wait=600)
    key(page, "Enter", wait=1200)
    key(page, "Enter", wait=600)
    key(page, "Escape", wait=400)
    ctx.close()

    # ---------------------------------------------------------------- seek
    header("TASK seek: MOUSE")
    ctx, page = fresh(b)
    hover_video(page)
    sb = page.locator("#seekbar").bounding_box()
    print("    seekbar box", sb)
    x, y = sb["x"] + sb["width"] * 0.5, sb["y"] + sb["height"] / 2
    page.mouse.move(x, y, steps=5)
    page.mouse.click(x, y)
    page.wait_for_timeout(700)
    print("    mouse click seekbar at 50% ->", st(page))
    # drag
    page.mouse.move(x, y, steps=3)
    page.mouse.down()
    page.mouse.move(sb["x"] + sb["width"] * 0.25, y, steps=8)
    page.mouse.up()
    page.wait_for_timeout(700)
    print("    mouse drag seekbar thumb to 25% ->", st(page))
    ctx.close()

    header("TASK seek: KEYBOARD")
    ctx, page = fresh(b)
    n = tab_to(page, "#seekbar")
    print(f"    reached #seekbar with {n} Tabs")
    key(page, "ArrowRight", n=5, wait=150)
    key(page, "PageUp", wait=500)
    key(page, "PageUp", n=4, wait=300)
    key(page, "PageDown", wait=500)
    key(page, "End", wait=500)
    key(page, "Home", wait=500)
    print("    aria-valuetext:", page.evaluate("()=>document.getElementById('seekbar').getAttribute('aria-valuetext')"),
          "time text:", page.inner_text("#time"))
    ctx.close()

    # ---------------------------------------------------------------- mute
    header("TASK mute-unmute: MOUSE")
    ctx, page = fresh(b)
    mclick(page, "#mute", "Mute button")
    mclick(page, "#mute", "Unmute button")
    ctx.close()
    header("TASK mute-unmute: KEYBOARD")
    ctx, page = fresh(b)
    n = tab_to(page, "#mute")
    print(f"    reached #mute with {n} Tabs")
    key(page, "Enter", wait=500)
    print("    active after Enter (mute innerHTML replaced):", active(page))
    key(page, "Enter", wait=500)
    key(page, "Space", wait=500)
    key(page, "Space", wait=500)
    ctx.close()

    # ---------------------------------------------------------------- volume
    header("TASK adjust-volume: MOUSE")
    ctx, page = fresh(b)
    hover_video(page)
    print("    volume slider box before hovering mute icon:", page.locator("#volume").bounding_box())
    c = centre(page, "#mute img")
    page.mouse.move(c[0], c[1], steps=5)
    page.wait_for_timeout(300)
    vb = page.locator("#volume").bounding_box()
    print("    after hovering mute icon: state", st(page), "volume box", vb)
    if vb:
        tx, ty = vb["x"] + vb["width"] * 0.5, vb["y"] + vb["height"] / 2
        page.mouse.move(vb["x"] + 3, ty, steps=3)
        page.mouse.move(tx, ty, steps=5)
        page.wait_for_timeout(100)
        page.mouse.click(tx, ty)
        page.wait_for_timeout(500)
        print("    mouse click volume slider at 50% ->", st(page))
        page.mouse.down()
        page.mouse.move(vb["x"] + vb["width"] * 0.2, ty, steps=8)
        page.mouse.up()
        page.wait_for_timeout(500)
        print("    mouse drag volume thumb to ~20% ->", st(page))
    ctx.close()

    header("TASK adjust-volume: KEYBOARD")
    ctx, page = fresh(b)
    n = tab_to(page, "#volume")
    print(f"    reached #volume with {n} Tabs")
    key(page, "ArrowLeft", n=10, wait=100)
    key(page, "ArrowDown", n=5, wait=100)
    key(page, "PageDown", wait=300)
    key(page, "ArrowRight", n=3, wait=100)
    key(page, "Home", wait=300)
    key(page, "End", wait=300)
    key(page, "Escape", wait=300)
    ctx.close()

    # ---------------------------------------------------------------- captions
    header("TASK toggle-captions: MOUSE")
    ctx, page = fresh(b)
    print("    initial", st(page))
    mclick(page, "#captions", "Captions button")
    mclick(page, "#captions", "Captions button again")
    ctx.close()
    header("TASK toggle-captions: KEYBOARD")
    ctx, page = fresh(b)
    n = tab_to(page, "#captions")
    print(f"    reached #captions with {n} Tabs")
    key(page, "Enter", wait=400)
    key(page, "Enter", wait=400)
    key(page, "Space", wait=400)
    key(page, "Space", wait=400)
    ctx.close()

    # ---------------------------------------------------------------- fullscreen
    header("TASK fullscreen: MOUSE")
    ctx, page = fresh(b)
    mclick(page, "#fullscreen", "Fullscreen button")
    page.wait_for_timeout(500)
    print("    fullscreenElement:", page.evaluate("()=>document.fullscreenElement && document.fullscreenElement.id"))
    ctx.close()
    header("TASK fullscreen: KEYBOARD")
    ctx, page = fresh(b)
    n = tab_to(page, "#fullscreen")
    print(f"    reached #fullscreen with {n} Tabs")
    key(page, "Enter", wait=900)
    print("    fullscreenElement:", page.evaluate("()=>document.fullscreenElement && document.fullscreenElement.id"),
          "active:", active(page))
    print("    in fullscreen, focus is on body (button was hidden by makeVideoModal); next keys:")
    key(page, "Tab", wait=400)
    key(page, "Space", wait=900)
    key(page, "Space", wait=400)
    key(page, "Escape", wait=900)
    print("    fullscreenElement after Escape:", page.evaluate("()=>document.fullscreenElement && document.fullscreenElement.id"))
    ctx.close()
    ctx, page = fresh(b)
    n = tab_to(page, "#fullscreen")
    key(page, "Space", wait=900)
    print("    Space on Fullscreen button: fullscreenElement:",
          page.evaluate("()=>document.fullscreenElement && document.fullscreenElement.id"))
    ctx.close()

    # ---------------------------------------------------------------- pip
    header("TASK picture-in-picture: MOUSE")
    ctx, page = fresh(b)
    mclick(page, "#pip", "Picture in Picture button")
    page.wait_for_timeout(800)
    print("    after wait:", st(page))
    ctx.close()
    header("TASK picture-in-picture: KEYBOARD")
    ctx, page = fresh(b)
    n = tab_to(page, "#pip")
    print(f"    reached #pip with {n} Tabs")
    key(page, "Enter", wait=1200)
    ctx.close()
    ctx, page = fresh(b)
    n = tab_to(page, "#pip")
    key(page, "Space", wait=1200)
    ctx.close()

    # ---------------------------------------------------------------- speed
    header("TASK change-speed: MOUSE")
    ctx, page = fresh(b)
    ok = mclick(page, "#speed", "Speed select (opens native popup)")
    print("    active after click:", active(page))
    sb = page.locator("#speed").bounding_box()
    # try clicking where the popup list would be rendered (below the select)
    page.mouse.click(sb["x"] + sb["width"] / 2, sb["y"] + sb["height"] + 45)
    page.wait_for_timeout(500)
    print("    mouse click below select where option '1.5' would be listed ->", st(page))
    ctx.close()
    header("TASK change-speed: KEYBOARD")
    ctx, page = fresh(b)
    n = tab_to(page, "#speed")
    print(f"    reached #speed with {n} Tabs")
    key(page, "ArrowDown", wait=400)
    key(page, "ArrowDown", wait=400)
    key(page, "ArrowUp", n=3, wait=400)
    ctx.close()
    ctx, page = fresh(b)
    n = tab_to(page, "#speed")
    key(page, "Space", wait=400)
    key(page, "ArrowDown", wait=300)
    key(page, "Enter", wait=400)
    ctx.close()
    print("    -- type-ahead on the focused select (native <select> behaviour) --")
    ctx, page = fresh(b)
    n = tab_to(page, "#speed")
    print(f"    reached #speed with {n} Tabs")
    key(page, "2", wait=1200)
    key(page, ".", wait=1200)
    key(page, "1", wait=1200)
    key(page, "N", wait=1200)
    ctx.close()

    print("\nSAFETY LOG (attempted and aborted):", SAFETY_LOG or "none")
    b.close()


if __name__ == "__main__":
    print("audit run at", datetime.datetime.now(datetime.timezone.utc).isoformat())
    with sync_playwright() as p:
        run(p)
