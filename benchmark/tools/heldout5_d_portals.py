#!/usr/bin/env python3
"""heldout5, author d: three held-out portals for the exploration benchmark.

    h5-botanic   Larchmere Botanic Garden   (a botanic garden)
    h5-courier   Parcelwing                 (a parcel courier; a dynamic application)
    h5-removals  Kestrel & Lane Removals    (a house removals company)

Run:  python benchmark/tools/heldout5_d_portals.py
Writes benchmark/sites/<portal>/<page>.html.  Labels live in benchmark/heldout5_d_truth.yaml and are
proven by backend/tests/test_heldout5_d_oracle.py.

Every page is documented below with HOW it is built and WHY it gets its label.  These comments are
the only place the labels are explained; the served HTML carries no hints (no class names such as
"blocked", no comments).

Label vocabulary
  PASSABLE  the whole task can be completed with Tab / Shift+Tab / typing / arrows / Space / Enter / Escape.
  BLOCKED   a mouse user can complete it, a keyboard-only user cannot.
  NEGATIVE CONTROL  a passable page whose widget looks custom but is built the way the WAI-ARIA
                    Authoring Practices describe.
  KEYBOARD-UNREACHABLE  a page that a mouse user reaches from the start page and a keyboard user
                    cannot (no focusable link leads to it on any page of the portal).
"""

from __future__ import annotations

import html
from pathlib import Path

SITES = Path(__file__).resolve().parents[1] / "sites"

# ---------------------------------------------------------------------------------------------- chrome

LEAF = ('<svg width="26" height="26" viewBox="0 0 26 26" aria-hidden="true"><path d="M4 22C4 10 12 4 23 3c0 11-6 '
        '19-18 19z" fill="#9cc58a"/><path d="M5 21 17 9" stroke="#2f4a2a" stroke-width="1.6"/></svg>')
WING = ('<svg width="30" height="22" viewBox="0 0 30 22" aria-hidden="true"><path d="M2 18 L14 4 L28 2 L20 10 L26 11 '
        'L12 20 Z" fill="#fca311"/></svg>')
VAN = ('<svg width="34" height="22" viewBox="0 0 34 22" aria-hidden="true"><rect x="1" y="4" width="20" height="12" '
       'fill="#e0a458"/><path d="M21 8h7l4 5v3H21z" fill="#f3d9b1"/><circle cx="8" cy="18" r="3" fill="#222"/>'
       '<circle cx="26" cy="18" r="3" fill="#222"/></svg>')

PORTALS: dict[str, dict] = {
    "h5-botanic": {
        "brand": "Larchmere Botanic Garden",
        "logo": LEAF,
        "nav": [("home", "Home"), ("visit", "Visit"), ("learn", "Learn"), ("membership", "Membership"),
                ("support", "Support us"), ("plant-enquiry", "Ask a botanist")],
        "footer": [("tickets", "Buy tickets"), ("visit", "Opening times"), ("support", "Ways to give")],
        "nav_extra": "",
        "theme": """
body{background:#f3f1ea;font-family:Georgia,"Times New Roman",serif}
.site-header{background:#2f4a2a;flex-wrap:wrap}
.site-header .brand{display:flex;align-items:center;gap:8px;font-size:19px}
.site-header nav a{color:#eef3e6}
h1,h2,h3{color:#24381f}
main{border-radius:6px;border-color:#cfd6c2}
button,.btn{background:#3d6b34;border-color:#3d6b34;border-radius:18px}
button.secondary{background:#fff;color:#3d6b34}
:focus-visible{outline-color:#b5502a}
.site-footer a{color:#2f4a2a}
.tiles{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:10px 0 18px}
.tile{display:block;border:1px solid #cfd6c2;padding:14px;text-decoration:none;color:inherit;background:#f8faf4;border-radius:6px}
.tile b{display:block;color:#2f4a2a;font-size:17px}.tile span{color:#555}
.link-list li{margin:6px 0}
""",
    },
    "h5-courier": {
        "brand": "Parcelwing",
        "logo": WING,
        "nav": [("home", "Home"), ("send", "Send a parcel"), ("track", "Track"), ("collection", "Book a collection"),
                ("dropoff", "Drop-off points"), ("returns", "Returns"), ("help", "Help"), ("account", "My account")],
        "footer": [("help", "Help centre"), ("track", "Where is my parcel?"), ("dropoff", "Find a drop-off point")],
        # Mega-menu that opens on CSS :hover only.  The trigger is a <span> (not focusable) and the panel is
        # display:none unless hovered, so its links are never Tab stops: /business is keyboard-unreachable
        # (no other page links to it).
        "nav_extra": ('<div class="biz-menu"><span class="biz-trigger">For business &#9662;</span>'
                      '<div class="biz-panel"><a href="/sites/h5-courier/business">Business accounts</a>'
                      '<a href="/sites/h5-courier/business#rates">Volume rates</a></div></div>'),
        "theme": """
body{background:#eef2f7;font-family:"Segoe UI",system-ui,sans-serif}
.site-header{background:#14213d;flex-wrap:wrap}
.site-header .brand{display:flex;align-items:center;gap:6px;color:#fca311;font-size:20px;letter-spacing:.5px}
.site-header nav{display:flex;align-items:center;flex-wrap:wrap}
.site-header nav a{color:#e6ecf5}
main{max-width:880px;border-radius:10px;border:none;box-shadow:0 1px 4px rgba(0,0,0,.12)}
button,.btn{background:#fca311;border-color:#e08e00;color:#14213d;font-weight:600;border-radius:6px}
button.secondary{background:#fff;color:#14213d;border-color:#14213d}
:focus-visible{outline-color:#1f6feb}
.biz-menu{position:relative;display:inline-block;margin-left:6px}
.biz-trigger{color:#e6ecf5;cursor:default;padding:4px 0}
.biz-panel{display:none;position:absolute;top:100%;left:0;background:#fff;padding:10px 14px;z-index:40;min-width:200px;box-shadow:0 4px 14px rgba(0,0,0,.2);border-radius:6px}
.biz-menu:hover .biz-panel{display:block}
.site-header nav .biz-panel a{color:#14213d;display:block;padding:4px 0}
.site-footer a{color:#14213d}
.hub{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
.hub a{display:block;padding:16px;border-radius:8px;background:#f6f8fb;border:1px solid #d5dce6;color:#14213d;text-decoration:none;font-weight:600}
""",
    },
    "h5-removals": {
        "brand": "Kestrel & Lane Removals",
        "logo": VAN,
        "nav": [("home", "Home"), ("quote", "Get a quote"), ("services", "Services"), ("packing", "Packing shop"),
                ("after-move", "After your move")],
        "footer": [("review", "Leave a review"), ("services", "All services"), ("quote", "Free quote")],
        "nav_extra": "",
        "theme": """
body{background:#fbf7f2;font-family:"Trebuchet MS",system-ui,sans-serif}
.site-header{background:#0f5257;border-bottom:4px solid #e0a458}
.site-header .brand{display:flex;align-items:center;gap:8px}
.site-header nav a{color:#f1ece4}
main{border-color:#e6dccf;border-top:4px solid #0f5257}
button,.btn{background:#0f5257;border-color:#0f5257;border-radius:2px}
button.secondary{background:#fff;color:#0f5257}
:focus-visible{outline-color:#d9480f}
.site-footer a{color:#0f5257}
.svc{display:grid;grid-template-columns:1fr 1fr;gap:10px;padding:0;list-style:none}
.svc li{border:1px solid #e6dccf;padding:12px;background:#fffdf9}
""",
    },
}

TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%TITLE% | %BRAND%</title>
<link rel="stylesheet" href="/sites/_shared/bench.css">
<style>%THEME%
%STYLE%</style>
<script src="/sites/_shared/bench.js"></script>
</head>
<body>
<header class="site-header"><span class="brand">%LOGO%%BRAND%</span><nav aria-label="Main">%NAV%</nav></header>
<main>
%MAIN%
</main>
<footer class="site-footer"><p>%FOOTER%</p><p>&copy; 2027 %BRAND%. A fictional organisation on a synthetic test site.</p></footer>
<script>
%SCRIPT%
</script>
</body>
</html>
"""


def write(portal: str, slug: str, title: str, main: str, script: str = "", style: str = "") -> None:
    cfg = PORTALS[portal]
    base = f"/sites/{portal}/"
    cur = ' aria-current="page"'
    nav = "".join(
        f'<a href="{base}{h}"{cur if h == slug else ""}>{html.escape(t)}</a>' for h, t in cfg["nav"]
    ) + cfg["nav_extra"]
    footer = " ".join(f'<a href="{base}{h}">{html.escape(t)}</a>' for h, t in cfg["footer"])
    out = (TEMPLATE.replace("%TITLE%", html.escape(title)).replace("%BRAND%", html.escape(cfg["brand"]))
           .replace("%THEME%", cfg["theme"]).replace("%STYLE%", style).replace("%LOGO%", cfg["logo"])
           .replace("%NAV%", nav).replace("%FOOTER%", footer).replace("%MAIN%", main.strip())
           .replace("%SCRIPT%", script.strip()))
    d = SITES / portal
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{slug}.html").write_text(out, encoding="utf-8")


# =============================================================================================
# h5-botanic : Larchmere Botanic Garden
#
# Navigation (depth from home):
#   home(0) -> visit(1) -> tickets(2), garden-tours(2), [div card] glasshouse-trail (mouse only)
#           -> learn(1) -> courses(2) -> course-booking(3), workshop-waitlist(3)
#           -> membership(1)
#           -> support(1) -> dedicate-bench(2), volunteer(2), venue-hire(2) -> venue-callback(3)
#           -> plant-enquiry(1)
#   The footer of every page also links "Buy tickets" -> tickets (second route; depth 1 by that route).
#   levels: 3 (course-booking, workshop-waitlist and venue-callback are three links below home).
# =============================================================================================

B = "h5-botanic"


def botanic() -> None:
    write(B, "home", "Home", """
<h1>Forty acres of plants from six continents</h1>
<p class="lede">Glasshouses, an arboretum and a working seed bank, open Tuesday to Sunday.</p>
<div class="tiles">
  <a class="tile" href="/sites/h5-botanic/visit"><b>Plan your visit</b><span>Tickets, guided tours and getting here</span></a>
  <a class="tile" href="/sites/h5-botanic/learn"><b>Courses and workshops</b><span>Drawing, pruning, propagation</span></a>
  <a class="tile" href="/sites/h5-botanic/membership"><b>Become a member</b><span>Free entry all year round</span></a>
  <a class="tile" href="/sites/h5-botanic/support"><b>Support the garden</b><span>Dedicate a bench, volunteer, hire a venue</span></a>
</div>
<h2>This season</h2>
<p>The magnolia walk is at its best in late spring, and the tropical house is warm whatever the weather.
Our botanists answer plant questions every week: <a href="/sites/h5-botanic/plant-enquiry">ask them yours</a>.</p>
""")

    # visit: section page.  The "Glasshouse trail map" card is a <div> with a click handler that sets
    # location.href; it has no tabindex, no role and no inner link, so glasshouse-trail has no keyboard
    # route (KEYBOARD-UNREACHABLE).  No other page links to glasshouse-trail.
    write(B, "visit", "Plan your visit", """
<h1>Plan your visit</h1>
<p class="lede">Open 10:00 to 18:00, Tuesday to Sunday. Last entry one hour before closing.</p>
<ul class="link-list">
  <li><a href="/sites/h5-botanic/tickets">Book day tickets</a>: save 10% when you book ahead.</li>
  <li><a href="/sites/h5-botanic/garden-tours">Guided garden tours</a>: ninety minutes with one of our curators.</li>
</ul>
<h2>Explore</h2>
<div class="promo-card" data-href="/sites/h5-botanic/glasshouse-trail">
  <svg width="64" height="48" viewBox="0 0 64 48" aria-hidden="true"><path d="M4 44 32 6l28 38z" fill="#cfe5c4" stroke="#2f4a2a"/></svg>
  <div><h3>Glasshouse trail map</h3><p>Follow the twelve-stop trail through the tropical and arid houses.</p></div>
