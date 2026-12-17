"""who-int keyboard vs mouse reference audit (hand-written, Playwright).

Usage: python audit.py [task_id ...]   (no args = all tasks)
Mouse attempts use page.mouse / locator.click / hover only.
Keyboard attempts use page.keyboard only (no element.focus(), no script clicks).
"""
import os
import sys
import time
import json
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
import safety

START = "https://www.who.int/"
SHOT = "/private/tmp/claude-501/s/661368763829/scratchpad/who_"

ACTIVE_JS = r"""
() => {
  const a = document.activeElement;
  if (!a) return null;
  const r = a.getBoundingClientRect();
  return {tag: a.tagName, id: a.id || '', cls: (typeof a.className==='string'?a.className:'').slice(0,60),
          text: (a.innerText || a.value || a.getAttribute('aria-label') || '').trim().replace(/\s+/g,' ').slice(0,50),
          href: a.getAttribute('href') || '', exp: a.getAttribute('aria-expanded'),
          vis: r.width>0 && r.height>0, y: Math.round(r.y)};
}
"""


def P(*a):
    print(*a, flush=True)


def active(page):
    return page.evaluate(ACTIVE_JS)


def fmt(a):
    if not a:
        return "None"
    s = f"<{a['tag']}"
    if a['id']:
        s += f" #{a['id'][:30]}"
    if a['cls']:
        s += f" .{a['cls'][:40]}"
    s += ">"
    if a['text']:
        s += f" '{a['text']}'"
    if a['href']:
        s += f" href={a['href'][:60]}"
    if a['exp'] is not None:
        s += f" aria-expanded={a['exp']}"
    if not a['vis']:
        s += " (NOT VISIBLE)"
    return s


def tab_until(page, pred, max_tabs=80, key="Tab", label=""):
    """Press Tab until pred(active) is true. Returns (n, active) or (None, last)."""
    seen = []
    for i in range(1, max_tabs + 1):
        page.keyboard.press(key)
        page.wait_for_timeout(120)
        a = active(page)
        seen.append(fmt(a))
        if a and pred(a):
            P(f"   [{label}] {key} x{i} -> {fmt(a)}")
            return i, a
    P(f"   [{label}] {key} x{max_tabs}: target never focused. Sequence:")
    for j, s in enumerate(seen):
        P(f"      {j+1}: {s}")
    return None, (a if seen else None)


def fresh(browser, url=START):
    ctx = safety.new_context(browser)
    page = ctx.new_page()
    safety.goto(page, url)
    page.wait_for_timeout(3500)
    return ctx, page


def wait_nav(page, old_url, timeout=15000):
    t0 = time.time()
    while time.time() - t0 < timeout / 1000:
        if page.url != old_url:
            try:
                page.wait_for_load_state("domcontentloaded", timeout=15000)
            except Exception:
                pass
            return page.url
        page.wait_for_timeout(200)
    return page.url


def is_visible(page, sel):
    return page.evaluate("""(sel)=>{const e=document.querySelector(sel); if(!e) return null;
        const r=e.getBoundingClientRect(); const cs=getComputedStyle(e);
        return r.width>0&&r.height>0&&cs.visibility!=='hidden'&&cs.display!=='none';}""", sel)


# ----------------------------------------------------------------- tasks

