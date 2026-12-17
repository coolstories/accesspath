"""Independent reference audit: uic-keyboard (demo page). Run with the backend venv python."""
import os, sys, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from kit import Kit, now

URL = "https://a11y4developers.uic.edu/exercises/keyboard-issue-investigation/"
PREFIX = "/exercises/keyboard-issue-investigation/"
out = []
K = Kit(URL, PREFIX, out)
K.log("audit start", now())

HINT_STATE = "()=>[...document.querySelectorAll('.hint-question-box')].map(e=>getComputedStyle(e).display)"
HINT_TITLES = "()=>[...document.querySelectorAll('img.hint-question-button')].map(i=>i.closest('h2').innerText.trim())"
SUB_STATE = "()=>[...document.querySelectorAll('nav.dropdown-nav > ul > li')].map(li=>{const s=li.querySelector('.submenu');return li.querySelector('a').innerText.trim()+':'+getComputedStyle(s).display})"
ACC_STATE = "()=>[...document.querySelectorAll('.accordion-content')].map(e=>getComputedStyle(e).display)"
PHONE_ERR = "()=>{const e=document.getElementById('phoneNumberError');return [getComputedStyle(e).display, e.textContent]}"

INFORM = "()=>!!document.querySelector('.click-here-button').form"
VMSG = "()=>document.getElementById('phoneNumberInput').validationMessage"

def shortsafe(l):
    l = l.split('?')[0]
    m = re.match(r'(ABORTED \S+ https?://[^/]+(?:/[^/]+){0,2})', l)
    return m.group(1) if m and 'navigation' not in l else l

# ---- page facts
ctx, pg, S = K.fresh()
titles = pg.evaluate(HINT_TITLES)
K.log("hint toggles (img.hint-question-button inside h2):", titles)
K.log("hint img attrs [tabindex, aria-hidden, role]:", pg.evaluate("()=>[...document.querySelectorAll('img.hint-question-button')].map(i=>[i.getAttribute('tabindex'),i.getAttribute('aria-hidden'),i.getAttribute('role')])"))
K.log("initial hint box display:", pg.evaluate(HINT_STATE))
K.log("initial submenus:", pg.evaluate(SUB_STATE))
K.log("initial accordion content display:", pg.evaluate(ACC_STATE))
K.log("copy-link buttons hidden attr:", pg.evaluate("()=>[...document.querySelectorAll('button.submit.tooltip')].map(b=>b.hidden)"))
K.mouse_cookie(pg)
b = pg.locator('button.click-here-button'); b.scroll_into_view_if_needed()
before = pg.evaluate("()=>document.body.innerHTML.length"); S.freeze_nav = True
b.click(); pg.wait_for_timeout(600)
K.log(f"empty button.click-here-button (outside any <form>, in form? {pg.evaluate(INFORM)}) clicked: body length {before}->{pg.evaluate('()=>document.body.innerHTML.length')}, nav attempts {S.nav_attempts}")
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
K.log("any submenu link focused during 200 Tabs:", any(x in s for s in seq for x in ("Constitution", "Miranda", "NX Light", "Oberth")))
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
    ctx, pg, S = K.fresh(); K.key_cookie(pg); S.freeze_nav = True
    opened = False; hit_icon = False; tried = []
    for i in range(200):
        pg.keyboard.press("Tab"); pg.wait_for_timeout(25)
        f = K.focus(pg)
        if "hint-question" in f: hit_icon = True
        in_sec = pg.evaluate("""(idx)=>{const a=document.activeElement; const h=document.querySelectorAll('img.hint-question-button')[idx].closest('h2');
           const next=document.querySelectorAll('img.hint-question-button')[idx+1]; const nh=next?next.closest('h2'):null;
           const after=h.compareDocumentPosition(a)&Node.DOCUMENT_POSITION_FOLLOWING; const before=!nh||(nh.compareDocumentPosition(a)&Node.DOCUMENT_POSITION_PRECEDING);
           return !!(after&&before)&&a.tagName!=='A'&&a.type!=='submit';}""", idx)
        if in_sec:
            for k in ("Enter", "Space"):
                pg.keyboard.press(k); pg.wait_for_timeout(150)
                if f"{k} on {f}" not in tried: tried.append(f"{k} on {f}")
        if pg.evaluate(HINT_STATE)[idx] == "block": opened = True; break
    K.log(f"  KEYBOARD: 200 Tabs (Enter+Space tried on non-link, non-submit focus stops inside this section: {tried or 'none present'}); hint icon ever focused={hit_icon}; box opened={opened}; final box state {pg.evaluate(HINT_STATE)[idx]}")
    K.close(ctx, S, "keyboard")

# ---- hint close task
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