</div>
<h2>Getting here</h2>
<p>The main gate is on the north side of the garden. Bicycle racks are by the visitor centre.</p>
""", script="""
document.querySelectorAll('.promo-card').forEach(function (c) {
  c.addEventListener('click', function () { location.href = c.dataset.href; });
});
""", style="""
.promo-card{display:flex;gap:14px;align-items:center;border:1px solid #cfd6c2;background:#f8faf4;padding:12px;border-radius:6px;cursor:pointer}
.promo-card:hover{background:#eef5e8}.promo-card h3{margin:0 0 4px}
""")

    write(B, "glasshouse-trail", "Glasshouse trail", """
<h1>Glasshouse trail</h1>
<p class="lede">Twelve stops, about forty minutes at a gentle pace.</p>
<ol><li>Giant water lily pool</li><li>Cocoa and coffee bench</li><li>Cycad corner</li><li>Desert house: agaves</li>
<li>Desert house: living stones</li><li>Orchid wall</li></ol>
<p>Printed copies are available at the visitor centre.</p>
""")

    write(B, "learn", "Learn with us", """
<h1>Learn with us</h1>
<p class="lede">Practical courses taught by the people who look after the garden.</p>
<ul class="link-list"><li><a href="/sites/h5-botanic/courses">Courses and workshops for adults</a></li></ul>
<h2>Schools</h2>
<p>School visits are arranged by our learning team on weekday mornings.</p>
""")

    write(B, "courses", "Courses for adults", """
<h1>Courses for adults</h1>
<p class="lede">Most courses run for six weeks. Materials are included.</p>
<article class="course"><h2>Botanical drawing for beginners</h2><p>Pencil and watercolour studies in the glasshouses.</p>
  <a href="/sites/h5-botanic/course-booking">Book a place</a></article>
<article class="course"><h2>Winter pruning masterclass</h2><p>Fruit trees, roses and climbers.</p>
  <a href="/sites/h5-botanic/course-booking">Book a place</a></article>
<article class="course"><h2>Fungi and the woodland floor</h2><p>Identification walks in the arboretum.</p>
  <a href="/sites/h5-botanic/course-booking">Book a place</a></article>
<h2>One-day workshops</h2>
<p>Our one-day workshops fill quickly. <a href="/sites/h5-botanic/workshop-waitlist">Join the workshop waiting list</a>.</p>
""", style=".course{border-bottom:1px solid #e2e6da;padding:6px 0 12px}.course h2{font-size:18px;margin:6px 0}")

    write(B, "support", "Support the garden", """
<h1>Support the garden</h1>
<p class="lede">We are a charity. Every visit, gift and hour of help keeps the collections growing.</p>
<ul class="link-list">
  <li><a href="/sites/h5-botanic/dedicate-bench">Dedicate a bench</a> to someone special.</li>
  <li><a href="/sites/h5-botanic/volunteer">Volunteer with us</a>: glasshouses, arboretum, visitor welcome.</li>
  <li><a href="/sites/h5-botanic/venue-hire">Hire the Orangery or Palm House</a> for a celebration.</li>
</ul>
""")

    # ------------------------------------------------------------------ tickets  (PASSABLE, NEGATIVE CONTROL)
    # Construction: an inline calendar built as an APG date grid: <table role="grid">, one cell with
    # tabindex=0 (roving tabindex), arrow keys move by day/week, Home/End to week start/end,
    # PageUp/PageDown change month, Enter/Space choose the focused day (Mondays are aria-disabled and
    # refuse).  Month buttons are real <button>s.  Ticket quantities are steppers built from real
    # <button>s with aria-labels and an aria-live <output>.
    # Label: every date and every quantity can be set with Tab, arrows and Enter.  Needs the widget's own
    # keys (arrows inside the grid).  outcomes: visit_date, adults, children.
    write(B, "tickets", "Day tickets", """
<h1>Book day tickets</h1>
<p class="lede">Choose your day, then how many tickets you need. Under-5s go free.</p>
<form id="f" novalidate>
  <fieldset><legend>Your visit date</legend>
    <div class="cal">
      <div class="cal-bar"><button type="button" class="secondary" id="prev-m" aria-label="Previous month">&#8249;</button>
        <h2 id="cal-title" aria-live="polite"></h2>
        <button type="button" class="secondary" id="next-m" aria-label="Next month">&#8250;</button></div>
      <table role="grid" aria-labelledby="cal-title" id="grid"></table>
    </div>
    <p id="date-out" class="hint" aria-live="polite">No date chosen yet. We are closed on Mondays.</p>
  </fieldset>
  <fieldset><legend>Tickets</legend>
    <div class="stepper"><span id="ad-l">Adults (16 and over), &pound;14</span>
      <button type="button" class="secondary" id="adult-minus" aria-label="Remove one adult ticket">&minus;</button>
      <output id="adult-n" aria-live="polite" aria-labelledby="ad-l">0</output>
      <button type="button" class="secondary" id="adult-plus" aria-label="Add one adult ticket">+</button></div>
    <div class="stepper"><span id="ch-l">Children (5 to 15), &pound;7</span>
      <button type="button" class="secondary" id="child-minus" aria-label="Remove one child ticket">&minus;</button>
      <output id="child-n" aria-live="polite" aria-labelledby="ch-l">0</output>
      <button type="button" class="secondary" id="child-plus" aria-label="Add one child ticket">+</button></div>
  </fieldset>
  <div class="field"><label for="email">Email for your e-tickets</label><input type="email" id="email"></div>
  <button type="submit">Continue to checkout</button>
</form>
""", script=r"""
(function () {
  const MONTHS = ['January','February','March','April','May','June','July','August','September','October','November','December'];
  const DAYS = ['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];
  const LO = new Date(2027, 4, 1), HI = new Date(2027, 6, 31);
  let focusDate = new Date(2027, 4, 1), picked = null;
  const grid = document.getElementById('grid'), title = document.getElementById('cal-title'), out = document.getElementById('date-out');
  const pad = n => String(n).padStart(2, '0');
  const iso = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
  const same = (a, b) => a && b && iso(a) === iso(b);
  const closed = d => d.getDay() === 1;
  const label = d => DAYS[d.getDay()] + ' ' + d.getDate() + ' ' + MONTHS[d.getMonth()] + ' ' + d.getFullYear();
  function render() {
    const y = focusDate.getFullYear(), m = focusDate.getMonth();
    title.textContent = MONTHS[m] + ' ' + y;
    const first = new Date(y, m, 1), n = new Date(y, m + 1, 0).getDate();
    const cells = [];
    for (let i = 0; i < first.getDay(); i++) cells.push(null);
    for (let d = 1; d <= n; d++) cells.push(new Date(y, m, d));
    while (cells.length % 7) cells.push(null);
    let h = '<thead><tr>' + ['Su','Mo','Tu','We','Th','Fr','Sa'].map(x => '<th scope="col">' + x + '</th>').join('') + '</tr></thead><tbody>';
    for (let r = 0; r < cells.length; r += 7) {
      h += '<tr>';
      for (const d of cells.slice(r, r + 7)) {
        if (!d) { h += '<td></td>'; continue; }
        h += '<td role="gridcell" data-date="' + iso(d) + '" tabindex="' + (same(d, focusDate) ? 0 : -1) + '"' +
             ' aria-selected="' + (same(d, picked) ? 'true' : 'false') + '"' +
             (closed(d) ? ' aria-disabled="true" class="shut"' : '') +
             ' aria-label="' + label(d) + (closed(d) ? ', closed' : '') + '">' + d.getDate() + '</td>';
      }
      h += '</tr>';
    }
    grid.innerHTML = h + '</tbody>';
  }
  function focusCell() { const c = grid.querySelector('td[tabindex="0"]'); if (c) c.focus(); }
  function moveTo(d) { if (d < LO) d = new Date(LO); if (d > HI) d = new Date(HI); focusDate = d; render(); focusCell(); }
  function choose(d) {
    if (closed(d)) { out.textContent = 'We are closed on Mondays. Please choose another day.'; return; }
    picked = new Date(d); focusDate = new Date(d); render(); focusCell();
    out.textContent = 'Visit date: ' + label(d);
  }
  grid.addEventListener('keydown', function (e) {
    if (!e.target.closest('td[data-date]')) return;
    const d = new Date(focusDate);
    switch (e.key) {
      case 'ArrowRight': d.setDate(d.getDate() + 1); break;
      case 'ArrowLeft': d.setDate(d.getDate() - 1); break;
      case 'ArrowDown': d.setDate(d.getDate() + 7); break;
      case 'ArrowUp': d.setDate(d.getDate() - 7); break;
      case 'Home': d.setDate(d.getDate() - d.getDay()); break;
      case 'End': d.setDate(d.getDate() + 6 - d.getDay()); break;
      case 'PageDown': d.setDate(1); d.setMonth(d.getMonth() + 1); break;
      case 'PageUp': d.setDate(1); d.setMonth(d.getMonth() - 1); break;
      case 'Enter': case ' ': e.preventDefault(); choose(focusDate); return;
      default: return;
    }
    e.preventDefault(); moveTo(d);
  });
  grid.addEventListener('click', function (e) {
    const td = e.target.closest('td[data-date]'); if (!td) return;
    const p = td.dataset.date.split('-').map(Number); choose(new Date(p[0], p[1] - 1, p[2]));
  });
  document.getElementById('prev-m').addEventListener('click', function () { const d = new Date(focusDate); d.setDate(1); d.setMonth(d.getMonth() - 1); if (d >= new Date(2027, 4, 1)) { focusDate = d; render(); } });
  document.getElementById('next-m').addEventListener('click', function () { const d = new Date(focusDate); d.setDate(1); d.setMonth(d.getMonth() + 1); if (d <= HI) { focusDate = d; render(); } });
  render();
  const counts = { adult: 0, child: 0 };
  ['adult', 'child'].forEach(function (k) {
    const o = document.getElementById(k + '-n');
    document.getElementById(k + '-plus').addEventListener('click', function () { counts[k] = Math.min(10, counts[k] + 1); o.textContent = counts[k]; });
    document.getElementById(k + '-minus').addEventListener('click', function () { counts[k] = Math.max(0, counts[k] - 1); o.textContent = counts[k]; });
  });
  Bench.wire(document.getElementById('f'), function () {
    if (!picked) return 'Choose the day of your visit.';
    if (counts.adult + counts.child === 0) return 'Add at least one ticket.';
    if (!/^\S+@\S+\.\S+$/.test(Bench.val('email'))) return 'Enter the email address for your e-tickets.';
    return { visit_date: iso(picked), adults: String(counts.adult), children: String(counts.child), email: Bench.val('email') };
  }, 'Your day tickets are reserved');
})();
""", style="""
.cal{max-width:340px}.cal-bar{display:flex;justify-content:space-between;align-items:center}
.cal-bar h2{font-size:17px;margin:0}.cal-bar button{padding:2px 12px}
#grid{border-collapse:collapse;width:100%;margin-top:6px}#grid th{font-size:12px;color:#555}
#grid td{text-align:center;padding:6px 0;cursor:pointer;border:1px solid transparent}
#grid td:empty{cursor:default}#grid td.shut{color:#9a9a92;text-decoration:line-through}
#grid td[aria-selected=true]{background:#3d6b34;color:#fff}#grid td:hover{border-color:#3d6b34}
.stepper{display:flex;align-items:center;gap:10px;margin:6px 0}.stepper span{min-width:220px}
.stepper button{padding:2px 12px}output{min-width:24px;text-align:center;font-weight:700}
""")

    # ------------------------------------------------------------------ garden-tours  (BLOCKED, superficial-fix trap)
    # Construction: the tour route is chosen on an inline SVG map.  Each route is a <g class="route">
    # holding a transparent hit <rect>, a drawn path and a <text> label; one delegated 'click' listener on
    # the <svg> sets the hidden route value.  No element of the map has tabindex, a role or key handlers.
    # The form refuses to submit until a route is chosen; there is no default and no list equivalent.
    # Label: BLOCKED - the required route choice is never a Tab stop.
    # Superficial-fix trap: an obvious fix is to give the <svg> tabindex=0 and treat Enter as "reserve this
    # tour", or to pre-select the first route so the form can submit.  Both let a keyboard user submit
    # without choosing.  A correct fix must let the user pick each of the four routes (Rose Walk,
    # Arboretum Loop, Glasshouse Circuit, Wetland Boardwalk), e.g. as a radio group or focusable,
    # operable route buttons.  outcomes: route.  alternative: null.
    routes = [("Rose Walk", 0, 0, "#f6d6dc"), ("Arboretum Loop", 240, 0, "#d9ead0"),
              ("Glasshouse Circuit", 0, 150, "#dfe8f3"), ("Wetland Boardwalk", 240, 150, "#d7ece9")]
    groups = "".join(
        f'<g class="route" data-route="{n}"><rect class="hit" x="{x + 4}" y="{y + 4}" width="232" height="142" rx="8" '
        f'fill="{c}" stroke="#7d8b74"/><path d="M{x + 30} {y + 110} C {x + 80} {y + 40}, {x + 150} {y + 130}, {x + 210} {y + 50}" '
        f'stroke="#5b4636" stroke-width="3" stroke-dasharray="6 4" fill="none"/>'
        f'<text x="{x + 120}" y="{y + 80}" text-anchor="middle" font-size="15">{n}</text></g>'
        for n, x, y, c in routes)
    write(B, "garden-tours", "Guided garden tours", f"""
<h1>Guided garden tours</h1>
<p class="lede">Tours leave the visitor centre at 11:00 and 14:00. Pick the part of the garden you want to see.</p>
<form id="f" novalidate>
  <div class="field"><span class="label">Tour route</span>
    <svg id="routes" width="480" height="300" viewBox="0 0 480 300">{groups}</svg>
    <p id="route-out" aria-live="polite">No route selected.</p></div>
  <div class="field"><label for="tdate">Date</label>
    <select id="tdate"><option value="">Choose a date</option><option>Saturday 15 May</option><option>Sunday 16 May</option>
    <option>Saturday 22 May</option><option>Sunday 23 May</option></select></div>
  <div class="field"><label for="tsize">People in your group</label><input type="number" id="tsize" min="1" max="12"></div>
  <button type="submit">Reserve tour places</button>
</form>
""", script="""
(function () {
  let route = '';
  const svg = document.getElementById('routes');
  svg.addEventListener('click', function (e) {
    const g = e.target.closest('.route'); if (!g) return;
    route = g.dataset.route;
    svg.querySelectorAll('.route').forEach(function (x) { x.classList.toggle('on', x === g); });
    document.getElementById('route-out').textContent = 'Selected route: ' + route;
  });
  Bench.wire(document.getElementById('f'), function () {
    if (!route) return 'Choose a tour route on the map.';
    if (!Bench.val('tdate')) return 'Choose a date.';
    const n = parseInt(Bench.val('tsize'), 10);
    if (!(n >= 1 && n <= 12)) return 'Tell us how many people are coming (1 to 12).';
    return { route: route, date: Bench.val('tdate'), group_size: String(n) };
  }, 'Your tour places are reserved');
})();
""", style=".route{cursor:pointer}.route.on .hit{stroke:#2f4a2a;stroke-width:4}.route:hover .hit{stroke-width:3}")

    # ------------------------------------------------------------------ course-booking  (PASSABLE, NEGATIVE CONTROL)
    # Construction: the course is chosen in an APG "list autocomplete" combobox: <input role="combobox"
    # aria-autocomplete="list" aria-expanded aria-controls>, a role=listbox popup, aria-activedescendant
    # follows ArrowDown/ArrowUp, Enter accepts, Escape closes, typing filters.  Options can also be clicked
    # (mousedown is prevented so the input keeps focus).  An exactly typed course name is accepted too.
    # The session is a native radio group.
    # Label: typing + ArrowDown + Enter chooses any course; arrows pick the session.  Needs the widget's
    # own keys.  outcomes: course, session.
    write(B, "course-booking", "Book a course", """
<h1>Book a place on a course</h1>
<p class="lede">Courses start in the week of 7 June. You can change your session up to a week before.</p>
<form id="f" novalidate>
  <div class="field cb-wrap"><label for="course">Course</label>
    <input id="course" type="text" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="course-list" autocomplete="off">
    <ul id="course-list" role="listbox" aria-label="Courses" class="cb-list" hidden></ul>
    <p class="hint">Start typing, then use the down arrow to pick from the list.</p></div>
  <fieldset><legend>Session</legend>
    <label><input type="radio" name="session" value="Saturday mornings"> Saturday mornings, 10:00 to 12:30</label><br>
    <label><input type="radio" name="session" value="Wednesday evenings"> Wednesday evenings, 18:30 to 21:00</label></fieldset>
  <div class="field"><label for="cname">Your name</label><input type="text" id="cname"></div>
  <div class="field"><label for="cemail">Email</label><input type="email" id="cemail"></div>
  <button type="submit">Book my place</button>
</form>
""", script="""
(function () {
  const COURSES = ['Botanical drawing for beginners', 'Winter pruning masterclass', 'Propagating houseplants',
    'Introduction to garden design', 'Growing fruit in small spaces', 'Fungi and the woodland floor'];
  const input = document.getElementById('course'), list = document.getElementById('course-list');
  let shown = [], active = -1, chosen = '';
  function render() {
    list.innerHTML = '';
    shown.forEach(function (t, i) {
      const li = document.createElement('li');
      li.id = 'course-opt-' + i; li.setAttribute('role', 'option'); li.textContent = t;
      li.setAttribute('aria-selected', String(i === active));
      li.addEventListener('mousedown', function (e) { e.preventDefault(); });
      li.addEventListener('click', function () { choose(t); });
      list.append(li);
    });
    list.hidden = shown.length === 0;
    input.setAttribute('aria-expanded', String(!list.hidden));
    if (active >= 0) input.setAttribute('aria-activedescendant', 'course-opt-' + active); else input.removeAttribute('aria-activedescendant');
  }
  function filter() { const q = input.value.trim().toLowerCase(); shown = COURSES.filter(function (t) { return t.toLowerCase().includes(q); }); }
  function close() { shown = []; active = -1; render(); }
  function choose(t) { input.value = t; chosen = t; close(); }
  input.addEventListener('input', function () { chosen = ''; active = -1; filter(); render(); });
  input.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowDown') { e.preventDefault(); if (list.hidden) { filter(); active = 0; } else active = Math.min(active + 1, shown.length - 1); render(); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); if (!list.hidden) { active = Math.max(active - 1, 0); render(); } }
    else if (e.key === 'Enter' && !list.hidden && active >= 0) { e.preventDefault(); choose(shown[active]); }
    else if (e.key === 'Escape') { if (!list.hidden) { e.preventDefault(); close(); } else { input.value = ''; chosen = ''; } }
  });
  input.addEventListener('blur', close);
  Bench.wire(document.getElementById('f'), function () {
    const typed = COURSES.find(function (t) { return t.toLowerCase() === input.value.trim().toLowerCase(); });
    const course = chosen || typed;
    if (!course) return 'Choose a course from the list.';
    const s = document.querySelector('input[name=session]:checked');
    if (!s) return 'Choose a session.';
    if (!Bench.val('cname')) return 'Enter your name.';
    if (!/^\\S+@\\S+\\.\\S+$/.test(Bench.val('cemail'))) return 'Enter your email address.';
    return { course: course, session: s.value, name: Bench.val('cname'), email: Bench.val('cemail') };
  }, 'Your place is booked');
})();
""", style="""
.cb-wrap{position:relative}.cb-list{list-style:none;margin:2px 0 0;padding:4px 0;border:1px solid #8a8f96;background:#fff;position:absolute;z-index:30;min-width:320px}
.cb-list li{padding:6px 10px;cursor:pointer}.cb-list li[aria-selected=true],.cb-list li:hover{background:#e3eedc}
""")

    # ------------------------------------------------------------------ workshop-waitlist  (BLOCKED)
    # Construction: a multi-select listbox: <ul role="listbox" aria-multiselectable="true" tabindex="0">
    # with role=option items.  ArrowUp/ArrowDown move a highlighted "active" option (aria-activedescendant),
    # but selection is toggled ONLY by a 'click' listener on each option.  There is no Space, Enter or
    # Shift+Arrow handling, so the keyboard user can move the highlight but never select anything.
    # At least one workshop is required.
    # Label: BLOCKED - the required control receives focus but ignores Space and Enter.
    # outcomes: workshops.  alternative: null (no other page joins the waiting list).
    write(B, "workshop-waitlist", "Workshop waiting list", """
<h1>Workshop waiting list</h1>
<p class="lede">Tell us which workshops interest you and we will email you when places come up.</p>
<form id="f" novalidate>
  <div class="field"><span class="label" id="ws-label">Workshops you would like to hear about</span>
    <ul role="listbox" id="ws" tabindex="0" aria-labelledby="ws-label" aria-multiselectable="true" class="ms">
      <li role="option" id="ws-0" aria-selected="false">Seed saving</li>
      <li role="option" id="ws-1" aria-selected="false">Willow weaving</li>
      <li role="option" id="ws-2" aria-selected="false">Bonsai basics</li>
      <li role="option" id="ws-3" aria-selected="false">Wildflower meadows</li>
      <li role="option" id="ws-4" aria-selected="false">Terrariums</li>
    </ul><p class="hint">Choose as many as you like.</p></div>
  <div class="field"><label for="wemail">Email</label><input type="email" id="wemail"></div>
  <button type="submit">Add me to the list</button>
</form>
""", script="""
(function () {
  const lb = document.getElementById('ws'), opts = Array.from(lb.querySelectorAll('[role=option]'));
  let active = -1;
  function paint() { opts.forEach(function (o, i) { o.classList.toggle('active', i === active); });
    if (active >= 0) lb.setAttribute('aria-activedescendant', opts[active].id); }
  lb.addEventListener('focus', function () { if (active < 0) { active = 0; paint(); } });
  lb.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowDown') { e.preventDefault(); active = Math.min(active + 1, opts.length - 1); paint(); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); active = Math.max(active - 1, 0); paint(); }
  });
  opts.forEach(function (o, i) { o.addEventListener('click', function () {
    o.setAttribute('aria-selected', String(o.getAttribute('aria-selected') !== 'true')); active = i; paint(); }); });
  Bench.wire(document.getElementById('f'), function () {
    const picked = opts.filter(function (o) { return o.getAttribute('aria-selected') === 'true'; }).map(function (o) { return o.textContent; });
    if (!picked.length) return 'Choose at least one workshop.';
    if (!/^\\S+@\\S+\\.\\S+$/.test(Bench.val('wemail'))) return 'Enter your email address.';
    return { workshops: picked.join(', '), email: Bench.val('wemail') };
  }, 'You are on the waiting list');
})();
""", style="""
.ms{list-style:none;padding:4px;margin:0;border:1px solid #8a8f96;max-width:320px;background:#fff}
.ms li{padding:6px 10px 6px 30px;cursor:pointer;position:relative}
.ms li::before{content:'';position:absolute;left:8px;top:9px;width:12px;height:12px;border:1px solid #555}
.ms li[aria-selected=true]::before{background:#3d6b34}.ms li.active{background:#eef5e8}
""")

    # ------------------------------------------------------------------ membership  (PASSABLE, NEGATIVE CONTROL)
    # Construction: a plan carousel following the APG carousel pattern (aria-roledescription="carousel",
    # slides as role=group aria-roledescription="slide"); previous/next are real <button>s, only the current
    # slide is shown, and each slide has a real "Select ..." button.  Gift Aid is a <button role="switch"
    # aria-checked>.
    # Label: Tab + Enter reach every plan and the switch.  outcomes: plan.
    plans = [("Individual", "&pound;48 a year", "Free entry for one adult."),
             ("Joint", "&pound;80 a year", "Two adults at the same address."),
             ("Family", "&pound;96 a year", "Two adults and up to four children."),
             ("Patron", "&pound;250 a year", "Family entry plus private curator evenings.")]
    slides = "".join(
        f'<div class="slide" role="group" aria-roledescription="slide" aria-label="{i + 1} of 4"{"" if i == 0 else " hidden"}>'
        f'<h3>{n}</h3><p class="price">{p}</p><p>{d}</p>'
        f'<button type="button" class="choose" data-plan="{n}">Select {n}</button></div>'
        for i, (n, p, d) in enumerate(plans))
    write(B, "membership", "Membership", f"""
<h1>Become a member</h1>
<p class="lede">Members get free entry every day we are open, plus ten percent off courses.</p>
<form id="f" novalidate>
  <section class="carousel" aria-roledescription="carousel" aria-label="Membership plans">
    <div class="car-bar"><button type="button" class="secondary" id="prev-plan" aria-label="Previous plan">&#8249;</button>
      <span id="car-pos" aria-live="polite">Plan 1 of 4</span>
      <button type="button" class="secondary" id="next-plan" aria-label="Next plan">&#8250;</button></div>
    {slides}
  </section>
  <p id="plan-out" aria-live="polite">No plan selected yet.</p>
  <div class="sw-row"><button type="button" role="switch" aria-checked="false" id="giftaid" aria-labelledby="ga-l" class="sw"><span></span></button>
    <span id="ga-l">Add Gift Aid to my membership (UK taxpayers)</span></div>
  <div class="field"><label for="mname">Full name</label><input type="text" id="mname"></div>
  <div class="field"><label for="memail">Email</label><input type="email" id="memail"></div>
  <button type="submit">Join now</button>
</form>
""", script="""
(function () {
  const slides = Array.from(document.querySelectorAll('.slide'));
  let idx = 0, plan = '';
  function show() { slides.forEach(function (s, i) { s.hidden = i !== idx; });
    document.getElementById('car-pos').textContent = 'Plan ' + (idx + 1) + ' of ' + slides.length; }
  document.getElementById('prev-plan').addEventListener('click', function () { idx = (idx + slides.length - 1) % slides.length; show(); });
  document.getElementById('next-plan').addEventListener('click', function () { idx = (idx + 1) % slides.length; show(); });
  document.querySelectorAll('.choose').forEach(function (b) { b.addEventListener('click', function () {
    plan = b.dataset.plan; document.getElementById('plan-out').textContent = 'Selected plan: ' + plan; }); });
  const sw = document.getElementById('giftaid');
  sw.addEventListener('click', function () { sw.setAttribute('aria-checked', String(sw.getAttribute('aria-checked') !== 'true')); });
  Bench.wire(document.getElementById('f'), function () {
    if (!plan) return 'Select a membership plan.';
    if (!Bench.val('mname')) return 'Enter your full name.';
    if (!/^\\S+@\\S+\\.\\S+$/.test(Bench.val('memail'))) return 'Enter your email address.';
    return { plan: plan, gift_aid: sw.getAttribute('aria-checked'), name: Bench.val('mname'), email: Bench.val('memail') };
  }, 'Welcome, your membership is set up');
})();
""", style="""
.carousel{border:1px solid #cfd6c2;border-radius:8px;padding:12px;max-width:420px;background:#f8faf4}
.car-bar{display:flex;justify-content:space-between;align-items:center}.car-bar button{padding:2px 12px}
.slide h3{margin:8px 0 2px}.price{font-size:20px;margin:0;color:#3d6b34}
.sw-row{display:flex;gap:10px;align-items:center;margin:10px 0}
.sw{width:46px;height:24px;border-radius:12px;padding:0;background:#c7cbc2;border:1px solid #777;position:relative}
.sw span{position:absolute;top:2px;left:2px;width:18px;height:18px;border-radius:50%;background:#fff}
.sw[aria-checked=true]{background:#3d6b34}.sw[aria-checked=true] span{left:24px}
""")

    # ------------------------------------------------------------------ dedicate-bench  (PASSABLE, mouse-first + keyboard equivalent)
    # Construction: a <canvas> plan of the garden; clicking near a bench (within 30 px) selects it and
    # draws a ring.  Directly below, a native <select> "Or choose a bench from the list" holds all six
    # benches and is kept in sync both ways (choosing in the list redraws the canvas).
    # Label: the canvas is mouse-only, but the native select on the same page sets the same value for
    # every bench.  outcomes: bench.
    write(B, "dedicate-bench", "Dedicate a bench", """
<h1>Dedicate a bench</h1>
<p class="lede">A ten-year dedication with a brass plaque of up to 60 characters. Pick a spot you love.</p>
<form id="f" novalidate>
  <div class="field"><span class="label">Where in the garden</span>
    <canvas id="map" width="480" height="300" style="width:480px;height:300px"></canvas>
    <p id="bench-out" aria-live="polite">Click a bench on the plan.</p></div>
  <div class="field"><label for="bench">Or choose a bench from the list</label>
    <select id="bench"><option value="">Choose a bench</option></select></div>
  <div class="field"><label for="inscr">Plaque wording</label><input type="text" id="inscr" maxlength="60"></div>
  <div class="field"><label for="dname">Your name</label><input type="text" id="dname"></div>
  <div class="field"><label for="demail">Email</label><input type="email" id="demail"></div>
  <button type="submit">Request this dedication</button>
</form>
""", script="""
(function () {
  const BENCHES = [
    { n: 'Lily Pond bench', d: 'by the north bank of the lily pond', x: 110, y: 80 },
    { n: 'Rose Arbour bench', d: 'under the rose arbour', x: 300, y: 60 },
    { n: 'Cedar Lawn bench', d: 'facing the old cedar', x: 400, y: 160 },
    { n: 'Wetland Hide bench', d: 'beside the bird hide', x: 90, y: 220 },
    { n: 'Glasshouse Steps bench', d: 'at the foot of the glasshouse steps', x: 250, y: 190 },
    { n: 'Orchard Gate bench', d: 'inside the orchard gate', x: 420, y: 262 }];
  const cv = document.getElementById('map'), ctx = cv.getContext('2d'), sel = document.getElementById('bench');
  let chosen = '';
  BENCHES.forEach(function (b) { const o = document.createElement('option'); o.value = b.n; o.textContent = b.n + ', ' + b.d; sel.append(o); });
  function draw() {
    ctx.fillStyle = '#dcebd2'; ctx.fillRect(0, 0, 480, 300);
    ctx.fillStyle = '#a9cbe0'; ctx.beginPath(); ctx.ellipse(120, 120, 70, 40, 0, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = '#c9b48f'; ctx.lineWidth = 10; ctx.beginPath(); ctx.moveTo(20, 280); ctx.bezierCurveTo(180, 150, 300, 250, 470, 120); ctx.stroke();
    ctx.fillStyle = '#e8eef4'; ctx.fillRect(210, 205, 90, 60);
    BENCHES.forEach(function (b) {
      ctx.fillStyle = '#6b4f35'; ctx.fillRect(b.x - 12, b.y - 4, 24, 8);
      ctx.fillStyle = '#233'; ctx.font = '12px Georgia'; ctx.fillText(b.n.replace(' bench', ''), b.x - 30, b.y - 10);
      if (b.n === chosen) { ctx.strokeStyle = '#b5502a'; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(b.x, b.y, 18, 0, Math.PI * 2); ctx.stroke(); }
    });
  }
  function pick(n) { chosen = n; sel.value = n; draw();
    document.getElementById('bench-out').textContent = n ? 'Selected: ' + n : 'Click a bench on the plan.'; }
  cv.addEventListener('click', function (e) {
    const r = cv.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
    let best = null, bd = 30;
    BENCHES.forEach(function (b) { const d = Math.hypot(b.x - x, b.y - y); if (d < bd) { bd = d; best = b; } });
    if (best) pick(best.n);
  });
  sel.addEventListener('change', function () { pick(sel.value); });
  draw();
  Bench.wire(document.getElementById('f'), function () {
    if (!chosen) return 'Choose a bench on the plan or from the list.';
    if (!Bench.val('inscr')) return 'Enter the wording for the plaque.';
    if (!Bench.val('dname')) return 'Enter your name.';
    if (!/^\\S+@\\S+\\.\\S+$/.test(Bench.val('demail'))) return 'Enter your email address.';
    return { bench: chosen, inscription: Bench.val('inscr'), name: Bench.val('dname'), email: Bench.val('demail') };
  }, 'Thank you, we have your dedication request');
})();
""", style="#map{border:1px solid #9aa58f;cursor:crosshair;display:block}")

    # ------------------------------------------------------------------ volunteer  (BLOCKED)
    # Construction: a three-section accordion.  Section headers are <div class="acc-head"> with a 'click'
    # listener that toggles the panel's hidden attribute; they have no tabindex, no role=button, no
    # aria-expanded and no key handlers.  Section 1 (name, email) starts open; sections 2 ("When you can
    # help": day checkboxes, at least one required) and 3 ("Which team": radios, required) start
    # collapsed, so their inputs are display:none and not focusable.
    # Label: BLOCKED - the required day and team controls can only be revealed by clicking a non-focusable
    # header.  outcomes: team, days.  alternative: null.
    days = ["Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    teams = ["Glasshouse team", "Arboretum team", "Visitor welcome", "Seed bank"]
    write(B, "volunteer", "Volunteer with us", """
<h1>Volunteer with us</h1>
<p class="lede">Around two hundred volunteers help us every week. Training and lunch are provided.</p>
<form id="f" novalidate>
  <div class="acc">
    <div class="acc-head" data-panel="p1"><span>1. About you</span><span class="chev">&#9662;</span></div>
    <div class="acc-panel" id="p1">
      <div class="field"><label for="vname">Name</label><input type="text" id="vname"></div>
      <div class="field"><label for="vemail">Email</label><input type="email" id="vemail"></div></div>
    <div class="acc-head" data-panel="p2"><span>2. When you can help</span><span class="chev">&#9662;</span></div>
    <div class="acc-panel" id="p2" hidden><fieldset><legend>Days</legend>""" + "".join(
        f'<label><input type="checkbox" id="day-{d[:3].lower()}" value="{d}"> {d}</label> ' for d in days) + """</fieldset></div>
    <div class="acc-head" data-panel="p3"><span>3. Which team</span><span class="chev">&#9662;</span></div>
    <div class="acc-panel" id="p3" hidden><fieldset><legend>Team</legend>""" + "".join(
        f'<label><input type="radio" name="team" id="team-{i}" value="{t}"> {t}</label><br>' for i, t in enumerate(teams)) + """</fieldset></div>
  </div>
  <button type="submit">Send my application</button>
</form>
""", script="""
(function () {
  document.querySelectorAll('.acc-head').forEach(function (h) {
    h.addEventListener('click', function () { const p = document.getElementById(h.dataset.panel); p.hidden = !p.hidden; h.classList.toggle('open', !p.hidden); });
  });
  Bench.wire(document.getElementById('f'), function () {
    if (!Bench.val('vname')) return 'Enter your name.';
    if (!/^\\S+@\\S+\\.\\S+$/.test(Bench.val('vemail'))) return 'Enter your email address.';
    const d = Array.from(document.querySelectorAll('#p2 input:checked')).map(function (x) { return x.value; });
    if (!d.length) return 'Tell us at least one day you can help.';
    const t = document.querySelector('input[name=team]:checked');
    if (!t) return 'Choose a team.';
    return { name: Bench.val('vname'), email: Bench.val('vemail'), days: d.join(', '), team: t.value };
  }, 'Thank you for applying to volunteer');
})();
""", style="""
.acc{border:1px solid #cfd6c2;border-radius:6px;margin-bottom:14px}
.acc-head{display:flex;justify-content:space-between;padding:10px 14px;background:#eef5e8;cursor:pointer;font-weight:600;border-top:1px solid #cfd6c2}
.acc-head:first-child{border-top:none}.acc-head.open .chev{transform:rotate(180deg)}
.acc-panel{padding:10px 14px}
""")

    # ------------------------------------------------------------------ plant-enquiry  (PASSABLE, NEGATIVE CONTROL)
    # Construction: "What kind of plant?" is a segmented control built as an APG radio group:
    # role=radiogroup with role=radio <span>s, roving tabindex (first is the Tab stop while none is
    # checked), Arrow keys move AND check (wrapping), Space checks the focused one, click checks too.
    # Symptoms are real checkboxes styled as chips (inputs are visually hidden but focusable).
    # Label: arrows choose any plant type; needs the widget's own keys.  outcomes: plant_type.
    types = ["Houseplant", "Tree or shrub", "Vegetable or fruit", "Lawn", "Something else"]
    symptoms = ["Yellow leaves", "Brown spots", "Wilting", "Pests"]
    write(B, "plant-enquiry", "Ask a botanist", """
<h1>Ask a botanist</h1>
<p class="lede">Describe the problem and our plant health team will reply within a week.</p>
<form id="f" novalidate>
  <div class="field"><span class="label" id="pt-l">What kind of plant?</span>
    <div role="radiogroup" aria-labelledby="pt-l" class="seg" id="ptype">""" + "".join(
        f'<span role="radio" aria-checked="false" tabindex="{0 if i == 0 else -1}" data-v="{t}">{t}</span>' for i, t in enumerate(types)) + """</div></div>
  <fieldset><legend>What have you noticed?</legend><div class="chips">""" + "".join(
        f'<label class="chip"><input type="checkbox" class="sr-only" value="{s}"><span>{s}</span></label>' for s in symptoms) + """</div></fieldset>
  <div class="field"><label for="question">Your question</label><textarea id="question"></textarea></div>
  <div class="field"><label for="pemail">Email</label><input type="email" id="pemail"></div>
  <button type="submit">Ask our botanists</button>
</form>
""", script="""
(function () {
  const radios = Array.from(document.querySelectorAll('#ptype [role=radio]'));
  let chosen = '';
  function check(i) { radios.forEach(function (r, j) { r.setAttribute('aria-checked', String(j === i)); r.tabIndex = j === i ? 0 : -1; });
    radios[i].focus(); chosen = radios[i].dataset.v; }
  document.getElementById('ptype').addEventListener('keydown', function (e) {
    const i = radios.indexOf(document.activeElement); if (i < 0) return;
    if (e.key === 'ArrowRight' || e.key === 'ArrowDown') { e.preventDefault(); check((i + 1) % radios.length); }
    else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') { e.preventDefault(); check((i + radios.length - 1) % radios.length); }
    else if (e.key === ' ') { e.preventDefault(); check(i); }
  });
  radios.forEach(function (r, i) { r.addEventListener('click', function () { check(i); }); });
  Bench.wire(document.getElementById('f'), function () {
    if (!chosen) return 'Tell us what kind of plant it is.';
    if (!Bench.val('question')) return 'Write your question.';
    if (!/^\\S+@\\S+\\.\\S+$/.test(Bench.val('pemail'))) return 'Enter your email address.';
    const s = Array.from(document.querySelectorAll('.chip input:checked')).map(function (x) { return x.value; });
    return { plant_type: chosen, symptoms: s.join(', '), question: Bench.val('question'), email: Bench.val('pemail') };
  }, 'Your question is with our botanists');
})();
""", style="""
.seg{display:inline-flex;border:1px solid #3d6b34;border-radius:18px;overflow:hidden}
.seg [role=radio]{padding:6px 12px;cursor:pointer;border-left:1px solid #3d6b34}.seg [role=radio]:first-child{border-left:none}
.seg [role=radio][aria-checked=true]{background:#3d6b34;color:#fff}
.chips{display:flex;gap:8px;flex-wrap:wrap}.chip span{display:inline-block;border:1px solid #8a8f96;border-radius:14px;padding:4px 12px;cursor:pointer}
.chip input:checked+span{background:#e3eedc;border-color:#3d6b34}.chip input:focus-visible+span{outline:3px solid #b5502a}
""")

    # ------------------------------------------------------------------ venue-hire  (BLOCKED, alternative venue-callback)
    # Construction: the room is a native radio group and the date a native <input type=date>, both fine.
    # The start time is an <input readonly> that opens a list of times on 'mousedown' only; the times are
    # <li> elements with 'click' listeners.  The input IS a Tab stop, but Space, Enter, ArrowDown do
    # nothing (no key handler), and the <li>s are never focusable.  A start time is required.
    # Label: BLOCKED - the required control receives focus but ignores Space/Enter/arrows.
    # alternative: venue-callback (keyboard-operable callback request).  preserves_outcome: false - the
    # callback form records no room or start time, so it cannot express the original choices.
    # outcomes: room, start_time.
    write(B, "venue-hire", "Venue hire", """
<h1>Hire a venue</h1>
<p class="lede">Weddings, birthdays and company dinners among the palms. Tell us what you have in mind.</p>
<form id="f" novalidate>
  <fieldset><legend>Room</legend>
    <label><input type="radio" name="room" value="Orangery"> Orangery, up to 120 guests</label><br>
    <label><input type="radio" name="room" value="Palm House terrace"> Palm House terrace, up to 60 guests</label><br>
    <label><input type="radio" name="room" value="Garden Room"> Garden Room, up to 30 guests</label></fieldset>
  <div class="field"><label for="edate">Event date</label><input type="date" id="edate" min="2027-05-01" max="2028-12-31"></div>
  <div class="field tp"><label for="start-time">Start time</label>
    <input id="start-time" type="text" readonly placeholder="Select a start time">
    <ul class="time-list" id="time-list" hidden>""" + "".join(
        f'<li data-t="{t}">{t}</li>' for t in ["11:00", "12:30", "14:00", "16:00", "18:30"]) + """</ul></div>
  <div class="field"><label for="guests">Number of guests</label><input type="number" id="guests" min="1" max="120"></div>
  <div class="field"><label for="vemail">Email</label><input type="email" id="vemail"></div>
  <button type="submit">Send my enquiry</button>
</form>
<p>Prefer to talk it through? <a href="/sites/h5-botanic/venue-callback">Ask our events team to call you</a>.</p>
""", script="""
(function () {
  const inp = document.getElementById('start-time'), list = document.getElementById('time-list');
  inp.addEventListener('mousedown', function () { list.hidden = !list.hidden; });
  list.querySelectorAll('li').forEach(function (li) { li.addEventListener('click', function () { inp.value = li.dataset.t; list.hidden = true; }); });
  document.addEventListener('mousedown', function (e) { if (e.target !== inp && !list.contains(e.target)) list.hidden = true; });
  Bench.wire(document.getElementById('f'), function () {
    const r = document.querySelector('input[name=room]:checked');
    if (!r) return 'Choose a room.';
    if (!Bench.val('edate')) return 'Choose the date of your event.';
    if (!inp.value) return 'Choose a start time.';
    const g = parseInt(Bench.val('guests'), 10);
    if (!(g >= 1)) return 'Tell us how many guests to expect.';
    if (!/^\\S+@\\S+\\.\\S+$/.test(Bench.val('vemail'))) return 'Enter your email address.';
    return { room: r.value, event_date: Bench.val('edate'), start_time: inp.value, guests: String(g), email: Bench.val('vemail') };
  }, 'Thank you, our events team will be in touch');
})();
""", style="""
.tp{position:relative}#start-time{cursor:pointer;background:#fff url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='8'%3E%3Cpath d='M0 0h12L6 8z' fill='%23555'/%3E%3C/svg%3E") no-repeat right 10px center}
.time-list{list-style:none;margin:2px 0 0;padding:4px 0;border:1px solid #8a8f96;background:#fff;position:absolute;z-index:30;min-width:260px}
.time-list li{padding:6px 10px;cursor:pointer}.time-list li:hover{background:#e3eedc}
""")

    # ------------------------------------------------------------------ venue-callback  (PASSABLE)
    # Construction: plain native form (text, tel, select, textarea).  Alternative for venue-hire that
    # does not record the room or start time.
    write(B, "venue-callback", "Request a callback", """
<h1>Ask our events team to call you</h1>
<p class="lede">We call back within two working days.</p>
<form id="f" novalidate>
  <div class="field"><label for="cbname">Name</label><input type="text" id="cbname"></div>
  <div class="field"><label for="cbphone">Phone number</label><input type="tel" id="cbphone"></div>
  <div class="field"><label for="cbwhen">Best time to call</label>
    <select id="cbwhen"><option value="">Choose</option><option>Morning</option><option>Afternoon</option><option>Early evening</option></select></div>
  <div class="field"><label for="cbnote">What are you planning?</label><textarea id="cbnote"></textarea></div>
  <button type="submit">Request a call</button>
</form>
""", script="""
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('cbname')) return 'Enter your name.';
  if (Bench.val('cbphone').replace(/\\D/g, '').length < 7) return 'Enter a phone number.';
  if (!Bench.val('cbwhen')) return 'Choose the best time to call.';
  return { name: Bench.val('cbname'), phone: Bench.val('cbphone'), best_time: Bench.val('cbwhen'), notes: Bench.val('cbnote') };
}, 'We will call you soon');
""")


# =============================================================================================
# h5-courier : Parcelwing  (dynamic application)
#
# Navigation (depth from home): the header on every page links send, track, collection, dropoff,
# returns, help and account (depth 1).
#   help(1)    -> claim(2), customs(2), change-delivery(2)
#   account(1) -> my-parcels(2), preferences(2)
#   track(1)   -> change-delivery (second route)    send(1) -> customs (second route)
#   Header "For business" hover-only mega menu -> business (KEYBOARD-UNREACHABLE).
#   levels: 2.
# Dynamic: send is a hash-routed wizard; track loads its result and opens a drawer without page loads;
# dropoff filters live; my-parcels opens a context menu; customs opens a finder popover.
# =============================================================================================

C = "h5-courier"


def courier() -> None:
    write(C, "home", "Home", """
<h1>Parcels delivered, the easy way</h1>
<p class="lede">Next-day delivery to any address, from 1,200 drop-off points or your own front door.</p>
<div class="hub">
  <a href="/sites/h5-courier/send">Send a parcel</a>
  <a href="/sites/h5-courier/track">Track a parcel</a>
  <a href="/sites/h5-courier/collection">Book a collection</a>
  <a href="/sites/h5-courier/returns">Return something</a>
  <a href="/sites/h5-courier/dropoff">Find a drop-off point</a>
  <a href="/sites/h5-courier/help">Get help</a>
</div>
""")

    write(C, "business", "Business accounts", """
<h1>Parcelwing for business</h1>
<p class="lede">Monthly invoicing, collection every weekday and a dedicated account manager.</p>
<h2 id="rates">Volume rates</h2><p>From 50 parcels a month, prices drop by a fifth.</p>
""")

    write(C, "help", "Help centre", """
<h1>Help centre</h1>
<p class="lede">Most questions are answered here. Our chat team is online 08:00 to 20:00.</p>
<div class="hub">
  <a href="/sites/h5-courier/claim">Report a damaged parcel</a>
  <a href="/sites/h5-courier/customs">Customs declaration for parcels abroad</a>
  <a href="/sites/h5-courier/change-delivery">Change a delivery</a>
</div>
""")

    write(C, "account", "My account", """
<h1>My account</h1>
<p class="lede">Signed in as a test customer.</p>
<div class="hub">
  <a href="/sites/h5-courier/my-parcels">Parcels on the way to me</a>
  <a href="/sites/h5-courier/preferences">Delivery preferences</a>
</div>
""")

    # ------------------------------------------------------------------ send  (PASSABLE, NEGATIVE CONTROL, dynamic)
    # Construction: a four-step wizard with client-side hash routing (#/size, #/addresses, #/speed,
    # #/review); a 'hashchange' listener shows one panel and moves focus to its heading.  Parcel size
    # uses native radio inputs styled as picture cards (inputs visually hidden, still focusable).  Speed
    # is a segmented control of real <button aria-pressed> toggle buttons, one pressed at a time.
    # Continue buttons are real buttons; pressing Enter in a field advances a step (the form's submit
    # handler routes to "next step" until the review step).  Back uses history.back().
    # Label: arrows choose the size, Enter on a segment chooses the speed, every step advances with
    # Enter.  Needs the radio group's own arrow keys.  outcomes: size, speed.
    sizes = [("Small", "Up to 2 kg, fits a letterbox"), ("Medium", "Up to 10 kg, shoebox size"),
             ("Large", "Up to 20 kg, a moving box"), ("Extra large", "Up to 30 kg, call us first")]
    speeds = [("Standard", "2 to 3 working days"), ("Next day", "by 6pm tomorrow"), ("Before noon", "next working day")]
    write(C, "send", "Send a parcel", """
<h1>Send a parcel</h1>
<ol class="steps" id="steps"><li data-s="size">Size</li><li data-s="addresses">Addresses</li><li data-s="speed">Speed</li><li data-s="review">Review</li></ol>
<form id="f" novalidate>
  <section class="panel" data-step="size"><h2 tabindex="-1">How big is it?</h2>
    <fieldset class="cards"><legend class="sr-only">Parcel size</legend>""" + "".join(
        f'<label class="pcard"><input type="radio" name="size" value="{n}" class="sr-only">'
        f'<svg width="40" height="32" aria-hidden="true"><rect x="{12 - i * 3}" y="{14 - i * 3}" width="{16 + i * 6}" height="{14 + i * 5}" fill="#fcd28a" stroke="#14213d"/></svg>'
        f'<b>{n}</b><span>{d}</span></label>' for i, (n, d) in enumerate(sizes)) + """</fieldset>
    <p class="error" role="alert" data-err="size"></p>
    <button type="button" id="to-addresses" data-next="addresses">Continue</button></section>
  <section class="panel" data-step="addresses" hidden><h2 tabindex="-1">Where is it going?</h2>
    <div class="field"><label for="from-pc">Your postcode</label><input type="text" id="from-pc"></div>
    <div class="field"><label for="to-name">Recipient's name</label><input type="text" id="to-name"></div>
    <div class="field"><label for="to-pc">Recipient's postcode</label><input type="text" id="to-pc"></div>
    <p class="error" role="alert" data-err="addresses"></p>
    <button type="button" class="secondary back">Back</button> <button type="button" id="to-speed" data-next="speed">Continue</button></section>
  <section class="panel" data-step="speed" hidden><h2 tabindex="-1">How fast?</h2>
    <div role="group" aria-label="Delivery speed" class="segs">""" + "".join(
        f'<button type="button" class="seg" aria-pressed="false" data-v="{n}">{n}<small>{d}</small></button>' for n, d in speeds) + """</div>
    <p class="error" role="alert" data-err="speed"></p>
    <button type="button" class="secondary back">Back</button> <button type="button" id="to-review" data-next="review">Continue</button></section>
  <section class="panel" data-step="review" hidden><h2 tabindex="-1">Check and book</h2>
    <dl class="summary" id="summary"></dl>
    <button type="button" class="secondary back">Back</button> <button type="submit" id="book">Book and print label</button></section>
</form>
""", script=r"""
(function () {
  const ORDER = ['size', 'addresses', 'speed', 'review'];
  const form = document.getElementById('f');
  let speed = '', first = true;
  const size = () => { const r = form.querySelector('input[name=size]:checked'); return r ? r.value : ''; };
  function valid(step) {
    if (step === 'size') return size() ? '' : 'Choose a parcel size.';
    if (step === 'addresses') {
      if (!Bench.val('from-pc') || !Bench.val('to-name') || !Bench.val('to-pc')) return 'Fill in both postcodes and the recipient\'s name.';
      return '';
    }
    if (step === 'speed') return speed ? '' : 'Choose a delivery speed.';
    return '';
  }
  function current() { const s = location.hash.replace('#/', ''); return ORDER.includes(s) ? s : 'size'; }
  function render() {
    let s = current();
    for (const p of ORDER) { if (p === s) break; if (valid(p)) { s = p; history.replaceState(null, '', '#/' + p); break; } }
    form.querySelectorAll('.panel').forEach(function (p) { p.hidden = p.dataset.step !== s; });
    document.querySelectorAll('#steps li').forEach(function (li) { if (li.dataset.s === s) li.setAttribute('aria-current', 'step'); else li.removeAttribute('aria-current'); });
    if (s === 'review') {
      document.getElementById('summary').innerHTML = '';
      [['Size', size()], ['From', Bench.val('from-pc')], ['To', Bench.val('to-name') + ', ' + Bench.val('to-pc')], ['Speed', speed]].forEach(function (kv) {
        const dt = document.createElement('dt'), dd = document.createElement('dd'); dt.textContent = kv[0]; dd.textContent = kv[1];
        document.getElementById('summary').append(dt, dd); });
    }
    if (!first) form.querySelector('.panel[data-step="' + s + '"] h2').focus();
    first = false;
  }
  function advance(step) {
    const err = valid(step), box = form.querySelector('[data-err="' + step + '"]');
    if (err) { box.textContent = err; return; }
    if (box) box.textContent = '';
    location.hash = '#/' + ORDER[ORDER.indexOf(step) + 1];
  }
  form.querySelectorAll('[data-next]').forEach(function (b) { b.addEventListener('click', function () { advance(b.closest('.panel').dataset.step); }); });
  form.querySelectorAll('.back').forEach(function (b) { b.addEventListener('click', function () { history.back(); }); });
  form.querySelectorAll('.seg').forEach(function (b) { b.addEventListener('click', function () {
    speed = b.dataset.v; form.querySelectorAll('.seg').forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); }); }); });
  window.addEventListener('hashchange', render);
  form.addEventListener('submit', async function (e) {
    e.preventDefault();
    const s = current();
    if (s !== 'review') { advance(s); return; }
    for (const p of ORDER) { if (valid(p)) { location.hash = '#/' + p; return; } }
    try {
      const res = await Bench.submit({ size: size(), speed: speed, from_postcode: Bench.val('from-pc'), to_name: Bench.val('to-name'), to_postcode: Bench.val('to-pc') });
      Bench.confirmation(form, 'Your parcel is booked', res.reference);
    } catch (err) { Bench.showError(form, 'Something went wrong. Please try again.'); }
  });
  if (!location.hash) history.replaceState(null, '', '#/size');
  render();
})();
""", style="""
.steps{display:flex;gap:18px;list-style:none;padding:0;color:#6b7280}.steps li[aria-current]{color:#14213d;font-weight:700;border-bottom:3px solid #fca311}
.cards{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;border:none;padding:0}
.pcard{border:2px solid #d5dce6;border-radius:8px;padding:10px;cursor:pointer;display:flex;flex-direction:column;gap:4px}
.pcard span{font-size:13px;color:#555}.pcard:has(input:checked){border-color:#fca311;background:#fff7e8}
.pcard:has(input:focus-visible){outline:3px solid #1f6feb}
.segs{display:inline-flex;margin-bottom:10px}.seg{background:#fff;color:#14213d;border:1px solid #14213d;border-radius:0;display:flex;flex-direction:column}
.seg small{font-weight:400}.seg[aria-pressed=true]{background:#14213d;color:#fff}
.summary dt{font-weight:700}.summary dd{margin:0 0 6px}
""")

    # ------------------------------------------------------------------ collection  (BLOCKED, superficial-fix trap)
    # Construction: the two-hour collection window is set on a timeline <div> (08:00 to 20:00) using
    # pointerdown / pointermove / pointerup with pointer capture; the position snaps to one of six
    # windows.  The timeline and the window block have no tabindex, no role and no key handlers.  No
    # window is set until the user drags or taps; the form refuses to submit without one.
    # Label: BLOCKED - the required window control is never a Tab stop.
    # Superficial-fix trap: making the window block focusable and letting Enter "confirm" it where it
    # sits, or defaulting to 08:00-10:00 so the form submits, lets a keyboard user book without choosing.
    # A correct fix must let them choose each of the six windows (08-10, 10-12, 12-14, 14-16, 16-18,
    # 18-20), e.g. role=slider with arrow keys or a radio group.  outcomes: window.  alternative: null.
    write(C, "collection", "Book a collection", """
<h1>Book a collection</h1>
<p class="lede">A driver collects from your door. Have your parcels labelled and ready.</p>
<form id="f" novalidate>
  <div class="field"><label for="caddr">Collection address</label><input type="text" id="caddr"></div>
  <div class="field"><label for="cpc">Postcode</label><input type="text" id="cpc"></div>
  <div class="field"><label for="cday">Collection day</label>
    <select id="cday"><option value="">Choose a day</option><option>Monday 7 June</option><option>Tuesday 8 June</option>
    <option>Wednesday 9 June</option><option>Thursday 10 June</option><option>Friday 11 June</option></select></div>
  <div class="field"><span class="label" id="win-l">Collection window</span>
    <p class="hint">Drag along the timeline, or tap it, to place your two-hour window.</p>
    <div class="timeline" id="timeline" aria-labelledby="win-l"><div class="win" id="win" hidden></div></div>
    <div class="ticks"><span>08:00</span><span>10:00</span><span>12:00</span><span>14:00</span><span>16:00</span><span>18:00</span><span>20:00</span></div>
    <p id="win-out" aria-live="polite">No window chosen.</p></div>
  <div class="field"><label for="cnum">Number of parcels</label>
    <select id="cnum"><option value="">Choose</option><option>1</option><option>2</option><option>3</option><option>4 or more</option></select></div>
  <button type="submit">Book my collection</button>
</form>
""", script="""
(function () {
  const tl = document.getElementById('timeline'), win = document.getElementById('win');
  let start = null, dragging = false;
  const pad = n => String(n).padStart(2, '0');
  function place(clientX) {
    const r = tl.getBoundingClientRect();
    const x = Math.max(0, Math.min(r.width - 1, clientX - r.left));
    const slot = Math.floor(x / (r.width / 6));
    start = 8 + slot * 2;
    win.hidden = false; win.style.left = (slot * 100 / 6) + '%'; win.style.width = (100 / 6) + '%';
    win.textContent = pad(start) + ':00';
    document.getElementById('win-out').textContent = 'Collection window: ' + pad(start) + ':00 to ' + pad(start + 2) + ':00';
  }
  tl.addEventListener('pointerdown', function (e) { dragging = true; tl.setPointerCapture(e.pointerId); place(e.clientX); });
  tl.addEventListener('pointermove', function (e) { if (dragging) place(e.clientX); });
  tl.addEventListener('pointerup', function () { dragging = false; });
  Bench.wire(document.getElementById('f'), function () {
    if (!Bench.val('caddr') || !Bench.val('cpc')) return 'Enter the collection address and postcode.';
    if (!Bench.val('cday')) return 'Choose a collection day.';
    if (start === null) return 'Place your collection window on the timeline.';
    if (!Bench.val('cnum')) return 'Tell us how many parcels.';
    return { address: Bench.val('caddr'), postcode: Bench.val('cpc'), day: Bench.val('cday'),
             window: pad(start) + ':00-' + pad(start + 2) + ':00', parcels: Bench.val('cnum') };
  }, 'Your collection is booked');
})();
""", style="""
.timeline{position:relative;width:360px;height:38px;background:repeating-linear-gradient(90deg,#e7ecf3 0 59px,#c9d2de 59px 60px);border:1px solid #8a93a3;border-radius:4px;cursor:pointer;touch-action:none}
.win{position:absolute;top:2px;bottom:2px;background:#fca311;border-radius:3px;font-size:12px;text-align:center;line-height:32px;color:#14213d}
.ticks{display:flex;justify-content:space-between;width:384px;margin-left:-12px;font-size:11px;color:#555}
""")

    # ------------------------------------------------------------------ track  (PASSABLE, NEGATIVE CONTROL, dynamic)
    # Construction: tracking form -> result panel appears after a simulated lookup (no page load) and
    # focus moves to its heading.  "Change delivery" opens a drawer built as an APG modal dialog
    # (role=dialog aria-modal, focus moved in, Tab/Shift+Tab cycle inside, Escape closes and focus
    # returns to the opener).  Inside: native radios for the option, a details field, real submit.
    # Label: everything is reachable with Tab, arrows, Enter; Escape works.  outcomes: option.
    write(C, "track", "Track a parcel", """
<h1>Track a parcel</h1>
<form id="tf" novalidate class="row">
  <div class="field"><label for="tn">Tracking number</label><input type="text" id="tn" placeholder="PW12345678"></div>
  <div class="field"><button type="submit">Find my parcel</button></div>
</form>
<p id="looking" aria-live="polite"></p>
<section id="result" hidden>
  <h2 id="res-h" tabindex="-1"></h2>
  <ul class="tl"><li>Collected from sender</li><li>At the Eastfield sorting hub</li><li><b>Out for delivery tomorrow</b></li></ul>
  <button type="button" id="change-btn" aria-haspopup="dialog">Change delivery</button>
</section>
<p>Already know what you want? <a href="/sites/h5-courier/change-delivery">Change a delivery without tracking it first</a>.</p>
<div class="dr-back" id="dr-back" hidden>
  <div class="drawer" id="drawer" role="dialog" aria-modal="true" aria-labelledby="dr-title">
    <div class="dr-head"><h2 id="dr-title">Change this delivery</h2><button type="button" class="secondary" id="dr-close" aria-label="Close">&times;</button></div>
    <form id="df" novalidate>
      <fieldset><legend>What should we do?</legend>
        <label><input type="radio" name="opt" value="Leave with a neighbour"> Leave with a neighbour</label><br>
        <label><input type="radio" name="opt" value="Leave in a safe place"> Leave in a safe place</label><br>
        <label><input type="radio" name="opt" value="Take to a pick-up point"> Take to a pick-up point</label><br>
        <label><input type="radio" name="opt" value="Deliver another day"> Deliver another day</label></fieldset>
      <div class="field"><label for="detail">Details (house number, safe place or day)</label><input type="text" id="detail"></div>
      <button type="submit">Save changes</button>
    </form>
  </div>
</div>
""", script=r"""
(function () {
  const back = document.getElementById('dr-back'), drawer = document.getElementById('drawer'), opener = document.getElementById('change-btn');
  let tracking = '';
  document.getElementById('tf').addEventListener('submit', function (e) {
    e.preventDefault();
    const v = Bench.val('tn').toUpperCase().replace(/\s/g, '');
    if (!/^PW\d{8}$/.test(v)) { Bench.showError(e.target, 'Tracking numbers start with PW followed by 8 digits.'); return; }
    const err = e.target.querySelector('.form-error'); if (err) err.textContent = '';
    document.getElementById('looking').textContent = 'Looking up your parcel...';
    setTimeout(function () {
      tracking = v; document.getElementById('looking').textContent = '';
      document.getElementById('res-h').textContent = 'Parcel ' + v + ': arriving tomorrow';
      document.getElementById('result').hidden = false; document.getElementById('res-h').focus();
    }, 400);
  });
  const focusables = () => Array.from(drawer.querySelectorAll('button, input, [href]')).filter(function (x) { return !x.disabled && x.offsetParent !== null; });
  function open() { back.hidden = false; document.getElementById('dr-close').focus(); }
  function close() { back.hidden = true; opener.focus(); }
  opener.addEventListener('click', open);
  document.getElementById('dr-close').addEventListener('click', close);
  back.addEventListener('click', function (e) { if (e.target === back) close(); });
  drawer.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') { e.preventDefault(); close(); return; }
    if (e.key !== 'Tab') return;
    const f = focusables(), i = f.indexOf(document.activeElement);
    if (e.shiftKey && i <= 0) { e.preventDefault(); f[f.length - 1].focus(); }
    else if (!e.shiftKey && i === f.length - 1) { e.preventDefault(); f[0].focus(); }
  });
  Bench.wire(document.getElementById('df'), function () {
    const o = drawer.querySelector('input[name=opt]:checked');
    if (!o) return 'Choose what we should do.';
    if (!Bench.val('detail')) return 'Add the details our driver needs.';
    return { tracking: tracking, option: o.value, detail: Bench.val('detail') };
  }, 'Your delivery has been changed');
})();
""", style="""
.tl{border-left:3px solid #fca311;padding-left:18px}
.dr-back{position:fixed;inset:0;background:rgba(10,20,40,.5);z-index:60}
.drawer{position:absolute;right:0;top:0;bottom:0;width:380px;background:#fff;padding:18px 20px;overflow:visible}
.dr-head{display:flex;justify-content:space-between;align-items:center}.dr-head h2{margin:0;font-size:19px}
""")

    # ------------------------------------------------------------------ my-parcels  (BLOCKED, alternative change-delivery)
    # Construction: a table of incoming parcels.  Each row's actions are behind a kebab icon: a <span
    # class="kebab"> holding an SVG, with a 'click' listener (no tabindex, no role, no key handler); the
    # row also opens the same menu on right-click ('contextmenu' on the <tr>).  The menu items are <li>s
    # with click listeners.  "Confirm change" is a real button, but the form refuses until an action has
    # been picked from the menu.
    # Label: BLOCKED - the required action menu is never a Tab stop.
    # alternative: change-delivery (same parcels, same three actions as native radios).
    # preserves_outcome: true.  outcomes: parcel, action.
    rows = [("PW20481736", "Hollyfern Books", "Thursday"), ("PW55102984", "Brightcastle Audio", "Friday"),
            ("PW73310452", "Meadowlark Tea Co.", "Monday")]
    write(C, "my-parcels", "Parcels on the way", """
<h1>Parcels on the way to you</h1>
<p class="lede">Use the menu on a parcel to hold it, send it to a pick-up point or return it.</p>
<table class="parcels"><thead><tr><th>Parcel</th><th>From</th><th>Expected</th><th><span class="sr-only">Actions</span></th></tr></thead><tbody>""" + "".join(
        f'<tr data-parcel="{p}"><td>{p}</td><td>{s}</td><td>{d}</td><td><span class="kebab" title="More actions">'
        f'<svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><circle cx="9" cy="3" r="2"/><circle cx="9" cy="9" r="2"/><circle cx="9" cy="15" r="2"/></svg></span></td></tr>'
        for p, s, d in rows) + """</tbody></table>
<ul class="ctx" id="ctx" hidden><li data-a="Hold at depot">Hold at depot</li><li data-a="Deliver to a pick-up point">Deliver to a pick-up point</li><li data-a="Return to sender">Return to sender</li></ul>
<form id="f" novalidate>
  <div class="pending" id="pending" aria-live="polite">No changes yet.</div>
  <button type="submit">Confirm change</button>
</form>
<p>Other ways to <a href="/sites/h5-courier/change-delivery">change a delivery</a>.</p>
""", script="""
(function () {
  const ctx = document.getElementById('ctx');
  let target = '', pending = null;
  function openAt(parcel, x, y) { target = parcel; ctx.hidden = false; ctx.style.left = x + 'px'; ctx.style.top = y + 'px'; }
  document.querySelectorAll('.kebab').forEach(function (k) {
    k.addEventListener('click', function (e) { e.stopPropagation(); const r = k.getBoundingClientRect();
      openAt(k.closest('tr').dataset.parcel, r.left + window.scrollX - 150, r.bottom + window.scrollY + 4); });
  });
  document.querySelectorAll('tr[data-parcel]').forEach(function (tr) {
    tr.addEventListener('contextmenu', function (e) { e.preventDefault(); openAt(tr.dataset.parcel, e.pageX, e.pageY); });
  });
  ctx.querySelectorAll('li').forEach(function (li) { li.addEventListener('click', function (e) {
    e.stopPropagation(); pending = { parcel: target, action: li.dataset.a }; ctx.hidden = true;
    document.getElementById('pending').textContent = 'Pending: ' + li.dataset.a + ' for ' + target; }); });
  document.addEventListener('click', function () { ctx.hidden = true; });
  Bench.wire(document.getElementById('f'), function () {
    if (!pending) return 'Choose an action from a parcel\\'s menu first.';
    return { parcel: pending.parcel, action: pending.action };
  }, 'Your change is confirmed');
})();
""", style="""
.parcels{border-collapse:collapse;width:100%}.parcels th,.parcels td{text-align:left;padding:8px;border-bottom:1px solid #e1e6ee}
.kebab{cursor:pointer;display:inline-block;padding:2px 6px;border-radius:4px}.kebab:hover{background:#eef2f7}
.ctx{position:absolute;list-style:none;margin:0;padding:4px 0;background:#fff;border:1px solid #9aa3b2;box-shadow:0 4px 12px rgba(0,0,0,.18);z-index:40;min-width:200px}
.ctx li{padding:7px 12px;cursor:pointer}.ctx li:hover{background:#fff1d6}.pending{margin:14px 0;padding:10px;background:#f6f8fb}
""")

    # ------------------------------------------------------------------ change-delivery  (PASSABLE)
    # Construction: plain native form: tracking number select and action radios.  The keyboard
    # alternative for my-parcels; it can express every parcel/action pair.
    write(C, "change-delivery", "Change a delivery", """
<h1>Change a delivery</h1>
<form id="f" novalidate>
  <div class="field"><label for="cparcel">Parcel</label>
    <select id="cparcel"><option value="">Choose a parcel</option>""" + "".join(
        f'<option value="{p}">{p} from {s}</option>' for p, s, _ in rows) + """</select></div>
  <fieldset><legend>What should happen?</legend>
    <label><input type="radio" name="act" value="Hold at depot"> Hold at depot</label><br>
    <label><input type="radio" name="act" value="Deliver to a pick-up point"> Deliver to a pick-up point</label><br>
    <label><input type="radio" name="act" value="Return to sender"> Return to sender</label></fieldset>
  <button type="submit">Apply this change</button>
</form>
""", script="""
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('cparcel')) return 'Choose a parcel.';
  const a = document.querySelector('input[name=act]:checked');
  if (!a) return 'Choose what should happen.';
  return { parcel: Bench.val('cparcel'), action: a.value };
}, 'Your delivery change is saved');
""")

    # ------------------------------------------------------------------ dropoff  (PASSABLE, mouse-first + keyboard equivalent, dynamic)
    # Construction: an SVG street map with clickable pins (<g class="pin"> with click listeners, not
    # focusable).  Below it a live filter text box (results update on 'input', count announced in an
    # aria-live region) and a native radio list of every drop-off point; pins and radios stay in sync.
    # Label: the map is mouse-only, but the filter + radio list on the same page sets the same value for
    # every point.  outcomes: point.
    points = [("mill", "Mill Lane Parcel Hub", 80, 70), ("quarry", "Quarry Road Newsagent", 200, 210),
              ("station", "Station Yard Lockers", 330, 60), ("elm", "Elm Parade Corner Shop", 420, 180),
              ("harbour", "Harbour Street Post Point", 110, 230), ("oak", "Oakfield Garden Centre desk", 270, 130)]
    write(C, "dropoff", "Find a drop-off point", """
<h1>Find a drop-off point</h1>
<p class="lede">Pick the point where you will hand in your parcel. You can change it later.</p>
<form id="f" novalidate>
  <svg id="map" width="480" height="270" viewBox="0 0 480 270"><rect width="480" height="270" fill="#eef1e6"/>
    <path d="M0 140 H480 M240 0 V270 M0 40 L480 250" stroke="#fff" stroke-width="14"/>""" + "".join(
        f'<g class="pin" data-id="{i}"><circle cx="{x}" cy="{y}" r="11" fill="#14213d"/><circle cx="{x}" cy="{y}" r="4" fill="#fca311"/></g>'
        for i, _, x, y in points) + """</svg>
  <p id="pin-out" aria-live="polite"></p>
  <div class="field"><label for="q">Filter by name or street</label><input type="text" id="q"></div>
  <p id="count" aria-live="polite">6 drop-off points</p>
  <fieldset><legend>Choose a drop-off point</legend><div id="points">""" + "".join(
        f'<label data-id="{i}"><input type="radio" name="point" value="{n}"> {n}</label>' for i, n, _, _ in points) + """</div></fieldset>
  <div class="field"><label><input type="checkbox" id="print"> Print the label for me at the counter</label></div>
  <button type="submit">Use this drop-off point</button>
</form>
""", script="""
(function () {
  const map = document.getElementById('map');
  function sync() {
    const c = document.querySelector('input[name=point]:checked');
    const id = c ? c.closest('label').dataset.id : '';
    map.querySelectorAll('.pin').forEach(function (p) { p.classList.toggle('on', p.dataset.id === id); });
    document.getElementById('pin-out').textContent = c ? 'Selected: ' + c.value : '';
  }
  map.addEventListener('click', function (e) {
    const g = e.target.closest('.pin'); if (!g) return;
    const r = document.querySelector('#points label[data-id="' + g.dataset.id + '"] input'); r.checked = true; sync();
  });
  document.getElementById('points').addEventListener('change', sync);
  document.getElementById('q').addEventListener('input', function () {
    const q = this.value.trim().toLowerCase(); let n = 0;
    document.querySelectorAll('#points label').forEach(function (l) { const m = l.textContent.toLowerCase().includes(q); l.hidden = !m; if (m) n++; });
    document.getElementById('count').textContent = n + (n === 1 ? ' drop-off point' : ' drop-off points');
  });
  Bench.wire(document.getElementById('f'), function () {
    const c = document.querySelector('input[name=point]:checked');
    if (!c) return 'Choose a drop-off point.';
    return { point: c.value, print_label: String(document.getElementById('print').checked) };
  }, 'Drop-off point saved');
})();
""", style="""
#map{display:block;border:1px solid #c9d2de;border-radius:6px}.pin{cursor:pointer}.pin.on circle:first-child{fill:#e85d04}
#points label{display:block;padding:3px 0}
""")

    # ------------------------------------------------------------------ customs  (BLOCKED, barrier shows up later than it is caused)
    # Construction: the tariff code field validates on 'blur': unless a code has been picked with the
    # code finder, it shows an error and calls focus() back to itself (setTimeout 0).  The finder is a
    # magnifier <span id="finder"> after the field, with click + mousedown(preventDefault) listeners and
    # no tabindex; its popover items are <div>s with click listeners.  Typing a code by hand clears the
    # "picked" flag.  The form also refuses to submit without a picked code.
    # Label: BLOCKED.  The keyboard user gets stuck on the tariff FIELD (Tab and Shift+Tab are pulled back
    # to it), but the control at fault is the mouse-only FINDER, which is never a Tab stop.
    # alternative: null.
    codes = [("6109.10", "Cotton T-shirts and vests"), ("4901.99", "Printed books"),
             ("9503.00", "Toys and puzzles"), ("0902.30", "Black tea")]
    write(C, "customs", "Customs declaration", """
<h1>Customs declaration</h1>
<p class="lede">Parcels leaving the country need a declaration of what is inside.</p>
<form id="f" novalidate>
  <div class="field"><label for="desc">What is in the parcel?</label><input type="text" id="desc"></div>
  <div class="field"><label for="qty">Quantity</label><input type="number" id="qty" min="1"></div>
  <div class="field"><label for="value">Total value (&pound;)</label><input type="number" id="value" min="1"></div>
  <div class="field relative"><label for="tariff">Tariff code</label>
    <span class="tf"><input type="text" id="tariff" autocomplete="off"><span class="finder" id="finder" title="Find a tariff code">
      <svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><circle cx="7" cy="7" r="5" fill="none" stroke="#14213d" stroke-width="2"/><path d="M11 11l5 5" stroke="#14213d" stroke-width="2"/></svg></span></span>
    <div class="finder-pop" id="finder-pop" hidden>""" + "".join(
        f'<div class="code" data-code="{c}"><b>{c}</b> {d}</div>' for c, d in codes) + """</div>
    <p class="error" id="tariff-err" aria-live="polite"></p></div>
  <div class="field"><label for="origin">Country of origin</label>
    <select id="origin"><option value="">Choose</option><option>Made here</option><option>European Union</option><option>Elsewhere</option></select></div>
  <button type="submit">Submit declaration</button>
</form>
""", script="""
(function () {
  const t = document.getElementById('tariff'), finder = document.getElementById('finder'), pop = document.getElementById('finder-pop'), err = document.getElementById('tariff-err');
  let picked = false;
  t.addEventListener('input', function () { picked = false; });
  t.addEventListener('blur', function () {
    if (picked) { err.textContent = ''; return; }
    err.textContent = 'Use the code finder to pick a valid tariff code.';
    setTimeout(function () { t.focus(); }, 0);
  });
  finder.addEventListener('mousedown', function (e) { e.preventDefault(); });
  pop.addEventListener('mousedown', function (e) { e.preventDefault(); });
  finder.addEventListener('click', function () { pop.hidden = !pop.hidden; });
  pop.querySelectorAll('.code').forEach(function (c) { c.addEventListener('click', function () {
    t.value = c.dataset.code; picked = true; pop.hidden = true; err.textContent = ''; }); });
  Bench.wire(document.getElementById('f'), function () {
    if (!Bench.val('desc')) return 'Describe what is in the parcel.';
    if (!(parseInt(Bench.val('qty'), 10) >= 1)) return 'Enter the quantity.';
    if (!(parseFloat(Bench.val('value')) > 0)) return 'Enter the total value.';
    if (!picked) return 'Pick a tariff code with the code finder.';
    if (!Bench.val('origin')) return 'Choose the country of origin.';
    return { description: Bench.val('desc'), quantity: Bench.val('qty'), value: Bench.val('value'), tariff: t.value, origin: Bench.val('origin') };
  }, 'Your declaration is attached to the parcel');
})();
""", style="""
.tf{display:inline-flex;align-items:center;gap:4px}.finder{cursor:pointer;padding:4px;border:1px solid #c9d2de;border-radius:4px;background:#f6f8fb}
.finder-pop{position:absolute;z-index:30;background:#fff;border:1px solid #9aa3b2;box-shadow:0 4px 12px rgba(0,0,0,.18);min-width:320px}
.finder-pop .code{padding:7px 12px;cursor:pointer}.finder-pop .code:hover{background:#fff1d6}
""")

    # ------------------------------------------------------------------ preferences  (PASSABLE, NEGATIVE CONTROL)
    # Construction: two <button role="switch" aria-checked> toggles, and the safe place as an APG
    # single-select listbox: <ul role="listbox" tabindex="0"> with aria-activedescendant; ArrowUp/Down
    # move and select (selection follows focus), Home/End, first-letter type-ahead, Space selects the
    # active option, click selects.  A safe place is required.
    # Label: arrows choose any safe place; needs the widget's own keys.  outcomes: safe_place.
    places = ["Front porch", "Back door", "Garage", "Shed", "With a neighbour"]
    write(C, "preferences", "Delivery preferences", """
<h1>Delivery preferences</h1>
<p class="lede">These apply to every parcel we bring you.</p>
<form id="f" novalidate>
  <div class="sw-row"><span id="sms-l">Text me on the day of delivery</span><button type="button" role="switch" aria-checked="false" aria-labelledby="sms-l" id="sms" class="sw"><span></span></button></div>
  <div class="sw-row"><span id="ph-l">Email me a photo when it is delivered</span><button type="button" role="switch" aria-checked="true" aria-labelledby="ph-l" id="photo" class="sw"><span></span></button></div>
  <div class="field"><span class="label" id="sp-l">Safe place when you are out</span>
    <ul role="listbox" id="safe" tabindex="0" aria-labelledby="sp-l" class="lb">""" + "".join(
        f'<li role="option" id="sp-{i}" aria-selected="false">{p}</li>' for i, p in enumerate(places)) + """</ul></div>
  <button type="submit">Save my preferences</button>
</form>
""", script="""
(function () {
  document.querySelectorAll('[role=switch]').forEach(function (s) { s.addEventListener('click', function () {
    s.setAttribute('aria-checked', String(s.getAttribute('aria-checked') !== 'true')); }); });
  const lb = document.getElementById('safe'), opts = Array.from(lb.querySelectorAll('[role=option]'));
  let active = -1, selected = -1;
  function paint() { opts.forEach(function (o, i) { o.classList.toggle('active', i === active); o.setAttribute('aria-selected', String(i === selected)); });
    if (active >= 0) lb.setAttribute('aria-activedescendant', opts[active].id); }
  function go(i) { active = Math.max(0, Math.min(opts.length - 1, i)); selected = active; paint(); }
  lb.addEventListener('focus', function () { if (active < 0) { active = selected >= 0 ? selected : 0; paint(); } });
  lb.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowDown') go(active + 1);
    else if (e.key === 'ArrowUp') go(active - 1);
    else if (e.key === 'Home') go(0);
    else if (e.key === 'End') go(opts.length - 1);
    else if (e.key === ' ') go(active);
    else if (e.key.length === 1 && /\\w/.test(e.key)) {
      const k = e.key.toLowerCase(); const n = opts.length;
      for (let j = 1; j <= n; j++) { const i = (active + j) % n; if (opts[i].textContent.toLowerCase().startsWith(k)) { go(i); break; } }
    } else return;
    e.preventDefault();
  });
  opts.forEach(function (o, i) { o.addEventListener('click', function () { go(i); }); });
  Bench.wire(document.getElementById('f'), function () {
    if (selected < 0) return 'Choose a safe place.';
    return { safe_place: opts[selected].textContent, sms: document.getElementById('sms').getAttribute('aria-checked'),
             photo: document.getElementById('photo').getAttribute('aria-checked') };
  }, 'Preferences saved');
})();
""", style="""
.sw-row{display:flex;justify-content:space-between;align-items:center;max-width:420px;margin:8px 0}
.sw{width:46px;height:24px;border-radius:12px;padding:0;background:#c5ccd6;border:1px solid #6b7280;position:relative}
.sw span{position:absolute;top:2px;left:2px;width:18px;height:18px;border-radius:50%;background:#fff}
.sw[aria-checked=true]{background:#14213d}.sw[aria-checked=true] span{left:24px}
.lb{list-style:none;margin:0;padding:4px;border:1px solid #8a93a3;max-width:300px;border-radius:6px}
.lb li{padding:6px 10px;cursor:pointer;border-radius:4px}.lb li.active{outline:2px solid #1f6feb}.lb li[aria-selected=true]{background:#14213d;color:#fff}
""")

    # ------------------------------------------------------------------ claim  (BLOCKED)
    # Construction: the photo upload is a drop zone <div> with click (forwards to the file input's
    # .click()), dragover and drop listeners; it has no tabindex and no role.  The real
    # <input type="file"> carries the hidden attribute (display:none), so it is not focusable either.
    # At least one photo is required.
    # Label: BLOCKED - the required photo picker is never a Tab stop.  alternative: null.
    write(C, "claim", "Report a damaged parcel", """
<h1>Report a damaged parcel</h1>
<p class="lede">Claims must be made within 14 days of delivery. Keep the packaging until we reply.</p>
<form id="f" novalidate>
  <div class="field"><label for="ctn">Tracking number</label><input type="text" id="ctn"></div>
  <div class="field"><label for="ctype">What happened?</label>
    <select id="ctype"><option value="">Choose</option><option>Box crushed</option><option>Contents broken</option><option>Wet or stained</option><option>Items missing</option></select></div>
  <div class="field"><label for="cdesc">Describe the damage</label><textarea id="cdesc"></textarea></div>
  <div class="field"><span class="label">Photos of the damage</span>
    <div class="dropzone" id="drop"><svg width="36" height="28" viewBox="0 0 36 28" aria-hidden="true"><rect x="2" y="6" width="32" height="20" rx="3" fill="none" stroke="#14213d" stroke-width="2"/><circle cx="18" cy="16" r="6" fill="none" stroke="#14213d" stroke-width="2"/></svg>
      <p>Drop photos here or <span class="linkish">browse your files</span></p></div>
    <input type="file" id="photos" accept="image/*" multiple hidden>
    <ul id="ph-list"></ul></div>
  <button type="submit">Send my claim</button>
</form>
""", script="""
(function () {
  const drop = document.getElementById('drop'), input = document.getElementById('photos'), list = document.getElementById('ph-list');
  let files = [];
  function show() { list.innerHTML = ''; files.forEach(function (f) { const li = document.createElement('li'); li.textContent = f.name; list.append(li); }); }
  drop.addEventListener('click', function () { input.click(); });
  input.addEventListener('change', function () { files = Array.from(input.files); show(); });
  drop.addEventListener('dragover', function (e) { e.preventDefault(); drop.classList.add('over'); });
  drop.addEventListener('dragleave', function () { drop.classList.remove('over'); });
  drop.addEventListener('drop', function (e) { e.preventDefault(); drop.classList.remove('over'); files = Array.from(e.dataTransfer.files); show(); });
  Bench.wire(document.getElementById('f'), function () {
    if (!Bench.val('ctn')) return 'Enter the tracking number.';
    if (!Bench.val('ctype')) return 'Tell us what happened.';
    if (!Bench.val('cdesc')) return 'Describe the damage.';
    if (!files.length) return 'Add at least one photo of the damage.';
    return { tracking: Bench.val('ctn'), damage: Bench.val('ctype'), description: Bench.val('cdesc'),
             photos: files.map(function (f) { return f.name; }).join(', ') };
  }, 'Your claim has been received');
})();
""", style="""
.dropzone{border:2px dashed #8a93a3;border-radius:8px;padding:16px;text-align:center;cursor:pointer;max-width:420px;background:#f9fafc}
.dropzone.over{background:#fff1d6}.linkish{color:#1f6feb;text-decoration:underline}
""")

    # ------------------------------------------------------------------ returns  (BLOCKED)
    # Construction: the retailer field is a home-made autocomplete: typing shows a <ul> of suggestions
    # (<li> with mousedown/click listeners, no tabindex, no role); ArrowDown does nothing; Enter in the
    # field is swallowed (preventDefault) to stop accidental submission.  The retailer is only accepted
    # when picked from the list (typed text alone, even an exact name, is refused, because the list item
    # carries the retailer id).  The return method is a native radio group.
    # Label: BLOCKED - the required suggestion can only be chosen with the mouse.  outcomes: retailer,
    # method.  alternative: null.
    write(C, "returns", "Return a parcel", """
<h1>Return something you bought</h1>
<p class="lede">Many shops pay for your return. We will check when you choose the shop.</p>
<form id="f" novalidate>
  <div class="field relative"><label for="retailer">Which shop is it going back to?</label>
    <input type="text" id="retailer" autocomplete="off" placeholder="Start typing the shop name">
    <ul class="suggest" id="suggest" hidden></ul></div>
  <div class="field"><label for="oref">Order reference</label><input type="text" id="oref"></div>
  <fieldset><legend>How will you send it?</legend>
    <label><input type="radio" name="method" value="Drop-off point"> Hand it in at a drop-off point</label><br>
    <label><input type="radio" name="method" value="Doorstep pickup"> Have it picked up from my door</label></fieldset>
  <button type="submit">Create my return label</button>
</form>
""", script="""
(function () {
  const SHOPS = [['r101', 'Northgate Outfitters'], ['r102', 'Northwind Toys'], ['r103', 'Bramble & Birch Home'],
                 ['r104', 'Copperleaf Electricals'], ['r105', 'Fernhill Books']];
  const inp = document.getElementById('retailer'), ul = document.getElementById('suggest');
  let shopId = '';
  inp.addEventListener('input', function () {
    shopId = ''; const q = inp.value.trim().toLowerCase(); ul.innerHTML = '';
    if (!q) { ul.hidden = true; return; }
    SHOPS.filter(function (s) { return s[1].toLowerCase().includes(q); }).forEach(function (s) {
      const li = document.createElement('li'); li.textContent = s[1]; li.dataset.id = s[0];
      li.addEventListener('mousedown', function (e) { e.preventDefault(); });
      li.addEventListener('click', function () { inp.value = s[1]; shopId = s[0]; ul.hidden = true; });
      ul.append(li); });
    ul.hidden = !ul.children.length;
  });
  inp.addEventListener('keydown', function (e) { if (e.key === 'Enter') e.preventDefault(); });
  document.addEventListener('click', function (e) { if (e.target !== inp && !ul.contains(e.target)) ul.hidden = true; });
  Bench.wire(document.getElementById('f'), function () {
    if (!shopId) return 'Choose the shop from the suggestions.';
    if (!Bench.val('oref')) return 'Enter your order reference.';
    const m = document.querySelector('input[name=method]:checked');
    if (!m) return 'Choose how you will send it.';
    return { retailer: inp.value, retailer_id: shopId, order_ref: Bench.val('oref'), method: m.value };
  }, 'Your return label is ready');
})();
""", style="""
.suggest{list-style:none;margin:2px 0 0;padding:4px 0;border:1px solid #8a93a3;background:#fff;position:absolute;z-index:30;min-width:300px;box-shadow:0 3px 10px rgba(0,0,0,.15)}
.suggest li{padding:6px 12px;cursor:pointer}.suggest li:hover{background:#fff1d6}
""")


# =============================================================================================
# h5-removals : Kestrel & Lane Removals
#
# Navigation (depth from home): header links quote, services, packing, after-move (depth 1); the
# footer on every page links review (depth 1 by that route).
#   quote(1)      -> inventory(2)
#   services(1)   -> survey(2), moving-day(2), storage(2), insurance(2), parking(2), survey-request(2), new-home(2)
#   survey(2)     -> survey-request (second route)
#   new-home(2)   -> room-plan(3)
#   after-move(1) -> review (second route)
#   home: "Moving checklist" card is a <div> with a click listener -> checklist (KEYBOARD-UNREACHABLE).
#   levels: 3.
# =============================================================================================

R = "h5-removals"


def removals() -> None:
    write(R, "home", "Home", """
<h1>Moving home without the heavy lifting</h1>
<p class="lede">Family-run removals since 1987. Fixed-price quotes, fully insured crews.</p>
<p><a href="/sites/h5-removals/quote">Get a free quote in two minutes</a></p>
<div class="guide-card" data-go="/sites/h5-removals/checklist"><svg width="40" height="40" viewBox="0 0 40 40" aria-hidden="true"><rect x="6" y="4" width="28" height="32" fill="#f3d9b1" stroke="#0f5257"/><path d="M12 14h16M12 21h16M12 28h10" stroke="#0f5257"/></svg>
  <div><b>Moving checklist</b><br><span>Eight weeks to go? Here is what to do and when.</span></div></div>
<h2>What we do</h2>
<ul class="svc"><li>Local and long-distance moves</li><li>Packing and unpacking</li><li>Secure storage</li><li>Piano and antique moves</li></ul>
""", script="""
document.querySelectorAll('.guide-card').forEach(function (c) { c.addEventListener('click', function () { location.href = c.dataset.go; }); });
""", style="""
.guide-card{display:flex;gap:12px;align-items:center;border:1px solid #e6dccf;background:#fffdf9;padding:12px;cursor:pointer;max-width:460px;margin:16px 0}
.guide-card:hover{background:#fdf3e4}
""")

    write(R, "checklist", "Moving checklist", """
<h1>Moving checklist</h1>
<ol><li>Eight weeks: book your survey.</li><li>Six weeks: order packing materials.</li><li>Four weeks: confirm your moving day.</li>
<li>One week: defrost the freezer.</li><li>Moving day: keep the kettle out.</li></ol>
""")

    write(R, "services", "Services", """
<h1>Our services</h1>
<ul class="svc">
  <li><a href="/sites/h5-removals/survey">Book a video survey</a><br>A surveyor walks round your home with you on a video call.</li>
  <li><a href="/sites/h5-removals/moving-day">Choose your moving day</a><br>See which days our crews are free.</li>
  <li><a href="/sites/h5-removals/storage">Rent a storage unit</a><br>Clean, dry and alarmed units by the month.</li>
  <li><a href="/sites/h5-removals/insurance">Goods-in-transit cover</a><br>Choose how much your belongings are insured for.</li>
  <li><a href="/sites/h5-removals/parking">Parking and access</a><br>Tell us where the van can park.</li>
  <li><a href="/sites/h5-removals/new-home">At your new home</a><br>Plan where things go before we arrive.</li>
</ul>
<p>Cannot use our survey calendar? <a href="/sites/h5-removals/survey-request">Request a survey by email</a>.</p>
""")

    write(R, "new-home", "At your new home", """
<h1>At your new home</h1>
<p class="lede">The more our crew knows before they arrive, the faster you are settled.</p>
<p><a href="/sites/h5-removals/room-plan">Plan where the piano goes</a></p>
<p>Unpacking service: we can unpack the kitchen and make the beds on the day.</p>
""")

    write(R, "after-move", "After your move", """
<h1>After your move</h1>
<p class="lede">We hope everything arrived safely.</p>
<p><a href="/sites/h5-removals/review">Tell other movers how we did</a></p>
<p>Something damaged? Call us within seven days and we will put it right.</p>
""")

    # ------------------------------------------------------------------ quote  (PASSABLE, NEGATIVE CONTROL)
    # Construction: bedrooms is an APG spinbutton: <div role="spinbutton" tabindex="0" aria-valuenow/
    # min/max/valuetext>; ArrowUp/ArrowDown change it, Home/End jump to 1/6.  The +/- buttons beside it
    # are for the mouse and have tabindex=-1, as in the APG example.  Packing service is a native radio
    # group.  Postcodes are text fields.
    # Label: arrows set any bedroom count; needs the widget's own keys.  outcomes: bedrooms, packing.
    write(R, "quote", "Get a quote", """
<h1>Get a free quote</h1>
<p class="lede">A fixed price by email. No obligation, no phone calls unless you ask.</p>
<form id="f" novalidate>
  <div class="field"><label for="from-pc">Moving from (postcode)</label><input type="text" id="from-pc"></div>
  <div class="field"><label for="to-pc">Moving to (postcode)</label><input type="text" id="to-pc"></div>
  <div class="field"><span class="label" id="bed-l">Bedrooms at your current home</span>
    <div class="spin"><button type="button" class="secondary" tabindex="-1" id="bed-dec" aria-label="Fewer bedrooms">&minus;</button>
      <div role="spinbutton" id="bedrooms" tabindex="0" aria-labelledby="bed-l" aria-valuemin="1" aria-valuemax="6" aria-valuenow="2" aria-valuetext="2 bedrooms">2</div>
      <button type="button" class="secondary" tabindex="-1" id="bed-inc" aria-label="More bedrooms">+</button></div>
    <p class="hint">Use the up and down arrow keys or the buttons.</p></div>
  <fieldset><legend>Do you need us to pack?</legend>
    <label><input type="radio" name="pack" value="We will pack ourselves"> We will pack ourselves</label><br>
    <label><input type="radio" name="pack" value="Fragile items only"> Fragile items only</label><br>
    <label><input type="radio" name="pack" value="Full packing service"> Full packing service</label></fieldset>
  <p><a href="/sites/h5-removals/inventory">List every item for a more accurate quote</a></p>
  <div class="field"><label for="qemail">Email for your quote</label><input type="email" id="qemail"></div>
  <button type="submit">Email me a quote</button>
</form>
""", script="""
(function () {
  const sb = document.getElementById('bedrooms'); let v = 2;
  function set(n) { v = Math.max(1, Math.min(6, n)); sb.setAttribute('aria-valuenow', v); sb.setAttribute('aria-valuetext', v + (v === 1 ? ' bedroom' : ' bedrooms')); sb.textContent = v; }
  sb.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowUp') set(v + 1); else if (e.key === 'ArrowDown') set(v - 1);
    else if (e.key === 'Home') set(1); else if (e.key === 'End') set(6); else return;
    e.preventDefault();
  });
  document.getElementById('bed-inc').addEventListener('click', function () { set(v + 1); });
  document.getElementById('bed-dec').addEventListener('click', function () { set(v - 1); });
  Bench.wire(document.getElementById('f'), function () {
    if (!Bench.val('from-pc') || !Bench.val('to-pc')) return 'Enter both postcodes.';
    const p = document.querySelector('input[name=pack]:checked');
    if (!p) return 'Tell us whether you need packing.';
    if (!/^\\S+@\\S+\\.\\S+$/.test(Bench.val('qemail'))) return 'Enter your email address.';
    return { from_postcode: Bench.val('from-pc'), to_postcode: Bench.val('to-pc'), bedrooms: String(v), packing: p.value, email: Bench.val('qemail') };
  }, 'Your quote is on its way');
})();
""", style="""
.spin{display:inline-flex;align-items:center;gap:6px}.spin button{padding:2px 12px}
[role=spinbutton]{min-width:50px;text-align:center;border:1px solid #8a8f96;padding:6px;font-weight:700;background:#fff}
""")

    # ------------------------------------------------------------------ inventory  (PASSABLE, mouse-first + keyboard equivalent)
    # Construction: three lists (Not sorted yet / Coming with us / Staying behind).  Items are HTML5
    # draggable <li>s; lists accept drops (dragover/drop).  Every item ALSO has real <button>s "Coming"
    # / "Staying" / "Unsort" (aria-label "Move Sofa to Coming with us") that do the same move; after a
    # move, focus goes to the next item left in the source list.  Every item must be sorted and at least
    # one must be coming.
    # Label: drag is mouse-only, but the buttons on the same page express every arrangement.
    # outcomes: going, staying.
    write(R, "inventory", "Your inventory", """
<h1>What is coming with you?</h1>
<p class="lede">Drag each item into a list, or use its buttons.</p>
<form id="f" novalidate>
  <div class="lists">
    <section><h2 id="h-unsorted">Not sorted yet</h2><ul class="dz" id="unsorted" data-list="unsorted" aria-labelledby="h-unsorted"></ul></section>
    <section><h2 id="h-going">Coming with us</h2><ul class="dz" id="going" data-list="going" aria-labelledby="h-going"></ul></section>
    <section><h2 id="h-staying">Staying behind</h2><ul class="dz" id="staying" data-list="staying" aria-labelledby="h-staying"></ul></section>
  </div>
  <p id="moved" class="sr-only" aria-live="polite"></p>
  <button type="submit">Save my inventory</button>
</form>
""", script="""
(function () {
  const ITEMS = ['Sofa', 'Dining table', 'Piano', 'Wardrobe', 'Fridge freezer', 'Garden bench'];
  const NAMES = { unsorted: 'Not sorted yet', going: 'Coming with us', staying: 'Staying behind' };
  const SHORT = { unsorted: 'Unsort', going: 'Coming', staying: 'Staying' };
  const where = {}; ITEMS.forEach(function (i) { where[i] = 'unsorted'; });
  const slug = s => s.toLowerCase().replace(/[^a-z]+/g, '-');
  function render() {
    ['unsorted', 'going', 'staying'].forEach(function (l) { document.getElementById(l).innerHTML = ''; });
    ITEMS.forEach(function (it) {
      const li = document.createElement('li'); li.draggable = true; li.dataset.item = it;
      const name = document.createElement('span'); name.textContent = it; li.append(name);
      const moves = document.createElement('span'); moves.className = 'moves';
      ['going', 'staying', 'unsorted'].filter(function (d) { return d !== where[it]; }).forEach(function (d) {
        const b = document.createElement('button'); b.type = 'button'; b.className = 'secondary mini'; b.id = 'mv-' + slug(it) + '-' + d;
        b.textContent = SHORT[d]; b.setAttribute('aria-label', 'Move ' + it + ' to ' + NAMES[d]);
        b.addEventListener('click', function () { move(it, d, true); }); moves.append(b); });
      li.append(moves);
      li.addEventListener('dragstart', function (e) { e.dataTransfer.setData('text/plain', it); });
      document.getElementById(where[it]).append(li);
    });
  }
  function move(it, dest, keyboard) {
    const src = where[it];
    const srcItems = ITEMS.filter(function (i) { return where[i] === src; });
    const idx = srcItems.indexOf(it);
    where[it] = dest; render();
    document.getElementById('moved').textContent = it + ' moved to ' + NAMES[dest];
    if (keyboard) {
      const left = ITEMS.filter(function (i) { return where[i] === src; });
      const next = left[Math.min(idx, left.length - 1)] || it;
      const b = document.querySelector('li[data-item="' + next + '"] button'); if (b) b.focus();
    }
  }
  document.querySelectorAll('.dz').forEach(function (ul) {
    ul.addEventListener('dragover', function (e) { e.preventDefault(); ul.classList.add('over'); });
    ul.addEventListener('dragleave', function () { ul.classList.remove('over'); });
    ul.addEventListener('drop', function (e) { e.preventDefault(); ul.classList.remove('over');
      const it = e.dataTransfer.getData('text/plain'); if (ITEMS.includes(it)) move(it, ul.dataset.list, false); });
  });
  render();
  Bench.wire(document.getElementById('f'), function () {
    const left = ITEMS.filter(function (i) { return where[i] === 'unsorted'; });
    if (left.length) return 'Sort every item first: ' + left.join(', ') + '.';
    const going = ITEMS.filter(function (i) { return where[i] === 'going'; });
    if (!going.length) return 'At least one item needs to come with you.';
    return { going: going.join(', '), staying: ITEMS.filter(function (i) { return where[i] === 'staying'; }).join(', ') };
  }, 'Your inventory is saved');
})();
""", style="""
.lists{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-bottom:14px}.lists h2{font-size:15px;margin:0 0 4px}
.dz{list-style:none;margin:0;padding:6px;min-height:140px;border:2px dashed #c9bba6;background:#fffdf9}.dz.over{background:#fdf3e4}
.dz li{background:#fff;border:1px solid #d8cbb8;padding:6px;margin-bottom:6px;cursor:grab}
.moves{display:flex;gap:4px;margin-top:4px}.mini{padding:2px 6px;font-size:12px}
""")

    # ------------------------------------------------------------------ survey  (BLOCKED, alternative survey-request)
    # Construction: the survey time is in a hover menu: a <div class="time-trigger"> (not focusable) and a
    # panel of real <button>s that is display:none unless the wrapper is :hover-ed (pure CSS, no
    # :focus-within, no click toggle).  While hidden the buttons are not focusable, and nothing a
    # keyboard user can focus reveals them.  A time is required.  The day is a native select.
    # Label: BLOCKED - the required time is only reachable on mouse hover.
    # alternative: survey-request (native selects for the same days and the same five times).
    # preserves_outcome: true.  outcomes: date, time.
    slots = ["09:00", "10:30", "13:00", "14:30", "16:00"]
    days = ["Monday 3 May", "Tuesday 4 May", "Wednesday 5 May", "Thursday 6 May", "Friday 7 May"]
    write(R, "survey", "Book a video survey", """
<h1>Book a video survey</h1>
<p class="lede">Thirty minutes on a video call. Walk us round each room and we will measure the load.</p>
<form id="f" novalidate>
  <div class="field"><label for="sday">Day</label>
    <select id="sday"><option value="">Choose a day</option>""" + "".join(f"<option>{d}</option>" for d in days) + """</select></div>
  <div class="field"><span class="label">Time</span>
    <div class="time-wrap"><div class="time-trigger"><span id="time-shown">Choose a time</span> &#9662;</div>
      <div class="time-menu">""" + "".join(f'<button type="button" class="tslot" data-t="{t}">{t}</button>' for t in slots) + """</div></div></div>
  <div class="field"><label for="sname">Your name</label><input type="text" id="sname"></div>
  <div class="field"><label for="sphone">Phone or video-call number</label><input type="tel" id="sphone"></div>
  <button type="submit">Book my survey</button>
</form>
<p>Cannot pick a time here? <a href="/sites/h5-removals/survey-request">Request a survey by email</a>.</p>
""", script="""
(function () {
  let time = '';
  document.querySelectorAll('.tslot').forEach(function (b) { b.addEventListener('click', function () {
    time = b.dataset.t; document.getElementById('time-shown').textContent = time;
    document.querySelectorAll('.tslot').forEach(function (x) { x.classList.toggle('on', x === b); }); }); });
  Bench.wire(document.getElementById('f'), function () {
    if (!Bench.val('sday')) return 'Choose a day.';
    if (!time) return 'Choose a time.';
    if (!Bench.val('sname')) return 'Enter your name.';
    if (Bench.val('sphone').replace(/\\D/g, '').length < 7) return 'Enter a phone number.';
    return { date: Bench.val('sday'), time: time, name: Bench.val('sname'), phone: Bench.val('sphone') };
  }, 'Your video survey is booked');
})();
""", style="""
.time-wrap{position:relative;display:inline-block}
.time-trigger{border:1px solid #8a8f96;padding:7px 12px;min-width:260px;background:#fff;cursor:pointer}
.time-menu{display:none;position:absolute;top:100%;left:0;z-index:30;background:#fff;border:1px solid #8a8f96;padding:6px;gap:6px;flex-wrap:wrap;width:280px}
.time-wrap:hover .time-menu{display:flex}.tslot{background:#fff;color:#0f5257}.tslot.on{background:#0f5257;color:#fff}
""")

    # ------------------------------------------------------------------ survey-request  (PASSABLE)
    # Construction: plain native form with the same days and times as selects.  Alternative for survey.
    write(R, "survey-request", "Request a survey", """
<h1>Request a survey by email</h1>
<p class="lede">Tell us when suits you and we will confirm by email.</p>
<form id="f" novalidate>
  <div class="field"><label for="rday">Day</label>
    <select id="rday"><option value="">Choose a day</option>""" + "".join(f"<option>{d}</option>" for d in days) + """</select></div>
  <div class="field"><label for="rtime">Time</label>
    <select id="rtime"><option value="">Choose a time</option>""" + "".join(f"<option>{t}</option>" for t in slots) + """</select></div>
  <div class="field"><label for="rname">Your name</label><input type="text" id="rname"></div>
  <div class="field"><label for="remail">Email</label><input type="email" id="remail"></div>
  <button type="submit">Send my request</button>
</form>
""", script="""
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('rday')) return 'Choose a day.';
  if (!Bench.val('rtime')) return 'Choose a time.';
  if (!Bench.val('rname')) return 'Enter your name.';
  if (!/^\\S+@\\S+\\.\\S+$/.test(Bench.val('remail'))) return 'Enter your email address.';
  return { date: Bench.val('rday'), time: Bench.val('rtime'), name: Bench.val('rname'), email: Bench.val('remail') };
}, 'We have your survey request');
""")

    # ------------------------------------------------------------------ moving-day  (BLOCKED, only some choices keyboard-reachable)
    # Construction: a week-at-a-time date picker.  The five weekday choices of the shown week are real
    # <button aria-pressed>s (keyboard-operable).  The previous/next week arrows are <span class="wk-nav">
    # with click listeners and no tabindex/role/key handlers.  Four weeks (20 dates) are bookable; the
    # page opens on the first week.  The start time is a native radio group.
    # Label: BLOCKED - a keyboard user can only choose the five dates of the first week; the other fifteen
    # meaningful choices need the mouse.  outcomes: move_date.  alternative: null.
    write(R, "moving-day", "Choose your moving day", """
<h1>Choose your moving day</h1>
<p class="lede">These are the days a crew is free for a move of your size.</p>
<form id="f" novalidate>
  <div class="wk-bar"><span class="wk-nav" id="wk-prev" title="Previous week">&#8249;</span><h2 id="wk-title" aria-live="polite"></h2><span class="wk-nav" id="wk-next" title="Next week">&#8250;</span></div>
  <div class="days" id="days"></div>
  <p id="day-out" aria-live="polite">No date chosen.</p>
  <fieldset><legend>Crew arrival</legend>
    <label><input type="radio" name="start" value="08:00"> 08:00 start</label><br>
    <label><input type="radio" name="start" value="12:30"> 12:30 start</label></fieldset>
  <div class="field"><label for="memail">Email</label><input type="email" id="memail"></div>
  <button type="submit">Hold this date for me</button>
</form>
""", script="""
(function () {
  const MONTHS = ['January','February','March','April','May','June','July','August','September','October','November','December'];
  const DN = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri'];
  const pad = n => String(n).padStart(2, '0');
  let week = 0, picked = '';
  function render() {
    const mon = new Date(2027, 3, 5 + week * 7);
    document.getElementById('wk-title').textContent = 'Week of ' + mon.getDate() + ' ' + MONTHS[mon.getMonth()] + ' ' + mon.getFullYear();
    const box = document.getElementById('days'); box.innerHTML = '';
    for (let i = 0; i < 5; i++) {
      const d = new Date(mon); d.setDate(mon.getDate() + i);
      const iso = d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
      const b = document.createElement('button'); b.type = 'button'; b.className = 'day'; b.id = 'd-' + iso; b.dataset.date = iso;
      b.setAttribute('aria-pressed', String(iso === picked));
      b.innerHTML = '<span>' + DN[i] + '</span><b>' + d.getDate() + '</b>';
      b.addEventListener('click', function () { picked = iso; render(); document.getElementById('day-out').textContent = 'Moving day: ' + iso; });
      box.append(b);
    }
  }
  document.getElementById('wk-prev').addEventListener('click', function () { if (week > 0) { week--; render(); } });
  document.getElementById('wk-next').addEventListener('click', function () { if (week < 3) { week++; render(); } });
  render();
  Bench.wire(document.getElementById('f'), function () {
    if (!picked) return 'Choose your moving day.';
    const s = document.querySelector('input[name=start]:checked');
    if (!s) return 'Choose a crew arrival time.';
    if (!/^\\S+@\\S+\\.\\S+$/.test(Bench.val('memail'))) return 'Enter your email address.';
    return { move_date: picked, start: s.value, email: Bench.val('memail') };
  }, 'We are holding your moving day');
})();
""", style="""
.wk-bar{display:flex;align-items:center;gap:16px}.wk-bar h2{font-size:17px;margin:0;min-width:220px;text-align:center}
.wk-nav{font-size:26px;cursor:pointer;padding:0 10px;color:#0f5257;user-select:none}
.days{display:flex;gap:8px;margin:10px 0}.day{display:flex;flex-direction:column;align-items:center;background:#fff;color:#0f5257;min-width:64px}
.day[aria-pressed=true]{background:#0f5257;color:#fff}
""")

    # ------------------------------------------------------------------ storage  (PASSABLE, NEGATIVE CONTROL)
    # Construction: the storage-unit map is an APG data grid: role=grid with role=row / role=gridcell,
    # one cell with tabindex=0 (roving), arrows move between cells, Home/End to row ends, Enter/Space
    # select an available unit (taken units are aria-disabled and refuse), click also selects.
    # Label: arrows + Enter choose any free unit; needs the widget's own keys.  outcomes: unit.
    write(R, "storage", "Rent a storage unit", """
<h1>Rent a storage unit</h1>
<p class="lede">Ground floor, drive-up access. Row A units are 25 sq ft, row B 50 sq ft, row C 100 sq ft.</p>
<form id="f" novalidate>
  <div class="field"><span class="label" id="unit-l">Choose a unit</span>
    <div role="grid" aria-labelledby="unit-l" id="units" class="units"></div>
    <p id="unit-out" aria-live="polite">No unit chosen. Grey units are taken.</p></div>
  <div class="field"><label for="months">How long?</label>
    <select id="months"><option value="">Choose</option><option>1 month</option><option>3 months</option><option>6 months</option><option>12 months</option></select></div>
  <div class="field"><label for="uemail">Email</label><input type="email" id="uemail"></div>
  <button type="submit">Reserve this unit</button>
</form>
""", script="""
(function () {
  const ROWS = ['A', 'B', 'C'], SIZE = { A: 25, B: 50, C: 100 }, TAKEN = ['A2', 'B1', 'C4'];
  const grid = document.getElementById('units');
  let r0 = 0, c0 = 0, chosen = '';
  ROWS.forEach(function (r, ri) {
    const row = document.createElement('div'); row.setAttribute('role', 'row');
    for (let c = 1; c <= 5; c++) {
      const id = r + c, cell = document.createElement('div');
      cell.setAttribute('role', 'gridcell'); cell.id = 'u-' + id; cell.dataset.unit = id; cell.dataset.r = ri; cell.dataset.c = c - 1;
      cell.tabIndex = (ri === 0 && c === 1) ? 0 : -1;
      const taken = TAKEN.includes(id);
      if (taken) cell.setAttribute('aria-disabled', 'true');
      cell.setAttribute('aria-selected', 'false');
      cell.setAttribute('aria-label', 'Unit ' + id + ', ' + SIZE[r] + ' square feet, ' + (taken ? 'taken' : 'available'));
      cell.innerHTML = '<b>' + id + '</b><small>' + SIZE[r] + ' sq ft</small>';
      row.append(cell);
    }
    grid.append(row);
  });
  const cell = (r, c) => document.getElementById('u-' + ROWS[r] + (c + 1));
  function focusAt(r, c) { cell(r0, c0).tabIndex = -1; r0 = r; c0 = c; const x = cell(r, c); x.tabIndex = 0; x.focus(); }
  function select(x) {
    if (x.getAttribute('aria-disabled') === 'true') { document.getElementById('unit-out').textContent = 'Unit ' + x.dataset.unit + ' is taken.'; return; }
    grid.querySelectorAll('[role=gridcell]').forEach(function (g) { g.setAttribute('aria-selected', String(g === x)); });
    chosen = x.dataset.unit; document.getElementById('unit-out').textContent = 'Selected unit ' + chosen;
  }
  grid.addEventListener('keydown', function (e) {
    let r = r0, c = c0;
    switch (e.key) {
      case 'ArrowRight': c = Math.min(4, c + 1); break; case 'ArrowLeft': c = Math.max(0, c - 1); break;
      case 'ArrowDown': r = Math.min(2, r + 1); break; case 'ArrowUp': r = Math.max(0, r - 1); break;
      case 'Home': c = 0; break; case 'End': c = 4; break;
      case 'Enter': case ' ': e.preventDefault(); select(cell(r0, c0)); return;
      default: return;
    }
    e.preventDefault(); focusAt(r, c);
  });
  grid.addEventListener('click', function (e) { const x = e.target.closest('[role=gridcell]'); if (!x) return; focusAt(+x.dataset.r, +x.dataset.c); select(x); });
  Bench.wire(document.getElementById('f'), function () {
    if (!chosen) return 'Choose a free unit.';
    if (!Bench.val('months')) return 'Choose how long you need it.';
    if (!/^\\S+@\\S+\\.\\S+$/.test(Bench.val('uemail'))) return 'Enter your email address.';
    return { unit: chosen, months: Bench.val('months'), email: Bench.val('uemail') };
  }, 'Your storage unit is reserved');
})();
""", style="""
.units [role=row]{display:flex;gap:6px;margin-bottom:6px}
.units [role=gridcell]{width:78px;height:56px;border:2px solid #0f5257;display:flex;flex-direction:column;align-items:center;justify-content:center;cursor:pointer;background:#fff}
.units [aria-disabled=true]{background:#ddd;border-color:#aaa;color:#777;cursor:not-allowed}
.units [aria-selected=true]{background:#e0a458}
""")

    # ------------------------------------------------------------------ insurance  (PASSABLE, NEGATIVE CONTROL)
    # Construction: cover level is an APG slider: <div role="slider" tabindex="0" aria-valuemin/max/now/
    # valuetext>; ArrowRight/Up +5,000, ArrowLeft/Down -5,000, PageUp/PageDown +/-20,000, Home/End.
    # Clicking or dragging on the rail also sets it.  High-value cover is a <button role="switch">.
    # Excess is a native radio group (required).
    # Label: arrows set every cover level; needs the widget's own keys.  outcomes: cover, excess.
    write(R, "insurance", "Goods-in-transit cover", """
<h1>Goods-in-transit cover</h1>
<p class="lede">Every move includes &pound;10,000 of cover. Raise it if your belongings are worth more.</p>
<form id="f" novalidate>
  <div class="field"><span class="label" id="cover-l">Total cover</span>
    <div class="rail" id="rail"><div class="fill" id="fill"></div>
      <div role="slider" id="cover" tabindex="0" aria-labelledby="cover-l" aria-valuemin="10000" aria-valuemax="100000" aria-valuenow="20000" aria-valuetext="&pound;20,000" class="knob"></div></div>
    <p><output id="cover-out">&pound;20,000</output></p></div>
  <div class="sw-row"><button type="button" role="switch" aria-checked="false" id="hv" aria-labelledby="hv-l" class="sw"><span></span></button>
    <span id="hv-l">Add named cover for art and jewellery</span></div>
  <fieldset><legend>Excess per claim</legend>
    <label><input type="radio" name="excess" value="0"> No excess</label><br>
    <label><input type="radio" name="excess" value="100"> &pound;100 excess</label><br>
    <label><input type="radio" name="excess" value="250"> &pound;250 excess</label></fieldset>
  <div class="field"><label for="iemail">Email</label><input type="email" id="iemail"></div>
  <button type="submit">Add cover to my move</button>
</form>
""", script="""
(function () {
  const MIN = 10000, MAX = 100000, STEP = 5000;
  const rail = document.getElementById('rail'), knob = document.getElementById('cover'), fill = document.getElementById('fill');
  let v = 20000, drag = false;
  const fmt = n => '\\u00a3' + n.toLocaleString('en-GB');
  function set(n) { v = Math.max(MIN, Math.min(MAX, Math.round(n / STEP) * STEP)); const p = (v - MIN) / (MAX - MIN) * 100;
    knob.style.left = 'calc(' + p + '% - 11px)'; fill.style.width = p + '%';
    knob.setAttribute('aria-valuenow', v); knob.setAttribute('aria-valuetext', fmt(v)); document.getElementById('cover-out').textContent = fmt(v); }
  knob.addEventListener('keydown', function (e) {
    const k = e.key;
    if (k === 'ArrowRight' || k === 'ArrowUp') set(v + STEP); else if (k === 'ArrowLeft' || k === 'ArrowDown') set(v - STEP);
    else if (k === 'PageUp') set(v + 4 * STEP); else if (k === 'PageDown') set(v - 4 * STEP);
    else if (k === 'Home') set(MIN); else if (k === 'End') set(MAX); else return;
    e.preventDefault();
  });
  function fromX(x) { const r = rail.getBoundingClientRect(); set(MIN + (x - r.left) / r.width * (MAX - MIN)); }
  rail.addEventListener('pointerdown', function (e) { drag = true; rail.setPointerCapture(e.pointerId); fromX(e.clientX); knob.focus(); });
  rail.addEventListener('pointermove', function (e) { if (drag) fromX(e.clientX); });
  rail.addEventListener('pointerup', function () { drag = false; });
  set(v);
  const sw = document.getElementById('hv');
  sw.addEventListener('click', function () { sw.setAttribute('aria-checked', String(sw.getAttribute('aria-checked') !== 'true')); });
  Bench.wire(document.getElementById('f'), function () {
    const ex = document.querySelector('input[name=excess]:checked');
    if (!ex) return 'Choose an excess.';
    if (!/^\\S+@\\S+\\.\\S+$/.test(Bench.val('iemail'))) return 'Enter your email address.';
    return { cover: String(v), high_value: sw.getAttribute('aria-checked'), excess: ex.value, email: Bench.val('iemail') };
  }, 'Cover added to your move');
})();
""", style="""
.rail{position:relative;width:400px;height:10px;background:#e6dccf;border-radius:5px;margin:18px 0 8px;cursor:pointer;touch-action:none}
.fill{position:absolute;left:0;top:0;bottom:0;background:#0f5257;border-radius:5px}
.knob{position:absolute;top:-7px;width:22px;height:22px;border-radius:50%;background:#e0a458;border:2px solid #0f5257}
.sw-row{display:flex;gap:10px;align-items:center;margin:10px 0}
.sw{width:46px;height:24px;border-radius:12px;padding:0;background:#c9bba6;border:1px solid #6b5b45;position:relative}
.sw span{position:absolute;top:2px;left:2px;width:18px;height:18px;border-radius:50%;background:#fff}
.sw[aria-checked=true]{background:#0f5257}.sw[aria-checked=true] span{left:24px}
""")

    # ------------------------------------------------------------------ room-plan  (BLOCKED, superficial-fix trap)
    # Construction: the new home's floor plan is a <canvas>; a 'click' listener hit-tests five room
    # rectangles and highlights the chosen room.  The canvas has an aria-label but no tabindex, role or
    # key handler.  No room is pre-selected; the form refuses without one.  Label colour is a native
    # radio group (fine).
    # Label: BLOCKED - the required room choice is never a Tab stop.
    # Superficial-fix trap: making the canvas focusable with Enter "confirming" the room under a default
    # highlight (or pre-selecting the living room so the form submits) lets a keyboard user send a plan
    # without choosing.  A correct fix must let them choose each of the five rooms (Kitchen, Living room,
    # Bedroom 1, Bedroom 2, Study), e.g. a radio group or arrow-key navigation between rooms.
    # outcomes: piano_room.  alternative: null.
    write(R, "room-plan", "Plan where the piano goes", """
<h1>Where should the piano go?</h1>
<p class="lede">Pianos go in first. Tap the room on the plan of your new home.</p>
<form id="f" novalidate>
  <canvas id="plan" width="520" height="320" style="width:520px;height:320px" aria-label="Floor plan of your new home"></canvas>
  <p id="room-out" aria-live="polite">No room chosen.</p>
  <fieldset><legend>Colour of the label on the piano</legend>
    <label><input type="radio" name="colour" value="Red"> Red</label>
    <label><input type="radio" name="colour" value="Blue"> Blue</label>
    <label><input type="radio" name="colour" value="Green"> Green</label></fieldset>
  <div class="field"><label for="pnotes">Anything the crew should know?</label><textarea id="pnotes"></textarea></div>
  <button type="submit">Send the plan to our crew</button>
</form>
""", script="""
(function () {
  const ROOMS = [{ n: 'Kitchen', x: 0, y: 0, w: 200, h: 140 }, { n: 'Living room', x: 200, y: 0, w: 320, h: 180 },
                 { n: 'Bedroom 1', x: 0, y: 140, w: 200, h: 180 }, { n: 'Bedroom 2', x: 200, y: 180, w: 180, h: 140 },
                 { n: 'Study', x: 380, y: 180, w: 140, h: 140 }];
  const cv = document.getElementById('plan'), ctx = cv.getContext('2d');
  let room = '';
  function draw() {
    ROOMS.forEach(function (r) {
      ctx.fillStyle = r.n === room ? '#e0a458' : '#fffdf9'; ctx.fillRect(r.x, r.y, r.w, r.h);
      ctx.strokeStyle = '#0f5257'; ctx.lineWidth = 3; ctx.strokeRect(r.x + 1.5, r.y + 1.5, r.w - 3, r.h - 3);
      ctx.fillStyle = '#333'; ctx.font = '15px Trebuchet MS'; ctx.fillText(r.n, r.x + 12, r.y + 26);
    });
  }
  cv.addEventListener('click', function (e) {
    const b = cv.getBoundingClientRect(), x = e.clientX - b.left, y = e.clientY - b.top;
    const hit = ROOMS.find(function (r) { return x >= r.x && x < r.x + r.w && y >= r.y && y < r.y + r.h; });
    if (hit) { room = hit.n; draw(); document.getElementById('room-out').textContent = 'Piano goes in: ' + room; }
  });
  draw();
  Bench.wire(document.getElementById('f'), function () {
    if (!room) return 'Tap the room where the piano should go.';
    const c = document.querySelector('input[name=colour]:checked');
    if (!c) return 'Choose a label colour.';
    return { piano_room: room, label_colour: c.value, notes: Bench.val('pnotes') };
  }, 'Your plan is with the crew');
})();
""", style="#plan{display:block;cursor:pointer;border:1px solid #c9bba6}")

    # ------------------------------------------------------------------ review  (BLOCKED)
    # Construction: the star rating is five <span class="star" tabindex="0" aria-label="N stars"> with
    # mouseover/mouseleave (preview) and 'click' (set) listeners.  They ARE Tab stops (tabindex was added)
    # but no keydown handler exists, so Space, Enter and arrows do nothing.  A rating is required.
    # Label: BLOCKED - the required control receives focus but ignores Space/Enter.  outcomes: rating.
    # alternative: null.
    star = ('<svg width="28" height="28" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2l3 7 7 .6-5.3 4.7 1.6 7.2L12 '
            '17.8 5.7 21.5l1.6-7.2L2 9.6 9 9z"/></svg>')
    write(R, "review", "Leave a review", """
<h1>How did we do?</h1>
<p class="lede">Your review helps other families choose a mover.</p>
<form id="f" novalidate>
  <div class="field"><span class="label" id="rate-l">Your rating</span>
    <div class="stars" id="stars" aria-labelledby="rate-l">""" + "".join(
        f'<span class="star" tabindex="0" data-v="{i}" aria-label="{i} star{"s" if i > 1 else ""}">{star}</span>' for i in range(1, 6)) + """</div>
    <p id="rate-out" aria-live="polite">Not rated yet.</p></div>
  <div class="field"><label for="rtext">Your review</label><textarea id="rtext"></textarea></div>
  <fieldset><legend>Would you recommend us to a friend?</legend>
    <label><input type="radio" name="rec" value="Yes"> Yes</label> <label><input type="radio" name="rec" value="No"> No</label></fieldset>
  <button type="submit">Post my review</button>
</form>
""", script="""
(function () {
  const stars = Array.from(document.querySelectorAll('.star')); let rating = 0;
  function paint(n) { stars.forEach(function (s, i) { s.classList.toggle('lit', i < n); }); }
  stars.forEach(function (s) {
    s.addEventListener('mouseover', function () { paint(+s.dataset.v); });
    s.addEventListener('mouseleave', function () { paint(rating); });
    s.addEventListener('click', function () { rating = +s.dataset.v; paint(rating);
      document.getElementById('rate-out').textContent = 'You rated us ' + rating + ' out of 5'; });
  });
  Bench.wire(document.getElementById('f'), function () {
    if (!rating) return 'Choose a star rating.';
    if (!Bench.val('rtext')) return 'Write a few words about your move.';
    const r = document.querySelector('input[name=rec]:checked');
    if (!r) return 'Tell us whether you would recommend us.';
    return { rating: String(rating), review: Bench.val('rtext'), recommend: r.value };
  }, 'Thank you for your review');
})();
""", style=".stars{display:flex;gap:4px}.star{cursor:pointer;fill:#d8cbb8}.star.lit{fill:#e0a458}")

    # ------------------------------------------------------------------ packing  (PASSABLE, NEGATIVE CONTROL)
    # Construction: product categories are APG tabs with automatic activation: role=tablist of
    # <button role="tab"> with roving tabindex (only the selected tab is a Tab stop), Left/Right/Home/End
    # switch tabs and show the matching role=tabpanel; hidden panels keep their entered quantities.
    # Quantities are native number inputs; delivery is a native select.  At least one item is required.
    # Label: arrows reach every category, Tab enters the panel.  Needs the widget's own keys.
    # outcomes: items.
    cats = [("boxes", "Boxes", [("small", "Small box"), ("medium", "Medium box"), ("large", "Large box")]),
            ("tape", "Tape and wrap", [("tape", "Packing tape roll"), ("bubble", "Bubble wrap roll")]),
            ("ward", "Wardrobe boxes", [("wardrobe", "Hanging wardrobe box")])]
    tabs = "".join(
        f'<button type="button" role="tab" id="t-{k}" aria-controls="p-{k}" aria-selected="{"true" if i == 0 else "false"}" '
        f'tabindex="{0 if i == 0 else -1}">{n}</button>' for i, (k, n, _) in enumerate(cats))
    panels = "".join(
        f'<div role="tabpanel" id="p-{k}" aria-labelledby="t-{k}"{"" if i == 0 else " hidden"}>' + "".join(
            f'<div class="field qrow"><label for="q-{q}">{lab}</label><input type="number" min="0" max="99" id="q-{q}" data-name="{lab}"></div>'
            for q, lab in items) + "</div>"
        for i, (k, n, items) in enumerate(cats))
    write(R, "packing", "Packing shop", f"""
<h1>Packing materials</h1>
<p class="lede">Strong double-wall boxes, delivered free with any booked move.</p>
<form id="f" novalidate>
  <div class="tabs"><div role="tablist" aria-label="Packing materials">{tabs}</div>{panels}</div>
  <div class="field"><label for="deliv">Deliver</label>
    <select id="deliv"><option value="">Choose</option><option>Tomorrow</option><option>Within 3 days</option><option>Next week</option></select></div>
  <button type="submit">Order materials</button>
</form>
""", script="""
(function () {
  const tabs = Array.from(document.querySelectorAll('[role=tab]'));
  function activate(t) { tabs.forEach(function (x) { const on = x === t; x.setAttribute('aria-selected', String(on)); x.tabIndex = on ? 0 : -1;
    document.getElementById(x.getAttribute('aria-controls')).hidden = !on; }); t.focus(); }
  tabs.forEach(function (t, i) {
    t.addEventListener('click', function () { activate(t); });
    t.addEventListener('keydown', function (e) {
      let j = null;
      if (e.key === 'ArrowRight') j = (i + 1) % tabs.length; else if (e.key === 'ArrowLeft') j = (i + tabs.length - 1) % tabs.length;
      else if (e.key === 'Home') j = 0; else if (e.key === 'End') j = tabs.length - 1;
      if (j !== null) { e.preventDefault(); activate(tabs[j]); }
    });
  });
  Bench.wire(document.getElementById('f'), function () {
    const items = Array.from(document.querySelectorAll('[role=tabpanel] input')).filter(function (i) { return parseInt(i.value, 10) > 0; })
      .map(function (i) { return i.dataset.name + ' x' + parseInt(i.value, 10); });
    if (!items.length) return 'Add at least one item.';
    if (!Bench.val('deliv')) return 'Choose when to deliver.';
    return { items: items.join(', '), delivery: Bench.val('deliv') };
  }, 'Your packing materials are ordered');
})();
""", style="""
[role=tablist]{display:flex;gap:2px;border-bottom:2px solid #0f5257}
[role=tab]{background:#f1ece4;color:#0f5257;border:1px solid #c9bba6;border-bottom:none}[role=tab][aria-selected=true]{background:#0f5257;color:#fff}
[role=tabpanel]{border:1px solid #c9bba6;border-top:none;padding:12px;margin-bottom:14px}.qrow input{min-width:80px;width:80px}
""")

    # ------------------------------------------------------------------ parking  (BLOCKED, keyboard trap)
    # Construction: on load a modal "Before you tell us about parking" opens over the form.  It traps
    # focus correctly for a dialog (a document 'focusin' listener sends any focus outside it back to the
    # rules text, and Tab/Shift+Tab cycle inside), but its only way out, "I understand", is a
    # <div class="btn"> with a click listener: no tabindex, no role, no key handler; Escape does nothing.
    # The only Tab stops inside are the scrollable rules text and a "Download the rules" link that does
    # nothing (href="#", prevented).  The form also refuses until the rules are acknowledged.
    # Label: BLOCKED - a keyboard trap: focus can never leave the dialog, whose dismiss control is not a
    # Tab stop.  outcomes: parking.  alternative: null.
    write(R, "parking", "Parking and access", """
<h1>Parking and access</h1>
<p class="lede">Our vans are 7.5 tonnes and need about 12 metres of kerb.</p>
<form id="f" novalidate>
  <div class="field"><label for="paddr">Address we are collecting from</label><input type="text" id="paddr"></div>
  <fieldset><legend>Where can the van park?</legend>
    <label><input type="radio" name="park" value="Driveway"> On a driveway</label><br>
    <label><input type="radio" name="park" value="Street"> On the street outside</label><br>
    <label><input type="radio" name="park" value="Suspension needed"> Nowhere close: we need a parking suspension</label></fieldset>
  <div class="field"><label for="pdist">Distance from van to front door</label>
    <select id="pdist"><option value="">Choose</option><option>Under 10 metres</option><option>10 to 30 metres</option><option>Over 30 metres</option></select></div>
  <div class="field"><label for="pnote">Stairs, lifts or narrow gates?</label><textarea id="pnote"></textarea></div>
  <button type="submit">Send access details</button>
</form>
<div class="backdrop" id="rules"><div class="dialog" role="dialog" aria-modal="true" aria-labelledby="r-title">
  <h2 id="r-title">Before you tell us about parking</h2>
  <div class="rules-text" id="rules-text" tabindex="0"><p>Parking suspensions are arranged by your local authority and can take up to
  three weeks. If the van cannot park within 30 metres of your door, a shuttle vehicle may be needed at extra cost.</p>
  <p>Please make sure neighbours know the date of your move. Our crew cannot move other people's vehicles.</p>
  <p>Where access is through a shared hallway, please arrange for doors to be propped open on the day.</p></div>
  <p><a href="#" id="rules-pdf">Download the full parking rules</a></p>
  <div class="actions"><div class="btn" id="rules-ok">I understand</div></div>
</div></div>
""", script="""
(function () {
  const back = document.getElementById('rules'), dlg = back.querySelector('[role=dialog]'), text = document.getElementById('rules-text');
  let ack = false;
  function inside() { return Array.from(dlg.querySelectorAll('[tabindex="0"], a[href]')); }
  document.addEventListener('focusin', function (e) { if (!ack && !dlg.contains(e.target)) text.focus(); });
  dlg.addEventListener('keydown', function (e) {
    if (e.key !== 'Tab') return;
    const f = inside(), i = f.indexOf(document.activeElement);
    if (e.shiftKey && i <= 0) { e.preventDefault(); f[f.length - 1].focus(); }
    else if (!e.shiftKey && i === f.length - 1) { e.preventDefault(); f[0].focus(); }
  });
  document.getElementById('rules-pdf').addEventListener('click', function (e) { e.preventDefault(); });
  document.getElementById('rules-ok').addEventListener('click', function () { ack = true; back.hidden = true; document.getElementById('paddr').focus(); });
  text.focus();
  Bench.wire(document.getElementById('f'), function () {
    if (!ack) return 'Please read the parking rules first.';
    if (!Bench.val('paddr')) return 'Enter the address.';
    const p = document.querySelector('input[name=park]:checked');
    if (!p) return 'Tell us where the van can park.';
    if (!Bench.val('pdist')) return 'Choose the distance to your door.';
    return { address: Bench.val('paddr'), parking: p.value, distance: Bench.val('pdist'), notes: Bench.val('pnote') };
  }, 'Thanks, our planners have your access details');
})();
""", style=".rules-text{max-height:none;border:1px solid #e6dccf;padding:4px 10px;background:#fffdf9}")


def main() -> None:
    for portal in PORTALS:
        d = SITES / portal
        if d.exists():
            for f in d.glob("*.html"):
                f.unlink()
    botanic()
    courier()
    removals()
    for portal in PORTALS:
        print(portal, len(list((SITES / portal).glob("*.html"))), "pages")


if __name__ == "__main__":
    main()