def t_site_search(b):
    P("\n=== TASK site-search: search the site for 'malaria' from the header search box ===")
    inp = "header input.site-search__input:visible"
    # mouse
    ctx, page = fresh(b)
    box = page.locator(inp).first
    P("   visible header search inputs:", page.locator(inp).count())
    box.click()
    page.keyboard.type("malaria", delay=60)
    page.wait_for_timeout(1500)
    sugg = page.locator("ul.ui-autocomplete:visible li").count()
    P(f"   [mouse] typed 'malaria' after click; visible autocomplete suggestions: {sugg}")
    btn = page.locator("header button.site-search__submit:visible").first
    old = page.url
    btn.click()
    url = wait_nav(page, old)
    page.wait_for_timeout(3000)
    P(f"   [mouse] clicked search submit -> URL {url}")
    P(f"   [mouse] results page title: {page.title()!r}; result items with 'alaria' text:",
      page.locator("text=/malaria/i").count())
    ctx.close()
    # keyboard, route 1: Tab to input, type, Enter
    ctx, page = fresh(b)
    n, a = tab_until(page, lambda a: a['tag'] == 'INPUT' and 'site-search__input' in a['cls'] and a['vis'], label="kbd")
    if n:
        page.keyboard.type("malaria", delay=60)
        page.wait_for_timeout(1200)
        old = page.url
        page.keyboard.press("Enter")
        url = wait_nav(page, old)
        page.wait_for_timeout(2500)
        P(f"   [kbd] typed 'malaria' + Enter -> URL {url}")
    ctx.close()
    # keyboard, route 2: Tab to input, type, Tab to submit button, Enter
    ctx, page = fresh(b)
    n, a = tab_until(page, lambda a: a['tag'] == 'INPUT' and 'site-search__input' in a['cls'] and a['vis'], label="kbd2")
    if n:
        page.keyboard.type("malaria", delay=60)
        page.wait_for_timeout(1200)
        n2, a2 = tab_until(page, lambda a: a['tag'] == 'BUTTON' and 'site-search__submit' in a['cls'], max_tabs=4, label="kbd2")
        if n2:
            old = page.url
            page.keyboard.press("Enter")
            url = wait_nav(page, old)
            page.wait_for_timeout(2500)
            P(f"   [kbd2] Enter on submit button -> URL {url}")
    ctx.close()


def t_search_suggestion(b):
    P("\n=== TASK search-suggestion: pick an autocomplete suggestion from the header search ===")
    inp = "header input.site-search__input:visible"
    ctx, page = fresh(b)
    page.locator(inp).first.click()
    page.keyboard.type("malar", delay=120)
    page.wait_for_timeout(2500)
    items = page.locator("ul.ui-autocomplete:visible li")
    cnt = items.count()
    P(f"   [mouse] suggestions visible after typing 'malar': {cnt}")
    if cnt:
        P("   [mouse] suggestions:", [items.nth(i).inner_text()[:40] for i in range(min(cnt, 6))])
        txt = items.first.inner_text()
        old = page.url
        items.first.click()
        url = wait_nav(page, old)
        P(f"   [mouse] clicked suggestion {txt!r} -> URL {url}")
    page.screenshot(path=SHOT + "sugg_mouse.png")
    ctx.close()
    ctx, page = fresh(b)
    n, a = tab_until(page, lambda a: a['tag'] == 'INPUT' and 'site-search__input' in a['cls'] and a['vis'], label="kbd")
    if n:
        page.keyboard.type("malar", delay=120)
        page.wait_for_timeout(2500)
        cnt = page.locator("ul.ui-autocomplete:visible li").count()
        P(f"   [kbd] suggestions visible: {cnt}")
        page.keyboard.press("ArrowDown")
        page.wait_for_timeout(400)
        val = page.evaluate("()=>document.activeElement.value")
        act = page.locator("ul.ui-autocomplete:visible .ui-state-active, ul.ui-autocomplete:visible [aria-selected=true]").count()
        P(f"   [kbd] ArrowDown -> input value now {val!r}; highlighted items: {act}; active={fmt(active(page))}")
        old = page.url
        page.keyboard.press("Enter")
        url = wait_nav(page, old)
        P(f"   [kbd] Enter -> URL {url}")
    ctx.close()


def _open_mega(page, mode):
    tog = page.locator("button.main-navigation-red__toggle:visible", has_text="Health topics").first
    panel_id = tog.get_attribute("aria-controls")
    return tog, panel_id


