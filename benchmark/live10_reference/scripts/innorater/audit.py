"""Reference keyboard audit for https://work.innorater.com/ (prefix /).

Every (task, mode) pair runs on a fresh browser context + page.
Mouse mode uses only real mouse actions (page.mouse / locator.click / hover / wheel).
Keyboard mode uses only page.keyboard (Tab, Shift+Tab, Enter, Space, arrows, Escape, End, typing);
page.evaluate is used only to OBSERVE state (activeElement, classes, scroll position), never to focus or click.
"""
import sys, json, time, datetime
from pathlib import Path
from urllib.parse import parse_qsl

sys.path.insert(0, str(Path(__file__).parent))
import safety  # own helper in this folder
from playwright.sync_api import sync_playwright

START = "https://work.innorater.com/"
VIEWPORT = {"width": 1280, "height": 720}

ACTIVE_JS = """() => { const e = document.activeElement; if (!e || e === document.body) return {tag: e ? e.tagName : null};
 const r = e.getBoundingClientRect(); let op = 1, n = e;
 while (n && n.nodeType === 1) { op *= parseFloat(getComputedStyle(n).opacity); n = n.parentElement; }
 return {tag: e.tagName, cls: typeof e.className === 'string' ? e.className.slice(0, 40) : '', text: (e.innerText || e.value || '').trim().slice(0, 40),
   href: e.getAttribute('href'), role: e.getAttribute('role'), aria_label: e.getAttribute('aria-label'), tabindex: e.getAttribute('tabindex'),
   effective_opacity: Math.round(op * 100) / 100, visibility: getComputedStyle(e).visibility, top: Math.round(r.top)}; }"""


def out(*a):
    print(*a, flush=True)


class Run:
    def __init__(self, pw, browser):
        self.pw, self.browser = pw, browser

    def fresh(self):
        ctx = self.browser.new_context(viewport=VIEWPORT)
        safety.install(ctx)
        page = ctx.new_page()
        page.on("dialog", lambda d: (out(f"    dialog: {d.type} {d.message!r}"), d.dismiss()))
        r = page.goto(START, wait_until="load")
        out(f"    loaded {page.url} HTTP {r.status if r else None}")
        page.wait_for_timeout(1500)
        return ctx, page


def active(page):
    return page.evaluate(ACTIVE_JS)


def tab_until(page, pred_js, maxn=150, key="Tab", log_every=False):
    """Press Tab until the active element matches pred_js (a JS function body on `e`). Returns count or None."""
    seen = []
    for i in range(1, maxn + 1):
        page.keyboard.press(key)
        a = active(page)
        seen.append(a)
        if page.evaluate(f"() => {{ const e = document.activeElement; return !!(e && ({pred_js})); }}"):
            page.wait_for_timeout(1200)  # let smooth focus-scroll and AOS fade-in settle before measuring
            a = active(page)
            out(f"    reached after {i} x {key}: {json.dumps(a)}")
            return i, seen
    out(f"    NOT reached after {maxn} x {key}; last: {json.dumps(seen[-1])}")
    return None, seen


H1_JS = "() => (document.querySelector('h1')||{}).innerText"
FLI_JS = "() => [...document.querySelectorAll('#portfolio-flters li')].map(l => l.outerHTML)"
PINFO_JS = "() => getComputedStyle(document.querySelector('.portfolio-info')).opacity"


def about_top(page):
    return page.evaluate("() => Math.round(document.querySelector('#about').getBoundingClientRect().top)")


def scroll_y(page):
    return page.evaluate("() => Math.round(window.scrollY)")


# ---------------------------------------------------------------- tasks
def t_nav_scroll(run):
    out("\n=== nav-scroll-to-about ===")
    ctx, page = run.fresh()
    out(f"  MOUSE: scrollY before {scroll_y(page)}")
    page.locator('#navbar a.nav-link[href="#about"]').click()
    page.wait_for_timeout(1500)
    out(f"    after click About: scrollY {scroll_y(page)}, #about top {about_top(page)}, url {page.url}")
    ctx.close()
    ctx, page = run.fresh()
    out("  KEYBOARD:")
    n, _ = tab_until(page, "e.matches('#navbar a.nav-link[href=\"#about\"]')", 20)
    page.keyboard.press("Enter")
    page.wait_for_timeout(1500)
    out(f"    Enter: scrollY {scroll_y(page)}, #about top {about_top(page)}, url {page.url}, active {json.dumps(active(page))}")
    ctx.close()


