"""Tasks filter-organization (Organization autocomplete -> U.S. Environmental Protection Agency) and
filter-org-type (Organization Type -> State Government checkbox). Mouse and keyboard-only runs."""
from playwright.sync_api import sync_playwright
from common import Run, verify_url

START = "https://catalog.data.gov/dataset"
SUGG_JS = """() => Array.from(document.querySelectorAll('#organization-suggestions .keyword-suggestion')).map(s => [s.innerText.replace(/\\s+/g,' ').trim(), s.className, s.getAttribute('aria-selected'), s.getAttribute('role'), s.getAttribute('tabindex')])"""


def org_mouse(pw):
    r = Run(pw, "org-mouse")
    r.goto(START)
    pg = r.page
    xy = r.click_center(pg.locator("button[aria-controls=filter-organization-autocomplete]"))
    pg.wait_for_timeout(700)
    r.p("clicked 'Organization' at", xy, "expanded:", pg.locator("button[aria-controls=filter-organization-autocomplete]").get_attribute("aria-expanded"))
    xy = r.click_center(pg.locator("#organization-input"))
    pg.keyboard.type("Environmental Protection", delay=80)
    pg.wait_for_timeout(2000)
    r.p("clicked input at", xy, "typed; suggestions:", pg.evaluate(SUGG_JS))
    xy = r.click_center(pg.locator("#organization-suggestions .keyword-suggestion").first)
    pg.wait_for_timeout(2500)
    r.p("clicked suggestion at", xy, "url", pg.url)
    r.close()
    return r.blocked_navs


def org_keyboard(pw):
    r = Run(pw, "org-keyboard")
    r.goto(START)
    pg = r.page
    r.p("initial active:", r.active())
    n = r.tab_until(lambda a: '"Organization A specific' in a or ('Organization' in a and 'button' in a and 'Type' not in a and 'href' not in a), 400, wait=40)
    r.p(f"Tab x{n} -> {r.active()}")
    r.p("last 6 stops before it:", [a for _, a in r.log[-7:-1]])
    a = r.key("Enter", 700)
    r.p("Enter -> expanded:", pg.locator("button[aria-controls=filter-organization-autocomplete]").get_attribute("aria-expanded"))
    r.log.clear()
    n = r.tab_until(lambda a: "organization-input" in a, 10)
    r.p(f"Tab x{n} -> {r.active()}")
    pg.keyboard.type("Environmental Protection", delay=80)
    pg.wait_for_timeout(2000)
    r.p("typed; suggestions:", pg.evaluate(SUGG_JS))
    a = r.key("ArrowDown", 500)
    r.p("ArrowDown -> active", a, "suggestions:", pg.evaluate(SUGG_JS), "aria-activedescendant:", pg.locator("#organization-input").get_attribute("aria-activedescendant"))
    a = r.key("Enter", 2500)
    r.p("Enter -> active", a, "url", pg.url)
    r.close()
    return r.blocked_navs


def org_keyboard_enter_only(pw):
    """Variant: Enter straight after typing (no arrow)."""
    r = Run(pw, "org-keyboard-enter")
    r.goto(START)
    pg = r.page
    r.tab_until(lambda a: '"Organization A specific' in a, 400, wait=40)
    r.key("Enter", 700)
    r.tab_until(lambda a: "organization-input" in a, 10)
    pg.keyboard.type("Environmental Protection", delay=80)
    pg.wait_for_timeout(2000)
    a = r.key("Enter", 2500)
    r.p("typed, Enter (no arrow) -> active", a, "url", pg.url)
    r.close()
    return r.blocked_navs


def type_mouse(pw):
    r = Run(pw, "orgtype-mouse")
    r.goto(START)
    pg = r.page
    xy = r.click_center(pg.locator("button[aria-controls=filter-organization]"))
    pg.wait_for_timeout(700)
    r.p("clicked 'Organization Type' at", xy)
    xy = r.click_center(pg.locator("label[for=filter-state]"))
    pg.wait_for_timeout(2500)
    r.p("clicked 'State Government' label at", xy, "url", pg.url)
    r.close()
    return r.blocked_navs


def type_keyboard(pw):
    r = Run(pw, "orgtype-keyboard")
    r.goto(START)
    pg = r.page
    n = r.tab_until(lambda a: '"Organization Type' in a, 400, wait=40)
    r.p(f"Tab x{n} -> {r.active()}")
    r.key("Enter", 700)
    r.p("Enter -> expanded:", pg.locator("button[aria-controls=filter-organization]").get_attribute("aria-expanded"))
    r.log.clear()
    n = r.tab_until(lambda a: "filter-state" in a, 10)
    r.p(f"Tab x{n} -> {r.active()}; path {[a for _, a in r.log]}")
    a = r.key("Space", 2500)
    r.p("Space -> url", pg.url, "active", a)
    r.close()
    return r.blocked_navs


with sync_playwright() as pw:
    navs = []
    navs += org_mouse(pw)
    navs += org_keyboard(pw)
    navs += org_keyboard_enter_only(pw)
    navs += type_mouse(pw)
    navs += type_keyboard(pw)
    for u in sorted(set(navs)):
        verify_url(pw, u)