def t_mega_menu_open(b):
    P("\n=== TASK mega-menu-open: open the 'Health topics' mega menu in the main navigation ===")
    ctx, page = fresh(b)
    tog, pid = _open_mega(page, "mouse")
    P(f"   panel id: {pid}")
    tog.hover()
    page.wait_for_timeout(800)
    P(f"   [mouse] hover only -> aria-expanded={tog.get_attribute('aria-expanded')} panel visible={is_visible(page, '#'+pid)}")
    tog.click()
    page.wait_for_timeout(1000)
    P(f"   [mouse] click -> aria-expanded={tog.get_attribute('aria-expanded')} panel visible={is_visible(page, '#'+pid)}")
    page.screenshot(path=SHOT + "mega_mouse.png")
    tog.click()
    page.wait_for_timeout(800)
    P(f"   [mouse] click again -> aria-expanded={tog.get_attribute('aria-expanded')} panel visible={is_visible(page, '#'+pid)}")
    ctx.close()
    ctx, page = fresh(b)
    tog, pid = _open_mega(page, "kbd")
    n, a = tab_until(page, lambda a: a['tag'] == 'BUTTON' and a['text'] == 'Health topics' and a['vis'], label="kbd")
    if n:
        page.keyboard.press("Enter")
        page.wait_for_timeout(1000)
        P(f"   [kbd] Enter -> aria-expanded={tog.get_attribute('aria-expanded')} panel visible={is_visible(page, '#'+pid)} active={fmt(active(page))}")
        page.keyboard.press("Tab")
        page.wait_for_timeout(200)
        a = active(page)
        inside = page.evaluate("(pid)=>!!document.getElementById(pid).contains(document.activeElement)", pid)
        P(f"   [kbd] next Tab -> {fmt(a)} inside panel={inside}")
        page.keyboard.press("Escape")
        page.wait_for_timeout(600)
        P(f"   [kbd] Escape -> aria-expanded={tog.get_attribute('aria-expanded')} panel visible={is_visible(page, '#'+pid)} active={fmt(active(page))}")
        page.keyboard.press("Space")
        page.wait_for_timeout(800)
        P(f"   [kbd] Space on toggle -> aria-expanded={tog.get_attribute('aria-expanded')} panel visible={is_visible(page, '#'+pid)}")
        page.keyboard.press("Space")
        page.wait_for_timeout(800)
        P(f"   [kbd] Space again -> aria-expanded={tog.get_attribute('aria-expanded')} panel visible={is_visible(page, '#'+pid)}")
    ctx.close()


def t_mega_menu_link(b):
    P("\n=== TASK mega-menu-link: follow 'Fact sheets' from the Health topics mega menu ===")
    ctx, page = fresh(b)
    tog, pid = _open_mega(page, "mouse")
    tog.click()
    page.wait_for_timeout(1000)
    link = page.locator(f"#{pid} a:visible", has_text="Fact sheets").first
    P(f"   [mouse] link href={link.get_attribute('href')}")
    old = page.url
    link.click()
    url = wait_nav(page, old)
    P(f"   [mouse] clicked 'Fact sheets' -> URL {url} title={page.title()!r}")
    ctx.close()
    ctx, page = fresh(b)
    tog, pid = _open_mega(page, "kbd")
    n, a = tab_until(page, lambda a: a['tag'] == 'BUTTON' and a['text'] == 'Health topics' and a['vis'], label="kbd")
    if n:
        page.keyboard.press("Enter")
        page.wait_for_timeout(1000)
        n2, a2 = tab_until(page, lambda a: a['tag'] == 'A' and a['text'] == 'Fact sheets' and a['vis'], max_tabs=40, label="kbd")
        if n2:
            old = page.url
            page.keyboard.press("Enter")
            url = wait_nav(page, old)
            P(f"   [kbd] Enter on 'Fact sheets' -> URL {url} title={page.title()!r}")
    ctx.close()


