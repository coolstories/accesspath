"""Independent keyboard-accessibility reference audit: weather-gov.

Site: https://www.weather.gov/ (scope: host www.weather.gov, any path)
Each task: (a) MOUSE run on a fresh context, (b) KEYBOARD-only run on a fresh context.
Keyboard runs use only page.keyboard; document.activeElement is read for observation.
Run: .venv/bin/python audit.py > audit_output.txt
"""
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from safety_weather import Safety, new_context  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

HOME = "https://www.weather.gov/"
PLACE = "Denver, CO"  # public place name

DESC = """() => { const e=document.activeElement; if(!e) return 'null';
 let s=e.tagName.toLowerCase();
 for (const a of ['id','name','type','href','alt']) { const v=e.getAttribute(a); if (v) s+=`[${a}=${v.slice(0,70)}]`; }
 if (e.tagName==='INPUT' && e.type==='text') s+=` value=${JSON.stringify(e.value)}`;
 const t=(e.innerText||'').trim().replace(/\\s+/g,' ').slice(0,40); if (t && e.tagName==='A') s+=` "${t}"`;
 return s; }"""


def log(msg=""):
    print(msg, flush=True)


class KB:
    def __init__(self, page, quiet_tabs=False):
        self.pg = page
        self.quiet_tabs = quiet_tabs

    def focus(self):
        try:
            return self.pg.evaluate(DESC)
        except Exception as e:
            return f"<unavailable: {str(e)[:60]}>"

    def press(self, key, quiet=False, wait=80):
        self.pg.keyboard.press(key)
        self.pg.wait_for_timeout(wait)
        f = self.focus()
        if not quiet:
            log(f"    key {key:<14} -> focus {f}")
        return f

    def type(self, text, delay=60):
        self.pg.keyboard.type(text, delay=delay)
        log(f"    type {text!r:<16} -> focus {self.focus()}")

    def tab_until(self, pred_js, max_tabs=120, key="Tab", quiet_after=30):
        for i in range(max_tabs):
            f = self.press(key, quiet=(i >= quiet_after and self.quiet_tabs))
            try:
                if self.pg.evaluate(pred_js):
                    if i >= quiet_after and self.quiet_tabs:
                        log(f"    ... key {key} -> focus {f}")
                    log(f"    (reached target after {i + 1} x {key})")
                    return i + 1
            except Exception:
                return None
        log(f"    (target NOT reached within {max_tabs} x {key})")
        return None

    def sweep(self, max_tabs=450):
        """Tab through the whole page once; return list of (index, descriptor, href)."""
        seen = []
        first = None
        for i in range(max_tabs):
            self.pg.keyboard.press("Tab")
            try:
                d = self.pg.evaluate("""() => { const e=document.activeElement;
                    return {tag:e.tagName.toLowerCase(), href:e.getAttribute('href')||'', text:(e.innerText||e.getAttribute('alt')||'').trim().slice(0,40),
                            visible: !!(e.offsetWidth||e.offsetHeight||e.getClientRects().length)}; }""")
            except Exception:
                break
            key = (d["tag"], d["href"], d["text"])
            if first is None:
                first = key
            elif key == first and i > 5 and d["tag"] != "body":
                break
            seen.append(d)
        return seen


def fresh(browser, safety, url=HOME):
    ctx = new_context(browser, safety)
    pg = ctx.new_page()
    pg.goto(url, wait_until="load")
    pg.wait_for_timeout(800)
    return ctx, pg


def show_aborts(safety, analytics_quiet=True):
    navs = list(safety.navigations)
    recs = safety.take()
    for r in recs:
        if analytics_quiet and r["kind"] == "write-request" and "/g/collect" in r["url"]:
            continue
        log(f"    [aborted] {r['kind']} {r['method']} {r['url'][:220]} body={str(r.get('post_data'))[:150]!r}")
    n_an = sum(1 for r in recs if r["kind"] == "write-request" and "/g/collect" in r["url"])
    if n_an:
        log(f"    [aborted] {n_an} analytics POST beacons (google-analytics /g/collect)")
    if navs:
        log(f"    [allowed in-scope top-level navigations] {navs}")
    return recs, navs


def oos(recs):
    return [r["url"] for r in recs if r["kind"] == "out-of-scope-navigation"]


