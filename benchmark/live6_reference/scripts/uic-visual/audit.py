"""Independent reference audit: uic-visual (demo page). Run with the backend venv python."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from kit import Kit, now

URL = "https://a11y4developers.uic.edu/exercises/visual-inspection-investigation/"
PREFIX = "/exercises/visual-inspection-investigation/"
out = []
K = Kit(URL, PREFIX, out)
K.log("audit start", now())

HINT_STATE = "()=>[...document.querySelectorAll('.hint-question-box')].map(e=>getComputedStyle(e).display)"
HINT_TITLES = "()=>[...document.querySelectorAll('img.hint-question-button')].map(i=>i.closest('h2').innerText.trim())"

# ---- page facts
ctx, pg, S = K.fresh()
titles = pg.evaluate(HINT_TITLES)
K.log("hint toggles (img.hint-question-button inside h2):", titles)
K.log("hint img attrs [tabindex, aria-hidden, role]:", pg.evaluate("()=>[...document.querySelectorAll('img.hint-question-button')].map(i=>[i.getAttribute('tabindex'),i.getAttribute('aria-hidden'),i.getAttribute('role')])"))
K.log("initial hint box display:", pg.evaluate(HINT_STATE))
K.log("copy-link buttons hidden attr:", pg.evaluate("()=>[...document.querySelectorAll('button.submit.tooltip')].map(b=>b.hidden)"))
K.log("marquee present:", pg.evaluate("()=>!!document.querySelector('marquee')"))
K.close(ctx, S, "facts")

# ---- full keyboard tab order on a fresh page
ctx, pg, S = K.fresh()
K.key_cookie(pg)
seq = K.tab_walk(pg, 200)
main_stops = []
for s in seq:
    if "[main]" in s and s not in main_stops: main_stops.append(s)
K.log("keyboard tab order, distinct stops inside <main>:")
for s in main_stops: K.log("   ", s)
K.log("any hint image focused during 200 Tabs:", any("hint-question" in s for s in seq))
seqb = K.tab_walk(pg, 200, back=True)
K.log("any hint image focused during 200 Shift+Tabs:", any("hint-question" in s for s in seqb))
K.close(ctx, S, "taborder")

# ---- hint open tasks
for idx, t in enumerate(titles):
    K.log(f"\n== TASK hint-{idx+1} open: '{t}'")
    ctx, pg, S = K.fresh(); K.mouse_cookie(pg)
    img = pg.locator('img.hint-question-button').nth(idx)
    img.scroll_into_view_if_needed(); box = img.bounding_box()
    pg.mouse.move(box["x"] + box["width"]/2, box["y"] + box["height"]/2); pg.mouse.down(); pg.mouse.up()
    pg.wait_for_timeout(300)
    st = pg.evaluate(HINT_STATE)
    K.log(f"  MOUSE: real click at hint icon centre -> box displays {st} -> opened={st[idx]=='block'}")
    K.close(ctx, S, "mouse")
    ctx, pg, S = K.fresh(); K.key_cookie(pg)
    opened = False; hit_icon = False; tried = []
    for i in range(200):
        pg.keyboard.press("Tab"); pg.wait_for_timeout(25)
        f = K.focus(pg)
        if "hint-question" in f: hit_icon = True
        in_sec = pg.evaluate("""(idx)=>{const a=document.activeElement; const h=document.querySelectorAll('img.hint-question-button')[idx].closest('h2');
           const next=document.querySelectorAll('img.hint-question-button')[idx+1]; const nh=next?next.closest('h2'):null;
           const after=h.compareDocumentPosition(a)&Node.DOCUMENT_POSITION_FOLLOWING; const before=!nh||(nh.compareDocumentPosition(a)&Node.DOCUMENT_POSITION_PRECEDING);
           return !!(after&&before)&&a.tagName!=='A'&&a.tagName!=='IFRAME';}""", idx)
        if in_sec:
            for k in ("Enter", "Space"):
                pg.keyboard.press(k); pg.wait_for_timeout(150)
                if f"{k} on {f}" not in tried: tried.append(f"{k} on {f}")
        if pg.evaluate(HINT_STATE)[idx] == "block": opened = True; break
    K.log(f"  KEYBOARD: 200 Tabs (Enter+Space tried on non-link focus stops inside this section: {tried or 'none present'}); hint icon ever focused={hit_icon}; box opened={opened}; final box state {pg.evaluate(HINT_STATE)[idx]}")
    K.close(ctx, S, "keyboard")

# ---- hint close task (first hint)
K.log(f"\n== TASK hint close (first hint '{titles[0]}')")
ctx, pg, S = K.fresh(); K.mouse_cookie(pg)
img = pg.locator('img.hint-question-button').nth(0); img.scroll_into_view_if_needed()
img.click(); pg.wait_for_timeout(300); s1 = pg.evaluate(HINT_STATE)[0]
img.click(); pg.wait_for_timeout(300); s2 = pg.evaluate(HINT_STATE)[0]
K.log(f"  MOUSE: click icon -> {s1}; click icon again -> {s2}; closed={s2=='none'}")
K.close(ctx, S, "mouse")
ctx, pg, S = K.fresh(); K.key_cookie(pg)
st0 = pg.evaluate(HINT_STATE)[0]; K.key(pg, "Escape", False)
K.log(f"  KEYBOARD: hint cannot be opened by keyboard (see hint-1); box state {st0}; after Escape {pg.evaluate(HINT_STATE)[0]}")
K.close(ctx, S, "keyboard")

# ---- Country input
K.log("\n== TASK enter a value in the 'Country' text input (#input-too-far-away)")
ctx, pg, S = K.fresh(); K.mouse_cookie(pg)
lab = pg.locator('label[for="input-too-far-away"]'); lab.scroll_into_view_if_needed()
lb = lab.bounding_box(); ib = pg.locator('#input-too-far-away').bounding_box()
K.log(f"  geometry: label box {lb}; input box {ib}")
pg.locator('#input-too-far-away').click(); pg.keyboard.type("Canada")
K.log(f"  MOUSE: click input + type -> value={pg.locator('#input-too-far-away').input_value()!r}")
K.close(ctx, S, "mouse")
ctx, pg, S = K.fresh(); K.key_cookie(pg)
K.tab_to(pg, "return document.activeElement&&document.activeElement.id==='input-too-far-away'", label="#input-too-far-away")
pg.keyboard.type("Canada")
K.log(f"  KEYBOARD: typed 'Canada' -> value={pg.locator('#input-too-far-away').input_value()!r}")
K.close(ctx, S, "keyboard")

# ---- Vimeo video (third-party iframe)
K.log("\n== TASK play the embedded Vimeo video (iframe title 'Video about Lacrosse ...')")
ctx, pg, S = K.fresh(); K.mouse_cookie(pg)
fr = pg.locator('.video-container iframe'); fr.scroll_into_view_if_needed(); pg.wait_for_timeout(4000)
vf = [f for f in pg.frames if 'player.vimeo.com' in f.url]
txt = vf[0].evaluate("()=>document.body.innerText.slice(0,200)") if vf else None
vid = vf[0].evaluate("()=>{const v=document.querySelector('video');return v?{paused:v.paused}:null}") if vf else None
K.log(f"  vimeo frame text: {txt!r}; <video> element: {vid}")
fb = fr.bounding_box(); pg.mouse.click(fb["x"] + fb["width"]/2, fb["y"] + fb["height"]/2); pg.wait_for_timeout(2000)
vid2 = vf[0].evaluate("()=>{const v=document.querySelector('video');return v?{paused:v.paused,t:v.currentTime}:null}") if vf else None
K.log(f"  MOUSE: clicked iframe centre -> <video> state {vid2}")
pg.screenshot(path=os.path.join(HERE, "vimeo_iframe.png"), clip={"x": fb["x"], "y": fb["y"], "width": fb["width"], "height": fb["height"]})
K.close(ctx, S, "mouse")
ctx, pg, S = K.fresh(); K.key_cookie(pg)
n = K.tab_to(pg, "return document.activeElement&&document.activeElement.tagName==='IFRAME'", label="vimeo iframe")
pg.keyboard.press("Tab"); pg.wait_for_timeout(300)
vf = [f for f in pg.frames if 'player.vimeo.com' in f.url]
inner = vf[0].evaluate("()=>{const a=document.activeElement;return a?a.tagName+' '+(a.getAttribute('aria-label')||a.innerText||'').slice(0,40):null}") if vf else None
K.log(f"  KEYBOARD: next Tab -> focus inside vimeo frame: {inner!r}; (player content replaced by challenge page, no player controls)")
K.close(ctx, S, "keyboard")

import re
def shortsafe(l):
    l = l.split('?')[0]
    m = re.match(r'(ABORTED \S+ https?://[^/]+(?:/[^/]+){0,2})', l)
    return m.group(1) if m and 'navigation' not in l else l
allsafe = sorted(set(shortsafe(l) for S in K.all_safety for l in S.log))
K.log("\nSAFETY SUMMARY (distinct aborted requests, grouped by host/path prefix):"); [K.log("  ", l) for l in allsafe]
K.log("audit end", now())
K.finish()
open(os.path.join(HERE, "audit_output.txt"), "w").write("\n".join(out) + "\n")
