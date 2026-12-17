"""Independent keyboard-accessibility reference audit: wai-bad-survey.

Page: https://www.w3.org/WAI/demos/bad/before/survey.html (scope: this page only)
Each task: (a) MOUSE run on a fresh context, (b) KEYBOARD-only run on a fresh context.
Keyboard runs use only page.keyboard (Tab/Shift+Tab/Enter/Space/arrows/typing);
document.activeElement is read after keys purely for observation.
Run: .venv/bin/python audit.py | tee audit_output.txt
"""
import json
import os
import sys
from datetime import datetime, timezone
from urllib.parse import parse_qs

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from safety_survey import Safety, new_context  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

URL = "https://www.w3.org/WAI/demos/bad/before/survey.html"
SYN_EMAIL = "test.user@example.com"
SYN_NAME = "Test User"

DESC = """() => { const e=document.activeElement; if(!e) return 'null';
 let s=e.tagName.toLowerCase();
 for (const a of ['id','name','type','value','href']) { const v=e.getAttribute(a); if (v) s+=`[${a}=${v.slice(0,45)}]`; }
 const t=(e.innerText||'').trim().replace(/\\s+/g,' ').slice(0,30); if (t && e.tagName!=='SELECT' && e.tagName!=='BODY') s+=` "${t}"`;
 const img=e.querySelector && e.querySelector('img'); if (img && e.tagName==='A') s+=` <img ${img.getAttribute('src')}>`;
 return s; }"""

STATE = """() => { const f=document.forms[0]; if(!f) return null;
 const r=[...f.querySelectorAll('input[name=res]')].find(x=>x.checked);
 const t=[...f.querySelectorAll('input[name=t]')].find(x=>x.checked);
 return {res: r?r.value:null, cc: f.cc.value, t: t?t.value:null, em: f.em.value, n: f.n.value, ev: f.ev.value}; }"""

LOG = []


def log(msg=""):
    print(msg, flush=True)


class KB:
    """Keyboard driver that logs every key and the resulting focus."""

    def __init__(self, page):
        self.pg = page
        self.steps = 0

    def focus(self):
        try:
            return self.pg.evaluate(DESC)
        except Exception as e:  # navigated / error page
            return f"<unavailable: {str(e)[:60]}>"

    def press(self, key, quiet=False, wait=60):
        self.pg.keyboard.press(key)
        self.pg.wait_for_timeout(wait)
        self.steps += 1
        f = self.focus()
        if not quiet:
            log(f"    key {key:<12} -> focus {f}")
        return f

    def type(self, text):
        self.pg.keyboard.type(text, delay=20)
        log(f"    type {text!r:<20} -> focus {self.focus()}")

    def tab_until(self, pred_js, max_tabs=60, key="Tab"):
        for i in range(max_tabs):
            f = self.press(key)
            try:
                if self.pg.evaluate(pred_js):
                    log(f"    (reached target after {i + 1} x {key})")
                    return True
            except Exception:
                return False
        log(f"    (target NOT reached within {max_tabs} x {key})")
        return False


def fresh(browser, safety):
    ctx = new_context(browser, safety)
    pg = ctx.new_page()
    pg.goto(URL, wait_until="load")
    pg.wait_for_timeout(300)
    return ctx, pg


def show_aborts(safety):
    recs = safety.take()
    for r in recs:
        body = r.get("post_data")
        parsed = {k: v for k, v in parse_qs(body or "", keep_blank_values=True).items()} if body else None
        log(f"    [aborted] {r['kind']} {r['method']} {r['url']} body={body!r} parsed={parsed}")
    return recs


def state(pg):
    try:
        return pg.evaluate(STATE)
    except Exception as e:
        return f"<unavailable {str(e)[:60]}>"


# --------------------------------------------------------------------------- tasks

def t_park_mouse(b, s):
    log("[MOUSE] answer-favorite-park: click radio res=2 (2nd radio, visually beside 'Central Park')")
    ctx, pg = fresh(b, s)
    pg.locator("input[name=res][value='2']").click()
    log(f"    state after click: {state(pg)}")
    ok = state(pg)["res"] == "2"
    show_aborts(s); ctx.close()
    return ok


