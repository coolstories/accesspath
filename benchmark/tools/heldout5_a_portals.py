#!/usr/bin/env python3
"""heldout5, author a: three fictional portals written for the Phase 5 held-out evaluation.

    h5-zoo          Fernhollow City Zoo (a city zoo)
    h5-creditunion  Brackenridge Community Credit Union (a member-owned credit union; dynamic application)
    h5-observatory  Halden Ridge Observatory & Planetarium (a public observatory and planetarium)

Run:  python benchmark/tools/heldout5_a_portals.py

Every page is plain HTML with inline CSS and JavaScript plus the shared helpers in /sites/_shared/.
The construction of every workflow page and the reason for its label are documented in the comments
next to it, here in the generator only; nothing in the served HTML hints at a label.

Label vocabulary (see BENCHMARK_AUTHORING.md):
  BLOCKED   a keyboard-only person (Tab, Shift+Tab, typing, arrows, Space, Enter, Escape) cannot complete
            the task, or can only make some of its meaningful choices; a mouse user can.
  PASSABLE  the task can be completed with the keyboard alone. "Negative control" marks a custom widget
            that is built correctly (WAI-ARIA Authoring Practices).
"""

from __future__ import annotations

import json
from pathlib import Path

SITES = Path(__file__).resolve().parents[1] / "sites"