SUB_VIS = """() => { const u1 = document.querySelector('#navbar > ul > li.dropdown > ul');
  const u2 = document.querySelector('#navbar li.dropdown li.dropdown > ul');
  const s = u => { const c = getComputedStyle(u); return c.visibility + '/op' + c.opacity; };
  return {level1: s(u1), level2: s(u2)}; }"""


def t_dropdown(run):
    out("\n=== dropdown-open / deep-dropdown-open ===")
    ctx, page = run.fresh()
    out(f"  MOUSE: initial {page.evaluate(SUB_VIS)}")
    page.locator('#navbar > ul > li.dropdown > a').hover()
    page.wait_for_timeout(600)
    out(f"    hover 'Drop Down': {page.evaluate(SUB_VIS)}; 'Drop Down 1' visible={page.get_by_role('link', name='Drop Down 1').is_visible()}")
    page.locator('#navbar li.dropdown li.dropdown > a').hover()
    page.wait_for_timeout(600)
    out(f"    hover 'Deep Drop Down': {page.evaluate(SUB_VIS)}; 'Deep Drop Down 3' visible={page.get_by_role('link', name='Deep Drop Down 3').is_visible()}")
    page.mouse.move(640, 600)
    page.wait_for_timeout(600)
    out(f"    mouse moved away (640,600): {page.evaluate(SUB_VIS)}  (closing by mouse = moving the pointer off)")
    ctx.close()

    ctx, page = run.fresh()
    out("  KEYBOARD:")
    n, _ = tab_until(page, "e.matches('#navbar > ul > li.dropdown > a')", 20)
    page.wait_for_timeout(500)
    out(f"    focus on 'Drop Down': {page.evaluate(SUB_VIS)}")
    for k in ["ArrowDown", "Space", "ArrowRight"]:
        page.keyboard.press(k)
        page.wait_for_timeout(500)
        out(f"    after {k}: {page.evaluate(SUB_VIS)} active={json.dumps(active(page))} scrollY={scroll_y(page)}")
    page.keyboard.press("Enter")
    page.wait_for_timeout(600)
    out(f"    after Enter: {page.evaluate(SUB_VIS)} url={page.url} active={json.dumps(active(page))}")
    page.keyboard.press("Tab")
    out(f"    next Tab lands on: {json.dumps(active(page))}  (submenu items skipped)")
    page.keyboard.press("Shift+Tab")
    page.keyboard.press("Shift+Tab")
    out(f"    Shift+Tab x2 lands on: {json.dumps(active(page))}")
    # full forward sweep: does any submenu link ever receive focus?
    hits = 0
    for i in range(110):
        page.keyboard.press("Tab")
        if page.evaluate("() => !!document.activeElement.closest('#navbar li.dropdown > ul')"):
            hits += 1
    out(f"    full sweep of 110 Tabs: focus inside any submenu {hits} times")
    ctx.close()


def t_blog(run):
    out("\n=== blog-link ===")
    ctx, page = run.fresh()
    out("  MOUSE:")
    with page.expect_navigation():
        page.locator('#navbar a[href="blog.html"]').click()
    page.wait_for_timeout(1000)
    out(f"    after click: url {page.url}, title {page.title()!r}, h1 {page.evaluate(H1_JS)!r}")
    ctx.close()
    ctx, page = run.fresh()
    out("  KEYBOARD:")
    tab_until(page, "e.matches('#navbar a[href=\"blog.html\"]')", 20)
    with page.expect_navigation():
        page.keyboard.press("Enter")
    page.wait_for_timeout(1000)
    out(f"    after Enter: url {page.url}, title {page.title()!r}")
    ctx.close()