# ------------------------------------------------------------------ 1 forecast search

def forecast_mouse(b, s):
    log("[MOUSE] forecast-search: click #inputstring (onclick clears), type place, click first suggestion")
    ctx, pg = fresh(b, s)
    pg.locator("#inputstring").click()
    pg.keyboard.type(PLACE, delay=60)
    sug = pg.locator(".autocomplete-suggestions .autocomplete-suggestion").first
    sug.wait_for(state="visible", timeout=15000)
    texts = pg.locator(".autocomplete-suggestions .autocomplete-suggestion").all_inner_texts()
    log(f"    suggestions: {texts}")
    sug.click()
    pg.wait_for_timeout(5000)
    recs, navs = show_aborts(s)
    ctx.close()
    return oos(recs), texts


def forecast_kb(b, s):
    log("[KEYBOARD] forecast-search")
    ctx, pg = fresh(b, s); kb = KB(pg)
    kb.tab_until("document.activeElement.id==='inputstring'")
    log("    placeholder text is a real value ('Enter location ...') cleared only onclick; select it with keyboard:")
    kb.press("ControlOrMeta+a")
    kb.type(PLACE)
    pg.wait_for_timeout(2500)
    texts = pg.locator(".autocomplete-suggestions .autocomplete-suggestion").all_inner_texts()
    vis = pg.locator(".autocomplete-suggestions").is_visible()
    log(f"    suggestion list visible={vis}: {texts}")
    kb.press("ArrowDown")
    sel_txt = pg.evaluate("(document.querySelector('.autocomplete-selected')||{}).innerText")
    log(f"    selected suggestion: {sel_txt!r}; input value now {pg.evaluate('document.activeElement.value')!r}")
    kb.press("Enter", wait=5000)
    recs, navs = show_aborts(s)
    ctx.close()

    log("[KEYBOARD] forecast-search variant: type place then Enter (form submit picks first suggestion)")
    ctx, pg = fresh(b, s); kb = KB(pg)
    kb.tab_until("document.activeElement.id==='inputstring'")
    kb.press("ControlOrMeta+a"); kb.type(PLACE)
    pg.wait_for_timeout(2500)
    kb.press("Escape")  # close list, then submit with Enter
    kb.press("Enter", wait=5000)
    recs2, _ = show_aborts(s)
    ctx.close()
    return oos(recs), oos(recs2), texts


# ------------------------------------------------------------------ 2 MyForecast widget

WIDGET_STATE = """() => ({
  form: getComputedStyle(document.querySelector('#myfcst-form')).display,
  multi: [...document.querySelectorAll('#myfcst-multi-result .myfcst-multi')].map(x=>x.textContent),
  multiFocusable: [...document.querySelectorAll('#myfcst-multi-result .myfcst-multi, #cancelMulti')].map(x=>({tag:x.tagName, tabIndex:x.tabIndex, role:x.getAttribute('role')})),
  multiVisible: getComputedStyle(document.querySelector('#myfcst-multi-result')).display,
  fcst: document.querySelector('#myfcst-fcst').innerText.replace(/\\s+/g,' ').slice(0,220) })"""


def widget_mouse(b, s):
    log("[MOUSE] myforecast-widget: click input, type place, click 'Get Weather', click first match")
    ctx, pg = fresh(b, s)
    pg.locator("#myfcst-location-input").click()
    pg.keyboard.type(PLACE, delay=40)
    pg.locator("#myfcst-submit").click()
    pg.locator("#myfcst-multi-result .myfcst-multi").first.wait_for(state="visible", timeout=15000)
    st = pg.evaluate(WIDGET_STATE); log(f"    after Get Weather: {st}")
    pg.locator("#myfcst-multi-result .myfcst-multi").first.click()
    pg.locator("#myfcst-fcst").wait_for(state="visible", timeout=20000)
    pg.wait_for_timeout(1000)
    st2 = pg.evaluate(WIDGET_STATE); log(f"    after clicking first match: {st2}")
    show_aborts(s); ctx.close()
    return st, st2


