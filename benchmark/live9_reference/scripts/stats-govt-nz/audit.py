"""stats-govt-nz keyboard vs mouse reference audit (hand-written, Playwright).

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

START = "https://www.stats.govt.nz/"
SHOT = "/private/tmp/claude-501/s/661368763829/scratchpad/stats_"

ACTIVE_JS = r"""
() => {
  const a = document.activeElement;
  if (!a) return null;
  const r = a.getBoundingClientRect();
  return {tag: a.tagName, id: a.id || '', cls: (typeof a.className==='string'?a.className:'').slice(0,60),
          text: (a.innerText || a.value || a.getAttribute('aria-label') || '').trim().replace(/\s+/g,' ').slice(0,50),
          href: a.getAttribute('href') || '', exp: a.getAttribute('aria-expanded'), al: a.getAttribute('aria-label') || '',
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


def in_view(page, sel):
    """Element rendered with size AND on screen (the closed mega menus sit at y~-9800)."""
    return page.evaluate("""(sel)=>{const e=document.querySelector(sel); if(!e) return null;
        const r=e.getBoundingClientRect(); const cs=getComputedStyle(e);
        return r.width>0&&r.height>0&&cs.visibility!=='hidden'&&cs.display!=='none'&&r.bottom>0&&r.top<innerHeight;}""", sel)


def menu_state(page, n):
    return page.evaluate("""(n)=>{const b=document.querySelector('button[aria-controls=mega-menu-'+n+']');
        const m=document.getElementById('mega-menu-'+n); const r=m.getBoundingClientRect();
        return {expanded:b.getAttribute('aria-expanded'), ariaHidden:m.getAttribute('aria-hidden'),
                top:Math.round(r.top), onscreen:r.bottom>0&&r.top<innerHeight&&r.height>0,
                tabbableLinks:[...m.querySelectorAll('a')].filter(a=>a.getAttribute('tabindex')!=='-1').length};}""", n)


def search_state(page):
    return page.evaluate("""()=>{const i=document.getElementById('MiniSearch_Form'); const r=i.getBoundingClientRect();
        const w=document.querySelector('.search-form__wrapper');
        return {inputWidth:Math.round(r.width), wrapperActive:w.classList.contains('search-form__wrapper--active'), value:i.value};}""")


def results_summary(page):
    page.wait_for_timeout(4000)
    return page.evaluate("""()=>({url:location.href, title:document.title,
        h1:(document.querySelector('h1')||{}).innerText,
        resultLinks:document.querySelectorAll('main a[href]').length,
        mentions:(document.querySelector('main')||document.body).innerText.toLowerCase().split('population').length-1,
        noResults:/no results|0 results/i.test((document.querySelector('main')||document.body).innerText)})""")


# ----------------------------------------------------------------- tasks

def t_site_search(b):
    P("\n=== TASK site-search: search the site for 'population' from the header search ===")
    ctx, page = fresh(b)
    P(f"   initial search state: {search_state(page)}")
    icon = page.locator("header button.search-form__btn--search").first
    icon.click()
    page.wait_for_timeout(800)
    P(f"   [mouse] click search icon -> {search_state(page)} active={fmt(active(page))}")
    page.keyboard.type("population", delay=60)
    page.wait_for_timeout(500)
    old = page.url
    icon.click()
    url = wait_nav(page, old)
    P(f"   [mouse] typed 'population' and clicked search icon -> URL {url}")
    P(f"   [mouse] results: {results_summary(page)}")
    page.screenshot(path=SHOT + "search_mouse.png")
    ctx.close()
    # keyboard route 1: Tab to the input, type, Enter
    ctx, page = fresh(b)
    n, a = tab_until(page, lambda a: a['id'] == 'MiniSearch_Form', label="kbd")
    if n:
        P(f"   [kbd] search state on focus: {search_state(page)}")
        page.keyboard.type("population", delay=60)
        old = page.url
        page.keyboard.press("Enter")
        url = wait_nav(page, old)
        P(f"   [kbd] typed 'population' + Enter -> URL {url}")
        P(f"   [kbd] results: {results_summary(page)}")
    ctx.close()
    # keyboard route 2: skip link 'Go to search form'
    ctx, page = fresh(b)
    n, a = tab_until(page, lambda a: a['tag'] == 'A' and 'search form' in a['text'].lower(), max_tabs=5, label="kbd-skip")
    if n:
        page.keyboard.press("Enter")
        page.wait_for_timeout(600)
        P(f"   [kbd-skip] Enter on skip link -> active={fmt(active(page))} state={search_state(page)}")
        if (active(page) or {}).get('id') != 'MiniSearch_Form':
            n2, a2 = tab_until(page, lambda a: a['id'] == 'MiniSearch_Form', max_tabs=3, label="kbd-skip")
        page.keyboard.type("population", delay=60)
        old = page.url
        # Tab past the close button to the search icon and press Enter
        n3, a3 = tab_until(page, lambda a: a['tag'] == 'BUTTON' and 'search-form__btn--search' in page.evaluate("()=>document.activeElement.className"), max_tabs=3, label="kbd-skip")
        if n3:
            page.keyboard.press("Enter")
            url = wait_nav(page, old)
            P(f"   [kbd-skip] Enter on Search icon button -> URL {url}")
    ctx.close()


def t_mega_open(b):
    P("\n=== TASK mega-menu-open: open the 'Statistics' mega menu ===")
    ctx, page = fresh(b)
    tog = page.locator("button[aria-controls='mega-menu-0']")
    P(f"   initial: {menu_state(page, 0)}")
    tog.hover()
    page.wait_for_timeout(800)
    P(f"   [mouse] hover -> {menu_state(page, 0)}")
    tog.click()
    page.wait_for_timeout(800)
    P(f"   [mouse] click -> {menu_state(page, 0)}")
    page.screenshot(path=SHOT + "mega_mouse.png")
    page.mouse.move(640, 700)
    page.wait_for_timeout(800)
    P(f"   [mouse] move pointer away -> {menu_state(page, 0)}")
    tog.click()
    page.wait_for_timeout(800)
    P(f"   [mouse] click trigger again -> {menu_state(page, 0)}")
    ctx.close()
    ctx, page = fresh(b)
    n, a = tab_until(page, lambda a: a['tag'] == 'BUTTON' and a['text'].lower() == 'statistics', label="kbd")
    if n:
        page.keyboard.press("Enter")
        page.wait_for_timeout(800)
        P(f"   [kbd] Enter -> {menu_state(page, 0)} active={fmt(active(page))}")
        page.keyboard.press("ArrowDown")
        page.wait_for_timeout(200)
        P(f"   [kbd] ArrowDown -> active={fmt(active(page))}")
        page.keyboard.press("Tab")
        page.wait_for_timeout(200)
        P(f"   [kbd] Tab -> active={fmt(active(page))}")
        page.keyboard.press("Escape")
        page.wait_for_timeout(600)
        P(f"   [kbd] Escape -> {menu_state(page, 0)} active={fmt(active(page))}")
        page.keyboard.press(" ")
        page.wait_for_timeout(600)
        P(f"   [kbd] Space -> {menu_state(page, 0)} active={fmt(active(page))}")
        page.keyboard.press("Escape")
        page.wait_for_timeout(600)
        P(f"   [kbd] Escape -> {menu_state(page, 0)} active={fmt(active(page))}")
        page.keyboard.press("ArrowRight")
        page.wait_for_timeout(300)
        P(f"   [kbd] ArrowRight on trigger -> active={fmt(active(page))}")
    ctx.close()


def t_mega_link(b):
    P("\n=== TASK mega-menu-link: follow 'Release calendar' from the Statistics mega menu ===")
    ctx, page = fresh(b)
    page.locator("button[aria-controls='mega-menu-0']").click()
    page.wait_for_timeout(800)
    link = page.locator("#mega-menu-0 a", has_text="Release calendar").first
    P(f"   [mouse] link href={link.get_attribute('href')}")
    old = page.url
    link.click()
    url = wait_nav(page, old)
    page.wait_for_timeout(1500)
    P(f"   [mouse] clicked -> URL {url} title={page.title()!r}")
    ctx.close()
    ctx, page = fresh(b)
    n, a = tab_until(page, lambda a: a['tag'] == 'BUTTON' and a['text'].lower() == 'statistics', label="kbd")
    if n:
        page.keyboard.press("Enter")
        page.wait_for_timeout(800)
        n2, a2 = tab_until(page, lambda a: a['tag'] == 'A' and a['text'] == 'Release calendar', max_tabs=30, label="kbd")
        if n2:
            old = page.url
            page.keyboard.press("Enter")
            url = wait_nav(page, old)
            page.wait_for_timeout(1500)
            P(f"   [kbd] Enter -> URL {url} title={page.title()!r}")
    ctx.close()


def _card_test(b, label, card_sel, idx=0):
    ctx, page = fresh(b)
    card = page.locator(card_sel).nth(idx)
    lab = card.get_attribute("aria-label")
    P(f"   card aria-label={lab!r} role={card.get_attribute('role')} tabindex={card.get_attribute('tabindex')}")
    card.scroll_into_view_if_needed()
    old = page.url
    card.click()
    url = wait_nav(page, old)
    page.wait_for_timeout(1500)
    P(f"   [mouse] click card -> URL {url} title={page.title()!r} pages={len(ctx.pages)}")
    ctx.close()
    ctx, page = fresh(b)
    n, a = tab_until(page, lambda a: a['tag'] == 'DIV' and a['al'] == lab, max_tabs=120, label="kbd")
    if n:
        old = page.url
        page.keyboard.press("Enter")
        url = wait_nav(page, old)
        page.wait_for_timeout(1500)
        P(f"   [kbd] Enter -> URL {url} title={page.title()!r} pages={len(ctx.pages)}")
    ctx.close()
    ctx, page = fresh(b)
    n, a = tab_until(page, lambda a: a['tag'] == 'DIV' and a['al'] == lab, max_tabs=120, label="kbd-space")
    if n:
        old = page.url
        page.keyboard.press(" ")
        url = wait_nav(page, old)
        P(f"   [kbd-space] Space -> URL {url}")
    ctx.close()


def t_news_card(b):
    P("\n=== TASK news-card: open the first story in the 'News' card grid ===")
    _card_test(b, "news", "div.thumbnail--clickable[role=button]", 0)


def t_release_card(b):
    P("\n=== TASK release-card: open the first 'Latest information releases' card ===")
    ctx, page = fresh(b)
    idx = page.evaluate("""()=>{const all=[...document.querySelectorAll('div.thumbnail--clickable[role=button]')];
        const h=[...document.querySelectorAll('h2')].find(h=>/Latest information releases/i.test(h.textContent));
        return all.findIndex(c=>h && (h.compareDocumentPosition(c) & Node.DOCUMENT_POSITION_FOLLOWING));}""")
    ctx.close()
    P(f"   index of first release card among clickable thumbnails: {idx}")
    _card_test(b, "release", "div.thumbnail--clickable[role=button]", idx)


def _link_test(b, sel):
    ctx, page = fresh(b)
    el = page.locator(sel).first
    href = el.get_attribute("href")
    P(f"   href={href}")
    old = page.url
    el.click()
    url = wait_nav(page, old)
    P(f"   [mouse] click -> URL {url} title={page.title()!r}")
    ctx.close()
    ctx, page = fresh(b)
    n, a = tab_until(page, lambda a: a['tag'] == 'A' and a['href'] == href, label="kbd")
    if n:
        old = page.url
        page.keyboard.press("Enter")
        url = wait_nav(page, old)
        P(f"   [kbd] Enter -> URL {url} title={page.title()!r}")
    ctx.close()


def t_indicator(b):
    P("\n=== TASK indicator-tile: open the 'Estimated population of NZ' key-indicator tile ===")
    _link_test(b, "a.miniIndicator[href='/indicators/population-of-nz/']")


def t_topic(b):
    P("\n=== TASK topic-button: open 'Population' from the Statistics topic buttons ===")
    _link_test(b, "a.block-links-buttons__btn[data-testid='Link - Population']")


TASKS = {
    "site-search": t_site_search,
    "mega-menu-open": t_mega_open,
    "mega-menu-link": t_mega_link,
    "news-card": t_news_card,
    "release-card": t_release_card,
    "indicator-tile": t_indicator,
    "topic-button": t_topic,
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
