"""Independent keyboard-accessibility reference audit of friendpurr.

Every task: (a) mouse run on a fresh context, (b) keyboard-only run on a fresh
context (keyboard.press / keyboard.type only; no element.focus()/click() from
script). Read-only page.evaluate is used to observe state (activeElement,
classes, URL) but never to change it.
"""
import sys, os, json, time, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety
from playwright.sync_api import sync_playwright

BASE = "https://googlechromelabs.github.io/friendpurr/"
FP = BASE + "friendpurr.html"
WIDE = {"width": 1280, "height": 900}
NARROW = {"width": 600, "height": 900}

ACTIVE = """() => { const e = document.activeElement; if (!e) return 'null';
  let s = e.tagName.toLowerCase();
  if (e.id) s += '#' + e.id;
  if (e.className && typeof e.className === 'string') s += '.' + e.className.trim().split(/\\s+/).join('.');
  const t = (e.getAttribute('aria-label') || e.innerText || e.value || e.placeholder || '').trim().replace(/\\s+/g,' ').slice(0,30);
  return s + (t ? ' "' + t + '"' : ''); }"""

RESULTS = {}


def out(*a):
    print(*a, flush=True)


class Run:
    def __init__(self, pw, browser, kind, task, viewport=WIDE, url=FP):
        self.kind, self.task = kind, task
        self.ctx = browser.new_context(viewport=viewport)
        safety.install(self.ctx, f"{task}/{kind}")
        self.page = self.ctx.new_page()
        for attempt in range(3):
            try:
                self.page.goto(url, wait_until="networkidle", timeout=45000)
                break
            except Exception as e:
                out(f"    (goto retry {attempt+1} after {e.__class__.__name__})")
        self.log = []

    def active(self):
        return self.page.evaluate(ACTIVE)

    def key(self, k, wait=150, observe=True):
        self.page.keyboard.press(k)
        if not observe:
            self.log.append(f"{k}->(navigation expected; not observed)")
            return ""
        self.page.wait_for_timeout(wait)
        a = self.active()
        self.log.append(f"{k}->{a}")
        return a

    def type(self, text):
        self.page.keyboard.type(text, delay=20)
        self.log.append(f"type({text!r})->{self.active()}")

    def tab_until(self, needle, maxn=40, shift=False):
        k = "Shift+Tab" if shift else "Tab"
        for i in range(maxn):
            a = self.key(k, wait=60)
            if needle in a:
                return True
        return False

    def ev(self, js):
        return self.page.evaluate(js)

    def close(self):
        self.ctx.close()


def record(task, kind, ok, detail, log=None):
    RESULTS.setdefault(task, {})[kind] = {"ok": ok, "detail": detail, "keys": log or []}
    out(f"[{task}] {kind}: {'OK' if ok else 'NOT ACHIEVED'} | {detail}")
    if log:
        out(f"    keys: {' | '.join(log)}")


# ---------------------------------------------------------------- state probes
def dropdown_open(r):
    return r.ev("() => document.querySelector('li.dropdown').classList.contains('open') && getComputedStyle(document.querySelector('ul.dropdown-menu')).display !== 'none'")


def modal_shown(r):
    return r.ev("() => { const m = document.getElementById('modal'); return m.classList.contains('in') && getComputedStyle(m).display === 'block'; }")


def collapse_open(r):
    return r.ev("() => { const c = document.getElementById('bs-example-navbar-collapse-1'); return c.classList.contains('in') && getComputedStyle(c).display !== 'none'; }")


def checks(r):
    return r.ev("() => [...document.querySelectorAll('[role=checkbox]')].map(e => e.getAttribute('aria-checked'))")


# ---------------------------------------------------------------- tasks
def t_open_window(pw, b):
    t = "open-friendpurr-window"
    r = Run(pw, b, "mouse", t, url=BASE)
    try:
        with r.ctx.expect_page(timeout=5000) as pinfo:
            r.page.click("#open_popup")
        p = pinfo.value
        p.wait_for_load_state()
        record(t, "mouse", p.url == FP, f"clicked link; new window opened at {p.url}, title={p.title()!r}")
    except Exception as e:
        record(t, "mouse", False, f"no new window: {e}")
    r.close()
    r = Run(pw, b, "keyboard", t, url=BASE)
    found = r.tab_until("open_popup")
    try:
        with r.ctx.expect_page(timeout=5000) as pinfo:
            r.key("Enter")
        p = pinfo.value
        p.wait_for_load_state()
        record(t, "keyboard", found and p.url == FP, f"Tab x{len(r.log)-1} reached a#open_popup; Enter opened new window at {p.url}, title={p.title()!r}", r.log)
    except Exception as e:
        record(t, "keyboard", False, f"Enter did not open window: {e}", r.log)
    r.close()


