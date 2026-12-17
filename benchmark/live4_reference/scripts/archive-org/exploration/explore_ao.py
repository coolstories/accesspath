import sys, time
SITE = "/Users/nirvaangoel/Desktop/Hackathons/GenHacks/benchmark/live4_reference/scripts/archive-org"
sys.path.insert(0, SITE)
from safety import new_context, active
from playwright.sync_api import sync_playwright

def fresh(b):
    ctx = new_context(b, ["archive.org"])
    pg = ctx.new_page()
    pg.goto("https://archive.org/", wait_until="domcontentloaded", timeout=60000)
    try: pg.wait_for_load_state("networkidle", timeout=15000)
    except Exception: pass
    time.sleep(2)
    return ctx, pg

with sync_playwright() as p:
    b = p.chromium.launch()
    # mouse click TEXTS
    ctx, pg = fresh(b)
    pg.get_by_title("Expand texts menu").click()
    time.sleep(1.5)
    print("after click url", pg.url)
    links = pg.evaluate("""() => {
      const out=[]; const walk=(root)=>{ root.querySelectorAll('*').forEach(e=>{ if(e.shadowRoot) walk(e.shadowRoot); if(e.tagName==='A'){const r=e.getBoundingClientRect(); if(r.width>0&&r.height>0&&r.top>40&&r.top<500) out.push((e.innerText||e.getAttribute('aria-label')||'').trim().slice(0,40)+' -> '+e.getAttribute('href')+' @'+Math.round(r.top));}})}; walk(document); return out;}""")
    print("\n".join(links[:60]))
    pg.screenshot(path="/private/tmp/claude-501/s/661368763829/ao_texts.png")
    ctx.close()
    # keyboard Enter on TEXTS
    ctx, pg = fresh(b)
    for i in range(4): pg.keyboard.press("Tab")
    print("focus", active(pg))
    pg.keyboard.press("Enter"); time.sleep(1.5)
    print("after Enter url", pg.url, active(pg))
    for i in range(6):
        pg.keyboard.press("Tab"); time.sleep(0.15); print(" tab", active(pg))
    pg.screenshot(path="/private/tmp/claude-501/s/661368763829/ao_texts_kb.png")
    ctx.close()
    b.close()