# ---- Email input
K.log("\n== TASK enter a value in the 'Email:' input (#email)")
ctx, pg, S = K.fresh(); K.mouse_cookie(pg)
pg.locator('#email').scroll_into_view_if_needed(); pg.locator('#email').click(); pg.keyboard.type("test.user@example.com")
K.log(f"  MOUSE: click + type -> value={pg.locator('#email').input_value()!r}")
K.close(ctx, S, "mouse")
ctx, pg, S = K.fresh(); K.key_cookie(pg)
K.tab_to(pg, "return document.activeElement&&document.activeElement.id==='email'", label="#email")
pg.keyboard.type("test.user@example.com")
K.log(f"  KEYBOARD: typed -> value={pg.locator('#email').input_value()!r}")
K.close(ctx, S, "keyboard")

# ---- Dropdown nav submenus
for idx, name in enumerate(["Cruisers", "Escorts", "Science Vessels"]):
    K.log(f"\n== TASK reveal the '{name}' submenu of the example nav (nav.dropdown-nav)")
    ctx, pg, S = K.fresh(); K.mouse_cookie(pg)
    a = pg.locator('nav.dropdown-nav > ul > li > a').nth(idx); a.scroll_into_view_if_needed()
    bb = a.bounding_box(); pg.mouse.move(bb["x"] + bb["width"]/2, bb["y"] + bb["height"]/2); pg.wait_for_timeout(300)
    st = pg.evaluate(SUB_STATE)
    subs = pg.evaluate("(i)=>[...document.querySelectorAll('nav.dropdown-nav > ul > li')[i].querySelectorAll('.submenu a')].map(a=>[a.innerText.trim(), a.offsetParent!==null])", idx)
    K.log(f"  MOUSE: hover top-level link -> {st}; submenu links visible: {subs}")
    # move into submenu to confirm it stays reachable for the mouse
    first = pg.locator('nav.dropdown-nav > ul > li').nth(idx).locator('.submenu a').first
    fb = first.bounding_box(); pg.mouse.move(fb["x"] + 10, fb["y"] + fb["height"]/2); pg.wait_for_timeout(200)
    K.log(f"  MOUSE: moved pointer onto first submenu item -> still {pg.evaluate(SUB_STATE)[idx]}; hovered item {first.inner_text()!r}")
    K.close(ctx, S, "mouse")
    ctx, pg, S = K.fresh(); K.key_cookie(pg)
    K.tab_to(pg, f"return document.activeElement&&document.activeElement.innerText&&document.activeElement.innerText.trim()==={name!r}&&!!document.activeElement.closest('nav.dropdown-nav')", label=name)
    K.log(f"    submenus while '{name}' focused: {pg.evaluate(SUB_STATE)}")
    for k in ["ArrowDown", "ArrowRight", "Space"]:
        f = K.key(pg, k, False)
        K.log(f"    key {k} -> focus {f}; submenu {pg.evaluate(SUB_STATE)[idx]}")
    # back to the top-level link (Space may scroll but focus stays)
    f = K.key(pg, "Tab", False)
    K.log(f"    key Tab -> focus {f} (next stop after the top-level item); submenu {pg.evaluate(SUB_STATE)[idx]}")
    f = K.key(pg, "Shift+Tab", False)
    K.log(f"    key Shift+Tab -> focus {f}; submenu {pg.evaluate(SUB_STATE)[idx]}")
    S.freeze_nav = True
    pg.keyboard.press("Enter"); pg.wait_for_timeout(800)
    K.log(f"    key Enter -> top-level navigation attempted {S.nav_attempts} (aborted by safety router; page replaced by error page, submenu never shown)")
    K.close(ctx, S, "keyboard")

# ---- Phone number inline error
K.log("\n== TASK trigger the phone number validation message (#phoneNumberInput)")
ctx, pg, S = K.fresh(); K.mouse_cookie(pg)
pg.locator('#phoneNumberInput').scroll_into_view_if_needed(); pg.locator('#phoneNumberInput').click(); pg.keyboard.type("312")
K.log(f"  MOUSE: click field + type '312' -> error {pg.evaluate(PHONE_ERR)}")
pg.keyboard.type("-555-0100")
K.log(f"  MOUSE: continue typing to '312-555-0100' -> error {pg.evaluate(PHONE_ERR)}")
K.close(ctx, S, "mouse")
ctx, pg, S = K.fresh(); K.key_cookie(pg)
K.tab_to(pg, "return document.activeElement&&document.activeElement.id==='phoneNumberInput'", label="#phoneNumberInput")
pg.keyboard.type("312")
K.log(f"  KEYBOARD: type '312' -> error {pg.evaluate(PHONE_ERR)}")
pg.keyboard.type("-555-0100")
K.log(f"  KEYBOARD: continue to '312-555-0100' -> error {pg.evaluate(PHONE_ERR)}")
K.close(ctx, S, "keyboard")