def t_regions(b):
    P("\n=== TASK regions-selector: open the Regions selector and go to the Europe regional site (in scope) ===")
    ctx, page = fresh(b)
    tog = page.locator("button.region-block__toggle:visible").first
    pid = tog.get_attribute("aria-controls")
    tog.click()
    page.wait_for_timeout(1000)
    P(f"   [mouse] click Regions -> aria-expanded={tog.get_attribute('aria-expanded')} panel #{pid} visible={is_visible(page, '#'+pid)}")
    link = page.locator(f"#{pid} a:visible", has_text="Europe").first
    P(f"   [mouse] Europe href={link.get_attribute('href')}")
    old = page.url
    link.click()
    url = wait_nav(page, old)
    P(f"   [mouse] clicked Europe -> URL {url}")
    ctx.close()
    ctx, page = fresh(b)
    tog = page.locator("button.region-block__toggle:visible").first
    pid = tog.get_attribute("aria-controls")
    n, a = tab_until(page, lambda a: a['tag'] == 'BUTTON' and 'region-block__toggle' in a['cls'] and a['vis'], label="kbd")
    if n:
        page.keyboard.press("Enter")
        page.wait_for_timeout(1000)
        P(f"   [kbd] Enter -> aria-expanded={tog.get_attribute('aria-expanded')} panel visible={is_visible(page, '#'+pid)} active={fmt(active(page))}")
        n2, a2 = tab_until(page, lambda a: a['tag'] == 'A' and a['text'] == 'Europe' and a['vis'], max_tabs=15, label="kbd")
        if n2:
            old = page.url
            page.keyboard.press("Enter")
            url = wait_nav(page, old)
            P(f"   [kbd] Enter on Europe -> URL {url}")
    ctx.close()
    # Escape closes?
    ctx, page = fresh(b)
    tog = page.locator("button.region-block__toggle:visible").first
    n, a = tab_until(page, lambda a: a['tag'] == 'BUTTON' and 'region-block__toggle' in a['cls'] and a['vis'], label="kbd-esc")
    if n:
        page.keyboard.press("Enter")
        page.wait_for_timeout(800)
        page.keyboard.press("Escape")
        page.wait_for_timeout(600)
        P(f"   [kbd-esc] Enter then Escape -> aria-expanded={tog.get_attribute('aria-expanded')} active={fmt(active(page))}")
    ctx.close()


def t_language(b):
    P("\n=== TASK language-selector: switch the site language to French ===")
    ctx, page = fresh(b)
    tog = page.locator("button.language-selector-red__toggle:visible").first
    pid = tog.get_attribute("aria-controls")
    tog.click()
    page.wait_for_timeout(1000)
    P(f"   [mouse] click English -> aria-expanded={tog.get_attribute('aria-expanded')} panel visible={is_visible(page, '#'+pid)}")
    fr = page.locator(f"#{pid} button:visible", has_text="Français").first
    old = page.url
    fr.click()
    url = wait_nav(page, old)
    page.wait_for_timeout(2000)
    P(f"   [mouse] clicked Français -> URL {url} html lang={page.evaluate('()=>document.documentElement.lang')}")
    ctx.close()
    ctx, page = fresh(b)
    tog = page.locator("button.language-selector-red__toggle:visible").first
    pid = tog.get_attribute("aria-controls")
    n, a = tab_until(page, lambda a: a['tag'] == 'BUTTON' and 'language-selector-red__toggle' in a['cls'] and a['vis'], label="kbd")
    if n:
        page.keyboard.press("Enter")
        page.wait_for_timeout(1000)
        P(f"   [kbd] Enter -> aria-expanded={tog.get_attribute('aria-expanded')} panel visible={is_visible(page, '#'+pid)} active={fmt(active(page))}")
        n2, a2 = tab_until(page, lambda a: a['tag'] == 'BUTTON' and a['text'] == 'Français' and a['vis'], max_tabs=12, label="kbd")
        if n2:
            old = page.url
            page.keyboard.press("Enter")
            url = wait_nav(page, old)
            page.wait_for_timeout(2000)
            P(f"   [kbd] Enter on Français -> URL {url} html lang={page.evaluate('()=>document.documentElement.lang')}")
    ctx.close()