def t_park_kb(b, s):
    log("[KEYBOARD] answer-favorite-park")
    ctx, pg = fresh(b, s); kb = KB(pg)
    kb.tab_until("document.activeElement.name==='res'")
    kb.press("ArrowDown")  # moves to and checks res=2 (Central Park)
    st = state(pg); log(f"    state: {st}")
    log("    also cycling the group with ArrowDown to confirm every option is reachable:")
    seen = [st["res"]]
    for _ in range(5):
        kb.press("ArrowDown", quiet=True); seen.append(state(pg)["res"])
    log(f"    res values reached by ArrowDown: {seen}")
    kb.press("ArrowUp", quiet=True); kb.press("ArrowUp", quiet=True); kb.press("ArrowUp", quiet=True)
    kb.press("ArrowUp", quiet=True)
    log(f"    after 4 x ArrowUp back to: {state(pg)['res']}")
    ok = st["res"] == "2"
    show_aborts(s); ctx.close()
    return ok, seen


def t_city_mouse(b, s):
    log("[MOUSE] answer-greenest-city: click select[name=cc], choose 'Canada, Ottawa'")
    ctx, pg = fresh(b, s)
    sel = pg.locator("select[name=cc]")
    sel.click()  # real click opens the native popup
    pg.wait_for_timeout(200)
    # native popup list is not part of the DOM in headless Chromium; choose the option
    sel.select_option(label="Canada, Ottawa")
    log(f"    state: {state(pg)}")
    ok = state(pg)["cc"] == "Canada, Ottawa"
    show_aborts(s); ctx.close()
    return ok


def t_city_kb(b, s):
    log("[KEYBOARD] answer-greenest-city")
    ctx, pg = fresh(b, s); kb = KB(pg)
    kb.tab_until("document.activeElement.name==='cc'")
    log("    ArrowDown on the closed select (macOS Chromium build: opens popup, value not changed in headless):")
    kb.press("ArrowDown"); log(f"    value now {state(pg)['cc']!r}")
    kb.press("Escape"); log(f"    value now {state(pg)['cc']!r}")
    log("    typeahead on the focused select:")
    kb.type("Canada")
    st = state(pg); log(f"    state: {st}")
    ok = st["cc"] == "Canada, Ottawa"
    show_aborts(s); ctx.close()
    return ok


def fill_mouse(pg):
    pg.locator("input[name=res][value='2']").click()
    sel = pg.locator("select[name=cc]"); sel.click(); pg.wait_for_timeout(150)
    sel.select_option(label="Canada, Ottawa")
    pg.locator("input[name=t][value='mrs']").click()
    pg.locator("#em").click(); pg.keyboard.type(SYN_EMAIL)
    pg.locator("#n").click(); pg.keyboard.type(SYN_NAME)
    pg.locator("#ev").click(); pg.keyboard.type(SYN_EMAIL)


def t_news_mouse(b, s):
    log("[MOUSE] newsletter-fields: click title radio 'mrs', click+type em, n, ev")
    ctx, pg = fresh(b, s)
    pg.locator("input[name=t][value='mrs']").click()
    pg.locator("#em").click(); pg.keyboard.type(SYN_EMAIL)
    pg.locator("#n").click(); pg.keyboard.type(SYN_NAME)
    pg.locator("#ev").click(); pg.keyboard.type(SYN_EMAIL)
    st = state(pg); log(f"    state: {st}")
    ok = st["t"] == "mrs" and st["em"] == SYN_EMAIL and st["n"] == SYN_NAME and st["ev"] == SYN_EMAIL
    show_aborts(s); ctx.close()
    return ok


def t_news_kb(b, s):
    log("[KEYBOARD] newsletter-fields")
    ctx, pg = fresh(b, s); kb = KB(pg)
    kb.tab_until("document.activeElement.name==='t'")
    kb.press("ArrowRight")  # mr (unchecked, focused) -> mrs checked
    kb.press("Tab"); kb.type(SYN_EMAIL)
    kb.press("Tab"); kb.type(SYN_NAME)
    kb.press("Tab"); kb.type(SYN_EMAIL)
    st = state(pg); log(f"    state: {st}")
    ok = st["t"] == "mrs" and st["em"] == SYN_EMAIL and st["n"] == SYN_NAME and st["ev"] == SYN_EMAIL
    show_aborts(s); ctx.close()
    return ok