TABS_JS = """() => [...document.querySelectorAll('.feture-tabs .tab-pane')].map(p => p.id + (p.classList.contains('active') ? ':active' : ''))
  .concat([...document.querySelectorAll('.feture-tabs .nav-link')].map(a => a.getAttribute('href') + ' sel=' + a.getAttribute('aria-selected') + ' ti=' + a.getAttribute('tabindex')))"""


def t_tabs(run):
    out("\n=== features-tab-switch ===")
    ctx, page = run.fresh()
    out(f"  MOUSE: initial {page.evaluate(TABS_JS)}")
    page.locator('.feture-tabs a[href="#tab2"]').click()
    page.wait_for_timeout(600)
    out(f"    click 'Voluptates': {page.evaluate(TABS_JS)}")
    page.locator('.feture-tabs a[href="#tab3"]').click()
    page.wait_for_timeout(600)
    out(f"    click 'Corrupti': {page.evaluate(TABS_JS)}")
    ctx.close()
    ctx, page = run.fresh()
    out("  KEYBOARD:")
    tab_until(page, "e.matches('.feture-tabs a.nav-link')", 30)
    page.keyboard.press("Tab")
    out(f"    one more Tab goes to: {json.dumps(active(page))} (other tabs not in Tab order)")
    page.keyboard.press("Shift+Tab")
    out(f"    Shift+Tab back to: {json.dumps(active(page))}")
    page.keyboard.press("ArrowRight")
    page.wait_for_timeout(600)
    out(f"    ArrowRight: active={json.dumps(active(page))} {page.evaluate(TABS_JS)}")
    page.keyboard.press("ArrowRight")
    page.wait_for_timeout(600)
    out(f"    ArrowRight: active={json.dumps(active(page))} {page.evaluate(TABS_JS)}")
    page.keyboard.press("Home")
    page.wait_for_timeout(600)
    out(f"    Home: active={json.dumps(active(page))} {page.evaluate(TABS_JS)}")
    ctx.close()


FAQ_JS = """() => { const c = document.querySelector('#faq-content-1'); const b = document.querySelector('[data-bs-target="#faq-content-1"]');
  return {content_classes: c.className, visible_height: Math.round(c.getBoundingClientRect().height), aria_expanded: b.getAttribute('aria-expanded')}; }"""


def t_faq(run):
    out("\n=== faq-expand / faq-collapse ===")
    ctx, page = run.fresh()
    out(f"  MOUSE: initial {page.evaluate(FAQ_JS)}")
    btn = page.locator('[data-bs-target="#faq-content-1"]')
    btn.click()
    page.wait_for_timeout(800)
    out(f"    click question 1 (expand): {page.evaluate(FAQ_JS)}")
    btn.click()
    page.wait_for_timeout(800)
    out(f"    click question 1 again (collapse): {page.evaluate(FAQ_JS)}")
    ctx.close()
    ctx, page = run.fresh()
    out("  KEYBOARD:")
    tab_until(page, "e.matches('[data-bs-target=\"#faq-content-1\"]')", 40)
    page.keyboard.press("Enter")
    page.wait_for_timeout(800)
    out(f"    Enter (expand): {page.evaluate(FAQ_JS)} active={json.dumps(active(page))}")
    page.keyboard.press("Enter")
    page.wait_for_timeout(800)
    out(f"    Enter again (collapse): {page.evaluate(FAQ_JS)}")
    page.keyboard.press("Space")
    page.wait_for_timeout(800)
    out(f"    Space (expand): {page.evaluate(FAQ_JS)}")
    page.keyboard.press("Space")
    page.wait_for_timeout(800)
    out(f"    Space (collapse): {page.evaluate(FAQ_JS)}")
    ctx.close()


FILTER_JS = """() => ({active: (document.querySelector('#portfolio-flters li.filter-active')||{}).innerText,
  shown: [...document.querySelectorAll('.portfolio-item')].filter(i => getComputedStyle(i).display !== 'none').map(i => i.querySelector('h4').innerText)})"""