def t_hash_link(pw, b, t, sel, needle):
    r = Run(pw, b, "mouse", t)
    before = r.page.url
    r.page.click(sel)
    r.page.wait_for_timeout(300)
    record(t, "mouse", r.page.url.endswith("#") and before != r.page.url, f"clicked {sel}; URL {before} -> {r.page.url}")
    r.close()
    r = Run(pw, b, "keyboard", t)
    before = r.page.url
    found = r.tab_until(needle)
    r.key("Enter", wait=300)
    record(t, "keyboard", found and r.page.url.endswith("#") and before != r.page.url, f"Tab to {needle}, Enter; URL {before} -> {r.page.url}", r.log)
    r.close()


def t_open_dropdown(pw, b):
    t = "open-circles-dropdown"
    r = Run(pw, b, "mouse", t)
    r.page.click("a.dropdown-toggle")
    r.page.wait_for_timeout(200)
    vis = r.ev("() => [...document.querySelectorAll('ul.dropdown-menu a')].map(a => a.offsetParent !== null)")
    exp = r.ev("() => document.querySelector('a.dropdown-toggle').getAttribute('aria-expanded')")
    record(t, "mouse", dropdown_open(r), f"clicked Circles; li.dropdown.open={dropdown_open(r)}, items visible={vis}, aria-expanded={exp}")
    r.close()
    r = Run(pw, b, "keyboard", t)
    found = r.tab_until("dropdown-toggle")
    r.key("Enter")
    o1 = dropdown_open(r)
    record(t, "keyboard", found and o1, f"Tab to Circles, Enter -> open={o1}", r.log)
    r.close()
    # alternative keys on the same control
    for k in ["Space", "ArrowDown"]:
        r = Run(pw, b, "keyboard", t)
        r.tab_until("dropdown-toggle")
        r.key(k)
        out(f"    alt key {k} on Circles -> open={dropdown_open(r)}; keys: {' | '.join(r.log)}")
        RESULTS[t].setdefault("alt", []).append(f"{k}: open={dropdown_open(r)}")
        r.close()


def t_close_dropdown(pw, b):
    t = "close-circles-dropdown"
    r = Run(pw, b, "mouse", t)
    r.page.click("a.dropdown-toggle"); r.page.wait_for_timeout(200)
    o = dropdown_open(r)
    r.page.click("h1"); r.page.wait_for_timeout(200)  # click outside
    c1 = not dropdown_open(r)
    r.page.click("a.dropdown-toggle"); r.page.wait_for_timeout(200)
    r.page.click("a.dropdown-toggle"); r.page.wait_for_timeout(200)  # click toggle again
    c2 = not dropdown_open(r)
    record(t, "mouse", o and c1 and c2, f"opened={o}; click outside closed={c1}; re-open then click Circles again closed={c2}")
    r.close()
    r = Run(pw, b, "keyboard", t)
    r.tab_until("dropdown-toggle")
    r.key("Enter"); o = dropdown_open(r)
    r.key("ArrowDown")
    a = r.key("Escape"); c = not dropdown_open(r)
    r.key("Enter"); o2 = dropdown_open(r)
    r.key("Enter"); c2 = not dropdown_open(r)
    record(t, "keyboard", o and c, f"Enter opened={o}; ArrowDown into menu, Escape closed={c} with focus returned to {a!r}; Enter re-opened={o2}, Enter on toggle again closed={c2}", r.log)
    r.close()