def t_credits(b):
    P("\n=== TASK image-credits: expand the hero image 'Credits' panel ===")
    sel = "button.sf-image-credit__label"
    ctx, page = fresh(b)
    btn = page.locator(sel).first
    cid = btn.get_attribute("aria-controls")
    P(f"   before: aria-expanded={btn.get_attribute('aria-expanded')} content visible={is_visible(page, '#'+cid)}")
    btn.click()
    page.wait_for_timeout(800)
    P(f"   [mouse] click -> aria-expanded={btn.get_attribute('aria-expanded')} content visible={is_visible(page, '#'+cid)} text={page.locator('#'+cid).inner_text()[:60]!r}")
    btn.click()
    page.wait_for_timeout(800)
    P(f"   [mouse] click again -> aria-expanded={btn.get_attribute('aria-expanded')} content visible={is_visible(page, '#'+cid)}")
    ctx.close()
    ctx, page = fresh(b)
    btn = page.locator(sel).first
    n, a = tab_until(page, lambda a: a['tag'] == 'BUTTON' and 'sf-image-credit__label' in a['cls'], label="kbd")
    if n:
        page.keyboard.press("Enter")
        page.wait_for_timeout(800)
        P(f"   [kbd] Enter -> aria-expanded={btn.get_attribute('aria-expanded')} content visible={is_visible(page, '#'+cid)}")
        page.keyboard.press("Enter")
        page.wait_for_timeout(800)
        P(f"   [kbd] Enter again -> aria-expanded={btn.get_attribute('aria-expanded')} content visible={is_visible(page, '#'+cid)}")
        page.keyboard.press("Space")
        page.wait_for_timeout(800)
        P(f"   [kbd] Space -> aria-expanded={btn.get_attribute('aria-expanded')} content visible={is_visible(page, '#'+cid)}")
    ctx.close()


def t_news_card(b):
    P("\n=== TASK latest-news-card: open the first 'Latest news' article card ===")
    ctx, page = fresh(b)
    card = page.locator("a.link-container[href*='/news/item/']").first
    href = card.get_attribute("href")
    P(f"   first news card href={href}")
    card.scroll_into_view_if_needed()
    old = page.url
    card.click()
    url = wait_nav(page, old)
    P(f"   [mouse] click card -> URL {url} title={page.title()!r}")
    ctx.close()
    ctx, page = fresh(b)
    n, a = tab_until(page, lambda a: a['tag'] == 'A' and '/news/item/' in a['href'], label="kbd")
    if n:
        old = page.url
        page.keyboard.press("Enter")
        url = wait_nav(page, old)
        P(f"   [kbd] Enter -> URL {url} title={page.title()!r}")
    ctx.close()


def t_emergency_card(b):
    P("\n=== TASK emergencies-card: open the first 'Latest on emergencies' card ===")
    ctx, page = fresh(b)
    art = page.locator("article.card--linked").first
    href = art.locator("a.card__stretched-link").get_attribute("href")
    P(f"   first emergencies card href={href}")
    art.scroll_into_view_if_needed()
    box = art.bounding_box()
    old = page.url
    page.mouse.click(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
    url = wait_nav(page, old)
    P(f"   [mouse] click centre of card -> URL {url}")
    ctx.close()
    ctx, page = fresh(b)
    target = href.replace("https://www.who.int", "")
    n, a = tab_until(page, lambda a: a['tag'] == 'A' and target in a['href'], max_tabs=120, label="kbd")
    if n:
        old = page.url
        page.keyboard.press("Enter")
        url = wait_nav(page, old)
        P(f"   [kbd] Enter -> URL {url}")
    ctx.close()


TASKS = {
    "site-search": t_site_search,
    "search-suggestion": t_search_suggestion,
    "mega-menu-open": t_mega_menu_open,
    "mega-menu-link": t_mega_menu_link,
    "regions-selector": t_regions,
    "language-selector": t_language,
    "image-credits": t_credits,
    "latest-news-card": t_news_card,
    "emergencies-card": t_emergency_card,
}

if __name__ == "__main__":
    sel = sys.argv[1:] or list(TASKS)
    P("run started", datetime.now(timezone.utc).isoformat())
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        P("chromium", b.version, "viewport", safety.VIEWPORT)
        for t in sel:
            try:
                TASKS[t](b)
            except Exception as e:
                P(f"   !!! task {t} raised {type(e).__name__}: {str(e)[:300]}")
        b.close()
    P("\n=== safety log summary ===")
    for l in safety.LOG:
        if "third-party" not in l:
            P(l)
    P("third-party POSTs aborted:", sum(1 for l in safety.LOG if "third-party" in l))
    P("429s:", safety.RATE_LIMITED)
    P("run finished", datetime.now(timezone.utc).isoformat())