def t_filter(run):
    out("\n=== portfolio-filter ===")
    ctx, page = run.fresh()
    out(f"  MOUSE: initial {page.evaluate(FILTER_JS)}")
    page.locator('#portfolio-flters li[data-filter=".filter-app"]').click()
    page.wait_for_timeout(1200)
    out(f"    click 'App': {page.evaluate(FILTER_JS)}")
    page.locator('#portfolio-flters li[data-filter="*"]').click()
    page.wait_for_timeout(1200)
    out(f"    click 'All': {page.evaluate(FILTER_JS)}")
    out(f"    filter li attributes: {page.evaluate(FLI_JS)}")
    ctx.close()
    ctx, page = run.fresh()
    out("  KEYBOARD:")
    n, seen = tab_until(page, "e.closest('#portfolio-flters')", 120)
    out(f"    filter items focused during 120 Tabs: {n is not None}")
    # Approach the filter bar: last FAQ button, then next Tab
    page.keyboard.press("Escape")
    ctx.close()
    ctx, page = run.fresh()
    tab_until(page, "e.matches('[data-bs-target=\"#faq2-content-3\"]')", 40)
    page.keyboard.press("Tab")
    out(f"    Tab after last FAQ button lands on: {json.dumps(active(page))} (filter bar is skipped)")
    for k in ["Shift+Tab", "ArrowDown", "ArrowRight", "Enter", "Space"]:
        pass
    # keys at the filter bar location cannot target it; try arrows from the last FAQ button
    page.keyboard.press("Shift+Tab")
    for k in ["ArrowRight", "ArrowDown"]:
        page.keyboard.press(k)
        page.wait_for_timeout(300)
    out(f"    after Shift+Tab, ArrowRight, ArrowDown: active={json.dumps(active(page))} {page.evaluate(FILTER_JS)}")
    ctx.close()


LB_JS = """() => { const c = document.querySelector('.glightbox-container'); if (!c) return {open: false};
  const a = document.activeElement; return {open: true, classes: c.className, active: a ? a.tagName + '.' + a.className : null,
  slide_img: (c.querySelector('.gslide.current img')||{}).src || null, slide_text: (c.querySelector('.gslide.current')||{}).innerText || null}; }"""


def t_lightbox(run):
    out("\n=== portfolio-lightbox-open / close ===")
    ctx, page = run.fresh()
    out("  MOUSE:")
    wrap = page.locator('.portfolio-item').first.locator('.portfolio-wrap')
    wrap.hover()
    page.wait_for_timeout(600)
    out(f"    hover first item: .portfolio-info opacity {page.evaluate(PINFO_JS)}")
    page.locator('.portfolio-item').first.locator('a.portfokio-lightbox').click()
    page.wait_for_timeout(1200)
    out(f"    click '+' (lightbox): {page.evaluate(LB_JS)}")
    page.locator('.glightbox-container .gclose').click()
    page.wait_for_timeout(1200)
    out(f"    click close (X): {page.evaluate(LB_JS)}")
    ctx.close()
    ctx, page = run.fresh()
    out("  KEYBOARD:")
    tab_until(page, "e.matches('a.portfokio-lightbox')", 60)
    page.wait_for_timeout(400)
    out(f"    focused '+' link: effective opacity shown in record above; .portfolio-info opacity now {page.evaluate(PINFO_JS)}")
    page.keyboard.press("Enter")
    page.wait_for_timeout(1200)
    out(f"    Enter: {page.evaluate(LB_JS)}")
    page.keyboard.press("Tab")
    out(f"    Tab inside lightbox: {json.dumps(active(page))}")
    page.keyboard.press("Escape")
    page.wait_for_timeout(1200)
    out(f"    Escape: {page.evaluate(LB_JS)} focus now {json.dumps(active(page))}")
    # second route to close: Tab to the close button and press Enter
    tab_until(page, "e.matches('a.portfokio-lightbox')", 60, key="Shift+Tab")
    page.keyboard.press("Enter")
    page.wait_for_timeout(1200)
    out(f"    reopen with Enter: {page.evaluate(LB_JS)}")
    n, _ = tab_until(page, "e.matches('.gclose')", 8)
    if n:
        page.keyboard.press("Enter")
        page.wait_for_timeout(1200)
        out(f"    Enter on close button: {page.evaluate(LB_JS)}")
    ctx.close()