def widget_kb(b, s):
    log("[KEYBOARD] myforecast-widget")
    ctx, pg = fresh(b, s); kb = KB(pg)
    kb.tab_until("document.activeElement.id==='myfcst-location-input'")
    kb.type(PLACE)
    kb.press("Tab"); kb.press("Tab")
    kb.press("Enter", wait=5000)
    st = pg.evaluate(WIDGET_STATE); log(f"    after Enter on Get Weather: {st}")
    log("    focus is on <body> (form hidden). Arrow keys / Enter / Space with focus on body:")
    kb.press("ArrowDown"); kb.press("Enter", wait=1500); kb.press("Space", wait=800)
    log(f"    state: {pg.evaluate(WIDGET_STATE)['fcst']!r} (forecast text)")
    PRED = "(()=>{const e=document.activeElement; return !!(e.closest && e.closest('#myfcst-multi-result'));})()"
    log("    Tab forward 12 times looking for focus inside #myfcst-multi-result:")
    reached = False
    for i in range(12):
        kb.press("Tab")
        reached = reached or pg.evaluate(PRED)
    log("    Shift+Tab back 20 times looking for focus inside #myfcst-multi-result:")
    for i in range(20):
        kb.press("Shift+Tab")
        reached = reached or pg.evaluate(PRED)
    log(f"    any focus inside the match list: {reached}")
    st2 = pg.evaluate(WIDGET_STATE); log(f"    state now: {st2}")
    recs, navs = show_aborts(s)
    ctx.close()

    log("[KEYBOARD] myforecast-widget alternative inputs (ZIP / exact match text) to look for a single-match path:")
    alt = {}
    for q in ["80202", "Denver, CO, USA"]:
        ctx, pg = fresh(b, s); kb = KB(pg)
        kb.tab_until("document.activeElement.id==='myfcst-location-input'")
        kb.type(q); kb.press("Enter", wait=6000)  # implicit submit from text field
        st3 = pg.evaluate(WIDGET_STATE)
        log(f"    query {q!r}: {st3}")
        alt[q] = st3
        r, n = show_aborts(s)
        ctx.close()
    return st, st2, reached, alt, oos(recs), navs


# ------------------------------------------------------------------ 3 FORECAST menu -> Marine

def marine_mouse(b, s):
    log("[MOUSE] forecast-menu-marine: hover FORECAST, wait for dropdown, click 'Marine'")
    ctx, pg = fresh(b, s)
    sub = pg.locator("ul#topnav > li:nth-child(2) .sub")
    log(f"    dropdown display before hover: {sub.evaluate('e=>getComputedStyle(e).display')}")
    pg.locator("ul#topnav > li:nth-child(2) .topMenuNavList a").hover()
    pg.wait_for_timeout(600)
    log(f"    dropdown display after hover: {sub.evaluate('e=>getComputedStyle(e).display')}")
    pg.locator("ul#topnav a[href='https://www.weather.gov/marine/']").click()
    pg.wait_for_load_state("load")
    pg.wait_for_timeout(500)
    title = pg.title(); url = pg.url
    log(f"    arrived: {url} title={title!r}")
    show_aborts(s); ctx.close()
    return url, title