def t_menu_item(pw, b, idx, name):
    t = f"choose-circle-{name.lower().replace(' ', '-')}"
    sel = f"ul.dropdown-menu li:nth-child({idx + 1}) a"
    r = Run(pw, b, "mouse", t)
    r.page.click("a.dropdown-toggle"); r.page.wait_for_timeout(200)
    r.page.click(sel); r.page.wait_for_timeout(300)
    record(t, "mouse", r.page.url.endswith("#") and not dropdown_open(r), f"click Circles, click {name!r}: menu closed={not dropdown_open(r)}, URL={r.page.url}")
    r.close()
    r = Run(pw, b, "keyboard", t)
    r.tab_until("dropdown-toggle")
    r.key("Enter")
    a = ""
    for _ in range(idx + 1):
        a = r.key("ArrowDown")
    on = name in a
    r.key("Enter", wait=300)
    ok = on and r.page.url.endswith("#") and not dropdown_open(r)
    record(t, "keyboard", ok, f"Tab to Circles, Enter, ArrowDown x{idx+1} focused {a!r}, Enter: menu closed={not dropdown_open(r)}, URL={r.page.url}", r.log)
    r.close()
    # Alternative: Tab into the open menu
    r = Run(pw, b, "keyboard", t)
    r.tab_until("dropdown-toggle"); r.key("Enter")
    reached = r.tab_until(name, maxn=idx + 1)
    r.key("Enter", wait=300)
    out(f"    alt route Tab-into-menu reached={reached}, URL={r.page.url}, closed={not dropdown_open(r)}; keys: {' | '.join(r.log)}")
    RESULTS[t].setdefault("alt", []).append(f"Tab into open menu reached {name}={reached}; Enter -> URL {r.page.url}, closed={not dropdown_open(r)}")
    r.close()


def t_search(pw, b):
    t = "submit-search"
    navs = []
    r = Run(pw, b, "mouse", t)
    r.page.on("request", lambda q: navs.append(("mouse", q.method, q.url)) if q.is_navigation_request() else None)
    r.page.click("input[placeholder=Search]")
    r.page.keyboard.type("goats")
    with r.page.expect_navigation(timeout=5000):
        r.page.click("button.glyphicon-search")
    murl = r.page.url
    record(t, "mouse", True, f"clicked field, typed 'goats', clicked search button: GET navigation to {murl}")
    r.close()
    r = Run(pw, b, "keyboard", t)
    r.page.on("request", lambda q: navs.append(("keyboard", q.method, q.url)) if q.is_navigation_request() else None)
    found = r.tab_until("Search")
    r.type("goats")
    try:
        with r.page.expect_navigation(timeout=5000):
            r.key("Enter", observe=False)
        kurl = r.page.url
        record(t, "keyboard", found and kurl == murl, f"Tab to search input, type 'goats', Enter: GET navigation to {kurl}; same as mouse={kurl == murl}", r.log)
    except Exception as e:
        record(t, "keyboard", False, f"Enter did not submit: {e}", r.log)
    r.close()
    # Alt: Tab to the search button and press Enter / Space
    for k in ["Enter", "Space"]:
        r = Run(pw, b, "keyboard", t)
        r.tab_until("Search"); r.type("goats"); r.key("Tab")
        try:
            with r.page.expect_navigation(timeout=5000):
                r.key(k, observe=False)
            res = r.page.url
        except Exception as e:
            res = f"no navigation ({e.__class__.__name__})"
        out(f"    alt: {k} on search button -> {res}; keys: {' | '.join(r.log)}")
        RESULTS[t].setdefault("alt", []).append(f"Tab to search button + {k}: {res}")
        r.close()
    out(f"    navigation requests: {navs}")
    RESULTS[t]["navs"] = navs


def t_write_post(pw, b):
    t = "write-post"
    r = Run(pw, b, "mouse", t)
    r.page.click("textarea[placeholder^='What are you']")
    r.page.keyboard.type("Hello cats")
    v = r.ev("() => document.querySelector(\"textarea[placeholder^='What are you']\").value")
    r.page.click("button.btn-default:has-text('Share')"); r.page.wait_for_timeout(300)
    after = r.ev("() => document.querySelector(\"textarea[placeholder^='What are you']\").value")
    record(t, "mouse", v == "Hello cats", f"clicked textarea, typed: value={v!r}; clicked Share: no visible change (value still {after!r}, URL {r.page.url})")
    r.close()
    r = Run(pw, b, "keyboard", t)
    found = r.tab_until("meowing")
    r.type("Hello cats")
    v = r.ev("() => document.querySelector(\"textarea[placeholder^='What are you']\").value")
    record(t, "keyboard", found and v == "Hello cats", f"Tab to textarea, typed: value={v!r}", r.log)
    r.close()