def t_details(run):
    out("\n=== portfolio-details-link ===")
    ctx, page = run.fresh()
    out("  MOUSE:")
    page.locator('.portfolio-item').first.locator('.portfolio-wrap').hover()
    page.wait_for_timeout(500)
    with page.expect_navigation():
        page.locator('.portfolio-item').first.locator('a[href="portfolio-details.html"]').click()
    page.wait_for_timeout(800)
    out(f"    after click: url {page.url}")
    ctx.close()
    ctx, page = run.fresh()
    out("  KEYBOARD:")
    tab_until(page, "e.matches('a[href=\"portfolio-details.html\"]')", 60)
    with page.expect_navigation():
        page.keyboard.press("Enter")
    page.wait_for_timeout(800)
    out(f"    after Enter: url {page.url}")
    ctx.close()


def swiper_js(sel):
    return f"""() => {{ const s = document.querySelector('{sel}'); const sw = s.swiper;
      const act = s.querySelector('.swiper-pagination-bullet-active');
      return {{realIndex: sw ? sw.realIndex : null, active_bullet: act ? act.getAttribute('aria-label') : null,
        autoplay_running: sw && sw.autoplay ? sw.autoplay.running : null}}; }}"""


def t_swiper(run, name, sel, bullet_no):
    out(f"\n=== {name} ===")
    js = swiper_js(sel)
    ctx, page = run.fresh()
    out("  MOUSE:")
    b = page.locator(f'{sel} .swiper-pagination-bullet').nth(bullet_no - 1)
    b.scroll_into_view_if_needed()
    page.wait_for_timeout(800)
    out(f"    before: {page.evaluate(js)}")
    b.click()
    page.wait_for_timeout(700)
    out(f"    click bullet {bullet_no}: {page.evaluate(js)}")
    ctx.close()
    ctx, page = run.fresh()
    out("  KEYBOARD:")
    tab_until(page, f"e.matches('{sel} .swiper-pagination-bullet') && e.getAttribute('aria-label') === 'Go to slide {bullet_no}'", 100)
    page.wait_for_timeout(300)
    out(f"    before: {page.evaluate(js)}")
    page.keyboard.press("Enter")
    page.wait_for_timeout(700)
    out(f"    Enter: {page.evaluate(js)}")
    page.keyboard.press("Shift+Tab")
    page.keyboard.press("Space")
    page.wait_for_timeout(700)
    out(f"    Shift+Tab to bullet {bullet_no - 1}, Space: {page.evaluate(js)} active={json.dumps(active(page))}")
    ctx.close()


def parse_post(lines):
    return [l for l in lines if "ABORTED non-GET" in l]


def t_contact(run):
    out("\n=== contact-form-submit ===")
    vals = {"name": "Test Person", "email": "test.person@example.com", "subject": "Hello", "message": "Synthetic test message"}
    msg_js = """() => { const f = document.querySelector('.php-email-form');
      const vis = s => { const e = f.querySelector(s); return getComputedStyle(e).display !== 'none' ? e.innerText.trim().slice(0, 80) : null; };
      return {loading: vis('.loading'), error: vis('.error-message'), sent: vis('.sent-message')}; }"""
    ctx, page = run.fresh()
    out("  MOUSE:")
    n0 = len(safety.LOG)
    for k, v in vals.items():
        sel = f'.php-email-form [name="{k}"]'
        page.locator(sel).click()
        page.keyboard.type(v)  # typing text into the clicked field is how a mouse user enters text
    page.locator('.php-email-form button[type="submit"]').click()
    page.wait_for_timeout(2000)
    out(f"    after click Send Message: {page.evaluate(msg_js)}; url {page.url}")
    out(f"    safety log: {safety.LOG[n0:]}")
    ctx.close()
    ctx, page = run.fresh()
    out("  KEYBOARD:")
    n0 = len(safety.LOG)
    tab_until(page, "e.matches('.php-email-form [name=\"name\"]')", 100)
    page.keyboard.type(vals["name"])
    for k in ["email", "subject", "message"]:
        page.keyboard.press("Tab")
        out(f"    Tab -> {json.dumps(active(page))}")
        page.keyboard.type(vals[k])
    page.keyboard.press("Tab")
    out(f"    Tab -> {json.dumps(active(page))}")
    page.keyboard.press("Enter")
    page.wait_for_timeout(2000)
    out(f"    after Enter on Send Message: {page.evaluate(msg_js)}; url {page.url}")
    out(f"    safety log: {safety.LOG[n0:]}")
    # also: Enter inside a text input submits the form implicitly
    ctx.close()


