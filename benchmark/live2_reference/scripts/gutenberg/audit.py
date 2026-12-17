"""Reference audit of https://www.gutenberg.org/ : mouse and keyboard-only runs per task.

Each run uses a fresh browser context (common.Session): POST/PUT/PATCH/DELETE and WebSockets aborted,
top-level navigations to another host aborted and recorded. Every run starts at the home page.
No cookie or donation banner appeared (the PayPal "Donate" image button posts to paypal.com and was
never activated).
Usage: python audit.py [task ...]
"""
import sys
import time
from playwright.sync_api import sync_playwright
from common import Session, make_logger, focus, fstr, tab_until, center

HOME = "https://www.gutenberg.org/"
log = make_logger("audit.log" if len(sys.argv) < 2 else f"audit_{'_'.join(sys.argv[1:])}.log")

STATE_JS = """() => ({url: location.href, title: document.title, h1: (document.querySelector('h1')||{}).innerText,
  status: [...document.querySelectorAll('.statusline')].slice(0,1).map(e => e.innerText.trim().replace(/\\s+/g,' ')).join(''),
  first: [...document.querySelectorAll('li.booklink .title')].slice(0,2).map(e => e.innerText.trim()).join(' / ')})"""


def state(p):
    time.sleep(1.0)
    return p.evaluate(STATE_JS)


def click_nav(p, loc, what):
    x, y = center(p, loc)
    p.mouse.move(x, y)
    with p.expect_navigation(timeout=45000):
        p.mouse.click(x, y)
    log(f"  clicked {what} ({x:.0f},{y:.0f}) -> {state(p)}")


def key_nav(p, key, what):
    with p.expect_navigation(timeout=45000):
        p.keyboard.press(key)
    log(f"  {key} on {what} -> {state(p)}")


def mouse_search(s, query):
    p = s.page
    box = p.locator("input[name=query]").first
    x, y = center(p, box); p.mouse.click(x, y); p.keyboard.type(query)
    log(f"  clicked search field, typed {query!r}")
    click_nav(p, p.locator("button.search-button").first, "'Go!'")


def keyboard_search(s, query):
    p = s.page
    n = tab_until(p, lambda f: f.get('name') == 'Search books', log, max_tabs=10)
    p.keyboard.type(query)
    log(f"  search field after {n} Tabs; typed {query!r}")
    key_nav(p, "Enter", "search field")
    return n


# ---------------------------------------------------------------- tasks
def search_mouse():
    with sync_playwright() as pw:
        s = Session(pw, log); s.goto(HOME)
        mouse_search(s, "Pride and Prejudice")
        log(f"  nav_aborted={s.nav_aborted} aborted={s.aborted}"); s.close()


def search_keyboard():
    with sync_playwright() as pw:
        s = Session(pw, log); s.goto(HOME)
        keyboard_search(s, "Pride and Prejudice")
        log(f"  nav_aborted={s.nav_aborted} aborted={s.aborted}"); s.close()


def book_mouse():
    with sync_playwright() as pw:
        s = Session(pw, log); s.goto(HOME); p = s.page
        mouse_search(s, "Pride and Prejudice")
        click_nav(p, p.locator("li.booklink a.link").first, "first result 'Pride and Prejudice / Jane Austen'")
        log(f"  nav_aborted={s.nav_aborted}"); s.close()


def book_keyboard():
    with sync_playwright() as pw:
        s = Session(pw, log); s.goto(HOME); p = s.page
        keyboard_search(s, "Pride and Prejudice")
        n = tab_until(p, lambda f: (f.get('href') or '').startswith('/ebooks/1342'), log, max_tabs=40)
        log(f"  first result reached after {n} Tabs on the results page")
        key_nav(p, "Enter", "first result")
        log(f"  nav_aborted={s.nav_aborted}"); s.close()


def next_mouse():
    with sync_playwright() as pw:
        s = Session(pw, log); s.goto(HOME); p = s.page
        mouse_search(s, "Charles Dickens")
        click_nav(p, p.locator(".statusline a", has_text="Next").first, "'Next'")
        log(f"  nav_aborted={s.nav_aborted}"); s.close()


def next_keyboard():
    with sync_playwright() as pw:
        s = Session(pw, log); s.goto(HOME); p = s.page
        keyboard_search(s, "Charles Dickens")
        n = tab_until(p, lambda f: f.get('name') == 'Next', log, max_tabs=40)
        log(f"  'Next' reached after {n} Tabs on the results page")
        key_nav(p, "Enter", "'Next'")
        log(f"  nav_aborted={s.nav_aborted}"); s.close()


SORT_JS = """() => { const m = document.querySelector('.sort-dropdown-menu'); const b = document.querySelector('.sort-dropdown-toggle');
  return 'menu ' + (m && getComputedStyle(m).display !== 'none' ? 'shown' : 'hidden') + ', button aria-expanded=' + (b ? b.getAttribute('aria-expanded') : null); }"""


def sort_mouse():
    with sync_playwright() as pw:
        s = Session(pw, log); s.goto(HOME); p = s.page
        mouse_search(s, "Charles Dickens")
        b = p.locator(".sort-dropdown-toggle").first
        x, y = center(p, b); p.mouse.move(x, y); time.sleep(0.4)
        log(f"  hovered sort button '{b.inner_text().strip()}' -> {p.evaluate(SORT_JS)}")
        p.mouse.click(x, y); time.sleep(0.4)
        log(f"  clicked it -> {p.evaluate(SORT_JS)}")
        click_nav(p, p.locator(".sort-dropdown-menu a", has_text="Title").first, "'Title'")
        log(f"  sort button now '{p.locator('.sort-dropdown-toggle').first.inner_text().strip()}'")
        log(f"  nav_aborted={s.nav_aborted}"); s.close()