def t_submit_mouse(b, s):
    log("[MOUSE] submit-survey: fill every question with the mouse, click 'submit'")
    ctx, pg = fresh(b, s)
    fill_mouse(pg)
    log(f"    state before submit: {state(pg)}")
    pg.locator("#submit").click()
    pg.wait_for_timeout(1500)
    recs = show_aborts(s)
    ctx.close()
    posts = [r for r in recs if r["method"] == "POST" and "survey.php" in r["url"]]
    return posts


def t_submit_kb(b, s):
    log("[KEYBOARD] submit-survey: Tab from top, answer every question, Enter on submit")
    ctx, pg = fresh(b, s); kb = KB(pg)
    kb.tab_until("document.activeElement.name==='res'")
    kb.press("ArrowDown")
    kb.press("Tab"); kb.type("Canada")
    kb.press("Tab"); kb.press("ArrowRight")
    kb.press("Tab"); kb.type(SYN_EMAIL)
    kb.press("Tab"); kb.type(SYN_NAME)
    kb.press("Tab"); kb.type(SYN_EMAIL)
    kb.press("Tab")
    log(f"    state before submit: {state(pg)}")
    kb.press("Enter", wait=1500)
    recs = show_aborts(s)
    ctx.close()
    posts = [r for r in recs if r["method"] == "POST" and "survey.php" in r["url"]]
    return posts


def t_submit_kb_space(b, s):
    log("[KEYBOARD] submit-survey (variant): Space on the submit button")
    ctx, pg = fresh(b, s); kb = KB(pg)
    kb.tab_until("document.activeElement.id==='submit'")
    kb.press("Space", wait=1500)
    recs = show_aborts(s); ctx.close()
    return [r for r in recs if r["method"] == "POST" and "survey.php" in r["url"]]


def t_quick_mouse(b, s):
    log("[MOUSE] quickmenu: click the QUICKMENU select, choose 'Health care'")
    ctx, pg = fresh(b, s)
    sel = pg.locator("select:not([name])")
    sel.click(); pg.wait_for_timeout(150)
    sel.select_option(label="Health care")
    pg.wait_for_timeout(1500)
    log(f"    page url now: {pg.url}")
    recs = show_aborts(s); ctx.close()
    return [r for r in recs if r["kind"] == "out-of-scope-navigation"]


def t_quick_kb(b, s):
    log("[KEYBOARD] quickmenu")
    ctx, pg = fresh(b, s); kb = KB(pg)
    kb.tab_until("document.activeElement.tagName==='SELECT' && !document.activeElement.name")
    log("    ArrowDown / Space+ArrowDown+Enter on closed select (macOS build opens a popup; headless popup not keyboard-drivable):")
    kb.press("ArrowDown"); kb.press("Escape")
    log(f"    value now {pg.evaluate('document.activeElement.value')!r}; aborted so far: {len(s.aborted)}")
    log("    typeahead 'h' (Health care):")
    pg.keyboard.type("h"); pg.wait_for_timeout(1500)
    log(f"    page url now: {pg.url}")
    recs = show_aborts(s); ctx.close()
    return [r for r in recs if r["kind"] == "out-of-scope-navigation"]


def t_leftnav_mouse(b, s):
    log("[MOUSE] left-image-nav: hover td#news (image swaps), click the News image link")
    ctx, pg = fresh(b, s)
    before = pg.evaluate("document.images['nav_news'].getAttribute('src')")
    pg.locator("td#news").hover(); pg.wait_for_timeout(200)
    after = pg.evaluate("document.images['nav_news'].getAttribute('src')")
    log(f"    nav_news src before hover {before} -> on hover {after}")
    pg.locator("td#news a").click(); pg.wait_for_timeout(1500)
    log(f"    page url now: {pg.url}")
    recs = show_aborts(s); ctx.close()
    return [r for r in recs if r["kind"] == "out-of-scope-navigation"]