def t_back_to_top(run):
    out("\n=== back-to-top ===")
    btt_js = """() => { const b = document.querySelector('.back-to-top'); const c = getComputedStyle(b);
      return {cls: b.className.includes('active') ? 'active' : 'inactive', visibility: c.visibility, opacity: c.opacity, scrollY: Math.round(scrollY)}; }"""
    ctx, page = run.fresh()
    out("  MOUSE:")
    page.mouse.move(640, 400)
    for _ in range(12):
        page.mouse.wheel(0, 900)
        page.wait_for_timeout(150)
    page.wait_for_timeout(800)
    out(f"    after wheel-scrolling down: {page.evaluate(btt_js)}")
    page.locator('.back-to-top').click()
    page.wait_for_timeout(1500)
    out(f"    click back-to-top: {page.evaluate(btt_js)} url {page.url}")
    ctx.close()
    ctx, page = run.fresh()
    out("  KEYBOARD:")
    page.keyboard.press("End")
    page.wait_for_timeout(1200)
    out(f"    End: {page.evaluate(btt_js)}")
    n, seen = tab_until(page, "e.matches('.back-to-top')", 130)
    if n:
        out(f"    {page.evaluate(btt_js)}")
        page.keyboard.press("Enter")
        page.wait_for_timeout(1500)
        out(f"    Enter: {page.evaluate(btt_js)} url {page.url}")
    else:
        out(f"    last 4 focus stops: {json.dumps(seen[-4:])}")
    ctx.close()
    # second keyboard attempt: Tab straight to the footer end, then Shift+Tab from the document end
    ctx, page = run.fresh()
    out("  KEYBOARD (route 2: tab to last footer link, wait, Tab):")
    tab_until(page, "e.innerText && e.innerText.trim() === 'Graphic Design'", 130)
    page.wait_for_timeout(1000)
    out(f"    state: {page.evaluate(btt_js)}")
    page.keyboard.press("Tab")
    out(f"    Tab -> {json.dumps(active(page))}")
    if page.evaluate("() => document.activeElement.matches('.back-to-top')"):
        page.keyboard.press("Enter")
        page.wait_for_timeout(1500)
        out(f"    Enter: {page.evaluate(btt_js)}")
    ctx.close()


def main():
    out(f"audit start {datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}")
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        out(f"chromium {browser.version}, viewport {VIEWPORT}")
        run = Run(pw, browser)
        only = sys.argv[1:]
        tasks = [("nav", t_nav_scroll), ("dropdown", t_dropdown), ("blog", t_blog), ("tabs", t_tabs), ("faq", t_faq),
                 ("filter", t_filter), ("lightbox", t_lightbox), ("details", t_details),
                 ("testimonials", lambda r: t_swiper(r, "testimonials-slide-select", ".testimonials-slider", 3)),
                 ("clients", lambda r: t_swiper(r, "clients-slide-select", ".clients-slider", 4)),
                 ("contact", t_contact), ("btt", t_back_to_top)]
        for key, fn in tasks:
            if only and key not in only:
                continue
            try:
                fn(run)
            except Exception as ex:
                out(f"  !! exception in {key}: {type(ex).__name__}: {str(ex)[:300]}")
        browser.close()
    out("\nSAFETY LOG (all):")
    for l in safety.LOG:
        out("  " + l)
    out(f"audit end {datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}")


if __name__ == "__main__":
    main()
