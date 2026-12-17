"""Task open-maps-menu: open the 'Maps & charts' menu panel in the main navigation and follow 'UK weather map'."""
from playwright.sync_api import sync_playwright
from common import Run

START = "https://www.metoffice.gov.uk/"
PANEL_JS = "() => Array.from(document.querySelectorAll('[id^=menu-panel]')).filter(p=>getComputedStyle(p).display!=='none' && p.getBoundingClientRect().height>0).map(p=>p.id + ' ' + p.innerText.trim().replace(/\\s+/g,' ').slice(0,80))"


def mouse_run(pw):
    r = Run(pw, "mouse")
    r.goto(START)
    pg = r.page
    r.click_center(pg.locator("#ccc-reject-settings"))
    pg.wait_for_timeout(800)
    tab = pg.locator(".lower-menu-items a.menu-tab", has_text="Maps & charts")
    box = tab.bounding_box()
    pg.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    pg.wait_for_timeout(1000)
    r.p("hover only -> open panels:", pg.evaluate(PANEL_JS))
    xy = r.click_center(tab)
    pg.wait_for_timeout(1200)
    r.p("click Maps & charts at", xy, "-> open panels:", pg.evaluate(PANEL_JS), "url", pg.url, "aria-expanded", tab.get_attribute("aria-expanded"))
    link = pg.locator("[id^=menu-panel] a", has_text="UK weather map").first
    xy = r.click_center(link)
    pg.wait_for_timeout(1500)
    r.p("click UK weather map at", xy, "url", pg.url)
    r.close()


def keyboard_run(pw):
    r = Run(pw, "keyboard")
    r.goto(START)
    pg = r.page
    n = r.tab_until(lambda a: "ccc-reject-settings" in a, 60)
    r.key("Enter", 1000)
    r.p(f"banner: Tab x{n} -> Reject All, Enter")
    r.log.clear()
    n = r.tab_until(lambda a: '"Maps & charts"' in a, 40)
    r.p(f"Tab x{n} -> {r.active()}; panels open on focus:", pg.evaluate(PANEL_JS))
    a = r.key("Enter", 1500)
    r.p("Enter ->", a, "url", pg.url, "panels:", pg.evaluate(PANEL_JS), "navs", r.blocked_navs)
    if r.blocked_navs:
        r.p("Enter followed the link instead of opening the panel; trying Space and ArrowDown on a fresh load")
        r.close()
        return False
    r.log.clear()
    n = r.tab_until(lambda a: "UK weather map" in a, 40)
    r.p(f"Tab x{n} -> {r.active()}; path:", [a for _, a in r.log])
    a = r.key("Enter", 1500)
    r.p("Enter ->", a, "url", pg.url)
    r.close()
    return True


def keyboard_escape_check(pw):
    """Does Escape close the open panel, and where does focus go?"""
    r = Run(pw, "keyboard-escape")
    r.goto(START)
    pg = r.page
    r.tab_until(lambda a: "ccc-reject-settings" in a, 60)
    r.key("Enter", 1000)
    r.tab_until(lambda a: '"Maps & charts"' in a, 40)
    r.key("Enter", 1200)
    a = r.key("Escape", 800)
    r.p("Escape after opening panel -> active", a, "panels:", pg.evaluate(PANEL_JS))
    r.close()


with sync_playwright() as pw:
    mouse_run(pw)
    keyboard_run(pw)
    keyboard_escape_check(pw)