# ---- Phone form submit (navigation captured and aborted)
K.log("\n== TASK submit the phone number form (GET, no action)")
ctx, pg, S = K.fresh(); K.mouse_cookie(pg); S.freeze_nav = True
pg.locator('#phoneNumberInput').scroll_into_view_if_needed(); pg.locator('#phoneNumberInput').click(); pg.keyboard.type("312-555-0100")
sub = pg.locator('#phoneNumberInput').locator('xpath=ancestor::form').locator('input[type=submit]'); sb = sub.bounding_box()
pg.mouse.click(sb["x"] + sb["width"]/2, sb["y"] + sb["height"]/2); pg.wait_for_timeout(800)
K.log(f"  MOUSE: valid value + click Submit -> submission attempts {S.nav_attempts}")
K.close(ctx, S, "mouse")
ctx, pg, S = K.fresh(); K.mouse_cookie(pg); S.freeze_nav = True
pg.locator('#phoneNumberInput').scroll_into_view_if_needed(); pg.locator('#phoneNumberInput').click(); pg.keyboard.type("312")
sb = pg.locator('#phoneNumberInput').locator('xpath=ancestor::form').locator('input[type=submit]').bounding_box(); pg.mouse.click(sb["x"] + sb["width"]/2, sb["y"] + sb["height"]/2); pg.wait_for_timeout(800)
K.log(f"  MOUSE (invalid '312'): click Submit -> submission attempts {S.nav_attempts}; validity message {pg.evaluate(VMSG)!r}")
K.close(ctx, S, "mouse-invalid")
ctx, pg, S = K.fresh(); K.key_cookie(pg); S.freeze_nav = True
K.tab_to(pg, "return document.activeElement&&document.activeElement.id==='phoneNumberInput'", label="#phoneNumberInput")
pg.keyboard.type("312-555-0100"); f = K.key(pg, "Enter", False); pg.wait_for_timeout(800)
K.log(f"  KEYBOARD route A: type valid value + Enter in field -> submission attempts {S.nav_attempts}")
K.close(ctx, S, "keyboard-A")
ctx, pg, S = K.fresh(); K.key_cookie(pg); S.freeze_nav = True
K.tab_to(pg, "return document.activeElement&&document.activeElement.id==='phoneNumberInput'", label="#phoneNumberInput")
pg.keyboard.type("312-555-0100"); f = K.key(pg, "Tab", False)
K.log(f"    Tab -> focus {f}")
K.key(pg, "Enter", False); pg.wait_for_timeout(800)
K.log(f"  KEYBOARD route B: Tab to Submit + Enter -> submission attempts {S.nav_attempts}")
K.close(ctx, S, "keyboard-B")

# ---- Accordion
K.log("\n== TASK expand accordion sections (button.accordion-header)")
ctx, pg, S = K.fresh(); K.mouse_cookie(pg)
for i in range(2):
    h = pg.locator('.accordion-header').nth(i); h.scroll_into_view_if_needed(); bb = h.bounding_box()
    pg.mouse.click(bb["x"] + 40, bb["y"] + bb["height"]/2); pg.wait_for_timeout(300)
    K.log(f"  MOUSE: click header {i+1} -> contents {pg.evaluate(ACC_STATE)}")
K.close(ctx, S, "mouse")
ctx, pg, S = K.fresh(); K.key_cookie(pg)
K.tab_to(pg, "return document.activeElement&&document.activeElement.id==='header1'", label="#header1")
K.key(pg, "Enter", False); K.log(f"  KEYBOARD: Enter on #header1 -> {pg.evaluate(ACC_STATE)}")
K.key(pg, "Tab", False); K.log(f"    Tab -> focus {K.focus(pg)}")
K.key(pg, "Space", False); K.log(f"  KEYBOARD: Space on #header2 -> {pg.evaluate(ACC_STATE)}")
K.log("  focus outline on #header2:", pg.evaluate("()=>{const s=getComputedStyle(document.activeElement);return [document.activeElement.id,s.outlineStyle,s.outlineWidth,s.boxShadow]}"))
K.close(ctx, S, "keyboard")

K.log("\n== TASK collapse an open accordion section")
ctx, pg, S = K.fresh(); K.mouse_cookie(pg)
h = pg.locator('#header1'); h.scroll_into_view_if_needed(); bb = h.bounding_box()
pg.mouse.click(bb["x"] + 40, bb["y"] + bb["height"]/2); pg.wait_for_timeout(300); a1 = pg.evaluate(ACC_STATE)
bb = h.bounding_box(); pg.mouse.click(bb["x"] + 40, bb["y"] + bb["height"]/2); pg.wait_for_timeout(300)
K.log(f"  MOUSE: click header1 -> {a1}; click again -> {pg.evaluate(ACC_STATE)}")
K.close(ctx, S, "mouse")
ctx, pg, S = K.fresh(); K.key_cookie(pg)
K.tab_to(pg, "return document.activeElement&&document.activeElement.id==='header1'", label="#header1")
K.key(pg, "Enter", False); a1 = pg.evaluate(ACC_STATE)
K.key(pg, "Enter", False)
K.log(f"  KEYBOARD: Enter -> {a1}; Enter again -> {pg.evaluate(ACC_STATE)}")
K.close(ctx, S, "keyboard")

allsafe = sorted(set(shortsafe(l) for S in K.all_safety for l in S.log))
K.log("\nSAFETY SUMMARY (distinct aborted requests, grouped by host/path prefix):"); [K.log("  ", l) for l in allsafe]
K.log("audit end", now())
K.finish()
open(os.path.join(HERE, "audit_output.txt"), "w").write("\n".join(out) + "\n")