def t_friends(pw, b):
    t = "select-share-friend"
    r = Run(pw, b, "mouse", t)
    before = checks(r)
    steps = []
    for c in [".friend2", ".friend3", ".friend1"]:
        r.page.click(c); r.page.wait_for_timeout(150)
        steps.append(f"click {c} -> {checks(r)} focus={r.active()}")
    changed = checks(r) != before
    record(t, "mouse", changed, f"initial aria-checked={before}; " + "; ".join(steps))
    r.close()
    r = Run(pw, b, "keyboard", t)
    before = checks(r)
    found = r.tab_until("friend2")
    r.key("Space"); s1 = checks(r)
    r.key("Enter"); s2 = checks(r)
    r.key("Tab"); r.key("Space"); s3 = checks(r)
    r.key("Shift+Tab"); r.key("Shift+Tab"); r.key("Space"); s4 = checks(r)
    record(t, "keyboard", checks(r) != before, f"initial={before}; Tab reached friend2={found}; Space->{s1}; Enter->{s2}; friend3 Space->{s3}; friend1 Space->{s4}", r.log)
    r.close()


def open_modal_kb(r):
    found = r.tab_until("Complete profile")
    r.key("Enter", wait=800)
    return found and modal_shown(r)


def t_open_modal(pw, b):
    t = "open-complete-profile-dialog"
    r = Run(pw, b, "mouse", t)
    r.page.click("button:has-text('Complete profile')"); r.page.wait_for_timeout(800)
    record(t, "mouse", modal_shown(r), f"clicked Complete profile: modal shown={modal_shown(r)}, focus={r.active()}")
    r.close()
    r = Run(pw, b, "keyboard", t)
    ok = open_modal_kb(r)
    record(t, "keyboard", ok, f"Tab to Complete profile, Enter: modal shown={modal_shown(r)}, focus={r.active()}", r.log)
    r.close()
    r = Run(pw, b, "keyboard", t)
    r.tab_until("Complete profile"); r.key("Space", wait=800)
    out(f"    alt Space on Complete profile -> shown={modal_shown(r)}")
    RESULTS[t].setdefault("alt", []).append(f"Space: shown={modal_shown(r)}")
    # focus containment tour
    tour = [r.key("Tab", wait=80) for _ in range(12)]
    out(f"    Tab tour inside open modal: {tour}")
    RESULTS[t]["tab_tour"] = tour
    tour2 = [r.key("Shift+Tab", wait=80) for _ in range(8)]
    out(f"    Shift+Tab tour inside open modal: {tour2}")
    RESULTS[t]["shift_tab_tour"] = tour2
    r.close()


def t_close_modal(pw, b, t, mouse_action, kb_needle, kb_key="Enter"):
    r = Run(pw, b, "mouse", t)
    r.page.click("button:has-text('Complete profile')"); r.page.wait_for_timeout(800)
    s = modal_shown(r)
    mouse_action(r.page); r.page.wait_for_timeout(800)
    record(t, "mouse", s and not modal_shown(r), f"opened (shown={s}); then {mouse_action.__doc__}: shown={modal_shown(r)}, focus after={r.active()}")
    r.close()
    r = Run(pw, b, "keyboard", t)
    s = open_modal_kb(r)
    found = True
    if kb_needle:
        found = r.tab_until(kb_needle, maxn=10)
    r.key(kb_key, wait=800)
    record(t, "keyboard", s and found and not modal_shown(r), f"opened by keyboard (shown={s}); reached {kb_needle or 'n/a'}={found}; {kb_key}: shown={modal_shown(r)}, focus after={r.active()}", r.log)
    r.close()


def m_x(p):
    """clicked the X (button.close)"""
    p.click("button.close")


def m_close(p):
    """clicked footer Close"""
    p.click(".modal-footer button:has-text('Close')")


def m_backdrop(p):
    """clicked the backdrop outside the dialog at (40, 850)"""
    p.mouse.click(40, 850)