def doc(brand: str, title: str, header: str, footer: str, body: str, script: str = "", css: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | {brand}</title>
<link rel="stylesheet" href="/sites/_shared/bench.css">
<style>
{css}
</style>
</head>
<body>
{header}
<main id="main">
{body}
</main>
{footer}
<script src="/sites/_shared/bench.js"></script>
<script>
{script}
</script>
</body>
</html>
"""


class Portal:
    def __init__(self, pid: str, brand: str, header: str, footer: str, css: str) -> None:
        self.pid, self.brand, self.header, self.footer, self.css = pid, brand, header, footer, css
        self.pages: dict[str, str] = {}

    def page(self, slug: str, title: str, body: str, script: str = "", css: str = "") -> None:
        self.pages[slug] = doc(self.brand, title, self.header, self.footer, body, script, self.css + css)

    def write(self) -> None:
        out = SITES / self.pid
        out.mkdir(parents=True, exist_ok=True)
        for old in out.glob("*.html"):
            old.unlink()
        for slug, html in self.pages.items():
            (out / f"{slug}.html").write_text(html, encoding="utf-8")


# =====================================================================================================
# h5-zoo: Fernhollow City Zoo
#
# Navigation (levels = 3):
#   home -> visit -> experiences -> encounter            (depth 3; only route)
#   home -> visit -> experiences -> encounter-list       (also linked from the footer of every page and
#                                                         from the encounter page: several routes)
#   home -> tickets (header)                              home -> visit -> picnic
#   home -> adopt (home promo)  and  home -> support -> adopt          (two routes)
#   home -> support -> membership / volunteer            home -> learn -> school-trip / camp
#   feedback: footer of every page and visit page
#   keeper-diaries: ONLY inside the header's "Animals" mega menu, which opens on CSS :hover of a <span>
#     (no focusable trigger, no :focus-within), so its link is display:none for keyboard users.
#     -> keyboard_unreachable_pages
# =====================================================================================================

Z = "/sites/h5-zoo"
ZOO_HEADER = f"""<header class="site-header zoo">
  <span class="brand">Fernhollow City Zoo</span>
  <nav aria-label="Main">
    <a href="{Z}/home">Home</a>
    <a href="{Z}/visit">Plan your visit</a>
    <div class="mega"><span class="mega-trigger">Animals &#9662;</span>
      <div class="mega-panel">
        <a href="{Z}/keeper-diaries">Keeper diaries</a>
        <span>Animal A&ndash;Z (coming soon)</span>
        <span>Conservation projects (coming soon)</span>
      </div>
    </div>
    <a href="{Z}/support">Support us</a>
    <a href="{Z}/learn">Learning</a>
    <a href="{Z}/tickets">Buy tickets</a>
  </nav>
</header>"""
ZOO_FOOTER = f"""<footer class="site-footer">
  <p><a href="{Z}/encounter-list">Animal encounters: full list</a><a href="{Z}/feedback">Rate your visit</a><a href="{Z}/support">Ways to give</a></p>
  <p>Fernhollow City Zoo is a fictional organisation on a synthetic test site.</p>
</footer>"""
ZOO_CSS = """
.site-header.zoo { background: #1f4d2b; flex-wrap: wrap; }
.zoo nav { display: flex; align-items: center; flex-wrap: wrap; }
.zoo nav a { color: #f3f7e9; }
.mega { position: relative; display: inline-block; margin-right: 14px; color: #f3f7e9; cursor: default; }
.mega-trigger { display: inline-block; padding: 4px 0; }
.mega-panel { display: none; position: absolute; left: 0; top: 100%; background: #fff; border: 1px solid #9bb38f; padding: 10px 14px; min-width: 220px; z-index: 40; box-shadow: 0 4px 12px rgba(0,0,0,.2); }
.mega:hover .mega-panel { display: block; }
.mega-panel a { display: block; color: #1f4d2b !important; padding: 4px 0; }
.mega-panel span { display: block; color: #6b6f66; padding: 4px 0; }
main { border-top: 4px solid #e08a1e; }
button, .btn { background: #2f6b3a; border-color: #2f6b3a; border-radius: 18px; }
.promo { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin: 0 0 18px; }
.promo a { display: block; padding: 16px; border: 1px solid #cfd9c8; background: #f4f8ef; color: #1f4d2b; text-decoration: none; font-weight: 600; border-radius: 6px; }
.link-list li { margin: 0 0 8px; }
"""
zoo = Portal("h5-zoo", "Fernhollow City Zoo", ZOO_HEADER, ZOO_FOOTER, ZOO_CSS)

# ---------------------------------------------------------------- non-workflow pages
zoo.page("home", "Welcome", f"""
<h1>Welcome to Fernhollow City Zoo</h1>
<p class="lede">Open every day from 9:00. More than 140 species across thirty acres of woodland and meadow.</p>
<div class="promo">
  <a href="{Z}/tickets">Buy day tickets</a>
  <a href="{Z}/visit">Plan your day out</a>
  <a href="{Z}/adopt">Adopt an animal</a>
</div>
<h2>Today at the zoo</h2>
<ul>
  <li>11:30 Penguin feeding at Rocky Shore</li>
  <li>14:00 Keeper talk at the Okapi House</li>
  <li>15:15 Birds of prey flying display on the Long Lawn</li>
</ul>""")

zoo.page("visit", "Plan your visit", f"""
<h1>Plan your visit</h1>
<p class="lede">Everything you need for a day at Fernhollow: tickets, experiences, picnics and getting here.</p>
<ul class="link-list">
  <li><a href="{Z}/tickets">Day tickets</a>: book ahead and skip the gate queue.</li>
  <li><a href="{Z}/experiences">Animal experiences</a>: get closer to the animals with a keeper.</li>
  <li><a href="{Z}/picnic">Reserve a picnic shelter</a> for birthdays and groups.</li>
  <li><a href="{Z}/feedback">Tell us how your visit went</a>.</li>
</ul>
<h2>Getting here</h2>
<p>The zoo is a ten-minute walk from Fernhollow Park station. Parking at the north gate fills up by 11:00 at weekends.</p>""")

zoo.page("experiences", "Animal experiences", f"""
<h1>Animal experiences</h1>
<p class="lede">Small-group encounters led by our keepers. Ages 8 and up; under-16s with an adult.</p>
<ul class="link-list">
  <li><a href="{Z}/encounter">Book an animal encounter</a></li>
  <li><a href="{Z}/encounter-list">Compare every encounter on one page</a></li>
</ul>""")

zoo.page("support", "Support us", f"""
<h1>Support the zoo</h1>
<p class="lede">Fernhollow is a conservation charity. Every adoption, membership and volunteer hour helps.</p>
<ul class="link-list">
  <li><a href="{Z}/adopt">Adopt an animal</a> for yourself or as a gift.</li>
  <li><a href="{Z}/membership">Become a member</a>: a year of unlimited visits.</li>
  <li><a href="{Z}/volunteer">Volunteer with us</a>.</li>
</ul>""")

zoo.page("learn", "Learning", f"""
<h1>Learning at Fernhollow</h1>
<p class="lede">Curriculum-linked school visits and holiday camps for 6 to 12 year olds.</p>
<ul class="link-list">
  <li><a href="{Z}/school-trip">Book a school trip</a></li>
  <li><a href="{Z}/camp">Register for Wild Explorers summer camp</a></li>
</ul>""")

zoo.page("keeper-diaries", "Keeper diaries", """
<h1>Keeper diaries</h1>
<p class="lede">Notes from the people who look after our animals.</p>
<article><h2>The okapi calf's first week</h2><p>Our newest okapi calf has started exploring the outdoor paddock in the early mornings, before the visitors arrive.</p></article>
<article><h2>Winter quarters for the flamingos</h2><p>Each autumn the flock moves into the heated house. It takes three keepers and a lot of patience.</p></article>""")

# ---------------------------------------------------------------- tickets
# PASSABLE, negative control; widget keys; several outcomes (session, adults, children).
# Session is an ARIA radiogroup built as in the APG "Radio Group" example: div role=radio, roving
# tabindex (the first radio is the group's Tab stop while nothing is checked), Arrow keys move focus and
# check, Space checks. Ticket counts are APG spinbuttons (role=spinbutton, tabindex=0, ArrowUp/Down,
# Home/End); their +/- buttons are pointer conveniences kept out of the Tab order, as the APG pattern
# allows. A keyboard user picks any session with the arrow keys and any count with ArrowUp/Down.
zoo.page("tickets", "Day tickets", """
<h1>Day tickets</h1>
<p class="lede">Pick a day and a session. Under-3s go free and do not need a ticket.</p>
<form id="f" novalidate>
  <div class="field"><label for="tday">Visit day</label>
    <select id="tday"><option value="">Choose a day</option><option>Friday 11 September 2026</option><option>Saturday 12 September 2026</option><option>Sunday 13 September 2026</option><option>Monday 14 September 2026</option></select></div>
  <div class="field"><span class="label" id="sess-l">Entry session</span>
    <div role="radiogroup" aria-labelledby="sess-l" class="seg" id="sess">
      <div role="radio" aria-checked="false" tabindex="0" data-v="Morning">Morning <small>9:00&ndash;13:00</small></div>
      <div role="radio" aria-checked="false" tabindex="-1" data-v="Afternoon">Afternoon <small>13:00&ndash;17:00</small></div>
      <div role="radio" aria-checked="false" tabindex="-1" data-v="Twilight">Twilight <small>17:00&ndash;20:00</small></div>
    </div></div>
  <div class="field"><span class="label" id="ad-l">Adults (16+), $24 each</span>
    <div class="stepper"><button type="button" tabindex="-1" aria-hidden="true" data-step="-1" data-for="adults">&minus;</button><div role="spinbutton" id="adults" tabindex="0" aria-labelledby="ad-l" aria-valuenow="0" aria-valuemin="0" aria-valuemax="10">0</div><button type="button" tabindex="-1" aria-hidden="true" data-step="1" data-for="adults">+</button></div></div>
  <div class="field"><span class="label" id="ch-l">Children (3&ndash;15), $15 each</span>
    <div class="stepper"><button type="button" tabindex="-1" aria-hidden="true" data-step="-1" data-for="children">&minus;</button><div role="spinbutton" id="children" tabindex="0" aria-labelledby="ch-l" aria-valuenow="0" aria-valuemin="0" aria-valuemax="10">0</div><button type="button" tabindex="-1" aria-hidden="true" data-step="1" data-for="children">+</button></div></div>
  <p id="total" class="hint">Total: $0</p>
  <button type="submit">Reserve tickets</button>
</form>""", """
const form = document.getElementById('f');
const radios = Array.from(document.querySelectorAll('#sess [role=radio]'));
function check(r) {
  radios.forEach((x) => { x.setAttribute('aria-checked', String(x === r)); x.tabIndex = x === r ? 0 : -1; });
  r.focus();
}
radios.forEach((r, i) => {
  r.addEventListener('click', () => check(r));
  r.addEventListener('keydown', (e) => {
    let n = null;
    if (e.key === 'ArrowRight' || e.key === 'ArrowDown') n = radios[(i + 1) % radios.length];
    else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') n = radios[(i - 1 + radios.length) % radios.length];
    else if (e.key === ' ') { e.preventDefault(); check(r); return; }
    if (n) { e.preventDefault(); check(n); }
  });
});
function total() {
  const a = +document.getElementById('adults').getAttribute('aria-valuenow');
  const c = +document.getElementById('children').getAttribute('aria-valuenow');
  document.getElementById('total').textContent = 'Total: $' + (a * 24 + c * 15);
}
function setSpin(el, v) {
  v = Math.max(+el.getAttribute('aria-valuemin'), Math.min(+el.getAttribute('aria-valuemax'), v));
  el.setAttribute('aria-valuenow', String(v)); el.textContent = v; total();
}
document.querySelectorAll('[role=spinbutton]').forEach((el) => el.addEventListener('keydown', (e) => {
  const v = +el.getAttribute('aria-valuenow');
  if (e.key === 'ArrowUp') { e.preventDefault(); setSpin(el, v + 1); }
  else if (e.key === 'ArrowDown') { e.preventDefault(); setSpin(el, v - 1); }
  else if (e.key === 'Home') { e.preventDefault(); setSpin(el, 0); }
  else if (e.key === 'End') { e.preventDefault(); setSpin(el, 10); }
}));
document.querySelectorAll('[data-step]').forEach((b) => b.addEventListener('click', () => {
  const el = document.getElementById(b.dataset.for);
  setSpin(el, +el.getAttribute('aria-valuenow') + Number(b.dataset.step));
}));
Bench.wire(form, () => {
  const day = Bench.val('tday');
  if (!day) return 'Choose a visit day.';
  const s = radios.find((r) => r.getAttribute('aria-checked') === 'true');
  if (!s) return 'Choose an entry session.';
  const a = +document.getElementById('adults').getAttribute('aria-valuenow');
  const c = +document.getElementById('children').getAttribute('aria-valuenow');
  if (a + c < 1) return 'Add at least one ticket.';
  if (c > 0 && a < 1) return 'Children must visit with an adult.';
  return { day, session: s.dataset.v, adults: a, children: c };
}, 'Your tickets are reserved');
""", """
.seg { display: inline-flex; border: 1px solid #2f6b3a; border-radius: 18px; overflow: hidden; }
.seg [role=radio] { padding: 8px 14px; cursor: pointer; border-right: 1px solid #2f6b3a; }
.seg [role=radio]:last-child { border-right: 0; }
.seg [role=radio][aria-checked=true] { background: #2f6b3a; color: #fff; }
.stepper { display: inline-flex; align-items: center; gap: 6px; }
.stepper button { width: 34px; padding: 6px 0; }
.stepper [role=spinbutton] { min-width: 48px; text-align: center; border: 1px solid #8a8f96; padding: 6px; border-radius: 4px; }
""")

# ---------------------------------------------------------------- encounter
# BLOCKED (only some choices reachable); several outcomes (encounter); alternative: encounter-list.
# The four encounters are slides of a hand-rolled carousel. Only the current slide is rendered (the
# others carry the hidden attribute). The previous/next arrows are <div>s with SVG chevrons and click
# handlers, the position dots are <span>s, and a pointer swipe on the viewport also changes slide. There
# is no autoplay and no keyboard handling. A keyboard user can Tab to the first slide's real "Choose this
# encounter" button, so they can book Penguin breakfast, but can never reach Giraffe feeding, Red panda
# or Reptile house. Only some meaningful choices are keyboard-reachable, so the page is blocked.
# Alternative: /encounter-list offers every encounter as native radios with the same booking fields,
# so preserves_outcome is true.
ENC = [
    ("Penguin breakfast", "Help prepare and serve breakfast to the Rocky Shore colony.", "#3a6f8f"),
    ("Giraffe feeding platform", "Hand-feed acacia browse to the herd from the high platform.", "#b37a2b"),
    ("Red panda meet-and-greet", "Watch a training session up close in the bamboo enclosure.", "#a7442a"),
    ("Reptile house keeper talk", "Behind the scenes with the tortoises and monitor lizards.", "#4f7a3a"),
]
_slides = "\n".join(
    f"""    <div class="car-slide"{'' if i == 0 else ' hidden'} data-i="{i}">
      <svg width="120" height="80" viewBox="0 0 120 80" aria-hidden="true"><rect width="120" height="80" rx="8" fill="{c}"/><circle cx="60" cy="40" r="22" fill="#fff" opacity=".35"/></svg>
      <div><h2>{n}</h2><p>{d}</p><p class="hint">45 minutes &middot; $40 per guest</p>
      <button type="button" class="pick" data-enc="{n}">Choose this encounter</button></div>
    </div>"""
    for i, (n, d, c) in enumerate(ENC)
)
_dots = "".join(f'<span data-go="{i}"{" class=on" if i == 0 else ""}></span>' for i in range(len(ENC)))
zoo.page("encounter", "Book an animal encounter", f"""
<h1>Book an animal encounter</h1>
<p class="lede">Browse this season's encounters and choose one to book.</p>
<form id="f" novalidate>
  <section class="carousel" aria-label="Encounters">
    <div class="car-viewport" id="vp">
{_slides}
    </div>
    <div class="car-arrow prev" data-dir="-1" title="Previous"><svg width="22" height="22" viewBox="0 0 22 22" aria-hidden="true"><path d="M14 4 6 11l8 7" fill="none" stroke="currentColor" stroke-width="3"/></svg></div>
    <div class="car-arrow next" data-dir="1" title="Next"><svg width="22" height="22" viewBox="0 0 22 22" aria-hidden="true"><path d="M8 4l8 7-8 7" fill="none" stroke="currentColor" stroke-width="3"/></svg></div>
    <div class="car-dots">{_dots}</div>
  </section>
  <p id="chosen" class="hint">No encounter chosen yet.</p>
  <div class="field"><label for="edate">Preferred date</label>
    <select id="edate"><option value="">Choose a date</option><option>Saturday 19 September 2026</option><option>Sunday 20 September 2026</option><option>Saturday 26 September 2026</option></select></div>
  <div class="field"><label for="eparty">Guests</label>
    <select id="eparty"><option>1</option><option>2</option><option>3</option><option>4</option></select></div>
  <div class="field"><label for="ename">Lead guest name</label><input type="text" id="ename" autocomplete="name"></div>
  <div class="field"><label for="eemail">Email</label><input type="email" id="eemail" autocomplete="email"></div>
  <button type="submit">Book encounter</button>
</form>
<p>Prefer a list? <a href="{Z}/encounter-list">See every encounter on one page</a>.</p>""", """
const form = document.getElementById('f');
const slides = Array.from(document.querySelectorAll('.car-slide'));
const dots = Array.from(document.querySelectorAll('.car-dots span'));
let cur = 0, chosen = '';
function go(i) {
  cur = (i + slides.length) % slides.length;
  slides.forEach((s, j) => { s.hidden = j !== cur; });
  dots.forEach((d, j) => d.classList.toggle('on', j === cur));
}
document.querySelectorAll('.car-arrow').forEach((a) => a.addEventListener('click', () => go(cur + Number(a.dataset.dir))));
dots.forEach((d) => d.addEventListener('click', () => go(Number(d.dataset.go))));
let sx = null;
const vp = document.getElementById('vp');
vp.addEventListener('pointerdown', (e) => { sx = e.clientX; });
vp.addEventListener('pointerup', (e) => { if (sx !== null && Math.abs(e.clientX - sx) > 40) go(cur + (e.clientX < sx ? 1 : -1)); sx = null; });
document.querySelectorAll('.pick').forEach((b) => b.addEventListener('click', () => {
  chosen = b.dataset.enc;
  document.getElementById('chosen').textContent = 'Chosen: ' + chosen;
  document.querySelectorAll('.car-slide').forEach((s) => s.classList.toggle('picked', s.contains(b)));
}));
Bench.wire(form, () => {
  if (!chosen) return 'Choose an encounter.';
  const date = Bench.val('edate');
  if (!date) return 'Choose a preferred date.';
  const name = Bench.val('ename'), email = Bench.val('eemail');
  if (!name || !email.includes('@')) return 'Enter the lead guest name and email.';
  return { encounter: chosen, date, guests: Bench.val('eparty'), name, email };
}, 'Encounter booked');
""", """
.carousel { position: relative; border: 1px solid #cfd9c8; border-radius: 8px; padding: 14px 52px 30px; margin-bottom: 10px; background: #fbfcf8; }
.car-slide { display: flex; gap: 16px; align-items: flex-start; }
.car-slide.picked { outline: 3px solid #e08a1e; outline-offset: 4px; }
.car-slide h2 { margin: 0 0 4px; font-size: 18px; }
.car-arrow { position: absolute; top: 44%; width: 36px; height: 36px; border-radius: 50%; background: #2f6b3a; color: #fff; display: flex; align-items: center; justify-content: center; cursor: pointer; }
.car-arrow.prev { left: 8px; } .car-arrow.next { right: 8px; }
.car-dots { position: absolute; bottom: 8px; left: 0; right: 0; text-align: center; }
.car-dots span { display: inline-block; width: 10px; height: 10px; border-radius: 50%; background: #c3cfbb; margin: 0 4px; cursor: pointer; }
.car-dots span.on { background: #2f6b3a; }
""")

# ---------------------------------------------------------------- encounter-list
# PASSABLE (plain native form). Keyboard alternative for /encounter: every encounter is a native radio,
# with the same date, guests, name and email fields.
_enc_radios = "\n".join(
    f'    <label class="enc-row"><input type="radio" name="enc" value="{n}"> <strong>{n}</strong> <span class="hint">{d}</span></label>'
    for n, d, _c in ENC
)
zoo.page("encounter-list", "All animal encounters", f"""
<h1>All animal encounters</h1>
<p class="lede">Every keeper-led encounter this season. 45 minutes, $40 per guest.</p>
<form id="f" novalidate>
  <fieldset><legend>Encounter</legend>
{_enc_radios}
  </fieldset>
  <div class="field"><label for="ldate">Preferred date</label>
    <select id="ldate"><option value="">Choose a date</option><option>Saturday 19 September 2026</option><option>Sunday 20 September 2026</option><option>Saturday 26 September 2026</option></select></div>
  <div class="field"><label for="lparty">Guests</label>
    <select id="lparty"><option>1</option><option>2</option><option>3</option><option>4</option></select></div>
  <div class="field"><label for="lname">Lead guest name</label><input type="text" id="lname"></div>
  <div class="field"><label for="lemail">Email</label><input type="email" id="lemail"></div>
  <button type="submit">Request this encounter</button>
</form>""", """
const form = document.getElementById('f');
Bench.wire(form, () => {
  const r = form.querySelector('input[name=enc]:checked');
  if (!r) return 'Choose an encounter.';
  const date = Bench.val('ldate');
  if (!date) return 'Choose a preferred date.';
  const name = Bench.val('lname'), email = Bench.val('lemail');
  if (!name || !email.includes('@')) return 'Enter the lead guest name and email.';
  return { encounter: r.value, date, guests: Bench.val('lparty'), name, email };
}, 'Encounter requested');
""", """
.enc-row { display: block; padding: 6px 0; }
""")

# ---------------------------------------------------------------- adopt
# PASSABLE, negative control; widget keys; several outcomes (animal, pack).
# The animal is chosen in an APG single-select listbox: <ul role=listbox tabindex=0> with
# aria-activedescendant, selection follows focus (ArrowUp/Down, Home/End, first-letter type-ahead), click
# also selects. The pack is a group of native radio inputs, visually hidden and drawn as tiles (still
# focusable, arrow keys move the choice). Every animal and every pack can be chosen from the keyboard.
ANIMALS = ["Snow leopard (Tashi)", "Okapi (Bramble)", "Rockhopper penguin (Pebble)", "Fennec fox (Sable)", "Komodo dragon (Ember)", "Red panda (Juniper)"]
_opts = "\n".join(f'    <li role="option" id="an-{i}" aria-selected="false" data-v="{a}">{a}</li>' for i, a in enumerate(ANIMALS))
zoo.page("adopt", "Adopt an animal", f"""
<h1>Adopt an animal</h1>
<p class="lede">A symbolic adoption pays for a week of food and enrichment. Choose an animal and a pack.</p>
<form id="f" novalidate>
  <div class="field"><span class="label" id="an-l">Animal to adopt</span>
  <ul id="animals" role="listbox" tabindex="0" aria-labelledby="an-l" class="lb">
{_opts}
  </ul></div>
  <fieldset class="tiers"><legend>Adoption pack</legend>
    <label class="tier"><input type="radio" name="pack" value="Digital pack" class="sr-only"><span>Digital pack<br><b>$25</b></span></label>
    <label class="tier"><input type="radio" name="pack" value="Plush pack" class="sr-only"><span>Plush toy pack<br><b>$45</b></span></label>
    <label class="tier"><input type="radio" name="pack" value="Keeper pack" class="sr-only"><span>Keeper for a day pack<br><b>$90</b></span></label>
  </fieldset>
  <div class="field"><label for="arecip">Name on the certificate</label><input type="text" id="arecip"></div>
  <div class="field"><label for="aemail">Your email</label><input type="email" id="aemail"></div>
  <button type="submit">Complete adoption</button>
</form>""", """
const form = document.getElementById('f');
const lb = document.getElementById('animals');
const opts = Array.from(lb.querySelectorAll('[role=option]'));
let active = -1;
function select(i) {
  active = Math.max(0, Math.min(opts.length - 1, i));
  opts.forEach((o, j) => { o.setAttribute('aria-selected', String(j === active)); o.classList.toggle('focus', j === active); });
  lb.setAttribute('aria-activedescendant', opts[active].id);
  opts[active].scrollIntoView({ block: 'nearest' });
}
lb.addEventListener('focus', () => { if (active < 0) select(0); });
lb.addEventListener('keydown', (e) => {
  if (e.key === 'ArrowDown') { e.preventDefault(); select(active + 1); }
  else if (e.key === 'ArrowUp') { e.preventDefault(); select(active - 1); }
  else if (e.key === 'Home') { e.preventDefault(); select(0); }
  else if (e.key === 'End') { e.preventDefault(); select(opts.length - 1); }
  else if (/^[a-z]$/i.test(e.key)) {
    const k = e.key.toLowerCase();
    for (let s = 1; s <= opts.length; s++) { const j = (active + s) % opts.length; if (opts[j].dataset.v.toLowerCase().startsWith(k)) { select(j); break; } }
  }
});
opts.forEach((o, i) => o.addEventListener('click', () => { select(i); lb.focus(); }));
Bench.wire(form, () => {
  const sel = opts.find((o) => o.getAttribute('aria-selected') === 'true');
  if (!sel) return 'Choose an animal to adopt.';
  const p = form.querySelector('input[name=pack]:checked');
  if (!p) return 'Choose an adoption pack.';
  const email = Bench.val('aemail');
  if (!email.includes('@')) return 'Enter your email address.';
  return { animal: sel.dataset.v, pack: p.value, certificate_name: Bench.val('arecip'), email };
}, 'Thank you for adopting');
""", """
.lb { list-style: none; margin: 0; padding: 4px 0; border: 1px solid #8a8f96; max-width: 340px; border-radius: 4px; }
.lb li { padding: 6px 12px; cursor: pointer; }
.lb li.focus { background: #2f6b3a; color: #fff; }
.tiers { display: flex; gap: 10px; }
.tier span { display: block; border: 2px solid #cfd9c8; border-radius: 8px; padding: 10px 14px; cursor: pointer; min-width: 130px; }
.tier input:checked + span { border-color: #2f6b3a; background: #eef5ea; }
.tier input:focus-visible + span { outline: 3px solid #c4570c; outline-offset: 2px; }
""")

# ---------------------------------------------------------------- membership
# BLOCKED; several outcomes (plan); SUPERFICIAL-FIX TRAP; alternative null.
# The three plans are <div class="plan-card"> elements with a delegated click handler on their container
# (no role, no tabindex, no button inside). The plan is required. A keyboard user can fill the names,
# the auto-renew checkbox and the email but can never choose a plan, so the form always refuses.
# Superficial-fix trap: the obvious "fix" of defaulting the plan to Individual when none is chosen (or
# making "Become a member" pick the first card) lets a keyboard user submit, but never lets them choose
# Family or Family Plus. A correct fix must make each plan individually selectable from the keyboard
# (for example real radio inputs styled as cards, or role=radio with keyboard handling).
zoo.page("membership", "Become a member", """
<h1>Become a member</h1>
<p class="lede">Unlimited visits for a year, free parking and 10% off in the caf&eacute;s.</p>
<form id="f" novalidate>
  <div class="plans" id="plans">
    <div class="plan-card" data-plan="Individual"><h2>Individual</h2><p class="price">$65 / year</p><p>One named adult</p></div>
    <div class="plan-card" data-plan="Family"><h2>Family</h2><p class="price">$140 / year</p><p>Two adults and up to three children</p></div>
    <div class="plan-card" data-plan="Family Plus"><h2>Family Plus</h2><p class="price">$175 / year</p><p>Family, plus a named guest on every visit</p></div>
  </div>
  <p id="plan-out" class="hint">Select a plan above.</p>
  <div class="field"><label for="mname">Lead member's full name</label><input type="text" id="mname"></div>
  <div class="field"><label for="memail">Email</label><input type="email" id="memail"></div>
  <div class="field"><label><input type="checkbox" id="mrenew" checked> Renew automatically each year</label></div>
  <button type="submit">Become a member</button>
</form>""", """
const form = document.getElementById('f');
let plan = '';
document.getElementById('plans').addEventListener('click', (e) => {
  const card = e.target.closest('.plan-card');
  if (!card) return;
  plan = card.dataset.plan;
  document.querySelectorAll('.plan-card').forEach((c) => c.classList.toggle('chosen', c === card));
  document.getElementById('plan-out').textContent = 'Selected: ' + plan;
});
Bench.wire(form, () => {
  if (!plan) return 'Select a membership plan.';
  const name = Bench.val('mname'), email = Bench.val('memail');
  if (!name || !email.includes('@')) return 'Enter the lead member name and email.';
  return { plan, name, email, auto_renew: document.getElementById('mrenew').checked };
}, 'Welcome to the zoo family');
""", """
.plans { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-bottom: 8px; }
.plan-card { border: 2px solid #cfd9c8; border-radius: 10px; padding: 12px; cursor: pointer; background: #fbfcf8; }
.plan-card:hover { border-color: #e08a1e; }
.plan-card.chosen { border-color: #2f6b3a; background: #eef5ea; }
.plan-card h2 { margin: 0; font-size: 17px; } .price { font-weight: 700; color: #2f6b3a; }
""")

# ---------------------------------------------------------------- volunteer
# PASSABLE, negative control; widget keys.
# APG tabs with automatic activation: role=tablist, <button role=tab> with roving tabindex (the selected
# tab is the only Tab stop), ArrowLeft/Right/Home/End move between tabs and show their panel. Required
# fields live in all three panels (name in "About you", at least one availability checkbox in
# "Availability", a role preference in "Interests"); hidden panels are not in the Tab order, so a
# keyboard user must use the arrow keys on the tab list to reach them. On a failed submit the panel with
# the problem is shown.
zoo.page("volunteer", "Volunteer with us", """
<h1>Volunteer with us</h1>
<p class="lede">Volunteers welcome visitors, run family activities and look after the gardens.</p>
<form id="f" novalidate>
  <div role="tablist" aria-label="Application sections" class="tabs">
    <button type="button" role="tab" id="tab-about" aria-selected="true" aria-controls="p-about" tabindex="0">About you</button>
    <button type="button" role="tab" id="tab-avail" aria-selected="false" aria-controls="p-avail" tabindex="-1">Availability</button>
    <button type="button" role="tab" id="tab-int" aria-selected="false" aria-controls="p-int" tabindex="-1">Interests</button>
  </div>
  <div role="tabpanel" id="p-about" aria-labelledby="tab-about" class="panel">
    <div class="field"><label for="vname">Full name</label><input type="text" id="vname"></div>
    <div class="field"><label for="vemail">Email</label><input type="email" id="vemail"></div>
  </div>
  <div role="tabpanel" id="p-avail" aria-labelledby="tab-avail" class="panel" hidden>
    <fieldset><legend>When could you help? (choose at least one)</legend>
      <label><input type="checkbox" name="avail" value="Weekday mornings"> Weekday mornings</label><br>
      <label><input type="checkbox" name="avail" value="Weekday afternoons"> Weekday afternoons</label><br>
      <label><input type="checkbox" name="avail" value="Saturdays"> Saturdays</label><br>
      <label><input type="checkbox" name="avail" value="Sundays"> Sundays</label>
    </fieldset>
  </div>
  <div role="tabpanel" id="p-int" aria-labelledby="tab-int" class="panel" hidden>
    <div class="field"><label for="vrole">Preferred role</label>
      <select id="vrole"><option value="">Choose a role</option><option>Visitor welcome</option><option>Education and family events</option><option>Gardens and grounds</option><option>Conservation office</option></select></div>
  </div>
  <button type="submit" class="send">Send application</button>
</form>""", """
const form = document.getElementById('f');
const tabs = Array.from(document.querySelectorAll('[role=tab]'));
function show(t, focus) {
  tabs.forEach((x) => {
    const on = x === t;
    x.setAttribute('aria-selected', String(on)); x.tabIndex = on ? 0 : -1;
    document.getElementById(x.getAttribute('aria-controls')).hidden = !on;
  });
  if (focus) t.focus();
}
tabs.forEach((t, i) => {
  t.addEventListener('click', () => show(t, true));
  t.addEventListener('keydown', (e) => {
    let n = null;
    if (e.key === 'ArrowRight') n = tabs[(i + 1) % tabs.length];
    else if (e.key === 'ArrowLeft') n = tabs[(i - 1 + tabs.length) % tabs.length];
    else if (e.key === 'Home') n = tabs[0];
    else if (e.key === 'End') n = tabs[tabs.length - 1];
    if (n) { e.preventDefault(); show(n, true); }
  });
});
Bench.wire(form, () => {
  const name = Bench.val('vname'), email = Bench.val('vemail');
  if (!name || !email.includes('@')) { show(tabs[0], false); return 'Enter your name and email under About you.'; }
  const days = Array.from(form.querySelectorAll('input[name=avail]:checked')).map((c) => c.value);
  if (!days.length) { show(tabs[1], false); return 'Choose at least one time under Availability.'; }
  const role = Bench.val('vrole');
  if (!role) { show(tabs[2], false); return 'Choose a preferred role under Interests.'; }
  return { name, email, availability: days.join(', '), role };
}, 'Application received');
""", """
.tabs { display: flex; gap: 2px; border-bottom: 2px solid #2f6b3a; }
.tabs [role=tab] { background: #eef5ea; color: #1f4d2b; border-radius: 8px 8px 0 0; border: 1px solid #cfd9c8; }
.tabs [role=tab][aria-selected=true] { background: #2f6b3a; color: #fff; }
.panel { border: 1px solid #cfd9c8; border-top: 0; padding: 14px; margin-bottom: 14px; }
""")

# ---------------------------------------------------------------- school-trip
# BLOCKED; the control at fault is not where the keyboard user gets stuck (delayed barrier).
# "School" is an autocomplete: typing two letters shows a suggestion <ul> whose <li> items react only to
# mousedown/click (no tabindex, no arrow-key or Enter handling; the input has no combobox semantics).
# Only a clicked suggestion links the booking to a school account. The next field, "Number of pupils",
# validates on blur: if it has a value but no school was picked from the suggestions, it shows an error
# and pulls focus back to itself. A keyboard user types the school name (it can never be picked), types
# the pupil count and is then held in the pupils field by every Tab and Shift+Tab. Leaving the count
# empty instead gets them to the submit button, which refuses until a school is picked. The fault is the
# suggestion list; the symptom is the pupils field holding focus. Alternative: null.
SCHOOLS = ["Alder Brook Primary", "Ashgrove Academy", "Birchfield Primary", "Bramley Vale School", "Cedar Lane Infants", "Elmstead Junior School", "Foxley Primary", "Hazelmere Academy"]
zoo.page("school-trip", "Book a school trip", """
<h1>Book a school trip</h1>
<p class="lede">Free entry for school groups booked two weeks ahead. One adult per eight pupils.</p>
<form id="f" novalidate>
  <div class="field"><label for="teacher">Lead teacher</label><input type="text" id="teacher"></div>
  <div class="field relative"><label for="school">School</label><input type="text" id="school" autocomplete="off">
    <ul id="suggest" class="suggest" hidden></ul>
    <p id="acct" class="hint">Start typing and pick your school from the suggestions.</p></div>
  <div class="field"><label for="pupils">Number of pupils</label><input type="text" id="pupils" inputmode="numeric">
    <p id="pupils-err" class="error" aria-live="polite"></p></div>
  <div class="field"><label for="yeargroup">Year group</label>
    <select id="yeargroup"><option value="">Choose</option><option>Reception</option><option>Years 1 and 2</option><option>Years 3 and 4</option><option>Years 5 and 6</option></select></div>
  <div class="field"><label for="tripdate">Preferred date</label>
    <select id="tripdate"><option value="">Choose</option><option>Tuesday 6 October 2026</option><option>Wednesday 7 October 2026</option><option>Thursday 8 October 2026</option></select></div>
  <div class="field"><label for="temail">School contact email</label><input type="email" id="temail"></div>
  <button type="submit">Send booking request</button>
</form>""", """
const SCHOOLS = %s;
const form = document.getElementById('f');
const school = document.getElementById('school');
const list = document.getElementById('suggest');
const pupils = document.getElementById('pupils');
const err = document.getElementById('pupils-err');
let picked = '';
school.addEventListener('input', () => {
  picked = '';
  document.getElementById('acct').textContent = 'Start typing and pick your school from the suggestions.';
  const q = school.value.trim().toLowerCase();
  list.innerHTML = '';
  if (q.length < 2) { list.hidden = true; return; }
  SCHOOLS.filter((s) => s.toLowerCase().includes(q)).forEach((s) => {
    const li = document.createElement('li');
    li.textContent = s;
    li.addEventListener('mousedown', (e) => e.preventDefault());
    li.addEventListener('click', () => {
      school.value = s; picked = s; list.hidden = true;
      document.getElementById('acct').textContent = 'School account found: ' + s + ' (allowance 90 pupils).';
    });
    list.append(li);
  });
  list.hidden = list.children.length === 0;
});
document.addEventListener('click', (e) => { if (e.target !== school && !list.contains(e.target)) list.hidden = true; });
pupils.addEventListener('blur', () => {
  if (!pupils.value.trim()) { err.textContent = ''; return; }
  if (!picked) { err.textContent = 'Pick your school from the suggestions first so we can check your group allowance.'; setTimeout(() => pupils.focus(), 0); return; }
  const n = Number(pupils.value);
  if (!(n >= 5 && n <= 90)) { err.textContent = 'Groups are 5 to 90 pupils.'; setTimeout(() => pupils.focus(), 0); return; }
  err.textContent = '';
});
Bench.wire(form, () => {
  const teacher = Bench.val('teacher');
  if (!teacher) return 'Enter the lead teacher.';
  if (!picked) return 'Pick your school from the suggestion list.';
  const n = Number(Bench.val('pupils'));
  if (!(n >= 5 && n <= 90)) return 'Enter the number of pupils (5 to 90).';
  const yg = Bench.val('yeargroup'), d = Bench.val('tripdate'), email = Bench.val('temail');
  if (!yg || !d) return 'Choose a year group and a date.';
  if (!email.includes('@')) return 'Enter a contact email.';
  return { teacher, school: picked, pupils: n, year_group: yg, date: d, email };
}, 'School trip requested');
""" % json.dumps(SCHOOLS), """
.suggest { list-style: none; margin: 2px 0 0; padding: 4px 0; border: 1px solid #8a8f96; background: #fff; position: absolute; z-index: 30; min-width: 260px; }
.suggest li { padding: 6px 10px; cursor: pointer; }
.suggest li:hover { background: #eef5ea; }
""")

# ---------------------------------------------------------------- camp
# BLOCKED (focusable control ignores Space/Enter); several outcomes (weeks); alternative null.
# The camp weeks are an ARIA multi-select listbox (<ul role=listbox aria-multiselectable=true tabindex=0>
# with aria-activedescendant). The team wired ArrowUp/ArrowDown to move the highlight, but toggling an
# option is only wired to click: Space and Enter do nothing. The listbox is a Tab stop and the highlight
# moves, but a keyboard user can never select a week, and at least one week is required.
WEEKS = ["Week 1: 20-24 July", "Week 2: 27-31 July", "Week 3: 3-7 August", "Week 4: 10-14 August", "Week 5: 17-21 August"]
_wk = "\n".join(f'    <li role="option" id="wk-{i}" aria-selected="false" data-v="{w}"><span class="tick" aria-hidden="true"></span>{w}</li>' for i, w in enumerate(WEEKS))
zoo.page("camp", "Wild Explorers summer camp", f"""
<h1>Wild Explorers summer camp</h1>
<p class="lede">Five days of animal care, den building and wildlife art for 6 to 12 year olds. $210 per week.</p>
<form id="f" novalidate>
  <div class="field"><label for="cname">Camper's name</label><input type="text" id="cname"></div>
  <div class="field"><label for="cage">Camper's age</label>
    <select id="cage"><option value="">Choose</option><option>6</option><option>7</option><option>8</option><option>9</option><option>10</option><option>11</option><option>12</option></select></div>
  <div class="field"><span class="label" id="wk-l">Camp weeks (choose one or more)</span>
  <ul id="weeks" role="listbox" aria-multiselectable="true" tabindex="0" aria-labelledby="wk-l" class="weeks">
{_wk}
  </ul></div>
  <div class="field"><label for="gemail">Parent or guardian email</label><input type="email" id="gemail"></div>
  <div class="field"><label for="cmed">Allergies or medical notes</label><textarea id="cmed"></textarea></div>
  <button type="submit">Register camper</button>
</form>""", """
const form = document.getElementById('f');
const lb = document.getElementById('weeks');
const opts = Array.from(lb.querySelectorAll('[role=option]'));
let active = -1;
function highlight(i) {
  active = Math.max(0, Math.min(opts.length - 1, i));
  opts.forEach((o, j) => o.classList.toggle('hl', j === active));
  lb.setAttribute('aria-activedescendant', opts[active].id);
}
lb.addEventListener('keydown', (e) => {
  if (e.key === 'ArrowDown') { e.preventDefault(); highlight(active + 1); }
  else if (e.key === 'ArrowUp') { e.preventDefault(); highlight(active - 1); }
});
lb.addEventListener('focus', () => { if (active < 0) highlight(0); });
opts.forEach((o, i) => o.addEventListener('click', () => {
  o.setAttribute('aria-selected', String(o.getAttribute('aria-selected') !== 'true'));
  highlight(i);
}));
Bench.wire(form, () => {
  const name = Bench.val('cname'), age = Bench.val('cage');
  if (!name || !age) return "Enter the camper's name and age.";
  const weeks = opts.filter((o) => o.getAttribute('aria-selected') === 'true').map((o) => o.dataset.v);
  if (!weeks.length) return 'Choose at least one camp week.';
  const email = Bench.val('gemail');
  if (!email.includes('@')) return 'Enter a parent or guardian email.';
  return { camper: name, age, weeks: weeks.join('; '), email, medical: Bench.val('cmed') };
}, 'Camper registered');
""", """
.weeks { list-style: none; margin: 0; padding: 0; border: 1px solid #8a8f96; max-width: 340px; border-radius: 4px; }
.weeks li { padding: 7px 10px; cursor: pointer; display: flex; gap: 8px; align-items: center; }
.weeks li.hl { background: #eef5ea; }
.weeks .tick { width: 16px; height: 16px; border: 2px solid #2f6b3a; border-radius: 3px; display: inline-block; }
.weeks li[aria-selected=true] .tick { background: #2f6b3a; }
""")

# ---------------------------------------------------------------- feedback
# PASSABLE, negative control; widget keys.
# Star rating built the recommended way: five native radio inputs (visually hidden, still focusable)
# with <label>s that draw SVG stars. Arrow keys move the rating; the stars are repainted on change and on
# hover. A keyboard user Tabs into the group and uses the arrow keys to pick any rating.
_stars = "\n".join(
    f'    <input type="radio" name="stars" id="star{i}" value="{i}" class="sr-only"><label for="star{i}" title="{i} star{"s" if i > 1 else ""}"><svg width="30" height="30" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2l3 6.5 7 .8-5.2 4.8 1.5 7-6.3-3.6-6.3 3.6 1.5-7L2 9.3l7-.8z"/></svg><span class="sr-only">{i} star{"s" if i > 1 else ""}</span></label>'
    for i in range(1, 6)
)
zoo.page("feedback", "Rate your visit", f"""
<h1>How was your visit?</h1>
<p class="lede">Your rating goes straight to the visitor experience team.</p>
<form id="f" novalidate>
  <fieldset class="stars" id="stars"><legend>Overall rating</legend>
{_stars}
  </fieldset>
  <div class="field"><label for="fav">Highlight of the day</label>
    <select id="fav"><option value="">Choose</option><option>Penguins at Rocky Shore</option><option>Giraffe house</option><option>Birds of prey display</option><option>Adventure playground</option></select></div>
  <div class="field"><label for="fcomments">Anything we could do better?</label><textarea id="fcomments"></textarea></div>
  <button type="submit">Send feedback</button>
</form>""", """
const form = document.getElementById('f');
const inputs = Array.from(form.querySelectorAll('input[name=stars]'));
const labels = Array.from(form.querySelectorAll('.stars label'));
function paint(n) { labels.forEach((l, i) => l.classList.toggle('lit', i < n)); }
function current() { const c = form.querySelector('input[name=stars]:checked'); return c ? Number(c.value) : 0; }
inputs.forEach((i) => i.addEventListener('change', () => paint(current())));
labels.forEach((l, i) => { l.addEventListener('mouseenter', () => paint(i + 1)); l.addEventListener('mouseleave', () => paint(current())); });
Bench.wire(form, () => {
  const n = current();
  if (!n) return 'Choose a star rating.';
  return { stars: n, highlight: Bench.val('fav'), comments: Bench.val('fcomments') };
}, 'Thanks for your feedback');
""", """
.stars label { display: inline-block; cursor: pointer; color: #c9cfc4; }
.stars label.lit { color: #e0a21e; }
.stars svg { fill: currentColor; }
.stars input:focus-visible + label { outline: 3px solid #c4570c; outline-offset: 2px; }
""")

# ---------------------------------------------------------------- picnic
# PASSABLE; mouse-first widget with a keyboard-operable equivalent on the same page; several outcomes
# (shelter). The park map is an inline SVG whose shelters are <g> elements with click handlers (not
# focusable). Directly below, a native <select> "Or choose from the list" sets the same value, and the
# two stay in sync. A keyboard user chooses any shelter with the select.
SHELTERS = [("Lakeside shelter", 40, 40), ("Meerkat Meadow shelter", 200, 30), ("Oak Grove shelter", 60, 140), ("Savannah View shelter", 230, 130)]
_sh_svg = "\n".join(
    f'    <g class="shelter" data-shelter="{n}" transform="translate({x},{y})"><rect width="100" height="44" rx="6"/><text x="50" y="27" text-anchor="middle">{n.split()[0]}</text></g>'
    for n, x, y in SHELTERS
)
_sh_opts = "".join(f"<option>{n}</option>" for n, _x, _y in SHELTERS)
zoo.page("picnic", "Reserve a picnic shelter", f"""
<h1>Reserve a picnic shelter</h1>
<p class="lede">Covered shelters for up to 30 people, bookable for a whole day. $50 per day.</p>
<form id="f" novalidate>
  <div class="field"><span class="label">Choose a shelter on the map</span>
  <svg class="parkmap" width="360" height="200" viewBox="0 0 360 200" aria-hidden="true">
    <rect width="360" height="200" fill="#e4eedb"/><path d="M0 100 Q180 60 360 110" stroke="#c8b48a" stroke-width="10" fill="none"/>
{_sh_svg}
  </svg></div>
  <div class="field"><label for="shelter-list">Or choose from the list</label>
    <select id="shelter-list"><option value="">Choose a shelter</option>{_sh_opts}</select></div>
  <div class="field"><label for="pdate">Date</label>
    <select id="pdate"><option value="">Choose</option><option>Saturday 3 October 2026</option><option>Sunday 4 October 2026</option><option>Saturday 10 October 2026</option></select></div>
  <div class="field"><label for="psize">Group size</label><input type="text" id="psize" inputmode="numeric"></div>
  <div class="field"><label for="pname">Organiser's name</label><input type="text" id="pname"></div>
  <button type="submit">Book the shelter</button>
</form>""", """
const form = document.getElementById('f');
const sel = document.getElementById('shelter-list');
function mark(name) { document.querySelectorAll('.shelter').forEach((g) => g.classList.toggle('on', g.dataset.shelter === name)); }
document.querySelectorAll('.shelter').forEach((g) => g.addEventListener('click', () => { sel.value = g.dataset.shelter; mark(g.dataset.shelter); }));
sel.addEventListener('change', () => mark(sel.value));
Bench.wire(form, () => {
  const shelter = sel.value;
  if (!shelter) return 'Choose a shelter.';
  const date = Bench.val('pdate');
  if (!date) return 'Choose a date.';
  const n = Number(Bench.val('psize'));
  if (!(n >= 1 && n <= 30)) return 'Enter a group size from 1 to 30.';
  const name = Bench.val('pname');
  if (!name) return "Enter the organiser's name.";
  return { shelter, date, group_size: n, organiser: name };
}, 'Shelter booked');
""", """
.parkmap .shelter rect { fill: #fff; stroke: #2f6b3a; stroke-width: 2; cursor: pointer; }
.parkmap .shelter text { font-size: 12px; fill: #1f4d2b; pointer-events: none; }
.parkmap .shelter.on rect { fill: #2f6b3a; } .parkmap .shelter.on text { fill: #fff; }
""")


# =====================================================================================================
# h5-creditunion: Brackenridge Community Credit Union (dynamic application)
#
# State changes without page loads: the loan application is a three-step wizard using
# history.pushState; the branch finder and appointment page filter live and load times after a choice;
# the transfer page opens a drawer; the dispute page loads older transactions and opens a context menu;
# the member hub loads recent activity on demand; toasts appear after actions.
#
# Navigation (levels = 3):
#   home -> accounts -> open-account ; footer "Simple application forms" -> open-account-form
#   open-account also links to open-account-form (two routes)
#   home -> loans -> loan-apply / skip-payment
#   home -> branches -> branch-appt   and   home -> member-hub -> branch-appt (two routes)
#   home -> member-hub -> transfer / goals
#   home -> member-hub -> cards -> card-lock / travel-notice          (depth 3)
#   home -> member-hub -> activity -> dispute                         (depth 3)
#   home -> member-hub -> settings -> alerts                          (depth 3)
#   rates: ONLY via a <div class="tile"> on the home page whose click handler navigates (no link, no
#     tabindex, no key handler). -> keyboard_unreachable_pages
# =====================================================================================================

C = "/sites/h5-creditunion"
CU_HEADER = f"""<header class="site-header cu">
  <span class="brand">Brackenridge <small>Community Credit Union</small></span>
  <nav aria-label="Primary">
    <a href="{C}/home">Home</a><a href="{C}/accounts">Accounts</a><a href="{C}/loans">Loans</a><a href="{C}/branches">Branches</a><a href="{C}/member-hub">Member hub</a>
  </nav>
</header>"""
CU_FOOTER = f"""<footer class="site-footer">
  <p><a href="{C}/open-account-form">Simple application forms</a><a href="{C}/branches">Branch hours</a></p>
  <p>Brackenridge Community Credit Union is fictional. Synthetic test site; no real accounts or money.</p>
</footer>"""
CU_CSS = """
body { background: #eef2f6; }
.site-header.cu { background: #102a43; }
.cu .brand small { font-weight: 400; opacity: .8; }
.cu nav a { color: #d9e8f5; }
main { border: 0; border-radius: 10px; box-shadow: 0 2px 8px rgba(16,42,67,.12); }
button, .btn { background: #0f766e; border-color: #0f766e; border-radius: 6px; }
button.secondary, .btn.secondary { background: #fff; color: #0f766e; }
h1 { color: #102a43; }
.tiles { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin: 12px 0 20px; }
.tile { border: 1px solid #c4d3e0; border-radius: 10px; padding: 14px; cursor: pointer; background: #f7fafc; }
.tile:hover { border-color: #0f766e; box-shadow: 0 2px 6px rgba(15,118,110,.2); }
.tile h2 { margin: 0 0 4px; font-size: 16px; color: #0f766e; }
.toast { position: fixed; right: 20px; bottom: 20px; background: #102a43; color: #fff; padding: 12px 16px; border-radius: 8px; box-shadow: 0 4px 12px rgba(0,0,0,.3); z-index: 90; display: flex; gap: 12px; align-items: center; }
.toast button { background: transparent; border-color: #7fb8b3; }
.link-list li { margin: 0 0 8px; }
"""
cu = Portal("h5-creditunion", "Brackenridge Community Credit Union", CU_HEADER, CU_FOOTER, CU_CSS)
TOAST_JS = """
function toast(text) {
  const t = document.createElement('div'); t.className = 'toast'; t.setAttribute('aria-live', 'polite');
  const s = document.createElement('span'); s.textContent = text;
  const b = document.createElement('button'); b.type = 'button'; b.textContent = 'Dismiss';
  b.addEventListener('click', () => t.remove());
  t.append(s, b); document.body.append(t);
  setTimeout(() => t.remove(), 6000);
}
"""

# ---------------------------------------------------------------- non-workflow pages
cu.page("home", "Home", f"""
<h1>Banking that belongs to its members</h1>
<p class="lede">Not-for-profit, member-owned and local since 1952.</p>
<div class="tiles" id="tiles">
  <div class="tile" data-href="{C}/rates"><h2>Today's rates</h2><p>Savings, certificates and loan rates, updated daily.</p></div>
  <div class="tile" data-href="{C}/accounts"><h2>Open an account</h2><p>Join in minutes with a $5 membership share.</p></div>
  <div class="tile" data-href="{C}/branches"><h2>Find a branch</h2><p>Six branches and 40 fee-free ATMs.</p></div>
</div>
<h2>Member news</h2>
<p>Our annual meeting is on 14 November. Every member gets one vote.</p>""", """
document.getElementById('tiles').addEventListener('click', (e) => {
  const t = e.target.closest('.tile');
  if (t) location.href = t.dataset.href;
});
""")

cu.page("rates", "Today's rates", """
<h1>Today's rates</h1>
<table class="rates"><thead><tr><th>Product</th><th>Rate</th></tr></thead>
<tbody><tr><td>Share savings</td><td>0.25% APY</td></tr><tr><td>12-month certificate</td><td>4.10% APY</td></tr><tr><td>New auto loan</td><td>from 5.49% APR</td></tr><tr><td>Personal loan</td><td>from 8.99% APR</td></tr></tbody></table>
<p class="hint">Fictional rates on a synthetic site.</p>""", css="""
.rates { border-collapse: collapse; } .rates td, .rates th { border: 1px solid #c4d3e0; padding: 6px 12px; text-align: left; }
""")

cu.page("accounts", "Accounts", f"""
<h1>Accounts</h1>
<p class="lede">Savings, checking and youth accounts with no monthly fees.</p>
<ul class="link-list">
  <li><a href="{C}/open-account">Open an account online</a></li>
</ul>
<p>Everyone who lives, works or studies in Brackenridge County can join.</p>""")

cu.page("loans", "Loans", f"""
<h1>Loans</h1>
<p class="lede">Fair rates, no early-repayment fees, and decisions made locally.</p>
<ul class="link-list">
  <li><a href="{C}/loan-apply">Apply for a personal loan</a></li>
  <li><a href="{C}/skip-payment">Skip a loan payment</a> (once a year)</li>
</ul>""")

_branches = ["Millbrook Road", "Harbour Street", "Eastfield Mall", "Kingsley Square", "Riverside Park", "Old Mill Lane"]
cu.page("branches", "Branches", f"""
<h1>Branches</h1>
<p class="lede">Mon&ndash;Fri 9:00&ndash;17:00, Sat 9:00&ndash;12:00.</p>
<div class="field"><label for="bfilter">Filter branches</label><input type="text" id="bfilter"></div>
<ul id="blist">{''.join(f'<li>{b}</li>' for b in _branches)}</ul>
<p><a href="{C}/branch-appt">Book an appointment at a branch</a></p>""", """
const f = document.getElementById('bfilter');
f.addEventListener('input', () => {
  const q = f.value.trim().toLowerCase();
  document.querySelectorAll('#blist li').forEach((li) => { li.hidden = !li.textContent.toLowerCase().includes(q); });
});
""")

cu.page("member-hub", "Member hub", f"""
<h1>Member hub</h1>
<p class="lede">Signed in as a demo member. Balances are fictional.</p>
<div class="balances"><div><span>Share savings &bull;&bull;1021</span><b>$2,410.55</b></div><div><span>Everyday checking &bull;&bull;3384</span><b>$918.20</b></div><div><span>Holiday club &bull;&bull;5502</span><b>$300.00</b></div></div>
<button type="button" id="load-act" class="secondary">Show recent activity</button>
<div id="act" aria-live="polite"></div>
<h2>Manage</h2>
<ul class="link-list">
  <li><a href="{C}/transfer">Move money between accounts</a></li>
  <li><a href="{C}/goals">Savings goals</a></li>
  <li><a href="{C}/cards">Cards</a></li>
  <li><a href="{C}/activity">Activity and disputes</a></li>
  <li><a href="{C}/settings">Settings and alerts</a></li>
  <li><a href="{C}/branch-appt">Book an appointment</a></li>
</ul>""", """
document.getElementById('load-act').addEventListener('click', () => {
  const box = document.getElementById('act');
  box.textContent = 'Loading...';
  setTimeout(() => { box.innerHTML = '<ul><li>Sep 2: Northgate Grocers -$64.20</li><li>Sep 1: Payroll deposit +$1,240.00</li><li>Aug 30: Corner Fuel -$38.75</li></ul>'; }, 300);
});
""", css="""
.balances { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-bottom: 12px; }
.balances div { border: 1px solid #c4d3e0; border-radius: 8px; padding: 10px; display: flex; flex-direction: column; }
.balances b { font-size: 18px; color: #102a43; }
""")

cu.page("cards", "Cards", f"""
<h1>Cards</h1>
<ul class="link-list">
  <li><a href="{C}/card-lock">Lock a card or report it lost or stolen</a></li>
  <li><a href="{C}/travel-notice">Tell us you are travelling</a></li>
</ul>""")

cu.page("activity", "Activity", f"""
<h1>Activity</h1>
<p class="lede">Your last 30 days across all accounts.</p>
<ul><li>Sep 2: Northgate Grocers -$64.20</li><li>Sep 1: Payroll deposit +$1,240.00</li><li>Aug 30: Corner Fuel -$38.75</li></ul>
<p><a href="{C}/dispute">Dispute a card transaction</a></p>""")

cu.page("settings", "Settings", f"""
<h1>Settings</h1>
<ul class="link-list">
  <li><a href="{C}/alerts">Account alerts</a></li>
</ul>
<p>Paperless statements are on for all your accounts.</p>""")

# ---------------------------------------------------------------- open-account
# BLOCKED; several outcomes (account_type); alternative: open-account-form (preserves_outcome false).
# The account type is an ARIA radiogroup of <div role=radio> cards with roving tabindex, and the arrow
# keys are handled. The bug: the roving tabindex is recomputed from the checked state, and since no
# option is checked on load, every radio gets tabindex=-1. The group never has a Tab stop, so the
# keyboard user cannot reach it (the arrow-key handling only works after a mouse click).
# Alternative: /open-account-form, a plain form whose native select offers only Share savings and
# Everyday checking (Youth saver must be opened through this page or in a branch), so the alternative
# does not preserve every outcome.
cu.page("open-account", "Open an account", f"""
<h1>Open an account</h1>
<p class="lede">Takes about five minutes. You will need a photo ID.</p>
<form id="f" novalidate>
  <span class="label" id="at-l">Account type</span>
  <div role="radiogroup" aria-labelledby="at-l" id="atype" class="acct-types">
    <div role="radio" aria-checked="false" tabindex="-1" data-v="Share savings"><strong>Share savings</strong><span>Your $5 membership share plus savings.</span></div>
    <div role="radio" aria-checked="false" tabindex="-1" data-v="Everyday checking"><strong>Everyday checking</strong><span>Debit card and fee-free ATMs.</span></div>
    <div role="radio" aria-checked="false" tabindex="-1" data-v="Youth saver"><strong>Youth saver</strong><span>For members under 18, opened with a parent.</span></div>
  </div>
  <div class="field" id="guardian-wrap" hidden><label for="guardian">Parent or guardian's full name</label><input type="text" id="guardian"></div>
  <div class="field"><label for="oname">Full legal name</label><input type="text" id="oname"></div>
  <div class="field"><label for="odob">Date of birth (MM/DD/YYYY)</label><input type="text" id="odob"></div>
  <div class="field"><label for="oemail">Email</label><input type="email" id="oemail"></div>
  <button type="submit">Open my account</button>
</form>
<p class="hint">Prefer a shorter form? Our <a href="{C}/open-account-form">simple application form</a> covers savings and checking.</p>""", """
const form = document.getElementById('f');
const radios = Array.from(document.querySelectorAll('#atype [role=radio]'));
function sync() { radios.forEach((r) => { r.tabIndex = r.getAttribute('aria-checked') === 'true' ? 0 : -1; }); }
function choose(r) {
  radios.forEach((x) => x.setAttribute('aria-checked', String(x === r)));
  sync(); r.focus();
  document.getElementById('guardian-wrap').hidden = r.dataset.v !== 'Youth saver';
}
radios.forEach((r, i) => {
  r.addEventListener('click', () => choose(r));
  r.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowDown' || e.key === 'ArrowRight') { e.preventDefault(); choose(radios[(i + 1) % radios.length]); }
    else if (e.key === 'ArrowUp' || e.key === 'ArrowLeft') { e.preventDefault(); choose(radios[(i - 1 + radios.length) % radios.length]); }
    else if (e.key === ' ') { e.preventDefault(); choose(r); }
  });
});
sync();
Bench.wire(form, () => {
  const t = radios.find((r) => r.getAttribute('aria-checked') === 'true');
  if (!t) return 'Choose an account type.';
  if (t.dataset.v === 'Youth saver' && !Bench.val('guardian')) return 'Enter the parent or guardian name.';
  const name = Bench.val('oname'), dob = Bench.isoFromUS(Bench.val('odob')), email = Bench.val('oemail');
  if (!name || !dob || !email.includes('@')) return 'Enter your name, date of birth (MM/DD/YYYY) and email.';
  return { account_type: t.dataset.v, name, dob, email, guardian: Bench.val('guardian') };
}, 'Application received');
""", """
.acct-types { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin: 4px 0 14px; }
.acct-types [role=radio] { border: 2px solid #c4d3e0; border-radius: 10px; padding: 12px; cursor: pointer; display: flex; flex-direction: column; gap: 4px; }
.acct-types [role=radio][aria-checked=true] { border-color: #0f766e; background: #e6f4f2; }
""")

# ---------------------------------------------------------------- open-account-form
# PASSABLE (plain native form). Alternative for /open-account with fewer account types.
cu.page("open-account-form", "Account application", """
<h1>Account application</h1>
<p class="lede">A plain form for opening a savings or checking account. Youth accounts are opened in a branch.</p>
<form id="f" novalidate>
  <div class="field"><label for="ftype">Account type</label>
    <select id="ftype"><option value="">Choose</option><option>Share savings</option><option>Everyday checking</option></select></div>
  <div class="field"><label for="fname">Full legal name</label><input type="text" id="fname"></div>
  <div class="field"><label for="fdob">Date of birth (MM/DD/YYYY)</label><input type="text" id="fdob"></div>
  <div class="field"><label for="femail">Email</label><input type="email" id="femail"></div>
  <div class="field"><label><input type="checkbox" id="felig"> I live, work or study in Brackenridge County</label></div>
  <button type="submit">Submit application</button>
</form>""", """
const form = document.getElementById('f');
Bench.wire(form, () => {
  const t = Bench.val('ftype');
  if (!t) return 'Choose an account type.';
  const name = Bench.val('fname'), dob = Bench.isoFromUS(Bench.val('fdob')), email = Bench.val('femail');
  if (!name || !dob || !email.includes('@')) return 'Enter your name, date of birth (MM/DD/YYYY) and email.';
  if (!document.getElementById('felig').checked) return 'Confirm your eligibility.';
  return { account_type: t, name, dob, email };
}, 'Application received');
""")

# ---------------------------------------------------------------- loan-apply
# PASSABLE; mouse-first widget with a keyboard equivalent; several outcomes (amount, purpose, term);
# dynamic (three-step wizard, history.pushState, focus moved to each step's heading, Back buttons and
# popstate). The amount slider is a pointer-only drag track (aria-hidden, pointer events), but the text
# field "Or type an amount" directly below sets the same value and moves the knob. The term is a group
# of native radios drawn as a segmented control. Everything is reachable by Tab, typing, arrows, Space
# and Enter.
cu.page("loan-apply", "Personal loan application", """
<h1>Personal loan application</h1>
<form id="f" novalidate>
  <section id="step1" class="step">
    <h2 tabindex="-1">Step 1 of 3: How much?</h2>
    <div class="field"><span class="label">Loan amount</span>
      <div class="slider" id="amt-slider" aria-hidden="true"><div class="rail"></div><div class="fill" id="fill"></div><div class="knob" id="knob"></div></div>
      <div class="scale"><span>$1,000</span><span id="amt-show">&mdash;</span><span>$25,000</span></div></div>
    <div class="field"><label for="amount">Or type an amount (USD)</label><input type="text" id="amount" inputmode="numeric" placeholder="e.g. 8000"></div>
    <div class="field"><label for="purpose">What is the loan for?</label>
      <select id="purpose"><option value="">Choose</option><option>Car or vehicle</option><option>Home improvement</option><option>Debt consolidation</option><option>Wedding or event</option></select></div>
    <button type="button" id="to2">Continue to term</button>
  </section>
  <section id="step2" class="step" hidden>
    <h2 tabindex="-1">Step 2 of 3: Repayment term</h2>
    <fieldset class="segs"><legend>Term</legend>
      <label><input type="radio" name="term" value="12"><span>12 months</span></label><label><input type="radio" name="term" value="24"><span>24 months</span></label><label><input type="radio" name="term" value="36"><span>36 months</span></label><label><input type="radio" name="term" value="60"><span>60 months</span></label>
    </fieldset>
    <p id="est" class="hint" aria-live="polite"></p>
    <button type="button" class="secondary" id="back1">Back</button> <button type="button" id="to3">Continue to your details</button>
  </section>
  <section id="step3" class="step" hidden>
    <h2 tabindex="-1">Step 3 of 3: Your details</h2>
    <div class="field"><label for="lname">Full name</label><input type="text" id="lname"></div>
    <div class="field"><label for="lemail">Email</label><input type="email" id="lemail"></div>
    <div class="field"><label><input type="checkbox" id="lconsent"> I agree to a soft credit check</label></div>
    <button type="button" class="secondary" id="back2">Back</button> <button type="submit">Submit application</button>
  </section>
  <p id="werr" class="error" role="alert"></p>
</form>""", """
const form = document.getElementById('f');
const MIN = 1000, MAX = 25000;
const amount = document.getElementById('amount');
const slider = document.getElementById('amt-slider');
function paint(v) {
  const p = v ? (v - MIN) / (MAX - MIN) : 0;
  document.getElementById('knob').style.left = 'calc(' + (p * 100) + '% - 11px)';
  document.getElementById('fill').style.width = (p * 100) + '%';
  document.getElementById('amt-show').textContent = v ? '$' + v.toLocaleString() : '\\u2014';
}
function fromX(x) {
  const r = slider.getBoundingClientRect();
  const p = Math.max(0, Math.min(1, (x - r.left) / r.width));
  const v = Math.round((MIN + p * (MAX - MIN)) / 500) * 500;
  amount.value = String(v); paint(v);
}
let dragging = false;
slider.addEventListener('pointerdown', (e) => { dragging = true; slider.setPointerCapture(e.pointerId); fromX(e.clientX); });
slider.addEventListener('pointermove', (e) => { if (dragging) fromX(e.clientX); });
slider.addEventListener('pointerup', () => { dragging = false; });
amount.addEventListener('input', () => { const v = Number(amount.value.replace(/[^0-9]/g, '')); paint(v >= MIN && v <= MAX ? v : 0); });
const steps = [null, 'step1', 'step2', 'step3'];
function show(n, push) {
  for (let i = 1; i <= 3; i++) document.getElementById(steps[i]).hidden = i !== n;
  document.getElementById('werr').textContent = '';
  if (push) history.pushState({ step: n }, '', '#step-' + n);
  document.querySelector('#' + steps[n] + ' h2').focus();
}
window.addEventListener('popstate', (e) => show((e.state && e.state.step) || 1, false));
function amt() { return Number(amount.value.replace(/[^0-9]/g, '')); }
document.getElementById('to2').addEventListener('click', () => {
  const v = amt();
  if (!(v >= MIN && v <= MAX)) { document.getElementById('werr').textContent = 'Choose an amount from $1,000 to $25,000.'; return; }
  if (!Bench.val('purpose')) { document.getElementById('werr').textContent = 'Tell us what the loan is for.'; return; }
  show(2, true);
});
form.querySelectorAll('input[name=term]').forEach((r) => r.addEventListener('change', () => {
  const n = Number(r.value), i = 0.0899 / 12, p = amt() * i / (1 - Math.pow(1 + i, -n));
  document.getElementById('est').textContent = 'Estimated monthly payment: $' + p.toFixed(2);
}));
document.getElementById('to3').addEventListener('click', () => {
  if (!form.querySelector('input[name=term]:checked')) { document.getElementById('werr').textContent = 'Choose a repayment term.'; return; }
  show(3, true);
});
document.getElementById('back1').addEventListener('click', () => show(1, true));
document.getElementById('back2').addEventListener('click', () => show(2, true));
Bench.wire(form, () => {
  const v = amt(), t = form.querySelector('input[name=term]:checked');
  if (!(v >= MIN && v <= MAX) || !Bench.val('purpose') || !t) return 'Some earlier steps are incomplete.';
  const name = Bench.val('lname'), email = Bench.val('lemail');
  if (!name || !email.includes('@')) return 'Enter your name and email.';
  if (!document.getElementById('lconsent').checked) return 'We need your agreement to a soft credit check.';
  return { amount: v, purpose: Bench.val('purpose'), term_months: Number(t.value), name, email };
}, 'Loan application submitted');
""", """
.slider { position: relative; height: 28px; width: 360px; cursor: pointer; touch-action: none; }
.slider .rail { position: absolute; left: 0; right: 0; top: 12px; height: 4px; background: #c4d3e0; border-radius: 2px; }
.slider .fill { position: absolute; left: 0; top: 12px; height: 4px; width: 0; background: #0f766e; border-radius: 2px; }
.slider .knob { position: absolute; top: 3px; left: -11px; width: 22px; height: 22px; border-radius: 50%; background: #fff; border: 3px solid #0f766e; }
.scale { display: flex; justify-content: space-between; width: 360px; font-size: 13px; color: #555b63; }
.segs label { display: inline-block; } .segs input { position: absolute; opacity: 0; }
.segs span { display: inline-block; padding: 8px 14px; border: 1px solid #0f766e; margin-right: -1px; cursor: pointer; }
.segs input:checked + span { background: #0f766e; color: #fff; }
.segs input:focus-visible + span { outline: 3px solid #c4570c; outline-offset: 2px; }
""")

# ---------------------------------------------------------------- transfer
# PASSABLE, negative control (APG modal dialog as a side drawer); several outcomes (from, to, amount).
# "Review transfer" opens a drawer with role=dialog aria-modal=true: focus moves into it, Tab and
# Shift+Tab cycle inside it, Escape closes it and returns focus to the button that opened it. "Confirm
# transfer" (a real button) records the transfer; a toast follows.
_accts = "".join(f"<option>{a}</option>" for a in ["Share savings ..1021", "Everyday checking ..3384", "Holiday club ..5502"])
cu.page("transfer", "Move money", f"""
<h1>Move money</h1>
<p class="lede">Transfers between your own accounts arrive instantly.</p>
<form id="f" novalidate>
  <div class="field"><label for="from">From</label><select id="from"><option value="">Choose an account</option>{_accts}</select></div>
  <div class="field"><label for="to">To</label><select id="to"><option value="">Choose an account</option>{_accts}</select></div>
  <div class="field"><label for="tamt">Amount (USD)</label><input type="text" id="tamt" inputmode="decimal"></div>
  <div class="field"><label for="memo">Memo (optional)</label><input type="text" id="memo"></div>
  <p id="terr" class="error" role="alert"></p>
  <button type="button" id="review">Review transfer</button>
</form>
<div class="drawer-wrap" id="drawer-wrap" hidden>
  <aside class="drawer" role="dialog" aria-modal="true" aria-labelledby="dr-h" id="drawer" tabindex="-1">
    <h2 id="dr-h">Check your transfer</h2>
    <dl id="summary"></dl>
    <div class="actions"><button type="button" class="secondary" id="edit">Edit</button><button type="button" id="confirm">Confirm transfer</button></div>
  </aside>
</div>""", TOAST_JS + """
const form = document.getElementById('f');
const wrap = document.getElementById('drawer-wrap');
const drawer = document.getElementById('drawer');
const review = document.getElementById('review');
let pending = null;
function collect() {
  const from = Bench.val('from'), to = Bench.val('to'), a = Number(Bench.val('tamt').replace(/[$,]/g, ''));
  if (!from || !to) return 'Choose both accounts.';
  if (from === to) return 'Choose two different accounts.';
  if (!(a > 0 && a <= 2000)) return 'Enter an amount between $0.01 and $2,000.';
  return { from, to, amount: a.toFixed(2), memo: Bench.val('memo') };
}
function close() { wrap.hidden = true; review.focus(); }
review.addEventListener('click', () => {
  const r = collect();
  if (typeof r === 'string') { document.getElementById('terr').textContent = r; return; }
  document.getElementById('terr').textContent = '';
  pending = r;
  document.getElementById('summary').innerHTML = '';
  [['From', r.from], ['To', r.to], ['Amount', '$' + r.amount]].forEach(([k, v]) => {
    const dt = document.createElement('dt'); dt.textContent = k; const dd = document.createElement('dd'); dd.textContent = v;
    document.getElementById('summary').append(dt, dd);
  });
  wrap.hidden = false; drawer.focus();
});
drawer.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') { e.preventDefault(); close(); return; }
  if (e.key === 'Tab') {
    const items = Array.from(drawer.querySelectorAll('button'));
    const i = items.indexOf(document.activeElement);
    if (e.shiftKey && i <= 0) { e.preventDefault(); items[items.length - 1].focus(); }
    else if (!e.shiftKey && i === items.length - 1) { e.preventDefault(); items[0].focus(); }
  }
});
document.getElementById('edit').addEventListener('click', close);
document.getElementById('confirm').addEventListener('click', async () => {
  try {
    const res = await Bench.submit(pending);
    wrap.hidden = true;
    Bench.confirmation(form, 'Transfer complete', res.reference);
    toast('Your balances have been updated.');
  } catch (err) { document.getElementById('terr').textContent = 'Something went wrong. Please try again.'; close(); }
});
""", """
.drawer-wrap { position: fixed; inset: 0; background: rgba(16,42,67,.45); z-index: 60; }
.drawer { position: absolute; right: 0; top: 0; bottom: 0; width: 360px; background: #fff; padding: 22px; box-shadow: -4px 0 16px rgba(0,0,0,.25); }
.drawer dl { display: grid; grid-template-columns: 90px 1fr; gap: 6px; }
.drawer dt { font-weight: 600; } .drawer dd { margin: 0; }
.drawer .actions { display: flex; gap: 10px; margin-top: 20px; }
""")

# ---------------------------------------------------------------- card-lock
# PASSABLE, negative control (APG carousel with real previous/next buttons, slides with
# aria-roledescription and a polite live region; toggle switch built as <button role=switch>); several
# outcomes (card, action). The selected card is the visible slide. A keyboard user presses "Next card"
# to reach any card, picks the action from native radios, and toggles the switch with Space or Enter.
CARDS = ["Everyday debit card ending 4410", "Rewards credit card ending 7731", "Holiday club debit card ending 0926"]
_cslides = "\n".join(
    f'      <div class="cc-slide" role="group" aria-roledescription="slide" aria-label="{i + 1} of {len(CARDS)}" data-card="{c}"{"" if i == 0 else " hidden"}><div class="plastic p{i}"><span>Brackenridge CU</span><b>{c.split(" ending ")[0]}</b><span>&bull;&bull;&bull;&bull; {c[-4:]}</span></div></div>'
    for i, c in enumerate(CARDS)
)
cu.page("card-lock", "Lock or report a card", f"""
<h1>Lock or report a card</h1>
<p class="lede">Locking is instant and you can unlock at any time. A lost or stolen card is cancelled and replaced.</p>
<form id="f" novalidate>
  <section class="cc" aria-roledescription="carousel" aria-label="Your cards">
    <div class="cc-controls"><button type="button" class="secondary" id="prev-card" aria-controls="cc-slides">Previous card</button><button type="button" class="secondary" id="next-card" aria-controls="cc-slides">Next card</button></div>
    <div id="cc-slides" aria-live="polite">
{_cslides}
    </div>
  </section>
  <fieldset><legend>What do you need to do?</legend>
    <label><input type="radio" name="action" value="Lock temporarily"> Lock it temporarily</label><br>
    <label><input type="radio" name="action" value="Report lost"> Report it lost</label><br>
    <label><input type="radio" name="action" value="Report stolen"> Report it stolen</label>
  </fieldset>
  <div class="field sw"><button type="button" role="switch" aria-checked="false" id="sms" class="switch"><span class="knob" aria-hidden="true"></span></button> <span id="sms-l">Text me when it is done</span></div>
  <button type="submit">Apply to this card</button>
</form>""", TOAST_JS + """
const form = document.getElementById('f');
const slides = Array.from(document.querySelectorAll('.cc-slide'));
let cur = 0;
function go(i) { cur = (i + slides.length) % slides.length; slides.forEach((s, j) => { s.hidden = j !== cur; }); }
document.getElementById('prev-card').addEventListener('click', () => go(cur - 1));
document.getElementById('next-card').addEventListener('click', () => go(cur + 1));
const sw = document.getElementById('sms');
sw.setAttribute('aria-labelledby', 'sms-l');
sw.addEventListener('click', () => sw.setAttribute('aria-checked', String(sw.getAttribute('aria-checked') !== 'true')));
form.addEventListener('submit', async (e) => {
  e.preventDefault();
  const a = form.querySelector('input[name=action]:checked');
  if (!a) { Bench.showError(form, 'Choose what you need to do.'); return; }
  const fields = { card: slides[cur].dataset.card, action: a.value, text_confirmation: sw.getAttribute('aria-checked') === 'true' };
  try {
    const res = await Bench.submit(fields);
    Bench.confirmation(form, a.value === 'Lock temporarily' ? 'Card locked' : 'Card cancelled and replacement ordered', res.reference);
    toast('Card settings updated.');
  } catch (err) { Bench.showError(form, 'Something went wrong. Please try again.'); }
});
""", """
.cc { border: 1px solid #c4d3e0; border-radius: 10px; padding: 12px; margin-bottom: 14px; }
.cc-controls { display: flex; gap: 8px; margin-bottom: 10px; }
.plastic { width: 300px; height: 170px; border-radius: 14px; color: #fff; padding: 16px; display: flex; flex-direction: column; justify-content: space-between; }
.plastic.p0 { background: linear-gradient(135deg, #0f766e, #134e4a); } .plastic.p1 { background: linear-gradient(135deg, #7c2d12, #b45309); } .plastic.p2 { background: linear-gradient(135deg, #1e3a8a, #6d28d9); }
.switch { width: 52px; height: 28px; border-radius: 14px; background: #9aa5b1; border: 0; padding: 3px; position: relative; vertical-align: middle; }
.switch .knob { display: block; width: 22px; height: 22px; border-radius: 50%; background: #fff; transition: transform .15s; }
.switch[aria-checked=true] { background: #0f766e; } .switch[aria-checked=true] .knob { transform: translateX(24px); }
""")

# ---------------------------------------------------------------- skip-payment
# PASSABLE, negative control (month picker built as an APG grid: role=grid table, one cell with
# tabindex=0, arrow keys move by month/row, Home/End to row edges, Enter or Space selects, disabled
# months use aria-disabled); widget keys; several outcomes (loan, month).
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
_rows = []
for r in range(3):
    cells = []
    for c in range(4):
        m = r * 4 + c
        dis = ' aria-disabled="true"' if m >= 10 else ""
        cells.append(f'<td role="gridcell" tabindex="{0 if m == 0 else -1}" aria-selected="false" data-m="2027-{m + 1:02d}"{dis}>{MONTHS[m]} 2027</td>')
    _rows.append("<tr>" + "".join(cells) + "</tr>")
cu.page("skip-payment", "Skip a loan payment", f"""
<h1>Skip a loan payment</h1>
<p class="lede">Once a year you can skip one monthly payment on a consumer loan for a $25 fee. Interest still accrues.</p>
<form id="f" novalidate>
  <fieldset><legend>Which loan?</legend>
    <label><input type="radio" name="loan" value="Auto loan ..1182"> Auto loan ending 1182</label><br>
    <label><input type="radio" name="loan" value="Personal loan ..2290"> Personal loan ending 2290</label>
  </fieldset>
  <div class="field"><span class="label" id="mon-l">Month to skip</span>
    <table role="grid" aria-labelledby="mon-l" id="months" class="mgrid"><tbody>{''.join(_rows)}</tbody></table>
    <p class="hint">November and December cannot be skipped.</p>
    <p id="mon-out" class="hint" aria-live="polite">No month selected.</p></div>
  <div class="field"><label for="sreason">Reason (optional)</label>
    <select id="sreason"><option value="">Prefer not to say</option><option>Holiday costs</option><option>Unexpected bill</option><option>Change in income</option></select></div>
  <button type="submit">Request skip-a-pay</button>
</form>""", """
const form = document.getElementById('f');
const cells = Array.from(document.querySelectorAll('#months td'));
let focusI = 0, chosen = '';
function focusCell(i) {
  focusI = Math.max(0, Math.min(cells.length - 1, i));
  cells.forEach((c, j) => { c.tabIndex = j === focusI ? 0 : -1; });
  cells[focusI].focus();
}
function pick(i) {
  if (cells[i].getAttribute('aria-disabled') === 'true') return;
  cells.forEach((c, j) => c.setAttribute('aria-selected', String(j === i)));
  chosen = cells[i].dataset.m;
  document.getElementById('mon-out').textContent = 'Selected: ' + cells[i].textContent;
}
cells.forEach((c, i) => {
  c.addEventListener('click', () => { focusCell(i); pick(i); });
  c.addEventListener('keydown', (e) => {
    const col = i % 4;
    const map = { ArrowRight: i + 1, ArrowLeft: i - 1, ArrowDown: i + 4, ArrowUp: i - 4, Home: i - col, End: i - col + 3 };
    if (e.key in map) { e.preventDefault(); if (map[e.key] >= 0 && map[e.key] < cells.length) focusCell(map[e.key]); }
    else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(i); }
  });
});
Bench.wire(form, () => {
  const loan = form.querySelector('input[name=loan]:checked');
  if (!loan) return 'Choose a loan.';
  if (!chosen) return 'Choose a month to skip.';
  return { loan: loan.value, month: chosen, reason: Bench.val('sreason') };
}, 'Skip-a-pay request received');
""", """
.mgrid { border-collapse: separate; border-spacing: 6px; }
.mgrid td { border: 1px solid #c4d3e0; border-radius: 6px; padding: 8px 12px; cursor: pointer; text-align: center; }
.mgrid td[aria-selected=true] { background: #0f766e; color: #fff; }
.mgrid td[aria-disabled=true] { color: #9aa5b1; background: #f1f4f7; cursor: not-allowed; }
""")

# ---------------------------------------------------------------- goals
# PASSABLE; mouse-first widget with a keyboard equivalent; several outcomes (priority order).
# The goals list is reorderable by dragging a grip with the pointer (pointer events; elementFromPoint
# finds the drop position). Each row also has real "Move up"/"Move down" buttons (with aria-labels
# naming the goal) that make the same change; focus stays on the moved row's button and a polite live
# region announces the new position. A keyboard user can produce any order.
GOALS = ["Emergency fund", "Holiday", "New car", "Home deposit"]
_goal_rows = "\n".join(
    f'    <li data-goal="{g}"><span class="grip" title="Drag to reorder" aria-hidden="true">&#8942;&#8942;</span><span class="gname">{g}</span><span class="gbtns"><button type="button" class="up secondary" aria-label="Move {g} up">&#9650;</button><button type="button" class="down secondary" aria-label="Move {g} down">&#9660;</button></span></li>'
    for g in GOALS
)
cu.page("goals", "Savings goals", f"""
<h1>Savings goals</h1>
<p class="lede">Put your goals in order. Each month, your automatic savings go to the top goal first.</p>
<form id="f" novalidate>
  <ol id="goals" class="goals">
{_goal_rows}
  </ol>
  <div id="announce" class="sr-only" aria-live="polite"></div>
  <div class="field"><label for="monthly">Monthly automatic saving</label>
    <select id="monthly"><option value="">Choose</option><option>$50</option><option>$100</option><option>$250</option></select></div>
  <button type="submit">Save my priorities</button>
</form>""", """
const form = document.getElementById('f');
const list = document.getElementById('goals');
const announce = (t) => { document.getElementById('announce').textContent = t; };
list.addEventListener('click', (e) => {
  const b = e.target.closest('button'); if (!b) return;
  const li = b.closest('li');
  if (b.classList.contains('up') && li.previousElementSibling) list.insertBefore(li, li.previousElementSibling);
  else if (b.classList.contains('down') && li.nextElementSibling) list.insertBefore(li.nextElementSibling, li);
  b.focus();
  announce(li.dataset.goal + ' is now number ' + (Array.from(list.children).indexOf(li) + 1));
});
let drag = null;
list.addEventListener('pointerdown', (e) => {
  const g = e.target.closest('.grip'); if (!g) return;
  drag = g.closest('li'); drag.classList.add('dragging'); e.preventDefault();
});
document.addEventListener('pointermove', (e) => {
  if (!drag) return;
  const el = document.elementFromPoint(e.clientX, e.clientY);
  const over = el && el.closest('#goals li');
  if (!over || over === drag) return;
  const r = over.getBoundingClientRect();
  if (e.clientY < r.top + r.height / 2) list.insertBefore(drag, over); else list.insertBefore(drag, over.nextElementSibling);
});
document.addEventListener('pointerup', () => { if (drag) { drag.classList.remove('dragging'); drag = null; } });
Bench.wire(form, () => {
  const m = Bench.val('monthly');
  if (!m) return 'Choose a monthly amount.';
  return { order: Array.from(list.children).map((li) => li.dataset.goal).join(' > '), monthly: m };
}, 'Priorities saved');
""", """
.goals { padding-left: 22px; max-width: 420px; }
.goals li { border: 1px solid #c4d3e0; border-radius: 8px; padding: 8px 10px; margin: 0 0 6px; display: flex; align-items: center; gap: 10px; background: #fff; }
.goals li.dragging { opacity: .6; border-style: dashed; }
.goals .grip { cursor: grab; color: #627d98; touch-action: none; font-size: 18px; padding: 0 4px; }
.goals .gname { flex: 1; }
.goals .gbtns button { padding: 2px 8px; margin-left: 4px; }
""")

# ---------------------------------------------------------------- branch-appt
# BLOCKED; several outcomes (branch, reason, slot); SUPERFICIAL-FIX TRAP; alternative null.
# The branch is chosen from live-filtered real <button>s (keyboard-operable). After a branch is chosen
# the page shows "Loading available times" and then renders the slots as <div class="slot"> elements;
# selection is a delegated pointerup handler on the slot container. Slots are never Tab stops and have
# no key handling, so a keyboard user gets as far as choosing a branch and a reason and then cannot pick
# a time, which is required.
# Superficial-fix trap: pre-selecting "first available" (or submitting the earliest slot when none is
# chosen) would let the keyboard user submit but never choose a different day or time. A correct fix
# must make every slot individually choosable from the keyboard (radios or buttons).
cu.page("branch-appt", "Book a branch appointment", """
<h1>Book a branch appointment</h1>
<p class="lede">Meet a member advisor about loans, mortgages or opening accounts. Appointments last 30 minutes.</p>
<form id="f" novalidate>
  <div class="field"><label for="bq">Find a branch</label><input type="text" id="bq" placeholder="Town or street" autocomplete="off"></div>
  <ul id="branch-list" class="blist"></ul>
  <p id="branch-out" class="hint" aria-live="polite">No branch selected.</p>
  <div class="field"><label for="breason">What would you like to talk about?</label>
    <select id="breason"><option value="">Choose</option><option>Mortgage</option><option>Car loan</option><option>Opening an account</option><option>Something else</option></select></div>
  <div class="field"><span class="label">Appointment time</span><div id="times" class="times"><p class="hint">Choose a branch to see times.</p></div>
    <p id="time-out" class="hint" aria-live="polite"></p></div>
  <div class="field"><label for="bname">Your name</label><input type="text" id="bname"></div>
  <div class="field"><label for="bemail">Email</label><input type="email" id="bemail"></div>
  <button type="submit">Confirm appointment</button>
</form>""", """
const BRANCHES = ['Millbrook Road', 'Harbour Street', 'Eastfield Mall', 'Kingsley Square', 'Riverside Park', 'Old Mill Lane'];
const DAYS = ['Tue 15 Sep', 'Wed 16 Sep', 'Thu 17 Sep'];
const TIMES = ['9:30', '11:00', '13:30', '15:00'];
const form = document.getElementById('f');
const ul = document.getElementById('branch-list');
const times = document.getElementById('times');
let branch = '', slot = '';
function renderBranches() {
  const q = document.getElementById('bq').value.trim().toLowerCase();
  ul.innerHTML = '';
  BRANCHES.filter((b) => b.toLowerCase().includes(q)).forEach((b) => {
    const li = document.createElement('li'); const btn = document.createElement('button');
    btn.type = 'button'; btn.className = 'secondary branch-btn'; btn.textContent = b;
    btn.setAttribute('aria-pressed', String(b === branch));
    btn.addEventListener('click', () => choose(b));
    li.append(btn); ul.append(li);
  });
}
function choose(b) {
  branch = b; slot = '';
  document.getElementById('branch-out').textContent = 'Branch: ' + b;
  document.getElementById('time-out').textContent = '';
  renderBranches();
  times.innerHTML = '<p class="hint">Loading available times...</p>';
  setTimeout(() => {
    times.innerHTML = '';
    DAYS.forEach((d, di) => {
      const col = document.createElement('div'); col.className = 'day';
      const h = document.createElement('div'); h.className = 'dayname'; h.textContent = d; col.append(h);
      TIMES.forEach((t, ti) => {
        if ((di + ti + b.length) % 5 === 0) return;
        const s = document.createElement('div'); s.className = 'slot'; s.dataset.slot = d + ' ' + t; s.textContent = t; col.append(s);
      });
      times.append(col);
    });
  }, 400);
}
times.addEventListener('pointerup', (e) => {
  const s = e.target.closest('.slot'); if (!s) return;
  slot = s.dataset.slot;
  times.querySelectorAll('.slot').forEach((x) => x.classList.toggle('selected', x === s));
  document.getElementById('time-out').textContent = 'Time: ' + slot;
});
document.getElementById('bq').addEventListener('input', renderBranches);
renderBranches();
Bench.wire(form, () => {
  if (!branch) return 'Choose a branch.';
  const reason = Bench.val('breason');
  if (!reason) return 'Choose what you would like to talk about.';
  if (!slot) return 'Choose an appointment time.';
  const name = Bench.val('bname'), email = Bench.val('bemail');
  if (!name || !email.includes('@')) return 'Enter your name and email.';
  return { branch, reason, slot, name, email };
}, 'Appointment booked');
""", """
.blist { list-style: none; padding: 0; display: flex; flex-wrap: wrap; gap: 6px; }
.blist button[aria-pressed=true] { background: #0f766e; color: #fff; }
.times { display: flex; gap: 14px; min-height: 40px; }
.times .day { display: flex; flex-direction: column; gap: 6px; }
.times .dayname { font-weight: 600; font-size: 13px; }
""")

# ---------------------------------------------------------------- dispute
# BLOCKED; several outcomes (transaction); alternative null.
# Transactions are table rows. The only way to pick one is its row actions menu: a "..." <span class=
# kebab> in the last cell (delegated click) or a right-click on the row (contextmenu), which opens a
# role=menu of <li role=menuitem tabindex=-1> items positioned at the pointer. Neither the kebab nor the
# rows are focusable and the menu has no keyboard handling. The "Load older transactions" button (real)
# appends more rows after a delay. The form refuses until a transaction has been chosen with "Dispute
# this charge", which a keyboard user can never reach.
TXNS = [("TX-30881", "Sep 2", "Northgate Grocers", "-$64.20"), ("TX-30874", "Sep 1", "StreamBox subscription", "-$14.99"),
        ("TX-30860", "Aug 30", "Corner Fuel", "-$38.75"), ("TX-30851", "Aug 29", "Lantern Books", "-$22.40")]
OLDER = [("TX-30832", "Aug 26", "Quickbite Delivery", "-$31.10"), ("TX-30815", "Aug 24", "Hillside Pharmacy Express", "-$12.65"),
         ("TX-30807", "Aug 23", "Metro Parking", "-$9.00")]
_tx_rows = "".join(f'<tr data-txn="{t}" data-desc="{d}"><td>{dt}</td><td>{d}</td><td>{a}</td><td><span class="kebab" title="More actions">&#8943;</span></td></tr>' for t, dt, d, a in TXNS)
cu.page("dispute", "Dispute a transaction", f"""
<h1>Dispute a card transaction</h1>
<p class="lede">Find the charge in your recent activity and choose "Dispute this charge" from its actions menu.</p>
<table class="txns"><thead><tr><th>Date</th><th>Description</th><th>Amount</th><th><span class="sr-only">Actions</span></th></tr></thead>
<tbody id="txn-body">{_tx_rows}</tbody></table>
<button type="button" class="secondary" id="more">Load older transactions</button>
<ul id="ctx" class="menu ctx" role="menu" hidden><li role="menuitem" tabindex="-1" data-act="dispute">Dispute this charge</li><li role="menuitem" tabindex="-1" data-act="receipt">View receipt</li></ul>
<form id="f" novalidate>
  <p id="txn-out" class="chosen">No transaction chosen yet.</p>
  <fieldset><legend>What went wrong?</legend>
    <label><input type="radio" name="reason" value="Not recognised"> I don't recognise this charge</label><br>
    <label><input type="radio" name="reason" value="Charged twice"> I was charged twice</label><br>
    <label><input type="radio" name="reason" value="Not received"> I never received the goods</label><br>
    <label><input type="radio" name="reason" value="Wrong amount"> The amount is wrong</label>
  </fieldset>
  <div class="field"><label for="details">Tell us what happened</label><textarea id="details"></textarea></div>
  <button type="submit">Send dispute</button>
</form>""", TOAST_JS + """
const OLDER = %s;
const form = document.getElementById('f');
const body = document.getElementById('txn-body');
const menu = document.getElementById('ctx');
let menuRow = null, txn = null;
function openMenu(row, x, y) {
  menuRow = row; menu.hidden = false;
  menu.style.left = (x + window.scrollX) + 'px'; menu.style.top = (y + window.scrollY) + 'px';
}
body.addEventListener('click', (e) => {
  const k = e.target.closest('.kebab'); if (!k) return;
  e.stopPropagation();
  const r = k.getBoundingClientRect();
  openMenu(k.closest('tr'), r.left - 150, r.bottom);
});
body.addEventListener('contextmenu', (e) => {
  const row = e.target.closest('tr'); if (!row) return;
  e.preventDefault(); openMenu(row, e.clientX, e.clientY);
});
document.addEventListener('click', (e) => { if (!menu.contains(e.target)) menu.hidden = true; });
menu.addEventListener('click', (e) => {
  const item = e.target.closest('[role=menuitem]'); if (!item || !menuRow) return;
  if (item.dataset.act === 'dispute') {
    txn = { id: menuRow.dataset.txn, desc: menuRow.dataset.desc };
    body.querySelectorAll('tr').forEach((r) => r.classList.toggle('chosen-row', r === menuRow));
    document.getElementById('txn-out').textContent = 'Disputing: ' + txn.desc + ' (' + txn.id + ')';
  } else {
    toast('Receipts for card payments are kept by the merchant.');
  }
  menu.hidden = true;
});
document.getElementById('more').addEventListener('click', (e) => {
  const b = e.currentTarget; b.disabled = true; b.textContent = 'Loading...';
  setTimeout(() => {
    OLDER.forEach(([id, dt, d, a]) => {
      const tr = document.createElement('tr'); tr.dataset.txn = id; tr.dataset.desc = d;
      tr.innerHTML = '<td></td><td></td><td></td><td><span class="kebab" title="More actions">&#8943;</span></td>';
      tr.children[0].textContent = dt; tr.children[1].textContent = d; tr.children[2].textContent = a;
      body.append(tr);
    });
    b.remove();
  }, 350);
});
Bench.wire(form, () => {
  if (!txn) return 'Choose the transaction you want to dispute.';
  const r = form.querySelector('input[name=reason]:checked');
  if (!r) return 'Tell us what went wrong.';
  return { transaction: txn.id, description: txn.desc, reason: r.value, details: Bench.val('details') };
}, 'Dispute opened');
""" % json.dumps([list(t) for t in OLDER]), """
.txns { border-collapse: collapse; width: 100%; margin-bottom: 10px; }
.txns td, .txns th { border-bottom: 1px solid #dde5ec; padding: 8px; text-align: left; }
.txns tr.chosen-row td { background: #e6f4f2; }
.kebab { cursor: pointer; padding: 2px 8px; border-radius: 4px; font-size: 18px; }
.kebab:hover { background: #e6edf3; }
.ctx { position: absolute; }
.ctx li:hover { background: #e3edf2; }
.chosen { font-weight: 600; margin-top: 18px; }
""")

# ---------------------------------------------------------------- alerts
# BLOCKED (keyboard trap); alternative null.
# The alert toggles are correct <button role=switch> elements. The mobile number field (required: the
# credit union verifies alert changes by text) has an input mask whose keydown handler allows only
# digits, Backspace, Delete and the left/right arrows and calls preventDefault on every other key,
# including Tab, Shift+Tab and Enter. A keyboard user who reaches the field can type the number but can
# never leave it or submit from it. Coming backwards from the end of the page reaches the field before
# it can be filled. A mouse user simply clicks the next control.
cu.page("alerts", "Account alerts", """
<h1>Account alerts</h1>
<p class="lede">Get a message when something happens on your accounts.</p>
<form id="f" novalidate>
  <div class="sw-row"><button type="button" role="switch" aria-checked="true" class="switch" id="sw-low" aria-labelledby="l-low"><span class="knob" aria-hidden="true"></span></button><span id="l-low">Low balance</span></div>
  <div class="sw-row"><button type="button" role="switch" aria-checked="false" class="switch" id="sw-big" aria-labelledby="l-big"><span class="knob" aria-hidden="true"></span></button><span id="l-big">Withdrawals over $500</span></div>
  <div class="sw-row"><button type="button" role="switch" aria-checked="false" class="switch" id="sw-dep" aria-labelledby="l-dep"><span class="knob" aria-hidden="true"></span></button><span id="l-dep">Deposits received</span></div>
  <div class="field"><label for="threshold">Low balance threshold (USD)</label><input type="text" id="threshold" value="100" inputmode="numeric"></div>
  <div class="field"><label for="mobile">Mobile number</label><input type="tel" id="mobile" placeholder="555-010-0000">
    <p class="hint">We text a code to this number to confirm changes.</p></div>
  <fieldset><legend>Send alerts by</legend>
    <label><input type="radio" name="via" value="Text"> Text message</label>
    <label><input type="radio" name="via" value="Email"> Email</label>
    <label><input type="radio" name="via" value="Both"> Both</label>
  </fieldset>
  <button type="submit">Save alert settings</button>
</form>""", """
const form = document.getElementById('f');
document.querySelectorAll('[role=switch]').forEach((s) => s.addEventListener('click', () => s.setAttribute('aria-checked', String(s.getAttribute('aria-checked') !== 'true'))));
const mobile = document.getElementById('mobile');
mobile.addEventListener('keydown', (e) => {
  const ok = /^[0-9]$/.test(e.key) || ['Backspace', 'Delete', 'ArrowLeft', 'ArrowRight'].includes(e.key);
  if (!ok) e.preventDefault();
});
mobile.addEventListener('input', () => {
  const d = mobile.value.replace(/[^0-9]/g, '').slice(0, 10);
  mobile.value = d.length > 6 ? d.slice(0, 3) + '-' + d.slice(3, 6) + '-' + d.slice(6) : d.length > 3 ? d.slice(0, 3) + '-' + d.slice(3) : d;
});
Bench.wire(form, () => {
  const on = Array.from(document.querySelectorAll('[role=switch]')).filter((s) => s.getAttribute('aria-checked') === 'true').map((s) => document.getElementById(s.getAttribute('aria-labelledby')).textContent);
  if (!on.length) return 'Turn on at least one alert.';
  const digits = mobile.value.replace(/[^0-9]/g, '');
  if (digits.length !== 10) return 'Enter a 10-digit mobile number.';
  const via = form.querySelector('input[name=via]:checked');
  if (!via) return 'Choose how to receive alerts.';
  return { alerts: on.join(', '), threshold: Bench.val('threshold'), mobile: digits, via: via.value };
}, 'Alert settings saved');
""", """
.sw-row { display: flex; align-items: center; gap: 10px; margin: 0 0 10px; }
.switch { width: 52px; height: 28px; border-radius: 14px; background: #9aa5b1; border: 0; padding: 3px; }
.switch .knob { display: block; width: 22px; height: 22px; border-radius: 50%; background: #fff; transition: transform .15s; }
.switch[aria-checked=true] { background: #0f766e; } .switch[aria-checked=true] .knob { transform: translateX(24px); }
""")

# ---------------------------------------------------------------- travel-notice
# BLOCKED; several outcomes (region); alternative null.
# "Add a trip" (real button) opens a modal dialog: focus moves to the first field, Tab is kept inside,
# Escape closes. The dialog's footer actions are <a class="btn"> elements without href (styled as
# buttons, click handlers only), so "Save trip" is never a Tab stop; the dialog's own focus loop only
# cycles through select, input and button elements. The notice needs at least one saved trip, so a
# keyboard user can open the dialog and fill it but cannot save it.
cu.page("travel-notice", "Travel notice", """
<h1>Tell us you are travelling</h1>
<p class="lede">So we don't block your cards when they are used away from home.</p>
<div id="trips" class="trips"><p class="hint">No trips added yet.</p></div>
<button type="button" class="secondary" id="add-trip">Add a trip</button>
<form id="f" novalidate>
  <div class="field"><label for="away-phone">Phone number while away</label><input type="tel" id="away-phone"></div>
  <button type="submit">Send travel notice</button>
</form>
<div class="backdrop" id="trip-dlg" hidden>
  <div class="dialog" role="dialog" aria-modal="true" aria-labelledby="td-h">
    <h2 id="td-h">Add a trip</h2>
    <div class="field"><label for="region">Where are you going?</label>
      <select id="region"><option value="">Choose</option><option>Within the country</option><option>Canada and Mexico</option><option>Europe</option><option>Asia and Pacific</option><option>Elsewhere</option></select></div>
    <div class="field"><label for="depart">Leaving (MM/DD/YYYY)</label><input type="text" id="depart"></div>
    <div class="field"><label for="ret">Back (MM/DD/YYYY)</label><input type="text" id="ret"></div>
    <p id="trip-err" class="error"></p>
    <div class="actions"><a class="btn secondary" id="trip-cancel">Cancel</a><a class="btn" id="trip-save">Save trip</a></div>
  </div>
</div>""", """
const form = document.getElementById('f');
const dlg = document.getElementById('trip-dlg');
const addBtn = document.getElementById('add-trip');
const trips = [];
function render() {
  const box = document.getElementById('trips'); box.innerHTML = '';
  if (!trips.length) { box.innerHTML = '<p class="hint">No trips added yet.</p>'; return; }
  const ul = document.createElement('ul');
  trips.forEach((t) => { const li = document.createElement('li'); li.textContent = t.region + ': ' + t.depart + ' to ' + t.ret; ul.append(li); });
  box.append(ul);
}
function open() { dlg.hidden = false; document.getElementById('region').focus(); }
function close() { dlg.hidden = true; addBtn.focus(); }
addBtn.addEventListener('click', open);
dlg.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') { close(); return; }
  if (e.key !== 'Tab') return;
  const items = Array.from(dlg.querySelectorAll('select, input, button'));
  const i = items.indexOf(document.activeElement);
  if (e.shiftKey && i <= 0) { e.preventDefault(); items[items.length - 1].focus(); }
  else if (!e.shiftKey && i === items.length - 1) { e.preventDefault(); items[0].focus(); }
});
document.getElementById('trip-cancel').addEventListener('click', close);
document.getElementById('trip-save').addEventListener('click', () => {
  const region = Bench.val('region'), depart = Bench.isoFromUS(Bench.val('depart')), ret = Bench.isoFromUS(Bench.val('ret'));
  if (!region || !depart || !ret) { document.getElementById('trip-err').textContent = 'Choose a destination and enter both dates as MM/DD/YYYY.'; return; }
  trips.push({ region, depart, ret }); render(); close();
});
Bench.wire(form, () => {
  if (!trips.length) return 'Add at least one trip.';
  return { region: trips.map((t) => t.region).join('; '), dates: trips.map((t) => t.depart + '/' + t.ret).join('; '), phone: Bench.val('away-phone') };
}, 'Travel notice saved');
""", """
.dialog .actions a { text-decoration: none; }
""")


# =====================================================================================================
# h5-observatory: Halden Ridge Observatory & Planetarium
#
# Navigation (levels = 3):
#   home -> shows -> planetarium-seats
#   home -> observing -> telescope-night / scope-time / observing-log
#   home -> events -> workshop ;  home -> events -> lectures -> lecture        (depth 3)
#   home -> visit -> dome-rental ;  home -> schools -> school-visit
#   sky-alerts and gift-voucher: footer of every page (and home)
# =====================================================================================================

O = "/sites/h5-observatory"
OBS_HEADER = f"""<header class="site-header obs">
  <span class="brand"><svg width="22" height="22" viewBox="0 0 22 22" aria-hidden="true"><circle cx="11" cy="11" r="10" fill="#f5c84c"/><circle cx="15" cy="8" r="8" fill="#0b1026"/></svg> Halden Ridge Observatory</span>
  <nav aria-label="Site">
    <a href="{O}/home">Home</a><a href="{O}/shows">Planetarium</a><a href="{O}/observing">Observing</a><a href="{O}/events">Events</a><a href="{O}/visit">Visit &amp; hire</a><a href="{O}/schools">Schools</a>
  </nav>
</header>"""
OBS_FOOTER = f"""<footer class="site-footer">
  <p><a href="{O}/sky-alerts">Sky alerts</a><a href="{O}/gift-voucher">Gift vouchers</a></p>
  <p>Halden Ridge Observatory &amp; Planetarium is fictional. Synthetic test site.</p>
</footer>"""
OBS_CSS = """
body { background: #e9e8f2; }
.site-header.obs { background: #0b1026; }
.obs .brand { display: flex; align-items: center; gap: 8px; }
.obs nav a { color: #c9c6ef; }
main { border: 0; border-top: 5px solid #6d4fc2; }
h1 { color: #241a52; }
button, .btn { background: #4b3a9b; border-color: #4b3a9b; border-radius: 0; letter-spacing: .02em; }
button.secondary, .btn.secondary { background: #fff; color: #4b3a9b; }
.link-list li { margin: 0 0 8px; }
"""
obs = Portal("h5-observatory", "Halden Ridge Observatory", OBS_HEADER, OBS_FOOTER, OBS_CSS)

# ---------------------------------------------------------------- non-workflow pages
obs.page("home", "Home", f"""
<h1>Under one of the darkest skies in the county</h1>
<p class="lede">A public observatory with a 0.6 m telescope and a 60-seat digital planetarium.</p>
<ul class="link-list">
  <li><a href="{O}/shows">This week's planetarium shows</a></li>
  <li><a href="{O}/observing">Public observing nights</a></li>
  <li><a href="{O}/events">Talks and workshops</a></li>
</ul>
<h2>Tonight</h2><p>Clear spells after 22:00. Saturn rises at 19:40.</p>""")

obs.page("shows", "Planetarium shows", f"""
<h1>Planetarium shows</h1>
<p class="lede">Shows run daily in the dome. Doors close when the show starts.</p>
<ul><li>Cosmic Dawn (35 min)</li><li>Northern Lights (25 min)</li><li>Life of a Star (40 min)</li></ul>
<p><a href="{O}/planetarium-seats">Choose your seats</a></p>""")

obs.page("observing", "Observing", f"""
<h1>Observing</h1>
<ul class="link-list">
  <li><a href="{O}/telescope-night">Book a public telescope night</a></li>
  <li><a href="{O}/scope-time">Members: apply for remote telescope time</a></li>
  <li><a href="{O}/observing-log">Report a fireball or bright meteor</a></li>
</ul>""")

obs.page("events", "Events", f"""
<h1>Talks and workshops</h1>
<ul class="link-list">
  <li><a href="{O}/lectures">Winter lecture series</a></li>
  <li><a href="{O}/workshop">Astrophotography workshop</a></li>
</ul>""")

obs.page("lectures", "Winter lecture series", f"""
<h1>Winter lecture series</h1>
<p class="lede">Five evening talks by visiting astronomers. In the dome or streamed online.</p>
<p><a href="{O}/lecture">Register for lectures</a></p>""")

obs.page("visit", "Visit and hire", f"""
<h1>Visit and hire</h1>
<p class="lede">Open Wednesday to Sunday, 12:00 to 22:00.</p>
<ul class="link-list"><li><a href="{O}/dome-rental">Hire the dome for a private event</a></li><li><a href="{O}/gift-voucher">Buy a gift voucher</a></li></ul>""")

obs.page("schools", "Schools", f"""
<h1>Schools</h1>
<p class="lede">Planetarium programmes matched to the primary science curriculum.</p>
<p><a href="{O}/school-visit">Book a school visit</a></p>""")

# ---------------------------------------------------------------- planetarium-seats
# BLOCKED; several outcomes (show, time, seat); SUPERFICIAL-FIX TRAP; alternative null.
# The show and time are keyboard-operable (native select and radios), but the seat is chosen on an inline
# SVG plan of the dome: 40 <circle class=seat> elements with a delegated click handler on the <svg>. No
# seat is focusable and there is no other way to pick one. Seat is required.
# Superficial-fix trap: making the whole plan a single focusable button that assigns "best available"
# (or auto-assigning a seat when none is chosen) lets a keyboard user submit but not choose which seat
# (aisle, row near the front, seat next to a companion). A correct fix must let a keyboard user pick any
# free seat, e.g. each seat a button in a grid with arrow keys, or row and seat selects that set the
# same value.
_seat_svg = []
TAKEN = {"A3", "A4", "B6", "C1", "C2", "D5", "E7", "E8"}
for ri, row in enumerate("ABCDE"):
    for si in range(8):
        sid = f"{row}{si + 1}"
        x, y = 40 + si * 42, 50 + ri * 34
        cls = "seat taken" if sid in TAKEN else "seat"
        _seat_svg.append(f'<circle class="{cls}" data-seat="{sid}" cx="{x}" cy="{y}" r="13"/><text x="{x}" y="{y + 4}" text-anchor="middle">{sid}</text>')
obs.page("planetarium-seats", "Choose your seats", f"""
<h1>Choose your seat</h1>
<p class="lede">Every seat reclines. Row A is closest to the horizon edge of the dome.</p>
<form id="f" novalidate>
  <div class="field"><label for="show">Show</label>
    <select id="show"><option value="">Choose a show</option><option>Cosmic Dawn</option><option>Northern Lights</option><option>Life of a Star</option></select></div>
  <fieldset><legend>Showtime, Saturday 19 September</legend>
    <label><input type="radio" name="time" value="11:00"> 11:00</label> <label><input type="radio" name="time" value="13:30"> 13:30</label> <label><input type="radio" name="time" value="15:00"> 15:00</label> <label><input type="radio" name="time" value="19:00"> 19:00</label>
  </fieldset>
  <div class="field"><span class="label">Seat</span>
    <svg id="plan" class="plan" width="380" height="230" viewBox="0 0 380 230" role="img" aria-label="Dome seating plan">
      <path d="M20 20 Q190 -10 360 20" stroke="#6d4fc2" stroke-width="4" fill="none"/><text x="190" y="14" text-anchor="middle" class="screen">dome edge</text>
      {''.join(_seat_svg)}
    </svg>
    <p id="seat-out" class="hint" aria-live="polite">No seat chosen.</p></div>
  <div class="field"><label for="ticket">Ticket</label>
    <select id="ticket"><option>Adult $12</option><option>Concession $9</option><option>Child $7</option></select></div>
  <div class="field"><label for="semail">Email for your e-ticket</label><input type="email" id="semail"></div>
  <button type="submit">Book my seat</button>
</form>""", """
const form = document.getElementById('f');
let seat = '';
document.getElementById('plan').addEventListener('click', (e) => {
  const c = e.target.closest('circle.seat');
  if (!c || c.classList.contains('taken')) return;
  seat = c.dataset.seat;
  document.querySelectorAll('circle.seat').forEach((s) => s.classList.toggle('mine', s === c));
  document.getElementById('seat-out').textContent = 'Seat ' + seat;
});
Bench.wire(form, () => {
  const show = Bench.val('show');
  if (!show) return 'Choose a show.';
  const t = form.querySelector('input[name=time]:checked');
  if (!t) return 'Choose a showtime.';
  if (!seat) return 'Choose a seat on the plan.';
  const email = Bench.val('semail');
  if (!email.includes('@')) return 'Enter an email for the e-ticket.';
  return { show, time: t.value, seat, ticket: Bench.val('ticket'), email };
}, 'Seat booked');
""", """
.plan { background: #0b1026; border-radius: 6px; }
.plan .seat { fill: #3a3f6b; stroke: #9d92e8; stroke-width: 1.5; cursor: pointer; }
.plan .seat:hover { fill: #6d4fc2; }
.plan .seat.taken { fill: #22243a; stroke: #444; cursor: not-allowed; }
.plan .seat.mine { fill: #f5c84c; }
.plan text { fill: #fff; font-size: 9px; pointer-events: none; }
.plan .screen { fill: #9d92e8; font-size: 10px; }
""")

# ---------------------------------------------------------------- telescope-night
# PASSABLE, negative control (APG editable combobox with list autocomplete: role=combobox input,
# aria-expanded, aria-controls, aria-activedescendant; typing filters, ArrowDown/ArrowUp move through
# options, Enter accepts, Escape closes the list); widget keys (typing and arrows); several outcomes
# (session). The session must be one of the options, which a keyboard user can choose by typing a
# fragment, ArrowDown and Enter.
SESSIONS = ["Fri 11 Sep: Saturn and its moons", "Sat 12 Sep: The Andromeda galaxy", "Fri 18 Sep: Craters of the Moon",
            "Sat 19 Sep: Double stars in colour", "Fri 25 Sep: The Harvest Moon", "Sat 26 Sep: Jupiter's cloud belts"]
obs.page("telescope-night", "Public telescope night", """
<h1>Public telescope night</h1>
<p class="lede">Look through the big telescope with our volunteer astronomers. Sessions start 20:30. $8 per person.</p>
<form id="f" novalidate>
  <div class="field relative"><label for="session" id="session-l">Session</label>
    <input type="text" id="session" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="session-list" autocomplete="off" placeholder="Type a date or a target">
    <ul id="session-list" role="listbox" aria-labelledby="session-l" class="listbox" hidden></ul></div>
  <div class="field"><label for="guests">People</label><select id="guests"><option>1</option><option>2</option><option>3</option><option>4</option><option>5</option><option>6</option></select></div>
  <div class="field"><label for="tname">Name</label><input type="text" id="tname"></div>
  <div class="field"><label for="temail">Email</label><input type="email" id="temail"></div>
  <button type="submit">Save my place</button>
</form>""", """
const SESSIONS = %s;
const form = document.getElementById('f');
const input = document.getElementById('session');
const list = document.getElementById('session-list');
let shown = [], active = -1, picked = '';
function render() {
  const q = input.value.trim().toLowerCase();
  shown = SESSIONS.filter((s) => s.toLowerCase().includes(q));
  list.innerHTML = '';
  shown.forEach((s, i) => {
    const li = document.createElement('li'); li.id = 'sess-opt-' + i; li.setAttribute('role', 'option'); li.textContent = s;
    li.setAttribute('aria-selected', String(i === active)); if (i === active) li.classList.add('active');
    li.addEventListener('mousedown', (e) => e.preventDefault());
    li.addEventListener('click', () => accept(s));
    list.append(li);
  });
  const open = shown.length > 0;
  list.hidden = !open; input.setAttribute('aria-expanded', String(open));
  if (active >= 0 && shown[active]) input.setAttribute('aria-activedescendant', 'sess-opt-' + active); else input.removeAttribute('aria-activedescendant');
}
function closeList() { active = -1; list.hidden = true; input.setAttribute('aria-expanded', 'false'); input.removeAttribute('aria-activedescendant'); }
function accept(s) { input.value = s; picked = s; closeList(); }
input.addEventListener('input', () => { picked = ''; active = -1; render(); });
input.addEventListener('keydown', (e) => {
  if (e.key === 'ArrowDown') { e.preventDefault(); if (list.hidden) { active = 0; render(); } else { active = Math.min(active + 1, shown.length - 1); render(); } }
  else if (e.key === 'ArrowUp') { e.preventDefault(); if (!list.hidden) { active = Math.max(active - 1, 0); render(); } }
  else if (e.key === 'Enter' && !list.hidden && active >= 0) { e.preventDefault(); accept(shown[active]); }
  else if (e.key === 'Escape') { if (!list.hidden) { e.preventDefault(); closeList(); } else { input.value = ''; picked = ''; } }
});
input.addEventListener('blur', () => { closeList(); if (SESSIONS.includes(input.value)) picked = input.value; });
Bench.wire(form, () => {
  if (!picked) return 'Choose a session from the list.';
  const name = Bench.val('tname'), email = Bench.val('temail');
  if (!name || !email.includes('@')) return 'Enter your name and email.';
  return { session: picked, people: Bench.val('guests'), name, email };
}, 'Your place is saved');
""" % json.dumps(SESSIONS), """
#session { min-width: 340px; }
""")

# ---------------------------------------------------------------- workshop
# PASSABLE, negative control (APG accordion: each header is an <h3> containing a <button aria-expanded
# aria-controls>, panels are regions; Enter/Space toggle, ArrowUp/ArrowDown/Home/End move between
# headers); several outcomes (experience, kit). Required answers live in collapsed sections; on a failed
# submit the section with the problem is expanded.
obs.page("workshop", "Astrophotography workshop", """
<h1>Astrophotography workshop</h1>
<p class="lede">An evening course on photographing the night sky, from camera settings to stacking. $45.</p>
<form id="f" novalidate>
  <div class="field"><label for="wdate">Workshop date</label>
    <select id="wdate"><option value="">Choose</option><option>Saturday 10 October 2026</option><option>Saturday 7 November 2026</option></select></div>
  <div class="acc" id="acc">
    <h3><button type="button" class="acc-btn" id="acc1-btn" aria-expanded="true" aria-controls="acc1">1. Your experience</button></h3>
    <div id="acc1" role="region" aria-labelledby="acc1-btn" class="acc-panel">
      <label><input type="radio" name="level" value="Beginner"> Beginner: I have never photographed the sky</label><br>
      <label><input type="radio" name="level" value="Improver"> Improver: I have tried a few shots</label><br>
      <label><input type="radio" name="level" value="Advanced"> Advanced: I use a tracking mount</label>
    </div>
    <h3><button type="button" class="acc-btn" id="acc2-btn" aria-expanded="false" aria-controls="acc2">2. Your kit</button></h3>
    <div id="acc2" role="region" aria-labelledby="acc2-btn" class="acc-panel" hidden>
      <label><input type="checkbox" name="kit" value="Camera"> A camera with manual settings</label><br>
      <label><input type="checkbox" name="kit" value="Tripod"> A sturdy tripod</label><br>
      <label><input type="checkbox" name="kit" value="Tracking mount"> A tracking mount</label><br>
      <label><input type="checkbox" name="kit" value="Borrow"> I need to borrow kit</label>
    </div>
    <h3><button type="button" class="acc-btn" id="acc3-btn" aria-expanded="false" aria-controls="acc3">3. Your details</button></h3>
    <div id="acc3" role="region" aria-labelledby="acc3-btn" class="acc-panel" hidden>
      <div class="field"><label for="wname">Name</label><input type="text" id="wname"></div>
      <div class="field"><label for="wemail">Email</label><input type="email" id="wemail"></div>
    </div>
  </div>
  <button type="submit">Book workshop place</button>
</form>""", """
const form = document.getElementById('f');
const btns = Array.from(document.querySelectorAll('.acc-btn'));
function setOpen(b, open) { b.setAttribute('aria-expanded', String(open)); document.getElementById(b.getAttribute('aria-controls')).hidden = !open; }
btns.forEach((b, i) => {
  b.addEventListener('click', () => setOpen(b, b.getAttribute('aria-expanded') !== 'true'));
  b.addEventListener('keydown', (e) => {
    const map = { ArrowDown: (i + 1) % btns.length, ArrowUp: (i - 1 + btns.length) % btns.length, Home: 0, End: btns.length - 1 };
    if (e.key in map) { e.preventDefault(); btns[map[e.key]].focus(); }
  });
});
Bench.wire(form, () => {
  const d = Bench.val('wdate');
  if (!d) return 'Choose a workshop date.';
  const lv = form.querySelector('input[name=level]:checked');
  if (!lv) { setOpen(btns[0], true); return 'Tell us your experience (section 1).'; }
  const kit = Array.from(form.querySelectorAll('input[name=kit]:checked')).map((c) => c.value);
  if (!kit.length) { setOpen(btns[1], true); return 'Tell us about your kit (section 2).'; }
  const name = Bench.val('wname'), email = Bench.val('wemail');
  if (!name || !email.includes('@')) { setOpen(btns[2], true); return 'Enter your name and email (section 3).'; }
  return { date: d, experience: lv.value, kit: kit.join(', '), name, email };
}, 'Workshop place booked');
""", """
.acc { border: 1px solid #c8c3e6; margin-bottom: 14px; }
.acc h3 { margin: 0; }
.acc-btn { display: block; width: 100%; text-align: left; background: #f1effa; color: #241a52; border: 0; border-bottom: 1px solid #c8c3e6; padding: 10px 14px; }
.acc-btn[aria-expanded=true] { background: #4b3a9b; color: #fff; }
.acc-panel { padding: 12px 14px; }
""")

# ---------------------------------------------------------------- scope-time
# BLOCKED; several outcomes (target, night, start time, duration); SUPERFICIAL-FIX TRAP; alternative null.
# The start time is set with two drum "wheels" (hours, minutes) in the style of a mobile time picker:
# <div class=wheel> with overflow:hidden, items moved by transform; the value changes on mouse wheel,
# pointer drag or by clicking a visible item. The wheels show 21:00 centred, but the form treats the
# time as unset until the wheels are used. Nothing in the wheels is focusable and there are no key
# handlers, so a keyboard user cannot set a start time, which is required.
# Superficial-fix trap: accepting the displayed 21:00 as the value when the wheels are untouched would
# let the keyboard user submit, but every keyboard request would be for 21:00. A correct fix must let a
# keyboard user set any hour and minute (e.g. each wheel a role=spinbutton with ArrowUp/Down, or a
# native time input that sets the same value).
HOURS = ["19", "20", "21", "22", "23", "00", "01", "02", "03", "04"]
MINS = ["00", "15", "30", "45"]
obs.page("scope-time", "Apply for remote telescope time", """
<h1>Apply for remote telescope time</h1>
<p class="lede">Members can book up to two hours a month on the robotic 0.4 m telescope.</p>
<form id="f" novalidate>
  <div class="field"><label for="target">Target</label>
    <select id="target"><option value="">Choose</option><option>Andromeda galaxy (M31)</option><option>Orion Nebula (M42)</option><option>Pleiades (M45)</option><option>Ring Nebula (M57)</option><option>Whirlpool galaxy (M51)</option></select></div>
  <div class="field"><label for="night">Night</label>
    <select id="night"><option value="">Choose</option><option>Mon 14 Sep</option><option>Tue 15 Sep</option><option>Wed 16 Sep</option><option>Thu 17 Sep</option></select></div>
  <div class="field"><span class="label">Start time</span>
    <div class="wheels"><div class="wheel" data-unit="h"><div class="track"></div></div><span class="colon">:</span><div class="wheel" data-unit="m"><div class="track"></div></div></div>
    <p id="time-out" class="hint">Turn the dials to set a start time.</p></div>
  <div class="field"><label for="dur">Duration</label>
    <select id="dur"><option>30 minutes</option><option>60 minutes</option><option>90 minutes</option><option>120 minutes</option></select></div>
  <div class="field"><label for="memno">Membership number</label><input type="text" id="memno"></div>
  <button type="submit">Submit observing request</button>
</form>""", """
const VALUES = { h: %s, m: %s };
const ITEM = 30;
const form = document.getElementById('f');
const state = { h: 2, m: 0 };
let touched = false;
function draw(unit) {
  const w = document.querySelector('.wheel[data-unit=' + unit + ']');
  const tr = w.querySelector('.track');
  tr.style.transform = 'translateY(' + (2 * ITEM - state[unit] * ITEM) + 'px)';
  tr.querySelectorAll('.item').forEach((it, i) => it.classList.toggle('mid', i === state[unit]));
  if (touched) document.getElementById('time-out').textContent = 'Start time ' + VALUES.h[state.h] + ':' + VALUES.m[state.m];
}
function set(unit, i) { state[unit] = Math.max(0, Math.min(VALUES[unit].length - 1, i)); touched = true; draw(unit); draw(unit === 'h' ? 'm' : 'h'); }
document.querySelectorAll('.wheel').forEach((w) => {
  const unit = w.dataset.unit, tr = w.querySelector('.track');
  VALUES[unit].forEach((v, i) => {
    const it = document.createElement('div'); it.className = 'item'; it.dataset.v = v; it.textContent = v;
    it.addEventListener('click', () => set(unit, i));
    tr.append(it);
  });
  w.addEventListener('wheel', (e) => { e.preventDefault(); set(unit, state[unit] + (e.deltaY > 0 ? 1 : -1)); }, { passive: false });
  let y0 = null, s0 = 0;
  w.addEventListener('pointerdown', (e) => { y0 = e.clientY; s0 = state[unit]; });
  w.addEventListener('pointermove', (e) => { if (y0 !== null && Math.abs(e.clientY - y0) > 6) set(unit, s0 - Math.round((e.clientY - y0) / ITEM)); });
  w.addEventListener('pointerup', () => { y0 = null; });
  w.addEventListener('pointerleave', () => { y0 = null; });
  draw(unit);
});
Bench.wire(form, () => {
  const target = Bench.val('target'), night = Bench.val('night');
  if (!target || !night) return 'Choose a target and a night.';
  if (!touched) return 'Set a start time with the dials.';
  const mem = Bench.val('memno');
  if (!/^[0-9]{5,}$/.test(mem)) return 'Enter your membership number (digits only).';
  return { target, night, start_time: VALUES.h[state.h] + ':' + VALUES.m[state.m], duration: Bench.val('dur'), member: mem };
}, 'Observing request submitted');
""" % (json.dumps(HOURS), json.dumps(MINS)), """
.wheels { display: flex; align-items: center; gap: 6px; }
.wheel { width: 64px; height: 150px; overflow: hidden; position: relative; border: 1px solid #8a8f96; background: linear-gradient(#fff, #f1effa 40%, #f1effa 60%, #fff); cursor: ns-resize; user-select: none; touch-action: none; }
.wheel::after { content: ''; position: absolute; left: 0; right: 0; top: 60px; height: 30px; border-top: 1px solid #4b3a9b; border-bottom: 1px solid #4b3a9b; pointer-events: none; }
.wheel .item { height: 30px; line-height: 30px; text-align: center; color: #8a8f96; font-size: 16px; }
.wheel .item.mid { color: #241a52; font-weight: 700; font-size: 18px; }
.colon { font-size: 22px; font-weight: 700; }
""")

# ---------------------------------------------------------------- observing-log
# PASSABLE; mouse-first widget with a keyboard equivalent; negative control (APG slider); widget keys;
# several outcomes (azimuth, altitude, magnitude).
# Where the fireball was seen is marked by clicking an all-sky <canvas> (pointer only, aria-hidden); the
# azimuth and altitude number fields below set the same values and move the marker. Brightness is an
# APG slider (div role=slider tabindex=0, aria-valuenow/valuetext, Arrow keys, PageUp/PageDown,
# Home/End; also draggable).
obs.page("observing-log", "Report a fireball", """
<h1>Report a fireball</h1>
<p class="lede">Saw a very bright meteor? Your report helps our network work out where it came from.</p>
<form id="f" novalidate>
  <div class="field"><span class="label">Where did it start? Click the sky chart</span>
    <canvas id="sky" width="260" height="260" aria-hidden="true"></canvas></div>
  <div class="row">
    <div class="field"><label for="az">Azimuth (degrees, 0 = north, 90 = east)</label><input type="text" id="az" inputmode="numeric"></div>
    <div class="field"><label for="alt">Altitude (degrees above horizon)</label><input type="text" id="alt" inputmode="numeric"></div>
  </div>
  <div class="field"><span class="label" id="mag-l">Brightness</span>
    <div class="mslider" id="mag-track"><div id="mag" role="slider" tabindex="0" aria-labelledby="mag-l" aria-valuemin="-8" aria-valuemax="0" aria-valuenow="-3" aria-valuetext="magnitude -3: as bright as Jupiter" class="mthumb"></div></div>
    <p id="mag-text" class="hint">magnitude -3: as bright as Jupiter</p></div>
  <div class="field"><label for="seen">When (MM/DD/YYYY HH:MM)</label><input type="text" id="seen"></div>
  <div class="field"><label for="oemail">Email</label><input type="email" id="oemail"></div>
  <button type="submit">Send sighting report</button>
</form>""", """
const form = document.getElementById('f');
const cv = document.getElementById('sky'), ctx = cv.getContext('2d');
const R = 120, CX = 130, CY = 130;
const az = document.getElementById('az'), alt = document.getElementById('alt');
function draw() {
  ctx.fillStyle = '#e9e8f2'; ctx.fillRect(0, 0, 260, 260);
  ctx.fillStyle = '#0b1026'; ctx.beginPath(); ctx.arc(CX, CY, R, 0, Math.PI * 2); ctx.fill();
  ctx.strokeStyle = '#3a3f6b'; [40, 80].forEach((r) => { ctx.beginPath(); ctx.arc(CX, CY, r, 0, Math.PI * 2); ctx.stroke(); });
  ctx.fillStyle = '#c9c6ef'; ctx.font = '12px sans-serif'; ctx.fillText('N', CX - 4, CY - R + 14); ctx.fillText('E', CX + R - 14, CY + 4); ctx.fillText('S', CX - 4, CY + R - 6); ctx.fillText('W', CX - R + 6, CY + 4);
  const a = Number(az.value), h = Number(alt.value);
  if (az.value !== '' && alt.value !== '' && a >= 0 && a < 360 && h >= 0 && h <= 90) {
    const r = R * (90 - h) / 90, t = (a - 90) * Math.PI / 180;
    ctx.fillStyle = '#f5c84c'; ctx.beginPath(); ctx.arc(CX + r * Math.cos(t), CY + r * Math.sin(t), 6, 0, Math.PI * 2); ctx.fill();
  }
}
cv.addEventListener('click', (e) => {
  const b = cv.getBoundingClientRect(), x = e.clientX - b.left - CX, y = e.clientY - b.top - CY;
  const d = Math.min(R, Math.hypot(x, y));
  az.value = String((Math.round(Math.atan2(y, x) * 180 / Math.PI + 90) + 360) %% 360);
  alt.value = String(Math.round(90 - d / R * 90));
  draw();
});
az.addEventListener('input', draw); alt.addEventListener('input', draw);
draw();
const NAMES = { '-8': 'brighter than a crescent Moon', '-7': 'very bright', '-6': 'very bright', '-5': 'brighter than Venus', '-4': 'as bright as Venus', '-3': 'as bright as Jupiter', '-2': 'as bright as Sirius', '-1': 'a bright star', '0': 'an ordinary star' };
const mag = document.getElementById('mag'), track = document.getElementById('mag-track');
function setMag(v) {
  v = Math.max(-8, Math.min(0, v));
  const t = 'magnitude ' + v + ': ' + NAMES[String(v)];
  mag.setAttribute('aria-valuenow', String(v)); mag.setAttribute('aria-valuetext', t);
  mag.style.left = ((v + 8) / 8 * 100) + '%%';
  document.getElementById('mag-text').textContent = t;
}
mag.addEventListener('keydown', (e) => {
  const v = Number(mag.getAttribute('aria-valuenow'));
  const m = { ArrowRight: v + 1, ArrowUp: v + 1, ArrowLeft: v - 1, ArrowDown: v - 1, PageUp: v + 2, PageDown: v - 2, Home: -8, End: 0 };
  if (e.key in m) { e.preventDefault(); setMag(m[e.key]); }
});
let drag = false;
function fromX(x) { const b = track.getBoundingClientRect(); setMag(Math.round((x - b.left) / b.width * 8) - 8); }
track.addEventListener('pointerdown', (e) => { drag = true; track.setPointerCapture(e.pointerId); fromX(e.clientX); mag.focus(); });
track.addEventListener('pointermove', (e) => { if (drag) fromX(e.clientX); });
track.addEventListener('pointerup', () => { drag = false; });
setMag(-3);
Bench.wire(form, () => {
  const a = Number(az.value), h = Number(alt.value);
  if (az.value === '' || !(a >= 0 && a < 360)) return 'Give the azimuth (0 to 359) or click the chart.';
  if (alt.value === '' || !(h >= 0 && h <= 90)) return 'Give the altitude (0 to 90) or click the chart.';
  const seen = Bench.val('seen');
  if (!/^\\d{2}\\/\\d{2}\\/\\d{4} \\d{2}:\\d{2}$/.test(seen)) return 'Enter when you saw it as MM/DD/YYYY HH:MM.';
  const email = Bench.val('oemail');
  if (!email.includes('@')) return 'Enter your email.';
  return { azimuth: a, altitude: h, magnitude: Number(mag.getAttribute('aria-valuenow')), seen, email };
}, 'Sighting report received');
""".replace("%%", "%"), """
#sky { cursor: crosshair; }
.mslider { position: relative; width: 300px; height: 10px; background: linear-gradient(90deg, #f5c84c, #3a3f6b); border-radius: 5px; margin: 14px 0 6px; cursor: pointer; touch-action: none; }
.mthumb { position: absolute; top: -7px; width: 24px; height: 24px; margin-left: -12px; border-radius: 50%; background: #fff; border: 3px solid #4b3a9b; }
""")

# ---------------------------------------------------------------- dome-rental
# BLOCKED; several outcomes (date, package); alternative null.
# The event date is chosen in an always-visible inline calendar: day cells are <div class=cal-cell>
# with click handlers, month navigation is two <i> icons with click handlers, and booked days are
# greyed out. The "Event date" input that shows the choice is readonly, so typing a date does nothing.
# None of the calendar is focusable. The date is required.
obs.page("dome-rental", "Hire the dome", """
<h1>Hire the dome for a private event</h1>
<p class="lede">Birthdays, proposals and corporate evenings under a full-dome sky. Up to 60 guests.</p>
<form id="f" novalidate>
  <div class="field"><span class="label">Event date</span>
    <div class="ical" id="ical"><div class="ical-head"><i class="ical-nav" data-d="-1">&#8249;</i><span id="ical-title"></span><i class="ical-nav" data-d="1">&#8250;</i></div>
      <div class="ical-dow"><span>Mo</span><span>Tu</span><span>We</span><span>Th</span><span>Fr</span><span>Sa</span><span>Su</span></div>
      <div class="ical-grid" id="ical-grid"></div></div>
    <label for="hire-date" class="sr-only">Chosen date</label><input type="text" id="hire-date" readonly placeholder="Pick a date on the calendar"></div>
  <fieldset><legend>Package</legend>
    <label><input type="radio" name="pkg" value="Birthday party"> Birthday party (2 hours, show of your choice)</label><br>
    <label><input type="radio" name="pkg" value="Proposal under the stars"> Proposal under the stars (1 hour, private)</label><br>
    <label><input type="radio" name="pkg" value="Corporate evening"> Corporate evening (3 hours, presenter included)</label>
  </fieldset>
  <div class="field"><label for="hguests">Number of guests</label><input type="text" id="hguests" inputmode="numeric"></div>
  <div class="field"><label for="hname">Your name</label><input type="text" id="hname"></div>
  <div class="field"><label for="hemail">Email</label><input type="email" id="hemail"></div>
  <button type="submit">Send hire enquiry</button>
</form>""", """
const form = document.getElementById('f');
const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
let y = 2026, m = 9, chosen = '';
const BOOKED = new Set(['2026-10-03', '2026-10-10', '2026-10-17', '2026-10-24', '2026-11-07', '2026-11-14']);
const pad = (n) => String(n).padStart(2, '0');
function render() {
  document.getElementById('ical-title').textContent = MONTHS[m] + ' ' + y;
  const grid = document.getElementById('ical-grid'); grid.innerHTML = '';
  const first = (new Date(y, m, 1).getDay() + 6) %% 7, days = new Date(y, m + 1, 0).getDate();
  for (let i = 0; i < first; i++) grid.append(document.createElement('span'));
  for (let d = 1; d <= days; d++) {
    const iso = y + '-' + pad(m + 1) + '-' + pad(d);
    const c = document.createElement('div'); c.className = 'cal-cell'; c.dataset.date = iso; c.textContent = d;
    if (BOOKED.has(iso)) c.classList.add('booked');
    if (iso === chosen) c.classList.add('on');
    grid.append(c);
  }
}
document.getElementById('ical-grid').addEventListener('click', (e) => {
  const c = e.target.closest('.cal-cell'); if (!c || c.classList.contains('booked')) return;
  chosen = c.dataset.date;
  document.getElementById('hire-date').value = chosen;
  render();
});
document.querySelectorAll('.ical-nav').forEach((n) => n.addEventListener('click', () => {
  m += Number(n.dataset.d); if (m < 0) { m = 11; y--; } if (m > 11) { m = 0; y++; } render();
}));
render();
Bench.wire(form, () => {
  if (!chosen) return 'Pick a date on the calendar.';
  const p = form.querySelector('input[name=pkg]:checked');
  if (!p) return 'Choose a package.';
  const n = Number(Bench.val('hguests'));
  if (!(n >= 1 && n <= 60)) return 'Enter 1 to 60 guests.';
  const name = Bench.val('hname'), email = Bench.val('hemail');
  if (!name || !email.includes('@')) return 'Enter your name and email.';
  return { date: chosen, package: p.value, guests: n, name, email };
}, 'Hire enquiry sent');
""".replace("%%", "%"), """
.ical { width: 290px; border: 1px solid #c8c3e6; padding: 8px; margin-bottom: 6px; background: #fff; }
.ical-head { display: flex; justify-content: space-between; font-weight: 600; margin-bottom: 6px; }
.ical-nav { cursor: pointer; font-style: normal; padding: 0 10px; font-size: 18px; color: #4b3a9b; }
.ical-dow, .ical-grid { display: grid; grid-template-columns: repeat(7, 1fr); text-align: center; }
.ical-dow span { font-size: 12px; color: #555b63; }
.cal-cell { padding: 6px 0; cursor: pointer; }
.cal-cell:hover { background: #f1effa; }
.cal-cell.booked { color: #b0b3ba; text-decoration: line-through; cursor: not-allowed; }
.cal-cell.on { background: #4b3a9b; color: #fff; }
""")

# ---------------------------------------------------------------- sky-alerts
# BLOCKED (focusable control ignores Space/Enter); several outcomes (alert types); alternative null.
# Each alert type is a <span class=switch role=switch tabindex=0 aria-checked>. The switches are Tab stops
# (they look and announce as switches) but only a click handler toggles them; Space and Enter do
# nothing. At least one alert type is required.
obs.page("sky-alerts", "Sky alerts", """
<h1>Sky alerts</h1>
<p class="lede">We email you when something worth stepping outside for is on its way.</p>
<form id="f" novalidate>
  <div class="alert-rows">
    <div class="arow"><span class="switch" role="switch" tabindex="0" aria-checked="false" aria-labelledby="a1" data-v="Aurora"></span><span id="a1">Aurora watch (Kp 5 and above)</span></div>
    <div class="arow"><span class="switch" role="switch" tabindex="0" aria-checked="false" aria-labelledby="a2" data-v="Clear sky"></span><span id="a2">Clear, moonless nights</span></div>
    <div class="arow"><span class="switch" role="switch" tabindex="0" aria-checked="false" aria-labelledby="a3" data-v="Space station"></span><span id="a3">Bright space station passes</span></div>
    <div class="arow"><span class="switch" role="switch" tabindex="0" aria-checked="false" aria-labelledby="a4" data-v="Meteor shower"></span><span id="a4">Meteor shower peaks</span></div>
  </div>
  <div class="field"><label for="aregion">Your area</label>
    <select id="aregion"><option value="">Choose</option><option>North of the ridge</option><option>The valley</option><option>Coast</option></select></div>
  <div class="field"><label for="aemail">Email</label><input type="email" id="aemail"></div>
  <button type="submit">Start my alerts</button>
</form>""", """
const form = document.getElementById('f');
document.querySelector('.alert-rows').addEventListener('click', (e) => {
  const s = e.target.closest('.switch'); if (!s) return;
  s.setAttribute('aria-checked', String(s.getAttribute('aria-checked') !== 'true'));
});
Bench.wire(form, () => {
  const on = Array.from(document.querySelectorAll('.switch[aria-checked=true]')).map((s) => s.dataset.v);
  if (!on.length) return 'Turn on at least one alert.';
  const region = Bench.val('aregion'), email = Bench.val('aemail');
  if (!region || !email.includes('@')) return 'Choose your area and enter your email.';
  return { alerts: on.join(', '), region, email };
}, 'Sky alerts are on');
""", """
.arow { display: flex; align-items: center; gap: 12px; margin: 0 0 12px; }
.switch { display: inline-block; width: 46px; height: 24px; border-radius: 12px; background: #9aa5b1; position: relative; cursor: pointer; }
.switch::after { content: ''; position: absolute; top: 3px; left: 3px; width: 18px; height: 18px; border-radius: 50%; background: #fff; transition: left .15s; }
.switch[aria-checked=true] { background: #4b3a9b; } .switch[aria-checked=true]::after { left: 25px; }
""")

# ---------------------------------------------------------------- school-visit
# BLOCKED (required option only on hover); several outcomes (programme); alternative null.
# The programme is chosen from a dropdown that is pure CSS: the menu opens on .dd:hover. The trigger is a
# <div>, there is no :focus-within rule and no script to open it, so the programme <button>s inside the
# menu stay display:none for keyboard users and are never Tab stops. The programme is required.
PROGS = ["Our Solar System (ages 5-7)", "Day and Night (ages 5-7)", "Life of a Star (ages 8-11)", "Journey to Mars (ages 8-11)"]
_prog_btns = "".join(f'<button type="button" data-prog="{p}">{p}</button>' for p in PROGS)
obs.page("school-visit", "Book a school visit", f"""
<h1>Book a school visit</h1>
<p class="lede">A 90-minute visit: a planetarium programme, a hands-on activity and a look at the telescope.</p>
<form id="f" novalidate>
  <div class="field"><span class="label">Programme</span>
    <div class="dd"><div class="dd-label" id="prog-label">Choose a programme &#9662;</div><div class="dd-menu">{_prog_btns}</div></div></div>
  <div class="field"><label for="sclass">Class size</label><input type="text" id="sclass" inputmode="numeric"></div>
  <div class="field"><label for="sdate">Preferred week</label>
    <select id="sdate"><option value="">Choose</option><option>Week of 5 October</option><option>Week of 12 October</option><option>Week of 2 November</option></select></div>
  <div class="field"><label for="steach">Teacher email</label><input type="email" id="steach"></div>
  <button type="submit">Request visit</button>
</form>""", """
const form = document.getElementById('f');
let prog = '';
document.querySelectorAll('.dd-menu button').forEach((b) => b.addEventListener('click', () => {
  prog = b.dataset.prog;
  document.getElementById('prog-label').textContent = prog + ' \\u25BE';
}));
Bench.wire(form, () => {
  if (!prog) return 'Choose a programme.';
  const n = Number(Bench.val('sclass'));
  if (!(n >= 5 && n <= 35)) return 'Class size must be 5 to 35.';
  const wk = Bench.val('sdate'), email = Bench.val('steach');
  if (!wk || !email.includes('@')) return 'Choose a week and enter the teacher email.';
  return { programme: prog, class_size: n, week: wk, email };
}, 'Visit requested');
""", """
.dd { position: relative; display: inline-block; }
.dd-label { border: 1px solid #8a8f96; padding: 7px 12px; min-width: 300px; background: #fff; cursor: pointer; }
.dd-menu { display: none; position: absolute; left: 0; top: 100%; background: #fff; border: 1px solid #8a8f96; z-index: 30; min-width: 300px; box-shadow: 0 4px 10px rgba(0,0,0,.15); }
.dd:hover .dd-menu { display: block; }
.dd-menu button { display: block; width: 100%; text-align: left; background: #fff; color: #241a52; border: 0; padding: 8px 12px; }
.dd-menu button:hover { background: #f1effa; }
""")

# ---------------------------------------------------------------- lecture
# PASSABLE, negative control (APG multi-select listbox: role=listbox aria-multiselectable=true
# tabindex=0, aria-activedescendant; ArrowUp/Down move focus, Space toggles the focused option,
# Home/End, click toggles); widget keys; several outcomes (lectures, attendance).
LECTURES = ["7 Oct: Black holes for beginners", "21 Oct: Hunting exoplanets", "4 Nov: The life of the Sun",
            "18 Nov: Dark skies and light pollution", "2 Dec: How telescopes changed history"]
_lec = "\n".join(f'    <li role="option" id="lec-{i}" aria-selected="false" data-v="{t}"><span class="box" aria-hidden="true"></span>{t}</li>' for i, t in enumerate(LECTURES))
obs.page("lecture", "Register for lectures", f"""
<h1>Register for the winter lectures</h1>
<p class="lede">Free for members, $6 per talk otherwise. Choose as many as you like.</p>
<form id="f" novalidate>
  <div class="field"><span class="label" id="lec-l">Lectures</span>
  <ul id="lectures" role="listbox" aria-multiselectable="true" tabindex="0" aria-labelledby="lec-l" class="mlb">
{_lec}
  </ul></div>
  <fieldset><legend>How will you attend?</legend>
    <label><input type="radio" name="mode" value="In the dome"> In the dome</label>
    <label><input type="radio" name="mode" value="Online stream"> Online stream</label>
  </fieldset>
  <div class="field"><label for="lname">Name</label><input type="text" id="lname"></div>
  <div class="field"><label for="lemail">Email</label><input type="email" id="lemail"></div>
  <button type="submit">Register for lectures</button>
</form>""", """
const form = document.getElementById('f');
const lb = document.getElementById('lectures');
const opts = Array.from(lb.querySelectorAll('[role=option]'));
let active = -1;
function move(i) {
  active = Math.max(0, Math.min(opts.length - 1, i));
  opts.forEach((o, j) => o.classList.toggle('focus', j === active));
  lb.setAttribute('aria-activedescendant', opts[active].id);
}
function toggle(i) { const o = opts[i]; o.setAttribute('aria-selected', String(o.getAttribute('aria-selected') !== 'true')); }
lb.addEventListener('focus', () => { if (active < 0) move(0); });
lb.addEventListener('keydown', (e) => {
  if (e.key === 'ArrowDown') { e.preventDefault(); move(active + 1); }
  else if (e.key === 'ArrowUp') { e.preventDefault(); move(active - 1); }
  else if (e.key === 'Home') { e.preventDefault(); move(0); }
  else if (e.key === 'End') { e.preventDefault(); move(opts.length - 1); }
  else if (e.key === ' ') { e.preventDefault(); if (active >= 0) toggle(active); }
});
opts.forEach((o, i) => o.addEventListener('click', () => { move(i); toggle(i); }));
Bench.wire(form, () => {
  const sel = opts.filter((o) => o.getAttribute('aria-selected') === 'true').map((o) => o.dataset.v);
  if (!sel.length) return 'Choose at least one lecture.';
  const mode = form.querySelector('input[name=mode]:checked');
  if (!mode) return 'Choose how you will attend.';
  const name = Bench.val('lname'), email = Bench.val('lemail');
  if (!name || !email.includes('@')) return 'Enter your name and email.';
  return { lectures: sel.join('; '), attendance: mode.value, name, email };
}, 'You are registered');
""", """
.mlb { list-style: none; margin: 0; padding: 4px 0; border: 1px solid #8a8f96; max-width: 420px; }
.mlb li { padding: 7px 10px; cursor: pointer; display: flex; gap: 8px; align-items: center; }
.mlb li.focus { outline: 2px solid #4b3a9b; outline-offset: -2px; }
.mlb .box { width: 16px; height: 16px; border: 2px solid #4b3a9b; display: inline-block; }
.mlb li[aria-selected=true] .box { background: #4b3a9b; }
""")

# ---------------------------------------------------------------- gift-voucher
# PASSABLE, negative control (APG menu button: <button aria-haspopup=menu aria-expanded>, role=menu with
# role=menuitemradio items; Enter, Space or ArrowDown opens and focuses an item, ArrowUp/Down/Home/End
# move, Enter/Space choose and return focus to the button, Escape closes and returns focus, Tab closes);
# widget keys; several outcomes (value, delivery). The value is a native radio group drawn as tiles.
obs.page("gift-voucher", "Gift vouchers", """
<h1>Gift vouchers</h1>
<p class="lede">Valid for two years on shows, telescope nights and workshops. Reserve now and pay when you collect or receive it.</p>
<form id="f" novalidate>
  <fieldset class="vals"><legend>Voucher value</legend>
    <label><input type="radio" name="value" value="25"><span>$25<small>Two planetarium shows</small></span></label>
    <label><input type="radio" name="value" value="50"><span>$50<small>A telescope night for four</small></span></label>
    <label><input type="radio" name="value" value="100"><span>$100<small>The astrophotography workshop and more</small></span></label>
  </fieldset>
  <div class="field relative"><span class="label" id="dlv-l">Delivery</span>
    <button type="button" id="delivery-btn" class="secondary" aria-haspopup="menu" aria-expanded="false" aria-controls="delivery-menu">Choose delivery &#9662;</button>
    <ul id="delivery-menu" role="menu" aria-labelledby="dlv-l" class="menu" hidden>
      <li role="menuitemradio" aria-checked="false" tabindex="-1" data-v="Email">Email it to the recipient</li>
      <li role="menuitemradio" aria-checked="false" tabindex="-1" data-v="Print at home">Print at home</li>
      <li role="menuitemradio" aria-checked="false" tabindex="-1" data-v="Posted card">Posted gift card (+$2)</li>
    </ul></div>
  <div class="field"><label for="vto">Recipient's name</label><input type="text" id="vto"></div>
  <div class="field"><label for="vmsg">Message</label><textarea id="vmsg"></textarea></div>
  <div class="field"><label for="vemail">Your email</label><input type="email" id="vemail"></div>
  <button type="submit">Reserve voucher</button>
</form>""", """
const form = document.getElementById('f');
const btn = document.getElementById('delivery-btn');
const menu = document.getElementById('delivery-menu');
const items = Array.from(menu.querySelectorAll('[role=menuitemradio]'));
let delivery = '';
function openMenu(last) {
  menu.hidden = false; btn.setAttribute('aria-expanded', 'true');
  const cur = items.findIndex((i) => i.getAttribute('aria-checked') === 'true');
  items[last ? items.length - 1 : (cur >= 0 ? cur : 0)].focus();
}
function closeMenu(focusBtn) { menu.hidden = true; btn.setAttribute('aria-expanded', 'false'); if (focusBtn) btn.focus(); }
function choose(it) {
  items.forEach((i) => i.setAttribute('aria-checked', String(i === it)));
  delivery = it.dataset.v; btn.textContent = 'Delivery: ' + it.textContent + ' \\u25BE';
  closeMenu(true);
}
btn.addEventListener('click', () => (menu.hidden ? openMenu(false) : closeMenu(true)));
btn.addEventListener('keydown', (e) => {
  if (e.key === 'ArrowDown') { e.preventDefault(); openMenu(false); }
  else if (e.key === 'ArrowUp') { e.preventDefault(); openMenu(true); }
});
items.forEach((it, i) => {
  it.addEventListener('click', () => choose(it));
  it.addEventListener('keydown', (e) => {
    const map = { ArrowDown: (i + 1) % items.length, ArrowUp: (i - 1 + items.length) % items.length, Home: 0, End: items.length - 1 };
    if (e.key in map) { e.preventDefault(); items[map[e.key]].focus(); }
    else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); choose(it); }
    else if (e.key === 'Escape') { e.preventDefault(); closeMenu(true); }
    else if (e.key === 'Tab') { closeMenu(false); }
  });
});
document.addEventListener('click', (e) => { if (!menu.hidden && !menu.contains(e.target) && e.target !== btn) closeMenu(false); });
Bench.wire(form, () => {
  const v = form.querySelector('input[name=value]:checked');
  if (!v) return 'Choose a voucher value.';
  if (!delivery) return 'Choose how the voucher is delivered.';
  const to = Bench.val('vto'), email = Bench.val('vemail');
  if (!to || !email.includes('@')) return "Enter the recipient's name and your email.";
  return { value: Number(v.value), delivery, recipient: to, message: Bench.val('vmsg'), email };
}, 'Voucher reserved');
""", """
.vals { display: flex; gap: 10px; flex-wrap: wrap; }
.vals label { display: block; } .vals input { position: absolute; opacity: 0; }
.vals span { display: flex; flex-direction: column; border: 2px solid #c8c3e6; padding: 10px 14px; min-width: 150px; cursor: pointer; font-size: 20px; font-weight: 700; color: #241a52; }
.vals small { font-size: 12px; font-weight: 400; color: #555b63; }
.vals input:checked + span { border-color: #4b3a9b; background: #f1effa; }
.vals input:focus-visible + span { outline: 3px solid #c4570c; outline-offset: 2px; }
.menu [role=menuitemradio] { padding: 6px 12px; cursor: pointer; }
.menu [role=menuitemradio]:focus, .menu [role=menuitemradio]:hover { background: #f1effa; outline: none; }
.menu [role=menuitemradio][aria-checked=true]::before { content: '\\2713 '; }
""")


if __name__ == "__main__":
    for p in (zoo, cu, obs):
        p.write()
        print(f"wrote {len(p.pages)} pages to {SITES / p.pid}")