def sort_keyboard():
    with sync_playwright() as pw:
        s = Session(pw, log); s.goto(HOME); p = s.page
        keyboard_search(s, "Charles Dickens")
        n = tab_until(p, lambda f: 'Popularity' in (f.get('name') or ''), log, max_tabs=40)
        log(f"  sort button reached after {n} Tabs -> {p.evaluate(SORT_JS)}")
        p.keyboard.press("Enter"); time.sleep(0.4)
        log(f"  Enter -> {p.evaluate(SORT_JS)}; focus {fstr(focus(p))}")
        p.keyboard.press("ArrowDown"); time.sleep(0.3)
        log(f"  ArrowDown -> focus {fstr(focus(p))}; {p.evaluate(SORT_JS)}")
        m = tab_until(p, lambda f: f.get('name') == 'Title', log, max_tabs=5)
        log(f"  'Title' reached after {m} more Tabs -> {p.evaluate(SORT_JS)}")
        key_nav(p, "Enter", "'Title'")
        log(f"  sort button now '{p.locator('.sort-dropdown-toggle').first.inner_text().strip()}'")
        log(f"  nav_aborted={s.nav_aborted}"); s.close()


ABOUT_JS = """() => { const c = document.querySelector('.dropdown-content'); const r = c.getBoundingClientRect();
  const t = document.getElementById('about-toggle');
  return 'About menu ' + (r.right > 0 && r.left >= 0 ? 'on screen' : 'off screen (left=' + Math.round(r.left) + ')') + ', about-toggle checked=' + (t ? t.checked : null); }"""


def about_mouse():
    with sync_playwright() as pw:
        s = Session(pw, log); s.goto(HOME); p = s.page
        lab = p.locator("label.dropdown-button").first
        x, y = center(p, lab); p.mouse.move(x, y); time.sleep(0.4)
        log(f"  hovered 'About' -> {p.evaluate(ABOUT_JS)}")
        p.mouse.click(x, y); time.sleep(0.5)
        log(f"  clicked 'About' ({x:.0f},{y:.0f}) -> {p.evaluate(ABOUT_JS)}")
        click_nav(p, p.locator(".dropdown-content a", has_text="Help Pages").first, "'Help Pages'")
        log(f"  nav_aborted={s.nav_aborted}"); s.close()


def about_keyboard():
    with sync_playwright() as pw:
        s = Session(pw, log); s.goto(HOME); p = s.page
        n = tab_until(p, lambda f: f.get('tag') == 'DIV' and (f.get('name') or '').startswith('About'), log, max_tabs=15)
        log(f"  'About' (div.dropdown tabindex=0) reached after {n} Tabs -> {p.evaluate(ABOUT_JS)}")
        p.keyboard.press("Enter"); time.sleep(0.4)
        log(f"  Enter -> {p.evaluate(ABOUT_JS)}; focus {fstr(focus(p))}")
        p.keyboard.press("Space"); time.sleep(0.4)
        log(f"  Space -> {p.evaluate(ABOUT_JS)}; focus {fstr(focus(p))}; scrollY={p.evaluate('scrollY')}")
        p.keyboard.press("ArrowDown"); time.sleep(0.3)
        log(f"  ArrowDown -> focus {fstr(focus(p))}; {p.evaluate(ABOUT_JS)}")
        m = tab_until(p, lambda f: f.get('name') == 'Help Pages', log, max_tabs=10)
        log(f"  'Help Pages' reached after {m} more Tabs -> {p.evaluate(ABOUT_JS)}")
        key_nav(p, "Enter", "'Help Pages'")
        log(f"  nav_aborted={s.nav_aborted}"); s.close()


TOP_JS = """() => ({url: location.href, h1: (document.querySelector('h1')||{}).innerText,
   h2: (document.querySelector('h2')||{}).innerText, first: [...document.querySelectorAll('ol li a')].slice(0,2).map(a=>a.innerText.trim()).join(' / '),
   n: (document.querySelector('ol')||{children:[]}).children.length})"""


def top_mouse():
    with sync_playwright() as pw:
        s = Session(pw, log); s.goto(HOME); p = s.page
        x, y = center(p, p.locator(".main-links a", has_text="Frequently Downloaded").first)
        with p.expect_navigation(timeout=45000):
            p.mouse.click(x, y)
        time.sleep(1)
        log(f"  clicked 'Frequently Downloaded' ({x:.0f},{y:.0f}) -> {p.evaluate(TOP_JS)}")
        log(f"  nav_aborted={s.nav_aborted}"); s.close()


def top_keyboard():
    with sync_playwright() as pw:
        s = Session(pw, log); s.goto(HOME); p = s.page
        n = tab_until(p, lambda f: f.get('name') == 'Frequently Downloaded', log, max_tabs=25)
        log(f"  'Frequently Downloaded' reached after {n} Tabs")
        with p.expect_navigation(timeout=45000):
            p.keyboard.press("Enter")
        time.sleep(1)
        log(f"  Enter -> {p.evaluate(TOP_JS)}")
        log(f"  nav_aborted={s.nav_aborted}"); s.close()


TASKS = {
    "search": [search_mouse, search_keyboard],
    "book": [book_mouse, book_keyboard],
    "next": [next_mouse, next_keyboard],
    "sort": [sort_mouse, sort_keyboard],
    "about": [about_mouse, about_keyboard],
    "top": [top_mouse, top_keyboard],
}

if __name__ == "__main__":
    names = sys.argv[1:] or list(TASKS)
    for name in names:
        for fn in TASKS[name]:
            log(f"=== {name}: {fn.__name__} ===")
            try:
                fn()
            except Exception as e:
                log(f"  ERROR {type(e).__name__}: {str(e)[:300]}")
            time.sleep(2)