def t_edit_bio(pw, b):
    t = "edit-profile-bio"
    r = Run(pw, b, "mouse", t)
    r.page.click("button:has-text('Complete profile')"); r.page.wait_for_timeout(800)
    r.page.click("#bio")
    r.page.keyboard.press("End"); r.page.keyboard.type(" Also naps.")
    v = r.ev("() => document.getElementById('bio').value")
    r.page.click(".modal-footer button:has-text('Save changes')"); r.page.wait_for_timeout(500)
    after = f"after Save changes click: modal shown={modal_shown(r)}, URL={r.page.url}"
    record(t, "mouse", "Also naps." in v, f"clicked bio, End, typed: value ends {v.strip()[-30:]!r}; {after}")
    r.close()
    r = Run(pw, b, "keyboard", t)
    s = open_modal_kb(r)
    found = r.tab_until("bio", maxn=10)
    r.key("End"); r.type(" Also naps.")
    v = r.ev("() => document.getElementById('bio').value")
    found2 = r.tab_until("Save changes", maxn=5)
    r.key("Enter", wait=500)
    record(t, "keyboard", s and found and "Also naps." in v, f"opened={s}; Tab reached #bio={found}; typed: value ends {v.strip()[-30:]!r}; Tab reached Save changes={found2}, Enter: modal shown={modal_shown(r)} (no handler, same as mouse)", r.log)
    r.close()


def t_mobile_nav(pw, b):
    t = "toggle-mobile-navigation"
    r = Run(pw, b, "mouse", t, viewport=NARROW)
    vis = r.ev("() => getComputedStyle(document.querySelector('.navbar-toggle')).display")
    before = collapse_open(r)
    r.page.click(".navbar-toggle"); r.page.wait_for_timeout(700)
    o = collapse_open(r)
    links = r.ev("() => [...document.querySelectorAll('.navbar-nav > li > a')].map(a => a.offsetParent !== null)")
    r.page.click(".navbar-toggle"); r.page.wait_for_timeout(700)
    c = not collapse_open(r)
    record(t, "mouse", (not before) and o and c, f"600px viewport; toggle display={vis}; menu open before={before}; click -> open={o}, nav links visible={links}; click again -> closed={c}")
    r.close()
    r = Run(pw, b, "keyboard", t, viewport=NARROW)
    found = r.tab_until("navbar-toggle")
    r.key("Enter", wait=700); o = collapse_open(r)
    after = [r.key("Tab", wait=60) for _ in range(4)]
    r2 = Run(pw, b, "keyboard", t, viewport=NARROW)
    r2.tab_until("navbar-toggle"); r2.key("Space", wait=700); o2 = collapse_open(r2)
    r2.key("Space", wait=700); c2 = not collapse_open(r2)
    record(t, "keyboard", found and o, f"Tab to toggle button, Enter -> open={o}; then Tab reaches {after}; alt Space -> open={o2}, Space again -> closed={c2}", r.log)
    r.close(); r2.close()


def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        out("Chromium", b.version, "| playwright 1.58.0 | started", datetime.datetime.utcnow().isoformat() + "Z")
        t_open_window(pw, b)
        t_hash_link(pw, b, "follow-brand-link", "a.navbar-brand", "navbar-brand")
        t_hash_link(pw, b, "follow-profile-link", ".navbar-nav > li.active > a", "Profile")
        t_hash_link(pw, b, "follow-feed-link", ".navbar-nav > li:nth-child(2) > a", "Feed")
        t_open_dropdown(pw, b)
        t_close_dropdown(pw, b)
        for i, n in enumerate(["Cool cats", "Updogs", "Goats"]):
            t_menu_item(pw, b, i, n)
        t_search(pw, b)
        t_write_post(pw, b)
        t_friends(pw, b)
        t_open_modal(pw, b)
        t_close_modal(pw, b, "close-dialog-x-button", m_x, "button.close")
        t_close_modal(pw, b, "close-dialog-close-button", m_close, '"Close"')
        t_close_modal(pw, b, "dismiss-dialog-outside-or-escape", m_backdrop, None, kb_key="Escape")
        t_edit_bio(pw, b)
        t_mobile_nav(pw, b)
        b.close()
    out("\nSAFETY LOG:")
    out("\n".join(safety.LOG))
    aborted = [l for l in safety.LOG if "ABORTED" in l]
    out(f"aborted count: {len(aborted)}")
    out("\nSUMMARY:")
    for t, v in RESULTS.items():
        out(f"  {t}: mouse={'OK' if v.get('mouse', {}).get('ok') else 'FAIL'} keyboard={'OK' if v.get('keyboard', {}).get('ok') else 'FAIL'}")


if __name__ == "__main__":
    main()