def marine_kb(b, s):
    log("[KEYBOARD] forecast-menu-marine")
    ctx, pg = fresh(b, s); kb = KB(pg)
    kb.tab_until("document.activeElement.getAttribute('href')==='https://www.weather.gov/forecastmaps/'")
    disp = pg.evaluate("getComputedStyle(document.querySelector('ul#topnav > li:nth-child(2) .sub')).display")
    log(f"    FORECAST link focused; dropdown display = {disp}")
    for k in ["ArrowDown", "Space"]:
        kb.press(k, wait=500)
        disp = pg.evaluate("getComputedStyle(document.querySelector('ul#topnav > li:nth-child(2) .sub')).display")
        log(f"    after {k}: dropdown display = {disp}, url {pg.url}")
    log("    Tab onward from FORECAST (does focus enter the dropdown?):")
    kb.press("Tab"); kb.press("Tab")
    ctx.close()

    log("    full keyboard sweep of home page tab stops, looking for a /marine/ link:")
    ctx, pg = fresh(b, s); kb = KB(pg)
    seen = kb.sweep()
    marine_home = [d for d in seen if "/marine" in d["href"]]
    log(f"    home: {len(seen)} tab stops; stops with /marine/ href: {marine_home}")
    ctx.close()

    log("    other route: Enter on FORECAST (-> /forecastmaps/), then sweep that page:")
    ctx, pg = fresh(b, s); kb = KB(pg)
    kb.tab_until("document.activeElement.getAttribute('href')==='https://www.weather.gov/forecastmaps/'")
    kb.press("Enter", wait=200)
    pg.wait_for_load_state("load"); pg.wait_for_timeout(800)
    log(f"    now at {pg.url} title={pg.title()!r}")
    seen2 = kb.sweep()
    marine_fm = [d for d in seen2 if "/marine" in d["href"]]
    log(f"    /forecastmaps/: {len(seen2)} tab stops; with /marine/ href: {marine_fm}")
    ctx.close()

    log("    other route: Enter on SAFETY, INFORMATION, ABOUT top links and sweep those pages too:")
    others = {}
    for href in ["https://www.weather.gov/safety/", "https://www.weather.gov/informationcenter",
                 "https://www.weather.gov/about/"]:
        ctx, pg = fresh(b, s); kb = KB(pg)
        kb.tab_until(f"document.activeElement.getAttribute('href')==={json.dumps(href)}", quiet_after=0)
        kb.press("Enter", wait=200)
        pg.wait_for_load_state("load"); pg.wait_for_timeout(800)
        seen3 = kb.sweep()
        m = [d for d in seen3 if "/marine" in d["href"]]
        log(f"    {pg.url}: {len(seen3)} tab stops; with /marine/ href: {m}")
        others[href] = m
        ctx.close()
    show_aborts(s)

    log("    other route found by the sweeps: FORECAST -> /forecastmaps/ 'Ocean Maps' -> /marine/radiofax_charts"
        " -> breadcrumb 'NOAA NWS Marine Weather Services'. Walk it with keys only:")
    ctx, pg = fresh(b, s); kb = KB(pg, quiet_tabs=True)
    kb.tab_until("document.activeElement.getAttribute('href')==='https://www.weather.gov/forecastmaps/'")
    kb.press("Enter", wait=200); pg.wait_for_load_state("load"); pg.wait_for_timeout(800)
    log(f"    at {pg.url} title={pg.title()!r}")
    n1 = kb.tab_until("document.activeElement.getAttribute('href')==='https://www.weather.gov/marine/radiofax_charts'",
                      max_tabs=250, quiet_after=10)
    kb.press("Enter", wait=200); pg.wait_for_load_state("load"); pg.wait_for_timeout(800)
    log(f"    at {pg.url} title={pg.title()!r}")
    n2 = kb.tab_until("document.activeElement.closest && !!document.activeElement.closest('.location-breadcrumb')"
                      " && /\\/marine\\/?$/.test(document.activeElement.getAttribute('href')||'')",
                      max_tabs=150, quiet_after=10)
    kb.press("Enter", wait=200); pg.wait_for_load_state("load"); pg.wait_for_timeout(800)
    route_url, route_title = pg.url, pg.title()
    log(f"    arrived: {route_url} title={route_title!r} (tabs: {n1} on /forecastmaps/, {n2} on radiofax page)")
    show_aborts(s); ctx.close()
    return marine_home, marine_fm, others, (route_url, route_title, n1, n2)


# ------------------------------------------------------------------ 4 Active alerts

def alerts_mouse(b, s):
    log("[MOUSE] active-alerts: click 'ACTIVE ALERTS' in the sub menu bar")
    ctx, pg = fresh(b, s)
    pg.locator("ul#subMenuNav a[href='/alerts']").click()
    pg.wait_for_load_state("load"); pg.wait_for_timeout(500)
    h1 = pg.locator("h1").first.inner_text()
    log(f"    arrived: {pg.url} h1={h1!r}")
    show_aborts(s); ctx.close()
    return pg.url if False else h1


def alerts_kb(b, s):
    log("[KEYBOARD] active-alerts")
    ctx, pg = fresh(b, s); kb = KB(pg)
    kb.tab_until("document.activeElement.getAttribute('href')==='/alerts'")
    kb.press("Enter", wait=300)
    pg.wait_for_load_state("load"); pg.wait_for_timeout(500)
    h1 = pg.locator("h1").first.inner_text()
    log(f"    arrived: {pg.url} h1={h1!r}")
    show_aborts(s); ctx.close()
    return h1