def t_leftnav_kb(b, s):
    log("[KEYBOARD] left-image-nav: Tab into the left image links (onFocus='blur()')")
    ctx, pg = fresh(b, s); kb = KB(pg)
    kb.tab_until("document.activeElement.tagName==='SELECT' && !document.activeElement.name")
    log("    next Tabs should land on the four left image links (td#home, #news, #tickets, #survey):")
    focus_events = pg.evaluate("""() => { window.__f=[]; document.querySelectorAll('td#home a, td#news a, td#tickets a, td#survey a')
        .forEach(a=>a.addEventListener('focus', ()=>window.__f.push(a.parentElement.id), true)); return true; }""")
    for i in range(4):
        kb.press("Tab")
        log(f"      focus events seen so far on left-nav links: {pg.evaluate('window.__f')}")
    log("    Shift+Tab back twice, then Enter (focus should be on the News link if it were not blurred):")
    kb.press("Shift+Tab"); kb.press("Shift+Tab")
    kb.press("Enter", wait=1200)
    log(f"    focus events: {pg.evaluate('window.__f')}; url {pg.url}")
    nav = [r for r in show_aborts(s) if r["kind"] == "out-of-scope-navigation"]
    log(f"    navigation attempts from left nav by keyboard: {nav}")
    ctx.close()

    log("[KEYBOARD] left-image-nav other route: WAI demo header 'News' link (same page) -> Enter")
    ctx, pg = fresh(b, s); kb = KB(pg)
    kb.tab_until("document.activeElement.getAttribute('href')==='news.html'")
    kb.press("Enter", wait=1500)
    log(f"    page url now: {pg.url}")
    other = [r for r in show_aborts(s) if r["kind"] == "out-of-scope-navigation"]
    ctx.close()

    log("[KEYBOARD] left-image-nav other route (Home): CityLights logo link inside the demo -> Enter")
    ctx, pg = fresh(b, s); kb = KB(pg)
    kb.tab_until("document.activeElement.getAttribute('href')==='home.html' && document.activeElement.querySelector('img')")
    kb.press("Enter", wait=1500)
    other_home = [r for r in show_aborts(s) if r["kind"] == "out-of-scope-navigation"]
    ctx.close()
    return nav, other, other_home


def main():
    log(f"audit started {datetime.now(timezone.utc).isoformat()}")
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        log(f"chromium {b.version}, headless, viewport 1280x900")
        s = Safety(log=lambda m: log("    " + m[:400]))
        res = {}
        res["park_mouse"] = t_park_mouse(b, s)
        res["park_kb"] = t_park_kb(b, s)
        res["city_mouse"] = t_city_mouse(b, s)
        res["city_kb"] = t_city_kb(b, s)
        res["news_mouse"] = t_news_mouse(b, s)
        res["news_kb"] = t_news_kb(b, s)
        pm = t_submit_mouse(b, s)
        pk = t_submit_kb(b, s)
        pks = t_submit_kb_space(b, s)
        res["submit_mouse_body"] = pm[0]["post_data"] if pm else None
        res["submit_kb_body"] = pk[0]["post_data"] if pk else None
        res["submit_kb_space_body"] = pks[0]["post_data"] if pks else None
        res["submit_bodies_equal"] = bool(pm and pk) and parse_qs(pm[0]["post_data"]) == parse_qs(pk[0]["post_data"])
        qm = t_quick_mouse(b, s); qk = t_quick_kb(b, s)
        res["quick_mouse_nav"] = [r["url"] for r in qm]
        res["quick_kb_nav"] = [r["url"] for r in qk]
        lm = t_leftnav_mouse(b, s)
        lk, lo, lh = t_leftnav_kb(b, s)
        res["leftnav_mouse_nav"] = [r["url"] for r in lm]
        res["leftnav_kb_same_control_nav"] = [r["url"] for r in lk]
        res["leftnav_kb_other_route_news"] = [r["url"] for r in lo]
        res["leftnav_kb_other_route_home_logo"] = [r["url"] for r in lh]
        res["relayed_get_count"] = s.relayed
        b.close()
    log("\nSUMMARY " + json.dumps(res, indent=1))
    log(f"audit finished {datetime.now(timezone.utc).isoformat()}")


if __name__ == "__main__":
    main()
