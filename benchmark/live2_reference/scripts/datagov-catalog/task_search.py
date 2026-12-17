"""Task search-datasets: search the catalogue for 'water quality' with the 'Search datasets' box."""
from playwright.sync_api import sync_playwright
from common import Run, verify_url

START = "https://catalog.data.gov/dataset"


def mouse_run(pw):
    r = Run(pw, "mouse")
    r.goto(START)
    pg = r.page
    r.p("landed on", pg.url)
    xy = r.click_center(pg.locator("#search-query"))
    r.p("clicked search box at", xy, "active", r.active())
    pg.keyboard.type("water quality", delay=60)
    xy = r.click_center(pg.locator("#main-search-form button[type=submit]"))
    pg.wait_for_timeout(2500)
    r.p("clicked Search at", xy, "url", pg.url)
    r.close()
    return r.blocked_navs


def keyboard_run(pw):
    r = Run(pw, "keyboard")
    r.goto(START)
    pg = r.page
    a = r.active()
    r.p("initial active (autofocus):", a)
    if "search-query" not in a:
        n = r.tab_until(lambda a: "search-query" in a, 40)
        r.p(f"Tab x{n} -> {r.active()}")
    pg.keyboard.type("water quality", delay=60)
    a = r.key("Enter", 2500)
    r.p("typed 'water quality', Enter -> url", pg.url)
    r.close()
    # also: reach the Search button by Tab and press it (second keyboard path)
    r2 = Run(pw, "keyboard-button")
    r2.goto(START)
    pg = r2.page
    pg.keyboard.type("water quality", delay=60)
    a = r2.key("Tab", 200)
    r2.p("Tab from box ->", a)
    a = r2.key("Enter", 2500)
    r2.p("Enter on button -> url", pg.url)
    r2.close()
    return r.blocked_navs


with sync_playwright() as pw:
    navs = mouse_run(pw)
    kb = keyboard_run(pw)
    for u in sorted(set(navs + kb)):
        verify_url(pw, u)