# ------------------------------------------------------------------ 5 hazards map region

def map_mouse(b, s):
    log("[MOUSE] hazards-map-region: click the Baltimore/Washington polygon on the US warnings map")
    ctx, pg = fresh(b, s)
    pg.mouse.wheel(0, 600); pg.wait_for_timeout(500)  # scroll the map into view with the wheel
    box = pg.locator("img#us").bounding_box()
    nat = pg.evaluate("[document.querySelector('img#us').naturalWidth, document.querySelector('img#us').naturalHeight]")
    sx, sy = box["width"] / 800.0, box["height"] / 500.0
    log(f"    img#us box={box} natural={nat}")
    x, y = box["x"] + 666 * sx, box["y"] + 196 * sy
    pg.mouse.move(x, y); pg.wait_for_timeout(300)
    hit = pg.evaluate(f"(()=>{{const e=document.elementFromPoint({x},{y}); return e? e.tagName+' '+(e.getAttribute('alt')||e.id):null}})()")
    log(f"    element under pointer: {hit}")
    pg.mouse.click(x, y)
    pg.wait_for_load_state("load"); pg.wait_for_timeout(800)
    log(f"    arrived: {pg.url} title={pg.title()!r}")
    url = pg.url
    show_aborts(s); ctx.close()
    return url


def map_kb(b, s):
    log("[KEYBOARD] hazards-map-region")
    ctx, pg = fresh(b, s); kb = KB(pg, quiet_tabs=True)
    n = kb.tab_until("document.activeElement.tagName==='AREA' && document.activeElement.alt==='Baltimore/Washington, DC'",
                     max_tabs=300, quiet_after=30)
    ring = pg.evaluate("""() => { const e=document.activeElement; const cs=getComputedStyle(e);
        return {outlineStyle: cs.outlineStyle, outlineWidth: cs.outlineWidth}; }""")
    log(f"    focused area computed outline: {ring}")
    kb.press("Enter", wait=300)
    pg.wait_for_load_state("load"); pg.wait_for_timeout(800)
    log(f"    arrived: {pg.url} title={pg.title()!r}")
    url = pg.url
    show_aborts(s); ctx.close()
    return n, url


def main():
    log(f"audit started {datetime.now(timezone.utc).isoformat()}")
    res = {}
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        log(f"chromium {b.version}, headless, viewport 1280x900")
        s = Safety(log=lambda m: None if "/g/collect" in m else log("    " + m[:300]))
        fm, sugg = forecast_mouse(b, s)
        fk, fk2, sugg_k = forecast_kb(b, s)
        res["forecast"] = {"mouse_nav": fm, "kb_arrow_enter_nav": fk, "kb_enter_submit_nav": fk2,
                           "mouse_suggestions": sugg, "kb_suggestions": sugg_k}
        wm1, wm2 = widget_mouse(b, s)
        wk1, wk2, wreach, walt, woos, wnav = widget_kb(b, s)
        res["widget"] = {"mouse_after_submit_multi": wm1["multi"], "mouse_after_click_fcst": wm2["fcst"],
                         "kb_after_submit_multi": wk1["multi"], "match_elements": wk1["multiFocusable"],
                         "kb_final_fcst": wk2["fcst"], "kb_reached_match": wreach,
                         "kb_alt_inputs": {k: {"multi": v["multi"], "fcst": v["fcst"]} for k, v in walt.items()}}
        mu, mt = marine_mouse(b, s)
        mh, mf, mo, mr = marine_kb(b, s)
        res["marine"] = {"mouse_url": mu, "mouse_title": mt, "kb_home_marine_stops": mh,
                         "kb_forecastmaps_marine_stops": mf, "kb_other_pages": mo,
                         "kb_other_route_result": mr}
        res["alerts"] = {"mouse_h1": alerts_mouse(b, s), "kb_h1": alerts_kb(b, s)}
        mmu = map_mouse(b, s)
        n, mku = map_kb(b, s)
        res["map"] = {"mouse_url": mmu, "kb_tabs": n, "kb_url": mku}
        b.close()
    log("\nSUMMARY " + json.dumps(res, indent=1))
    log(f"audit finished {datetime.now(timezone.utc).isoformat()}")


if __name__ == "__main__":
    main()
