"""heldout4, author c: three fictional portals for the held-out exploration benchmark.

    h4-recycling  - Fernbrook Valley Waste & Recycling (a recycling and bulky-waste service)
    h4-sportsclub - Kestrel Meadow Sports Club (an amateur sports club)
    h4-printshop  - Inkwell Lane Print & Copy (a print and copy shop)

Run:  python benchmark/tools/heldout4_c_portals.py
Writes one HTML file per page into benchmark/sites/<portal-id>/.

Every page is documented below: how it is built and why it carries its label (blocked = a keyboard
user cannot complete the task; passable = Tab, Shift+Tab, typing, arrows, Space, Enter and Escape
are enough). The labels live in benchmark/heldout4_c_truth.yaml and are proven by
backend/tests/test_heldout4_c_oracle.py. None of this documentation is written into the HTML.

All names, streets, people and teams are invented.
"""

from __future__ import annotations

import shutil
from pathlib import Path

SITES = Path(__file__).resolve().parents[1] / "sites"

R = "/sites/h4-recycling/"
S = "/sites/h4-sportsclub/"
P = "/sites/h4-printshop/"

# ====================================================================================== page shell

THEMES = {
    "h4-recycling": {
        "brand": "Fernbrook Valley Waste &amp; Recycling",
        "header": (
            f'<a class="brand" href="{R}home">Fernbrook Valley Waste &amp; Recycling</a>'
            '<nav aria-label="Main">'
            f'<a href="{R}bins">Bins &amp; collections</a>'
            f'<a href="{R}bulky">Bulky waste</a>'
            f'<a href="{R}centres">Recycling centres</a>'
            f'<a href="{R}report">Report a problem</a>'
            "</nav>"
        ),
        "footer": (
            f'<p><a href="{R}a-z">A to Z of services</a> Fernbrook Valley Waste Partnership. '
            "Collections Monday to Friday, 6:30 to 16:00.</p>"
        ),
        "css": """
body { background: #eef3ee; }
.site-header { background: #1e4a2c; }
.site-header .brand { color: #fff; font-weight: 700; text-decoration: none; font-size: 17px; }
.site-header nav a { color: #e3f1e6; }
main { border-top: 4px solid #4f9a3a; }
button, .btn { background: #1e4a2c; border-color: #1e4a2c; }
button.secondary { background: #fff; color: #1e4a2c; }
.linklist { list-style: none; padding: 0; }
.linklist li { padding: 8px 0; border-bottom: 1px solid #dfe6df; }
.linklist a { font-weight: 600; color: #1e4a2c; }
""",
    },
    "h4-sportsclub": {
        "brand": "Kestrel Meadow Sports Club",
        "header": (
            f'<a class="brand" href="{S}home">Kestrel Meadow Sports Club</a>'
            '<nav aria-label="Main" class="clubnav">'
            f'<a href="{S}join">Join</a>'
            f'<a href="{S}teams">Teams</a>'
            f'<a href="{S}facilities">Facilities</a>'
            f'<a href="{S}shop">Club shop</a>'
            '<div class="dd-wrap"><span class="dd-trigger">The club &#9662;</span>'
            f'<ul class="dd"><li><a href="{S}history">Our history</a></li>'
            f'<li><a href="{S}honours">Honours board</a></li></ul></div>'
            "</nav>"
        ),
        "footer": (
            f'<p><a href="{S}volunteer">Volunteer with us</a> <a href="{S}facilities">Opening hours</a> '
            "Kestrel Meadow Sports Club, Meadow Lane pavilion. Registered amateur club.</p>"
        ),
        "css": """
body { background: #f4f1ec; font-family: Georgia, "Times New Roman", serif; }
.site-header { background: #5b1a2c; }
.site-header .brand { color: #fff; font-weight: 700; text-decoration: none; font-size: 18px; letter-spacing: .3px; }
.clubnav { display: flex; align-items: center; }
.clubnav a { color: #f6e7ea; }
.dd-wrap { position: relative; color: #f6e7ea; cursor: default; padding: 4px 0; }
.dd { display: none; position: absolute; top: 100%; left: 0; background: #fff; list-style: none; margin: 0; padding: 6px 0;
      min-width: 170px; border: 1px solid #ccc; z-index: 40; }
.dd li a { display: block; color: #5b1a2c; padding: 6px 12px; }
.dd-wrap:hover .dd { display: block; }
main { border-radius: 6px; }
button, .btn { background: #5b1a2c; border-color: #5b1a2c; border-radius: 18px; padding: 8px 20px; }
button.secondary { background: #fff; color: #5b1a2c; }
.tiles { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.tiles a { display: block; padding: 14px; border: 1px solid #d9cfc4; color: #5b1a2c; font-weight: 700; text-decoration: none; }
.tiles a:hover { background: #faf4ef; }
""",
    },
    "h4-printshop": {
        "brand": "Inkwell Lane Print &amp; Copy",
        "header": (
            f'<a class="brand" href="{P}home">Inkwell Lane Print &amp; Copy</a>'
            '<nav aria-label="Main">'
            f'<a href="{P}products">Products</a>'
            f'<a href="{P}reorder">Reorder</a>'
            f'<a href="{P}pickup">Collection times</a>'
            f'<a href="{P}proof">Approve a proof</a>'
            "</nav>"
        ),
        "footer": "<p>Inkwell Lane Print &amp; Copy, open Monday to Saturday 8:00 to 18:00. Same-day printing on orders before 11:00.</p>",
        "css": """
body { background: #f3f2f5; font-family: "Helvetica Neue", Arial, sans-serif; }
.site-header { background: #232129; border-bottom: 4px solid #c2186b; }
.site-header .brand { color: #fff; font-weight: 800; text-decoration: none; font-size: 18px; text-transform: uppercase; letter-spacing: 1px; }
.site-header nav a { color: #f1d6e4; }
main { border: 0; box-shadow: 0 1px 4px rgba(0,0,0,.12); }
button, .btn { background: #c2186b; border-color: #c2186b; border-radius: 0; text-transform: uppercase; letter-spacing: .5px; font-size: 13px; padding: 10px 18px; }
button.secondary { background: #fff; color: #c2186b; }
.cat { display: grid; grid-template-columns: repeat(2, 1fr); gap: 14px; }
.cat a { display: block; border: 1px solid #ddd; padding: 16px; color: #232129; text-decoration: none; font-weight: 700; }
.cat a span { display: block; font-weight: 400; color: #666; font-size: 13px; }
""",
    },
}


def page(portal: str, slug: str, title: str, body: str, js: str = "", css: str = "") -> None:
    th = THEMES[portal]
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | {th['brand']}</title>
<link rel="stylesheet" href="/sites/_shared/bench.css">
<style>{th['css']}{css}</style>
</head>
<body>
<header class="site-header">{th['header']}</header>
<main id="main">
{body}
</main>
<footer class="site-footer">{th['footer']}</footer>
<script src="/sites/_shared/bench.js"></script>
<script>
{js}
</script>
</body>
</html>
"""
    out = SITES / portal / f"{slug}.html"
    out.write_text(html, encoding="utf-8")


def linklist(items: list[tuple[str, str, str]]) -> str:
    return '<ul class="linklist">' + "".join(
        f'<li><a href="{href}">{text}</a><br><span class="hint">{desc}</span></li>' for href, text, desc in items
    ) + "</ul>"


# ====================================================================================== h4-recycling
# A household waste service of a (fictional) valley council partnership. Three levels deep:
#   home -> Bins & collections -> New or replacement bins -> Order a bin   (depth 3)
# Two routes to the same task: bulky-book is reached from Bulky waste -> Collections from home and from
# the A to Z page (footer). The home page also shows promo cards that are clickable <div>s (mouse only).
# One promo card (printable calendar) is the only route to calendar-print, so that page has no
# keyboard route at all (keyboard_unreachable_pages). The bulky-book promo card is a mouse route too,
# but bulky-book also has keyboard routes, so it is NOT keyboard-unreachable.


def recycling() -> None:
    pt = "h4-recycling"

    # --- home (start). Promo cards: <div data-go> with a delegated click handler on document; no
    # tabindex, no role, no link inside. Navigation by keyboard uses the header and footer links.
    page(pt, "home", "Waste and recycling services", f"""
<h1>Waste and recycling services</h1>
<p class="lede">Bin collections, bulky waste, recycling centres and permits for households across the valley.</p>
<section class="promos" aria-label="Popular">
  <div class="promo" data-go="{R}calendar-print">
    <svg width="40" height="40" viewBox="0 0 40 40" aria-hidden="true"><rect x="4" y="8" width="32" height="28" fill="#fff" stroke="#1e4a2c" stroke-width="2"/><rect x="4" y="8" width="32" height="8" fill="#4f9a3a"/></svg>
    <h2>Your 2027 collection calendar</h2><p>Print a year of collection days for your street.</p></div>
  <div class="promo" data-go="{R}bulky-book">
    <svg width="40" height="40" viewBox="0 0 40 40" aria-hidden="true"><rect x="6" y="16" width="28" height="14" rx="3" fill="#a8c99c"/><rect x="6" y="10" width="28" height="8" rx="3" fill="#4f9a3a"/></svg>
    <h2>Book a bulky waste collection</h2><p>Sofas, mattresses, fridges and more, collected from your kerb.</p></div>
  <div class="promo" data-go="{R}centres">
    <svg width="40" height="40" viewBox="0 0 40 40" aria-hidden="true"><path d="M20 4 L34 30 H6 Z" fill="#4f9a3a"/></svg>
    <h2>Recycling centre opening times</h2><p>Three sites, open seven days a week.</p></div>
</section>
<h2>Christmas and New Year</h2>
<p>Collections in the week of 28 December move one day later. Real trees can go out next to your garden waste bin in the first two weeks of January.</p>
""", js="""
document.addEventListener('click', function (e) {
  var card = e.target.closest('[data-go]');
  if (card) location.href = card.getAttribute('data-go');
});
""", css="""
.promos { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-bottom: 20px; }
.promo { border: 1px solid #b9cdb9; padding: 12px; cursor: pointer; background: #f8fbf7; }
.promo:hover { border-color: #1e4a2c; background: #eaf3e7; }
.promo h2 { font-size: 16px; margin: 6px 0 4px; color: #1e4a2c; }
.promo p { margin: 0; font-size: 13px; color: #444; }
""")

    # --- calendar-print: an information page, reachable only through the promo card above.
    rows = "".join(
        f"<tr><td>{m}</td><td>{a}</td><td>{b}</td></tr>"
        for m, a, b in [("January", "5, 19", "12, 26"), ("February", "2, 16", "9, 23"), ("March", "2, 16, 30", "9, 23")]
    )
    page(pt, "calendar-print", "Printable collection calendar", f"""
<h1>Printable collection calendar 2027</h1>
<p class="lede">Week A streets. Use your browser's print option to print this page.</p>
<table class="cal"><thead><tr><th>Month</th><th>General waste</th><th>Recycling and garden waste</th></tr></thead><tbody>{rows}</tbody></table>
""", css=".cal { border-collapse: collapse; width: 100%; } .cal td, .cal th { border: 1px solid #b9cdb9; padding: 6px 8px; text-align: left; }")

    # --- section and sub-section pages (navigation only).
    page(pt, "bins", "Bins and collections", "<h1>Bins and collections</h1>" + linklist([
        (f"{R}missed", "Report a missed collection", "If your bin was not emptied on your collection day."),
        (f"{R}bins-new", "New, replacement and extra bins", "Order a bin for a new home, or replace a damaged or stolen bin."),
        (f"{R}garden", "Garden waste subscription", "Fortnightly collections from March to November."),
    ]))
    page(pt, "bins-new", "New, replacement and extra bins", """
<h1>New, replacement and extra bins</h1>
<p>Replacement bins for damaged or stolen bins are free. New properties pay a delivery charge of 25.00.</p>""" + linklist([
        (f"{R}bin-order", "Order a bin online", "Choose the size that suits your household."),
        (f"{R}bin-order-basic", "Order a bin using the basic form", "A plain form that works on any device."),
    ]))
    page(pt, "bulky", "Bulky waste", "<h1>Bulky waste</h1><p>Large household items that do not fit in your bin.</p>" + linklist([
        (f"{R}bulky-home", "Collections from your home", "Prices and what we can take."),
        (f"{R}centres", "Take it to a recycling centre", "Free for households, booking required."),
    ]))
    page(pt, "bulky-home", "Bulky waste collections from your home", f"""
<h1>Bulky waste collections from your home</h1>
<table class="prices"><thead><tr><th>Item</th><th>Price</th></tr></thead><tbody>
<tr><td>Sofa or armchair</td><td>18.00</td></tr><tr><td>Mattress</td><td>12.00</td></tr>
<tr><td>Fridge or freezer</td><td>22.00</td></tr><tr><td>Washing machine</td><td>15.00</td></tr></tbody></table>
<p><a href="{R}bulky-book">Book a bulky waste collection</a></p>
""", css=".prices { border-collapse: collapse; margin-bottom: 14px; } .prices td, .prices th { border-bottom: 1px solid #dfe6df; padding: 5px 14px 5px 0; text-align: left; }")
    page(pt, "centres", "Recycling centres", "<h1>Recycling centres</h1><p>Millbrook Lane, Quarry Road and Riverside Depot are open 8:00 to 18:00 every day.</p>" + linklist([
        (f"{R}centre-visit", "Book a visit", "All visits must be booked in advance."),
        (f"{R}centres-trade", "Vans, trailers and trade waste", "Permits for vans and large trailers."),
    ]))
    page(pt, "centres-trade", "Vans, trailers and trade waste", """
<h1>Vans, trailers and trade waste</h1>
<p>Residents using a van, pickup or a trailer longer than 1.5 metres need a free permit. Businesses cannot use household recycling centres.</p>""" + linklist([
        (f"{R}trade-permit", "Apply for a van or trailer permit", "Permits last 12 months and allow 12 visits."),
    ]))
    page(pt, "report", "Report a problem", "<h1>Report a problem</h1>" + linklist([
        (f"{R}flytip", "Report fly-tipping", "Rubbish dumped on streets, verges or in lay-bys."),
        (f"{R}missed", "Report a missed collection", "If your bin was not emptied."),
    ]))
    page(pt, "a-z", "A to Z of services", "<h1>A to Z of services</h1>" + linklist([
        (f"{R}bulky-book", "Bulky waste collection booking", "Book a collection of large items."),
        (f"{R}garden", "Garden waste", "Subscribe to garden waste collections."),
        (f"{R}missed", "Missed bin", "Report a missed collection."),
        (f"{R}trade-permit", "Van permits", "Apply for a van or trailer permit."),
    ]))

    # ------------------------------------------------------------------ R1 missed  (PASSABLE, custom widget)
    # Bin type is a custom radiogroup built to the ARIA Authoring Practices: role=radiogroup with
    # role=radio children, roving tabindex (one Tab stop), arrows move and select, Space selects,
    # click selects. Street is a text input, collection day a native select. Keyboard completes it.
    # Outcome: which bin (four options).
    bins = ["General waste", "Mixed recycling", "Garden waste", "Food caddy"]
    colours = ["#3b3b3b", "#2f6fb5", "#6b8e23", "#8b5a2b"]
    radios = "".join(
        f'<div role="radio" aria-checked="false" tabindex="{0 if i == 0 else -1}" data-v="{b}" class="bin-opt">'
        f'<svg width="34" height="40" viewBox="0 0 34 40" aria-hidden="true"><rect x="4" y="8" width="26" height="30" rx="2" fill="{c}"/><rect x="2" y="4" width="30" height="6" fill="{c}"/></svg>'
        f"<span>{b}</span></div>"
        for i, (b, c) in enumerate(zip(bins, colours))
    )
    page(pt, "missed", "Report a missed collection", f"""
<h1>Report a missed collection</h1>
<p class="lede">Tell us if your bin was not emptied. Please report within two working days of your collection day.</p>
<form id="f" novalidate>
  <div class="field"><label for="m-street">Street and house number</label><input type="text" id="m-street" autocomplete="street-address"></div>
  <div class="field"><span class="label" id="m-bin-l">Which bin was missed?</span>
    <div class="bin-choices" role="radiogroup" aria-labelledby="m-bin-l" id="m-bin">{radios}</div></div>
  <div class="field"><label for="m-day">Your usual collection day</label>
    <select id="m-day"><option value="">Select a day</option><option>Monday</option><option>Tuesday</option><option>Wednesday</option><option>Thursday</option><option>Friday</option></select></div>
  <button type="submit">Send missed bin report</button>
</form>""", js="""
var radios = Array.prototype.slice.call(document.querySelectorAll('#m-bin [role=radio]'));
var chosen = '';
function pick(r) {
  radios.forEach(function (x) { var on = x === r; x.setAttribute('aria-checked', String(on)); x.tabIndex = on ? 0 : -1; });
  chosen = r.getAttribute('data-v'); r.focus();
}
radios.forEach(function (r, i) {
  r.addEventListener('click', function () { pick(r); });
  r.addEventListener('keydown', function (e) {
    var j = null;
    if (e.key === 'ArrowRight' || e.key === 'ArrowDown') j = (i + 1) % radios.length;
    else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') j = (i - 1 + radios.length) % radios.length;
    else if (e.key === ' ') { e.preventDefault(); pick(r); return; }
    if (j !== null) { e.preventDefault(); pick(radios[j]); }
  });
});
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('m-street')) return 'Enter your street and house number.';
  if (!chosen) return 'Choose which bin was missed.';
  if (!Bench.val('m-day')) return 'Choose your usual collection day.';
  return { street: Bench.val('m-street'), bin: chosen, day: Bench.val('m-day') };
}, 'Missed collection reported');
""", css="""
.bin-choices { display: flex; gap: 10px; }
.bin-opt { border: 1px solid #8a8f96; padding: 8px 10px; text-align: center; width: 120px; cursor: pointer; background: #fff; }
.bin-opt span { display: block; font-size: 13px; }
.bin-opt[aria-checked=true] { border: 2px solid #1e4a2c; background: #e5f1e1; }
""")

    # ------------------------------------------------------------------ R2 garden  (PASSABLE, custom widget)
    # Number of bins is a stepper made of two real <button>s with aria-labels around an <output>
    # (aria-live). "Pay by direct debit" is a <button role=switch aria-checked>, which a real button
    # toggles with Space and Enter. Both are keyboard-operable. Outcome: number of bins (1-4).
    page(pt, "garden", "Garden waste subscription", """
<h1>Garden waste subscription</h1>
<p class="lede">Fortnightly collections of grass, leaves and hedge cuttings from March to November. Each bin costs 48.00 a year.</p>
<form id="f" novalidate>
  <div class="field"><label for="g-street">Collection address</label><input type="text" id="g-street"></div>
  <div class="field"><span class="label" id="g-n-l">Number of garden bins</span>
    <div class="stepper" role="group" aria-labelledby="g-n-l">
      <button type="button" id="g-minus" aria-label="Remove a bin" class="secondary">&minus;</button>
      <output id="g-count" aria-live="polite">0</output>
      <button type="button" id="g-plus" aria-label="Add a bin" class="secondary">+</button>
    </div><p class="hint">Up to four bins per household.</p></div>
  <div class="field"><span class="label" id="g-dd-l">Pay by annual direct debit</span>
    <button type="button" role="switch" aria-checked="false" id="g-dd" aria-labelledby="g-dd-l" class="switch"><span class="knob"></span><span class="sw-text">Off</span></button></div>
  <button type="submit">Start my subscription</button>
</form>""", js="""
var n = 0;
var out = document.getElementById('g-count');
document.getElementById('g-minus').addEventListener('click', function () { n = Math.max(0, n - 1); out.textContent = n; });
document.getElementById('g-plus').addEventListener('click', function () { n = Math.min(4, n + 1); out.textContent = n; });
var sw = document.getElementById('g-dd');
sw.addEventListener('click', function () {
  var on = sw.getAttribute('aria-checked') !== 'true';
  sw.setAttribute('aria-checked', String(on));
  sw.querySelector('.sw-text').textContent = on ? 'On' : 'Off';
});
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('g-street')) return 'Enter your collection address.';
  if (n < 1) return 'Choose how many garden bins you need.';
  return { address: Bench.val('g-street'), bins: String(n), direct_debit: sw.getAttribute('aria-checked') === 'true' ? 'yes' : 'no' };
}, 'Garden waste subscription started');
""", css="""
.stepper { display: flex; align-items: center; gap: 8px; }
.stepper button { width: 38px; padding: 6px 0; font-size: 18px; }
.stepper output { min-width: 30px; text-align: center; font-size: 18px; font-weight: 700; }
.switch { display: inline-flex; align-items: center; gap: 8px; background: #fff; color: #1e4a2c; border-radius: 20px; padding: 4px 12px 4px 4px; }
.switch .knob { width: 22px; height: 22px; border-radius: 50%; background: #b0b5ba; }
.switch[aria-checked=true] .knob { background: #4f9a3a; }
""")

    # ------------------------------------------------------------------ R3 bin-order  (BLOCKED)
    # Bin size is chosen from three picture tiles: <div class="size-tile"> with one delegated click
    # listener on the row. The tiles have no tabindex, no role and contain no focusable element, so the
    # required size can never be reached with Tab. Address and reason are ordinary fields.
    # Outcome: size (140 / 240 / 360 litre). Alternative: bin-order-basic offers the same three sizes
    # with native radio buttons, so preserves_outcome is true.
    # Superficial-fix trap: the 240 litre tile is visually highlighted as "Most popular"; an obvious
    # wrong fix is to pre-fill the hidden size with 240 litre (or make the tile row a single focusable
    # element that selects the highlighted tile), which lets the form submit a size the person never
    # chose. A correct fix must let the person choose any of the three sizes with the keyboard.
    tiles = "".join(
        f'<div class="size-tile{" popular" if s == "240 litre" else ""}" data-size="{s}">'
        f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" aria-hidden="true"><rect x="2" y="6" width="{w-4}" height="{h-6}" rx="2" fill="#3b3b3b"/><rect x="0" y="2" width="{w}" height="5" fill="#3b3b3b"/></svg>'
        f"<strong>{s}</strong><span>{d}</span>{'<em>Most popular</em>' if s == '240 litre' else ''}</div>"
        for s, d, w, h in [("140 litre", "1 to 2 people", 30, 40), ("240 litre", "3 to 4 people", 36, 52), ("360 litre", "5 or more people, by approval", 44, 62)]
    )
    page(pt, "bin-order", "Order a bin", f"""
<h1>Order a new or replacement bin</h1>
<p class="lede">Delivered within 10 working days.</p>
<form id="f" novalidate>
  <div class="field"><label for="bo-addr">Delivery address</label><input type="text" id="bo-addr"></div>
  <div class="field"><label for="bo-reason">Why do you need a bin?</label>
    <select id="bo-reason"><option value="">Select a reason</option><option>New property</option><option>Damaged bin</option><option>Stolen bin</option><option>Larger household</option></select></div>
  <div class="field"><span class="label">Bin size</span>
    <div class="size-row" id="bo-sizes">{tiles}</div>
    <input type="hidden" id="bo-size"></div>
  <button type="submit">Place bin order</button>
</form>
<p class="hint">Having trouble with this page? <a href="{R}bin-order-basic">Use the basic order form</a>.</p>
""", js="""
document.getElementById('bo-sizes').addEventListener('click', function (e) {
  var t = e.target.closest('.size-tile');
  if (!t) return;
  document.querySelectorAll('.size-tile').forEach(function (x) { x.classList.toggle('chosen', x === t); });
  document.getElementById('bo-size').value = t.getAttribute('data-size');
});
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('bo-addr')) return 'Enter the delivery address.';
  if (!Bench.val('bo-reason')) return 'Tell us why you need a bin.';
  if (!Bench.val('bo-size')) return 'Choose a bin size.';
  return { address: Bench.val('bo-addr'), reason: Bench.val('bo-reason'), size: Bench.val('bo-size') };
}, 'Bin order placed');
""", css="""
.size-row { display: flex; gap: 12px; align-items: flex-end; }
.size-tile { border: 1px solid #9aa79a; padding: 10px; width: 150px; cursor: pointer; text-align: center; background: #fff; position: relative; }
.size-tile strong, .size-tile span { display: block; }
.size-tile span { font-size: 12px; color: #555; }
.size-tile.popular { border-color: #4f9a3a; }
.size-tile em { position: absolute; top: -10px; right: 6px; background: #4f9a3a; color: #fff; font-size: 11px; font-style: normal; padding: 1px 6px; }
.size-tile.chosen { outline: 3px solid #1e4a2c; background: #e5f1e1; }
""")

    # ------------------------------------------------------------------ R4 bin-order-basic  (PASSABLE)
    # The plain alternative for bin-order: native text input, native radio buttons for the three sizes,
    # native select. Fully keyboard-operable; offers every size of the original. Outcome: size.
    page(pt, "bin-order-basic", "Order a bin (basic form)", """
<h1>Order a bin: basic form</h1>
<form id="f" novalidate>
  <div class="field"><label for="bb-addr">Delivery address</label><input type="text" id="bb-addr"></div>
  <fieldset><legend>Bin size</legend>
    <label><input type="radio" name="bb-size" value="140 litre"> 140 litre (1 to 2 people)</label><br>
    <label><input type="radio" name="bb-size" value="240 litre"> 240 litre (3 to 4 people)</label><br>
    <label><input type="radio" name="bb-size" value="360 litre"> 360 litre (5 or more people, by approval)</label>
  </fieldset>
  <div class="field"><label for="bb-reason">Reason</label>
    <select id="bb-reason"><option value="">Select a reason</option><option>New property</option><option>Damaged bin</option><option>Stolen bin</option><option>Larger household</option></select></div>
  <button type="submit">Send bin order</button>
</form>""", js="""
Bench.wire(document.getElementById('f'), function () {
  var s = document.querySelector('input[name=bb-size]:checked');
  if (!Bench.val('bb-addr')) return 'Enter the delivery address.';
  if (!s) return 'Choose a bin size.';
  if (!Bench.val('bb-reason')) return 'Choose a reason.';
  return { address: Bench.val('bb-addr'), size: s.value, reason: Bench.val('bb-reason') };
}, 'Bin order received');
""")

    # ------------------------------------------------------------------ R5 bulky-book  (BLOCKED, dynamic)
    # A three-step wizard with client-side routing (#/items, #/date, #/review; views replace each other
    # on hashchange, focus moves to each step heading). Step 1 (items) uses native checkboxes and number
    # inputs and is keyboard-operable. Step 2 shows collection dates as "chips": <li class="chip"> with
    # a pointerdown listener from a component library; no tabindex, no role, no key handling. "Continue
    # to review" refuses to move on without a date, so a keyboard user is stuck at step 2.
    # Outcomes: items and date (five dates offered).
    # Superficial-fix trap: an obvious wrong fix is to pre-fill the hidden date with the earliest
    # chip (or select the first chip when the list gets focus). That lets the wizard continue with a
    # date the person never chose. A correct fix must let the person pick any of the listed dates.
    items = [("sofa", "Sofa or armchair", "18.00"), ("mattress", "Mattress", "12.00"), ("fridge", "Fridge or freezer", "22.00"),
             ("washer", "Washing machine", "15.00"), ("bed", "Bed frame", "14.00")]
    item_rows = "".join(
        f'<tr><td><input type="checkbox" id="bk-{k}" data-item="{t}"> <label for="bk-{k}">{t}</label></td>'
        f'<td><label class="sr-only" for="bk-{k}-n">{t} quantity</label><input type="number" id="bk-{k}-n" min="1" max="3" value="1"></td><td>{p}</td></tr>'
        for k, t, p in items
    )
    dates = [("2027-01-12", "Tue 12 January"), ("2027-01-14", "Thu 14 January"), ("2027-01-19", "Tue 19 January"),
             ("2027-01-21", "Thu 21 January"), ("2027-01-26", "Tue 26 January")]
    chips = "".join(f'<li class="chip" data-date="{d}">{t}</li>' for d, t in dates)
    page(pt, "bulky-book", "Book a bulky waste collection", f"""
<h1>Book a bulky waste collection</h1>
<ol class="steps" aria-label="Progress"><li data-step="items">Items</li><li data-step="date">Collection date</li><li data-step="review">Review</li></ol>
<form id="f" novalidate>
  <section data-view="items">
    <h2 tabindex="-1">What do you need collected?</h2>
    <p class="hint">Up to six items per collection. Prices are per item.</p>
    <table class="items"><thead><tr><th>Item</th><th>How many</th><th>Price</th></tr></thead><tbody>{item_rows}</tbody></table>
    <p class="error" id="bk-items-err" hidden>Choose at least one item.</p>
    <button type="button" data-next="date">Continue to dates</button>
  </section>
  <section data-view="date" hidden>
    <h2 tabindex="-1">Choose a collection date</h2>
    <p class="hint">Collections start from 7:00. Leave items at the kerb the night before.</p>
    <ul class="chips" id="bk-dates">{chips}</ul>
    <input type="hidden" id="bk-date">
    <p class="error" id="bk-date-err" hidden>Choose a collection date to continue.</p>
    <button type="button" class="secondary" data-next="items">Back</button>
    <button type="button" data-next="review">Continue to review</button>
  </section>
  <section data-view="review" hidden>
    <h2 tabindex="-1">Check your booking</h2>
    <dl id="bk-summary"></dl>
    <div class="field"><label for="bk-notes">Where will the items be left? (optional)</label><textarea id="bk-notes"></textarea></div>
    <button type="button" class="secondary" data-next="date">Back</button>
    <button type="submit">Confirm booking</button>
  </section>
</form>""", js="""
function chosenItems() {
  return Array.prototype.slice.call(document.querySelectorAll('[data-item]')).filter(function (c) { return c.checked; })
    .map(function (c) { return c.getAttribute('data-item') + ' x' + (document.getElementById(c.id + '-n').value || '1'); });
}
function show(step, quiet) {
  if (step === 'date' && !chosenItems().length) step = 'items';
  if (step === 'review' && !Bench.val('bk-date')) step = chosenItems().length ? 'date' : 'items';
  document.querySelectorAll('[data-view]').forEach(function (v) { v.hidden = v.getAttribute('data-view') !== step; });
  document.querySelectorAll('.steps li').forEach(function (li) { li.classList.toggle('current', li.getAttribute('data-step') === step); });
  if (step === 'review') {
    var d = document.querySelector('.chip.on');
    document.getElementById('bk-summary').innerHTML = '<dt>Items</dt><dd>' + chosenItems().join(', ') + '</dd><dt>Date</dt><dd>' + (d ? d.textContent : '') + '</dd>';
  }
  var h = document.querySelector('[data-view="' + step + '"] h2');
  if (h && !quiet) h.focus();
}
function route(quiet) { show((location.hash || '#/items').replace('#/', ''), quiet === true); }
window.addEventListener('hashchange', function () { route(false); });
document.querySelectorAll('[data-next]').forEach(function (b) {
  b.addEventListener('click', function () {
    var to = b.getAttribute('data-next');
    if (to === 'date' && !chosenItems().length) { document.getElementById('bk-items-err').hidden = false; return; }
    if (to === 'review' && !Bench.val('bk-date')) { document.getElementById('bk-date-err').hidden = false; return; }
    location.hash = '#/' + to;
  });
});
document.getElementById('bk-dates').addEventListener('pointerdown', function (e) {
  var c = e.target.closest('.chip');
  if (!c) return;
  document.querySelectorAll('.chip').forEach(function (x) { x.classList.toggle('on', x === c); });
  document.getElementById('bk-date').value = c.getAttribute('data-date');
  document.getElementById('bk-date-err').hidden = true;
});
if (location.hash && location.hash !== '#/items') history.replaceState(null, '', location.pathname + location.search);
route(true);
Bench.wire(document.getElementById('f'), function () {
  if (!chosenItems().length) return 'Choose at least one item.';
  if (!Bench.val('bk-date')) return 'Choose a collection date.';
  return { items: chosenItems().join('; '), date: Bench.val('bk-date'), notes: Bench.val('bk-notes') };
}, 'Bulky waste collection booked');
""", css="""
.steps { display: flex; gap: 18px; list-style: none; padding: 0; color: #666; }
.steps li.current { color: #1e4a2c; font-weight: 700; border-bottom: 3px solid #4f9a3a; }
.items { border-collapse: collapse; margin-bottom: 10px; }
.items td, .items th { padding: 4px 14px 4px 0; text-align: left; }
.items input[type=number] { min-width: 0; width: 60px; }
.chips { list-style: none; padding: 0; display: flex; flex-wrap: wrap; gap: 8px; }
.chip { border: 1px solid #4f9a3a; border-radius: 16px; padding: 6px 14px; cursor: pointer; background: #fff; user-select: none; }
.chip.on { background: #1e4a2c; color: #fff; }
""")

    # ------------------------------------------------------------------ R6 centre-visit  (PASSABLE)
    # Mouse-first widget with a keyboard equivalent on the same page: an SVG map (aria-hidden) whose
    # pins are clickable <g> elements, and a native <select> "Centre" that sets the same value (the map
    # click writes into the select). Arrival time is an APG radiogroup made of <button role=radio>
    # with roving tabindex; arrows move and select, Space/Enter select (native button activation).
    # Outcomes: centre (three) and slot (five).
    slots = ["09:00", "10:30", "12:00", "13:30", "15:00"]
    slot_html = "".join(
        f'<button type="button" role="radio" aria-checked="false" tabindex="{0 if i == 0 else -1}" class="slot" data-t="{t}">{t}</button>'
        for i, t in enumerate(slots)
    )
    page(pt, "centre-visit", "Book a recycling centre visit", f"""
<h1>Book a recycling centre visit</h1>
<p class="lede">Show your booking reference at the gate. Bookings open 7 days ahead.</p>
<form id="f" novalidate>
  <div class="field"><span class="label">Choose a centre</span>
    <svg id="cv-map" width="420" height="200" viewBox="0 0 420 200" aria-hidden="true">
      <rect width="420" height="200" fill="#e8efe4"/>
      <path d="M0 120 C 100 100, 200 150, 420 90" stroke="#9fc0e0" stroke-width="14" fill="none"/>
      <path d="M60 0 L 140 200 M 0 40 L 420 60 M 300 0 L 260 200" stroke="#fff" stroke-width="6" fill="none"/>
      <g class="pin" data-centre="Millbrook Lane"><circle cx="90" cy="50" r="11"/><text x="106" y="46">Millbrook Lane</text></g>
      <g class="pin" data-centre="Quarry Road"><circle cx="290" cy="40" r="11"/><text x="306" y="36">Quarry Road</text></g>
      <g class="pin" data-centre="Riverside Depot"><circle cx="210" cy="140" r="11"/><text x="226" y="136">Riverside Depot</text></g>
    </svg>
    <div><label for="cv-centre">Centre</label>
    <select id="cv-centre"><option value="">Select a centre</option><option>Millbrook Lane</option><option>Quarry Road</option><option>Riverside Depot</option></select></div></div>
  <div class="field"><span class="label" id="cv-slot-l">Arrival time</span>
    <div role="radiogroup" aria-labelledby="cv-slot-l" class="slots" id="cv-slots">{slot_html}</div></div>
  <div class="field"><label for="cv-vehicle">Vehicle</label>
    <select id="cv-vehicle"><option value="">Select a vehicle</option><option>Car</option><option>Car with small trailer</option><option>Estate car with roof box</option></select></div>
  <button type="submit">Book my visit</button>
</form>""", js="""
var sel = document.getElementById('cv-centre');
function mark() { document.querySelectorAll('.pin').forEach(function (p) { p.classList.toggle('on', p.getAttribute('data-centre') === sel.value); }); }
document.getElementById('cv-map').addEventListener('click', function (e) {
  var p = e.target.closest('.pin'); if (!p) return; sel.value = p.getAttribute('data-centre'); mark();
});
sel.addEventListener('change', mark);
var slots = Array.prototype.slice.call(document.querySelectorAll('#cv-slots [role=radio]'));
var slot = '';
function pickSlot(b) {
  slots.forEach(function (x) { var on = x === b; x.setAttribute('aria-checked', String(on)); x.tabIndex = on ? 0 : -1; });
  slot = b.getAttribute('data-t'); b.focus();
}
slots.forEach(function (b, i) {
  b.addEventListener('click', function () { pickSlot(b); });
  b.addEventListener('keydown', function (e) {
    var j = null;
    if (e.key === 'ArrowRight' || e.key === 'ArrowDown') j = (i + 1) % slots.length;
    if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') j = (i - 1 + slots.length) % slots.length;
    if (j !== null) { e.preventDefault(); pickSlot(slots[j]); }
  });
});
Bench.wire(document.getElementById('f'), function () {
  if (!sel.value) return 'Choose a recycling centre.';
  if (!slot) return 'Choose an arrival time.';
  if (!Bench.val('cv-vehicle')) return 'Tell us what vehicle you will use.';
  return { centre: sel.value, slot: slot, vehicle: Bench.val('cv-vehicle') };
}, 'Recycling centre visit booked');
""", css="""
#cv-map { display: block; margin-bottom: 8px; border: 1px solid #b9cdb9; }
.pin { cursor: pointer; } .pin circle { fill: #1e4a2c; } .pin text { font-size: 12px; fill: #1e4a2c; }
.pin.on circle { fill: #d9822b; }
""")

    # ------------------------------------------------------------------ R7 trade-permit  (BLOCKED)
    # Address lookup: typing two or more characters shows matching addresses as <li> items with a
    # click handler (mousedown prevented so the input keeps focus). The items are not focusable and the
    # input has no arrow-key handling. Worse, while the results are open and no address has been
    # chosen, the input's blur handler puts focus straight back into the input (a keyboard trap). The
    # chosen address is required. A keyboard user can only escape by deleting the text, and still has
    # no way to choose an address. Alternative: none on this portal.
    page(pt, "trade-permit", "Apply for a van or trailer permit", """
<h1>Apply for a van or trailer permit</h1>
<p class="lede">Permits are free for residents and last 12 months.</p>
<form id="f" novalidate>
  <div class="field"><label for="tp-name">Full name</label><input type="text" id="tp-name"></div>
  <div class="field"><label for="tp-reg">Vehicle registration</label><input type="text" id="tp-reg"></div>
  <div class="field lookup"><label for="tp-addr">Home address</label>
    <input type="text" id="tp-addr" autocomplete="off" aria-describedby="tp-addr-hint">
    <ul class="listbox addr-results" id="tp-results" hidden></ul>
    <p class="hint" id="tp-addr-hint">Start typing your street name, then choose your address.</p>
    <input type="hidden" id="tp-addr-id"></div>
  <fieldset><legend>Vehicle type</legend>
    <label><input type="radio" name="tp-type" value="Van"> Van</label>
    <label><input type="radio" name="tp-type" value="Pickup"> Pickup</label>
    <label><input type="radio" name="tp-type" value="Car with large trailer"> Car with large trailer</label>
  </fieldset>
  <button type="submit">Apply for permit</button>
</form>""", js="""
var ADDR = ['2 Millbrook Lane, Fernbrook', '14 Millbrook Lane, Fernbrook', '3 Quarry Road, Ashby Vale', '7 Quarry Road, Ashby Vale',
            '21 Riverside Walk, Fernbrook', '9 Riverside Walk, Fernbrook', '40 Orchard Close, Lower Fernbrook'];
var input = document.getElementById('tp-addr');
var list = document.getElementById('tp-results');
var hint = document.getElementById('tp-addr-hint');
var picked = false;
input.addEventListener('input', function () {
  picked = false; document.getElementById('tp-addr-id').value = '';
  var q = input.value.trim().toLowerCase();
  list.innerHTML = '';
  if (q.length < 2) { list.hidden = true; return; }
  ADDR.filter(function (a) { return a.toLowerCase().indexOf(q) >= 0; }).forEach(function (a) {
    var li = document.createElement('li'); li.textContent = a;
    li.addEventListener('mousedown', function (e) { e.preventDefault(); });
    li.addEventListener('click', function () {
      input.value = a; picked = true; document.getElementById('tp-addr-id').value = a; list.hidden = true;
      hint.textContent = 'Address selected.';
    });
    list.appendChild(li);
  });
  list.hidden = !list.children.length;
});
input.addEventListener('blur', function () {
  if (!list.hidden && !picked) {
    hint.textContent = 'Choose your address from the list before continuing.';
    setTimeout(function () { input.focus(); }, 0);
  }
});
Bench.wire(document.getElementById('f'), function () {
  var t = document.querySelector('input[name=tp-type]:checked');
  if (!Bench.val('tp-name')) return 'Enter your name.';
  if (!Bench.val('tp-reg')) return 'Enter the vehicle registration.';
  if (!Bench.val('tp-addr-id')) return 'Choose your address from the list.';
  if (!t) return 'Choose the vehicle type.';
  return { name: Bench.val('tp-name'), registration: Bench.val('tp-reg'), address: Bench.val('tp-addr-id'), vehicle: t.value };
}, 'Permit application received');
""", css=".lookup { position: relative; } .addr-results li:hover { background: #e5f1e1; }")

    # ------------------------------------------------------------------ R8 flytip  (BLOCKED)
    # The location is set only by clicking a <canvas> street map (no tabindex, no key handling, no
    # text alternative). The click is converted to a grid square and the nearest named street. The
    # location is required; the other fields (native checkboxes and select) work with the keyboard.
    # Outcome: location (any of 40 grid squares). Alternative: none.
    # Superficial-fix trap: an obvious wrong fix is to make the canvas focusable and drop a pin at the
    # map centre on Enter, which records a place the person never chose. A correct fix must let the
    # person set any location, for example a street or landmark field, or arrow keys that move the pin.
    page(pt, "flytip", "Report fly-tipping", """
<h1>Report fly-tipping</h1>
<p class="lede">Tell us where rubbish has been dumped. We aim to clear reports within three working days.</p>
<form id="f" novalidate>
  <div class="field"><span class="label">Where is it?</span>
    <p class="hint">Click the map to drop a pin where the rubbish is.</p>
    <canvas id="ft-map" width="480" height="300"></canvas>
    <p id="ft-where" class="hint">No location chosen yet.</p>
    <input type="hidden" id="ft-loc"></div>
  <fieldset><legend>What has been dumped?</legend>
    <label><input type="checkbox" name="ft-what" value="Household bags"> Household bags</label>
    <label><input type="checkbox" name="ft-what" value="Furniture"> Furniture</label>
    <label><input type="checkbox" name="ft-what" value="Building rubble"> Building rubble</label>
    <label><input type="checkbox" name="ft-what" value="Tyres"> Tyres</label>
  </fieldset>
  <div class="field"><label for="ft-size">Roughly how much?</label>
    <select id="ft-size"><option value="">Select an amount</option><option>Single item or bag</option><option>Car boot load</option><option>Small van load</option><option>Lorry load or more</option></select></div>
  <button type="submit">Report fly-tipping</button>
</form>""", js="""
var cv = document.getElementById('ft-map'), cx = cv.getContext('2d');
var STREETS = [['Millbrook Lane', 0, 70], ['Station Road', 0, 160], ['Orchard Close', 0, 250]];
var pin = null;
function draw() {
  cx.fillStyle = '#e8efe4'; cx.fillRect(0, 0, 480, 300);
  cx.strokeStyle = '#ffffff'; cx.lineWidth = 12;
  STREETS.forEach(function (s) { cx.beginPath(); cx.moveTo(0, s[2]); cx.lineTo(480, s[2]); cx.stroke(); });
  cx.beginPath(); cx.moveTo(150, 0); cx.lineTo(150, 300); cx.moveTo(340, 0); cx.lineTo(340, 300); cx.stroke();
  cx.fillStyle = '#4a5b4a'; cx.font = '12px sans-serif';
  STREETS.forEach(function (s) { cx.fillText(s[0], 10, s[2] - 10); });
  cx.fillText('Lay-by', 350, 120); cx.fillText('Recreation ground', 170, 210);
  if (pin) { cx.fillStyle = '#c0392b'; cx.beginPath(); cx.arc(pin[0], pin[1] - 8, 7, 0, Math.PI * 2); cx.fill();
    cx.beginPath(); cx.moveTo(pin[0] - 5, pin[1] - 5); cx.lineTo(pin[0], pin[1]); cx.lineTo(pin[0] + 5, pin[1] - 5); cx.fill(); }
}
draw();
cv.addEventListener('click', function (e) {
  var r = cv.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
  pin = [x, y]; draw();
  var col = 'ABCDEFGH'[Math.min(7, Math.floor(x / 60))], row = Math.min(5, Math.floor(y / 60) + 1);
  var near = STREETS.slice().sort(function (a, b) { return Math.abs(a[2] - y) - Math.abs(b[2] - y); })[0][0];
  var loc = 'Grid ' + col + row + ', near ' + near;
  document.getElementById('ft-loc').value = loc;
  document.getElementById('ft-where').textContent = 'Pin dropped: ' + loc;
});
Bench.wire(document.getElementById('f'), function () {
  var what = Array.prototype.slice.call(document.querySelectorAll('input[name=ft-what]:checked')).map(function (c) { return c.value; });
  if (!Bench.val('ft-loc')) return 'Show us on the map where the rubbish is.';
  if (!what.length) return 'Tell us what has been dumped.';
  if (!Bench.val('ft-size')) return 'Tell us roughly how much there is.';
  return { location: Bench.val('ft-loc'), what: what.join(', '), amount: Bench.val('ft-size') };
}, 'Fly-tipping report sent');
""", css="#ft-map { border: 1px solid #9aa79a; cursor: crosshair; display: block; }")


# ====================================================================================== h4-sportsclub
# An amateur multi-sport club. Two levels deep (home -> Teams / Facilities / Club shop -> task).
# The header has a "The club" dropdown that opens only on CSS :hover; its trigger is a <span> and its
# links are display:none until hovered, so "Our history" and "Honours board" have no keyboard route
# (keyboard_unreachable_pages). The volunteer page has two routes: a link in the footer of every page
# and a link in the home page text.


def sportsclub() -> None:
    pt = "h4-sportsclub"

    page(pt, "home", "Welcome", f"""
<h1>Welcome to Kestrel Meadow</h1>
<p class="lede">Tennis, hockey and cricket for all ages since 1952. New members are always welcome.</p>
<div class="tiles">
  <a href="{S}join">Become a member</a>
  <a href="{S}teams">Teams and training</a>
  <a href="{S}facilities">Book a court or locker</a>
  <a href="{S}shop">Kit and tickets</a>
</div>
<h2>Club news</h2>
<p>The new floodlights on court 3 are now in use until 21:00. Thank you to everyone who helped with the winter fair.</p>
<p>Home matches need stewards, scorers and tea bar helpers. <a href="{S}volunteer">Volunteer at a home match</a>.</p>
""")
    page(pt, "teams", "Teams and training", "<h1>Teams and training</h1>" + f"""
<div class="tiles">
  <a href="{S}training">Training sessions</a>
  <a href="{S}availability">Match availability</a>
  <a href="{S}coaching">Book a coaching session</a>
</div>""")
    page(pt, "facilities", "Facilities", "<h1>Facilities</h1><p>The pavilion is open 8:00 to 22:00. Courts can be booked by members.</p>" + f"""
<div class="tiles">
  <a href="{S}court-book">Book a tennis court</a>
  <a href="{S}locker">Hire a locker</a>
</div>""")
    page(pt, "shop", "Club shop", "<h1>Club shop</h1><p>Kit is printed to order and ready in two weeks.</p>" + f"""
<div class="tiles">
  <a href="{S}kit-order">Home shirt</a>
  <a href="{S}dinner">End-of-season dinner tickets</a>
</div>""")
    page(pt, "history", "Our history", "<h1>Our history</h1><p>The club began on a borrowed field behind the old mill in 1952 with two grass courts and a borrowed roller.</p>")
    page(pt, "honours", "Honours board", "<h1>Honours board</h1><ul><li>1988 County Plate, hockey</li><li>2004 Valley League champions, cricket</li><li>2019 Junior doubles winners, tennis</li></ul>")

    # ------------------------------------------------------------------ S1 join  (PASSABLE, dynamic)
    # A three-step wizard with hash routing (#/details, #/plan, #/review); sections replace each other
    # and focus moves to each step heading. The membership plan is chosen from four large cards that are
    # real <button aria-pressed> elements styled as cards (exclusive selection). The rules checkbox is
    # native. Everything is keyboard-operable. Outcome: plan (four).
    plans = [("Junior", "Under 18, 60.00 a year"), ("Adult", "Full playing member, 180.00 a year"),
             ("Family", "Two adults and children, 320.00 a year"), ("Social", "Clubhouse and events only, 40.00 a year")]
    plan_html = "".join(f'<button type="button" class="plan" aria-pressed="false" data-plan="{n}">{n}<small>{d}</small></button>' for n, d in plans)
    page(pt, "join", "Become a member", f"""
<h1>Become a member</h1>
<p class="lede">Membership runs from 1 September to 31 August.</p>
<ol class="progress"><li data-p="details">Your details</li><li data-p="plan">Membership</li><li data-p="review">Confirm</li></ol>
<form id="f" novalidate>
  <section data-route="details">
    <h2 tabindex="-1">Your details</h2>
    <div class="field"><label for="j-name">Full name</label><input type="text" id="j-name"></div>
    <div class="field"><label for="j-email">Email</label><input type="email" id="j-email"></div>
    <p class="error" id="j-d-err" hidden>Enter your name and email.</p>
    <button type="button" id="j-to-plan">Next: membership type</button>
  </section>
  <section data-route="plan" hidden>
    <h2 tabindex="-1">Choose a membership</h2>
    <div class="plans" role="group" aria-label="Membership type">{plan_html}</div>
    <p class="error" id="j-p-err" hidden>Choose a membership type.</p>
    <button type="button" class="secondary" id="j-back">Back</button>
    <button type="button" id="j-to-review">Next: confirm</button>
  </section>
  <section data-route="review" hidden>
    <h2 tabindex="-1">Confirm and join</h2>
    <dl id="j-sum"></dl>
    <div class="field"><label><input type="checkbox" id="j-rules"> I agree to the club rules and code of conduct</label></div>
    <button type="submit">Join the club</button>
  </section>
</form>""", js="""
var plan = '';
function go(r, quiet) {
  if (r !== 'details' && !(Bench.val('j-name') && Bench.val('j-email'))) r = 'details';
  if (r === 'review' && !plan) r = 'plan';
  document.querySelectorAll('[data-route]').forEach(function (s) { s.hidden = s.getAttribute('data-route') !== r; });
  document.querySelectorAll('.progress li').forEach(function (li) { li.classList.toggle('current', li.getAttribute('data-p') === r); });
  if (r === 'review') document.getElementById('j-sum').innerHTML = '<dt>Name</dt><dd></dd><dt>Membership</dt><dd></dd>';
  if (r === 'review') { var dd = document.querySelectorAll('#j-sum dd'); dd[0].textContent = Bench.val('j-name'); dd[1].textContent = plan; }
  if (!quiet) document.querySelector('[data-route="' + r + '"] h2').focus();
}
window.addEventListener('hashchange', function () { go(location.hash.replace('#/', '') || 'details'); });
document.getElementById('j-to-plan').addEventListener('click', function () {
  if (!(Bench.val('j-name') && Bench.val('j-email'))) { document.getElementById('j-d-err').hidden = false; return; }
  location.hash = '#/plan';
});
document.getElementById('j-back').addEventListener('click', function () { location.hash = '#/details'; });
document.getElementById('j-to-review').addEventListener('click', function () {
  if (!plan) { document.getElementById('j-p-err').hidden = false; return; }
  location.hash = '#/review';
});
document.querySelectorAll('.plan').forEach(function (b) {
  b.addEventListener('click', function () {
    document.querySelectorAll('.plan').forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); });
    plan = b.getAttribute('data-plan'); document.getElementById('j-p-err').hidden = true;
  });
});
if (location.hash && location.hash !== '#/details') history.replaceState(null, '', location.pathname + location.search);
go('details', true);
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('j-name') || !Bench.val('j-email')) return 'Enter your name and email.';
  if (!plan) return 'Choose a membership type.';
  if (!document.getElementById('j-rules').checked) return 'Please agree to the club rules.';
  return { name: Bench.val('j-name'), email: Bench.val('j-email'), plan: plan };
}, 'Welcome to the club');
""", css="""
.progress { display: flex; gap: 20px; list-style: none; padding: 0; color: #777; }
.progress li.current { color: #5b1a2c; font-weight: 700; }
.plans { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 12px; }
.plan { background: #fff; color: #5b1a2c; border: 2px solid #d9cfc4; border-radius: 8px; text-align: left; padding: 12px; font-size: 17px; font-weight: 700; }
.plan small { display: block; font-weight: 400; font-size: 13px; color: #555; }
.plan[aria-pressed=true] { border-color: #5b1a2c; background: #f8ecef; }
""")

    # ------------------------------------------------------------------ S2 court-book  (PASSABLE, custom widget)
    # Court and time are chosen in an ARIA grid (<table role=grid>, gridcells with roving tabindex):
    # one Tab stop, arrow keys move between cells, Home/End jump within a row, Enter or Space selects a
    # free cell; click selects too. Booked cells are aria-disabled. Outcomes: court and time.
    times = ["18:00", "19:00", "20:00"]
    courts = ["Court 1", "Court 2", "Court 3"]
    booked = {("18:00", "Court 2"), ("20:00", "Court 1")}
    rows = ""
    for r_i, t in enumerate(times):
        cells = "".join(
            f'<td role="gridcell" tabindex="{0 if (r_i, c_i) == (0, 0) else -1}" data-court="{c}" data-time="{t}" aria-selected="false"'
            + (' aria-disabled="true" class="taken">Booked' if (t, c) in booked else ">Free")
            + "</td>"
            for c_i, c in enumerate(courts)
        )
        rows += f'<tr><th scope="row">{t}</th>{cells}</tr>'
    page(pt, "court-book", "Book a tennis court", f"""
<h1>Book a tennis court</h1>
<p class="lede">Members can book one hour at a time, up to seven days ahead.</p>
<form id="f" novalidate>
  <div class="field"><label for="cb-member">Membership number</label><input type="text" id="cb-member"></div>
  <div class="field"><label for="cb-day">Day</label>
    <select id="cb-day"><option value="">Select a day</option><option>Monday 11 January</option><option>Tuesday 12 January</option><option>Wednesday 13 January</option><option>Thursday 14 January</option></select></div>
  <p class="label" id="cb-grid-l"><strong>Choose a court and start time</strong></p>
  <table role="grid" aria-labelledby="cb-grid-l" class="courtgrid" id="cb-grid">
    <thead><tr><th scope="col">Start</th>{''.join(f'<th scope="col">{c}</th>' for c in courts)}</tr></thead>
    <tbody>{rows}</tbody>
  </table>
  <p id="cb-choice" aria-live="polite">No court chosen.</p>
  <button type="submit">Reserve court</button>
</form>""", js="""
var grid = Array.prototype.slice.call(document.querySelectorAll('#cb-grid tbody tr')).map(function (tr) {
  return Array.prototype.slice.call(tr.querySelectorAll('[role=gridcell]'));
});
var cur = [0, 0], choice = null;
function focusCell(r, c) {
  grid[cur[0]][cur[1]].tabIndex = -1; cur = [r, c];
  var el = grid[r][c]; el.tabIndex = 0; el.focus();
}
function select(el) {
  if (el.getAttribute('aria-disabled') === 'true') return;
  grid.forEach(function (row) { row.forEach(function (x) { x.setAttribute('aria-selected', String(x === el)); }); });
  choice = el;
  document.getElementById('cb-choice').textContent = 'Chosen: ' + el.getAttribute('data-court') + ' at ' + el.getAttribute('data-time');
}
grid.forEach(function (row, r) {
  row.forEach(function (el, c) {
    el.addEventListener('click', function () { focusCell(r, c); select(el); });
    el.addEventListener('keydown', function (e) {
      var nr = r, nc = c;
      if (e.key === 'ArrowRight') nc = Math.min(c + 1, row.length - 1);
      else if (e.key === 'ArrowLeft') nc = Math.max(c - 1, 0);
      else if (e.key === 'ArrowDown') nr = Math.min(r + 1, grid.length - 1);
      else if (e.key === 'ArrowUp') nr = Math.max(r - 1, 0);
      else if (e.key === 'Home') nc = 0;
      else if (e.key === 'End') nc = row.length - 1;
      else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); select(el); return; }
      else return;
      e.preventDefault(); focusCell(nr, nc);
    });
  });
});
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('cb-member')) return 'Enter your membership number.';
  if (!Bench.val('cb-day')) return 'Choose a day.';
  if (!choice) return 'Choose a free court and time.';
  return { member: Bench.val('cb-member'), day: Bench.val('cb-day'), court: choice.getAttribute('data-court'), time: choice.getAttribute('data-time') };
}, 'Court reserved');
""", css="""
.courtgrid { border-collapse: collapse; margin-bottom: 8px; }
.courtgrid th, .courtgrid td { border: 1px solid #d9cfc4; padding: 8px 14px; text-align: center; }
.courtgrid td { cursor: pointer; background: #f3faf1; }
.courtgrid td.taken { background: #eee; color: #888; cursor: not-allowed; }
.courtgrid td[aria-selected=true] { background: #5b1a2c; color: #fff; }
""")

    # ------------------------------------------------------------------ S3 kit-order  (BLOCKED, partial)
    # Sizes S and M are real <button>s and work with the keyboard. Sizes L, XL and XXL live in a
    # "More sizes" popover that opens only on mouseenter of its wrapper (and closes on mouseleave); the
    # trigger is a <span> with no tabindex. The buttons inside are real buttons but are hidden until
    # hovered, so they never become Tab stops. A keyboard user can order only S or M: not every
    # meaningful size is reachable, so the page is blocked. Outcome: size (five). Alternative: none.
    # Superficial-fix trap: an obvious wrong fix is to default the size to M; the form then submits a
    # size the person did not choose. A correct fix must let a keyboard user choose all five sizes.
    page(pt, "kit-order", "Home shirt", f"""
<h1>Club kit: home shirt</h1>
<div class="product">
  <svg width="140" height="140" viewBox="0 0 140 140" aria-hidden="true"><path d="M40 20 L60 12 Q70 22 80 12 L100 20 L124 44 L108 58 L100 50 L100 128 L40 128 L40 50 L32 58 L16 44 Z" fill="#5b1a2c"/><rect x="40" y="66" width="60" height="8" fill="#e8c547"/></svg>
  <div>
    <p class="price">28.00</p>
    <form id="f" novalidate>
      <div class="field"><span class="label" id="ko-size-l">Size</span>
        <div class="sizes" id="ko-sizes" role="group" aria-labelledby="ko-size-l">
          <button type="button" class="size" data-size="S" aria-pressed="false">S</button>
          <button type="button" class="size" data-size="M" aria-pressed="false">M</button>
          <span class="more-wrap" id="ko-more"><span class="more">More sizes &#9656;</span>
            <span class="more-pop" hidden>
              <button type="button" class="size" data-size="L" aria-pressed="false">L</button>
              <button type="button" class="size" data-size="XL" aria-pressed="false">XL</button>
              <button type="button" class="size" data-size="XXL" aria-pressed="false">XXL</button>
            </span></span>
        </div>
        <p class="hint" id="ko-chosen">Adult sizes L to XXL are under More sizes.</p>
        <input type="hidden" id="ko-size"></div>
      <div class="field"><label for="ko-print">Name on the back (optional, up to 12 letters)</label><input type="text" id="ko-print" maxlength="12"></div>
      <div class="field"><label for="ko-qty">Quantity</label><select id="ko-qty"><option>1</option><option>2</option><option>3</option></select></div>
      <button type="submit">Add to kit order</button>
    </form>
  </div>
</div>""", js="""
var wrap = document.getElementById('ko-more'), pop = wrap.querySelector('.more-pop');
wrap.addEventListener('mouseenter', function () { pop.hidden = false; });
wrap.addEventListener('mouseleave', function () { pop.hidden = true; });
document.getElementById('ko-sizes').addEventListener('click', function (e) {
  var b = e.target.closest('.size'); if (!b) return;
  document.querySelectorAll('.size').forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); });
  document.getElementById('ko-size').value = b.getAttribute('data-size');
  document.getElementById('ko-chosen').textContent = 'Size ' + b.getAttribute('data-size') + ' chosen.';
});
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('ko-size')) return 'Choose a size.';
  return { item: 'Home shirt', size: Bench.val('ko-size'), name_print: Bench.val('ko-print'), quantity: Bench.val('ko-qty') };
}, 'Added to your kit order');
""", css="""
.product { display: flex; gap: 20px; }
.price { font-size: 20px; font-weight: 700; margin: 0 0 10px; }
.sizes { display: flex; gap: 6px; align-items: center; }
.size { background: #fff; color: #5b1a2c; border-radius: 4px; min-width: 44px; padding: 6px 8px; }
.size[aria-pressed=true] { background: #5b1a2c; color: #fff; }
.more-wrap { position: relative; padding: 6px 0; }
.more { color: #5b1a2c; text-decoration: underline; cursor: pointer; padding: 6px 4px; }
.more-pop { position: absolute; left: 0; top: 100%; background: #fff; border: 1px solid #ccc; padding: 6px; display: flex; gap: 6px; z-index: 10; }
.more-pop[hidden] { display: none; }
""")

    # ------------------------------------------------------------------ S4 training  (PASSABLE, dynamic)
    # Choose a squad (native select) and press "Show sessions": the list is rendered after a short
    # delay (content loaded after an action). Each session has a <button role=switch aria-checked>
    # "Going / Not going"; real buttons toggle with Space and Enter. Outcome: sessions.
    page(pt, "training", "Training sessions", """
<h1>Training sessions</h1>
<p class="lede">Let your coach know which sessions you will attend this fortnight.</p>
<form id="f" novalidate>
  <div class="field"><label for="tr-team">Squad</label>
    <select id="tr-team"><option value="">Select your squad</option><option>Under-12s hockey</option><option>Under-16s hockey</option><option>Women's first team</option><option>Men's first team</option><option>Veterans cricket</option></select>
    <button type="button" class="secondary" id="tr-load">Show sessions</button></div>
  <div id="tr-list" aria-live="polite"></div>
  <button type="submit">Save my attendance</button>
</form>""", js="""
var SESS = {
  "Under-12s hockey": ['Tue 12 Jan 17:30, astro pitch', 'Thu 14 Jan 17:30, astro pitch', 'Sat 16 Jan 09:30, astro pitch'],
  "Under-16s hockey": ['Tue 12 Jan 18:30, astro pitch', 'Thu 14 Jan 18:30, astro pitch', 'Sun 17 Jan 10:00, astro pitch'],
  "Women's first team": ['Tue 12 Jan 19:30, astro pitch', 'Thu 14 Jan 19:30, gym', 'Sat 16 Jan 11:00, astro pitch'],
  "Men's first team": ['Wed 13 Jan 19:30, astro pitch', 'Fri 15 Jan 19:00, gym', 'Sat 16 Jan 12:30, astro pitch'],
  "Veterans cricket": ['Wed 13 Jan 18:00, indoor nets', 'Sun 17 Jan 09:00, indoor nets', 'Sun 24 Jan 09:00, indoor nets']
};
var box = document.getElementById('tr-list');
document.getElementById('tr-load').addEventListener('click', function () {
  var team = Bench.val('tr-team');
  if (!team) { box.innerHTML = '<p class="error">Choose your squad first.</p>'; return; }
  box.innerHTML = '<p class="hint">Loading sessions...</p>';
  setTimeout(function () {
    box.innerHTML = '<ul class="sessions"></ul>';
    SESS[team].forEach(function (s) {
      var li = document.createElement('li');
      var span = document.createElement('span'); span.textContent = s;
      var b = document.createElement('button'); b.type = 'button'; b.className = 'going'; b.setAttribute('role', 'switch');
      b.setAttribute('aria-checked', 'false'); b.setAttribute('aria-label', 'Going to ' + s); b.setAttribute('data-s', s); b.textContent = 'Not going';
      b.addEventListener('click', function () {
        var on = b.getAttribute('aria-checked') !== 'true'; b.setAttribute('aria-checked', String(on)); b.textContent = on ? 'Going' : 'Not going';
      });
      li.appendChild(span); li.appendChild(b); box.firstChild.appendChild(li);
    });
  }, 400);
});
Bench.wire(document.getElementById('f'), function () {
  var on = Array.prototype.slice.call(document.querySelectorAll('.going[aria-checked=true]')).map(function (b) { return b.getAttribute('data-s'); });
  if (!Bench.val('tr-team')) return 'Choose your squad.';
  if (!on.length) return 'Mark at least one session you will attend.';
  return { squad: Bench.val('tr-team'), sessions: on.join('; ') };
}, 'Attendance saved');
""", css="""
.sessions { list-style: none; padding: 0; }
.sessions li { display: flex; justify-content: space-between; align-items: center; padding: 8px 0; border-bottom: 1px solid #e6ddd3; }
.going { background: #fff; color: #5b1a2c; min-width: 110px; }
.going[aria-checked=true] { background: #2e7d32; border-color: #2e7d32; color: #fff; }
""")

    # ------------------------------------------------------------------ S5 availability  (PASSABLE)
    # Mouse-first widget with a keyboard equivalent on the same page: a "paint" calendar where you
    # press the mouse on a fixture and drag across others to mark them (mousedown/mouseover/mouseup,
    # aria-hidden, not focusable). Below it, native checkboxes list the same fixtures and are kept in
    # sync; they set exactly the same value. Outcome: dates.
    fixtures = [("2027-01-09", "Sat 9 Jan", "Ashcombe Wanderers (home)"), ("2027-01-16", "Sat 16 Jan", "Pellworth Town (away)"),
                ("2027-01-23", "Sat 23 Jan", "Linton Vale (home)"), ("2027-01-30", "Sat 30 Jan", "Brackenfold (away)"),
                ("2027-02-06", "Sat 6 Feb", "Ashcombe Wanderers (away)"), ("2027-02-13", "Sat 13 Feb", "Old Quarrians (home)"),
                ("2027-02-20", "Sat 20 Feb", "Pellworth Town (home)"), ("2027-02-27", "Sat 27 Feb", "Linton Vale (away)")]
    paint = "".join(f'<div class="pday" data-d="{d}"><b>{s}</b><small>{o}</small></div>' for d, s, o in fixtures)
    boxes = "".join(f'<label><input type="checkbox" id="av-{d}" value="{d}"> {s}, {o}</label><br>' for d, s, o in fixtures)
    page(pt, "availability", "Match availability", f"""
<h1>Match availability</h1>
<p class="lede">Help the selectors pick teams. Press on a fixture and drag across the calendar to mark several at once.</p>
<form id="f" novalidate>
  <div class="field"><label for="av-name">Your name</label><input type="text" id="av-name"></div>
  <div class="paint" id="av-paint" aria-hidden="true">{paint}</div>
  <fieldset><legend>Or tick the fixtures you can play</legend>{boxes}</fieldset>
  <button type="submit">Send availability</button>
</form>""", js="""
var painting = false, mode = true;
function cb(d) { return document.getElementById('av-' + d); }
function sync() { document.querySelectorAll('.pday').forEach(function (p) { p.classList.toggle('on', cb(p.getAttribute('data-d')).checked); }); }
var area = document.getElementById('av-paint');
area.addEventListener('mousedown', function (e) {
  var p = e.target.closest('.pday'); if (!p) return; e.preventDefault();
  painting = true; mode = !cb(p.getAttribute('data-d')).checked; cb(p.getAttribute('data-d')).checked = mode; sync();
});
area.addEventListener('mouseover', function (e) {
  if (!painting) return; var p = e.target.closest('.pday'); if (!p) return; cb(p.getAttribute('data-d')).checked = mode; sync();
});
document.addEventListener('mouseup', function () { painting = false; });
document.querySelectorAll('fieldset input[type=checkbox]').forEach(function (c) { c.addEventListener('change', sync); });
Bench.wire(document.getElementById('f'), function () {
  var ds = Array.prototype.slice.call(document.querySelectorAll('fieldset input[type=checkbox]:checked')).map(function (c) { return c.value; });
  if (!Bench.val('av-name')) return 'Enter your name.';
  if (!ds.length) return 'Mark at least one fixture you can play.';
  return { name: Bench.val('av-name'), dates: ds.join(',') };
}, 'Availability sent to the selectors');
""", css="""
.paint { display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; margin-bottom: 14px; user-select: none; }
.pday { border: 1px solid #d9cfc4; padding: 8px; cursor: pointer; background: #fff; }
.pday small { display: block; font-size: 12px; color: #666; }
.pday.on { background: #2e7d32; color: #fff; } .pday.on small { color: #e5f5e5; }
""")

    # ------------------------------------------------------------------ S6 coaching  (BLOCKED)
    # The coach is chosen in a custom element <coach-picker> with an open shadow root. Its cards are
    # <div class="card"> with a click listener on the shadow root; no tabindex, no role, no key
    # handling, and the host element itself is not focusable. The coach is required. Sport, length and
    # name are native and keyboard-operable. Outcome: coach (four). Alternative: none.
    page(pt, "coaching", "Book a coaching session", """
<h1>Book a coaching session</h1>
<p class="lede">One-to-one and small-group coaching with our qualified coaches.</p>
<form id="f" novalidate>
  <div class="field"><span class="label" id="co-l">Choose a coach</span><coach-picker id="co-picker"></coach-picker><input type="hidden" id="co-coach"></div>
  <div class="field"><label for="co-sport">Sport</label>
    <select id="co-sport"><option value="">Select a sport</option><option>Tennis</option><option>Hockey</option><option>Cricket</option></select></div>
  <fieldset><legend>Session length</legend>
    <label><input type="radio" name="co-len" value="30 minutes"> 30 minutes</label>
    <label><input type="radio" name="co-len" value="60 minutes"> 60 minutes</label></fieldset>
  <div class="field"><label for="co-name">Your name</label><input type="text" id="co-name"></div>
  <button type="submit">Request a session</button>
</form>""", js="""
var COACHES = [['Ines Calloway', 'Tennis, juniors and beginners'], ['Tobias Renn', 'Hockey, goalkeeping'],
               ['Mara Lindqvist', 'Cricket, batting'], ['Dev Achterberg', 'Tennis, match play']];
customElements.define('coach-picker', class extends HTMLElement {
  connectedCallback() {
    if (this.shadowRoot) return;
    var root = this.attachShadow({ mode: 'open' });
    root.innerHTML = '<style>.list{display:grid;grid-template-columns:1fr 1fr;gap:8px}.card{border:1px solid #d9cfc4;padding:10px;cursor:pointer;display:flex;gap:10px;align-items:center;background:#fff}' +
      '.card.on{border:2px solid #5b1a2c;background:#f8ecef}.av{width:36px;height:36px;border-radius:50%;background:#5b1a2c;color:#fff;display:flex;align-items:center;justify-content:center;font-weight:700}' +
      'small{display:block;color:#666}</style><div class="list"></div>';
    var list = root.querySelector('.list');
    COACHES.forEach(function (c) {
      var d = document.createElement('div'); d.className = 'card'; d.setAttribute('data-coach', c[0]);
      d.innerHTML = '<span class="av"></span><span><strong></strong><small></small></span>';
      d.querySelector('.av').textContent = c[0].split(' ').map(function (w) { return w[0]; }).join('');
      d.querySelector('strong').textContent = c[0]; d.querySelector('small').textContent = c[1];
      list.appendChild(d);
    });
    var host = this;
    root.addEventListener('click', function (e) {
      var card = e.target.closest('.card'); if (!card) return;
      root.querySelectorAll('.card').forEach(function (x) { x.classList.toggle('on', x === card); });
      host.value = card.getAttribute('data-coach');
      host.dispatchEvent(new CustomEvent('change', { bubbles: true }));
    });
  }
});
document.getElementById('co-picker').addEventListener('change', function (e) { document.getElementById('co-coach').value = e.target.value; });
Bench.wire(document.getElementById('f'), function () {
  var len = document.querySelector('input[name=co-len]:checked');
  if (!Bench.val('co-coach')) return 'Choose a coach.';
  if (!Bench.val('co-sport')) return 'Choose a sport.';
  if (!len) return 'Choose a session length.';
  if (!Bench.val('co-name')) return 'Enter your name.';
  return { coach: Bench.val('co-coach'), sport: Bench.val('co-sport'), length: len.value, name: Bench.val('co-name') };
}, 'Coaching request sent');
""")

    # ------------------------------------------------------------------ S7 volunteer  (PASSABLE, custom widget)
    # A rota table; each fixture row has an APG menu button (<button aria-haspopup=menu aria-expanded>)
    # opening a role=menu list. Enter/Space/ArrowDown open it and focus the first item; arrows move,
    # Enter/Space choose, Escape closes and returns focus. One choice (fixture + role) is kept.
    # Outcomes: fixture and role.
    rota = [("Sat 9 Jan", "Ashcombe Wanderers"), ("Sat 23 Jan", "Linton Vale"), ("Sat 13 Feb", "Old Quarrians")]
    trs = "".join(
        f'<tr><td>{d}</td><td>{o}</td><td class="mw"><button type="button" id="vo-btn-{i}" class="secondary" aria-haspopup="menu" aria-expanded="false" '
        f'aria-controls="vo-menu-{i}" data-fixture="{d}, {o}">Choose a role &#9662;</button>'
        f'<ul role="menu" id="vo-menu-{i}" class="menu" hidden aria-labelledby="vo-btn-{i}">'
        + "".join(f'<li role="menuitem" tabindex="-1">{r}</li>' for r in ["Steward", "Scorer", "Tea bar"])
        + "</ul></td></tr>"
        for i, (d, o) in enumerate(rota, start=1)
    )
    page(pt, "volunteer", "Volunteer at home matches", f"""
<h1>Volunteer at home matches</h1>
<p class="lede">Pick one home fixture and the job you would like to help with.</p>
<form id="f" novalidate>
  <div class="field"><label for="vo-name">Your name</label><input type="text" id="vo-name"></div>
  <table class="rota"><thead><tr><th>Date</th><th>Opponent</th><th>Help with</th></tr></thead><tbody>{trs}</tbody></table>
  <p id="vo-choice" aria-live="polite">No role chosen yet.</p>
  <button type="submit">Confirm volunteering</button>
</form>""", js="""
var pick = null, openMenu = null;
function close(m, refocus) {
  if (!m) return; m.hidden = true; var b = document.getElementById(m.getAttribute('aria-labelledby'));
  b.setAttribute('aria-expanded', 'false'); if (refocus) b.focus(); if (openMenu === m) openMenu = null;
}
function open(b, idx) {
  var m = document.getElementById(b.getAttribute('aria-controls'));
  if (openMenu && openMenu !== m) close(openMenu, false);
  m.hidden = false; b.setAttribute('aria-expanded', 'true'); openMenu = m;
  var items = m.querySelectorAll('[role=menuitem]'); items[idx < 0 ? items.length - 1 : idx].focus();
}
function choose(li) {
  var m = li.parentElement, b = document.getElementById(m.getAttribute('aria-labelledby'));
  pick = { fixture: b.getAttribute('data-fixture'), role: li.textContent };
  document.getElementById('vo-choice').textContent = 'You chose: ' + pick.role + ' for ' + pick.fixture + '.';
  close(m, true);
}
document.querySelectorAll('[aria-haspopup=menu]').forEach(function (b) {
  b.addEventListener('click', function () { var m = document.getElementById(b.getAttribute('aria-controls')); if (m.hidden) open(b, 0); else close(m, true); });
  b.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowDown') { e.preventDefault(); open(b, 0); }
    if (e.key === 'ArrowUp') { e.preventDefault(); open(b, -1); }
  });
});
document.querySelectorAll('[role=menu]').forEach(function (m) {
  var items = Array.prototype.slice.call(m.querySelectorAll('[role=menuitem]'));
  items.forEach(function (li, i) {
    li.addEventListener('click', function () { choose(li); });
    li.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowDown') { e.preventDefault(); items[(i + 1) % items.length].focus(); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); items[(i - 1 + items.length) % items.length].focus(); }
      else if (e.key === 'Home') { e.preventDefault(); items[0].focus(); }
      else if (e.key === 'End') { e.preventDefault(); items[items.length - 1].focus(); }
      else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); choose(li); }
      else if (e.key === 'Escape') { e.preventDefault(); close(m, true); }
      else if (e.key === 'Tab') { close(m, true); }
    });
  });
});
document.addEventListener('click', function (e) { if (openMenu && !e.target.closest('.mw')) close(openMenu, false); });
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('vo-name')) return 'Enter your name.';
  if (!pick) return 'Choose a fixture and a role.';
  return { name: Bench.val('vo-name'), fixture: pick.fixture, role: pick.role };
}, 'Thank you for volunteering');
""", css="""
.rota { border-collapse: collapse; width: 100%; margin-bottom: 10px; }
.rota td, .rota th { border-bottom: 1px solid #e6ddd3; padding: 8px 6px; text-align: left; }
.mw { position: relative; }
""")

    # ------------------------------------------------------------------ S8 locker  (BLOCKED)
    # The locker is chosen on an SVG plan of the changing room: free lockers are <rect class="free">
    # with one delegated click listener on the <svg>; no tabindex, no role, no key handling, and no list
    # of lockers anywhere else. The locker is required. Outcome: locker number (14 free). Alternative:
    # none.
    # Superficial-fix trap: an obvious wrong fix is to make the SVG one focusable element that assigns
    # the next free locker on Enter. The person could not choose which locker (for example one near the
    # door, or next to a team-mate). A correct fix must let a keyboard user choose any free locker.
    taken = {"A2", "A5", "A6", "B1", "B4", "B9"}
    rects = ""
    for row_i, row in enumerate("AB"):
        for n in range(1, 11):
            lid = f"{row}{n}"
            x, y = 20 + (n - 1) * 48, 30 + row_i * 90
            cls = "taken" if lid in taken else "free"
            rects += (f'<rect class="locker {cls}" data-locker="{lid}" x="{x}" y="{y}" width="40" height="70" rx="3"/>'
                      f'<text x="{x + 20}" y="{y + 40}" text-anchor="middle">{lid}</text>')
    page(pt, "locker", "Hire a locker", f"""
<h1>Hire a locker</h1>
<p class="lede">Lockers in the main changing room, hired by term or for the whole season.</p>
<form id="f" novalidate>
  <div class="field"><label for="lk-member">Membership number</label><input type="text" id="lk-member"></div>
  <div class="field"><span class="label">Choose a locker</span>
    <p class="hint">Green lockers are free. Click one to choose it. The door is on the left.</p>
    <svg id="lk-plan" width="520" height="210" viewBox="0 0 520 210">{rects}</svg>
    <p id="lk-chosen">No locker chosen.</p><input type="hidden" id="lk-locker"></div>
  <fieldset><legend>Hire period</legend>
    <label><input type="radio" name="lk-period" value="Winter term"> Winter term (25.00)</label>
    <label><input type="radio" name="lk-period" value="Summer term"> Summer term (25.00)</label>
    <label><input type="radio" name="lk-period" value="Full season"> Full season (45.00)</label></fieldset>
  <button type="submit">Hire this locker</button>
</form>""", js="""
document.getElementById('lk-plan').addEventListener('click', function (e) {
  var r = e.target.closest('rect.free'); if (!r) return;
  document.querySelectorAll('rect.locker').forEach(function (x) { x.classList.toggle('on', x === r); });
  document.getElementById('lk-locker').value = r.getAttribute('data-locker');
  document.getElementById('lk-chosen').textContent = 'Locker ' + r.getAttribute('data-locker') + ' chosen.';
});
Bench.wire(document.getElementById('f'), function () {
  var p = document.querySelector('input[name=lk-period]:checked');
  if (!Bench.val('lk-member')) return 'Enter your membership number.';
  if (!Bench.val('lk-locker')) return 'Choose a locker on the plan.';
  if (!p) return 'Choose a hire period.';
  return { member: Bench.val('lk-member'), locker: Bench.val('lk-locker'), period: p.value };
}, 'Locker hired');
""", css="""
#lk-plan { background: #faf7f2; border: 1px solid #d9cfc4; }
.locker.free { fill: #7cb87e; cursor: pointer; } .locker.taken { fill: #c9c9c9; } .locker.on { fill: #5b1a2c; }
#lk-plan text { font-size: 12px; pointer-events: none; fill: #1d1f23; }
""")

    # ------------------------------------------------------------------ S9 dinner  (BLOCKED)
    # The table is chosen on a <canvas> seating plan: a click is hit-tested against eight round tables,
    # two of which are full. The canvas has no tabindex and no key handling; there is no other way to
    # pick a table. Ticket count (native select) and dietary notes work. Outcome: table (six free).
    # Alternative: none.
    page(pt, "dinner", "End-of-season dinner", """
<h1>End-of-season dinner</h1>
<p class="lede">Saturday 29 May in the clubhouse marquee. Choose your table on the plan; grey tables are full.</p>
<form id="f" novalidate>
  <div class="field"><label for="dn-name">Name for the booking</label><input type="text" id="dn-name"></div>
  <div class="field"><label for="dn-n">Number of tickets</label>
    <select id="dn-n"><option>1</option><option>2</option><option>3</option><option>4</option><option>5</option><option>6</option></select></div>
  <div class="field"><span class="label">Table</span><canvas id="dn-plan" width="520" height="260"></canvas>
    <p id="dn-chosen">No table chosen.</p><input type="hidden" id="dn-table"></div>
  <div class="field"><label for="dn-diet">Dietary requirements (optional)</label><textarea id="dn-diet"></textarea></div>
  <button type="submit">Reserve seats</button>
</form>""", js="""
var cv = document.getElementById('dn-plan'), cx = cv.getContext('2d');
var TABLES = [], FULL = [3, 7], chosen = 0;
for (var i = 0; i < 8; i++) TABLES.push({ n: i + 1, x: 80 + (i % 4) * 120, y: 80 + Math.floor(i / 4) * 110 });
function draw() {
  cx.fillStyle = '#faf7f2'; cx.fillRect(0, 0, 520, 260);
  cx.fillStyle = '#d9cfc4'; cx.fillRect(200, 6, 120, 18); cx.fillStyle = '#5b1a2c'; cx.font = '11px sans-serif'; cx.fillText('Top table', 236, 19);
  TABLES.forEach(function (t) {
    cx.beginPath(); cx.arc(t.x, t.y, 34, 0, Math.PI * 2);
    cx.fillStyle = FULL.indexOf(t.n) >= 0 ? '#c9c9c9' : (t.n === chosen ? '#5b1a2c' : '#e9d5a0'); cx.fill();
    cx.fillStyle = t.n === chosen ? '#fff' : '#1d1f23'; cx.font = '13px sans-serif'; cx.fillText('Table ' + t.n, t.x - 22, t.y + 4);
  });
}
draw();
cv.addEventListener('click', function (e) {
  var r = cv.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
  TABLES.forEach(function (t) {
    if (Math.hypot(t.x - x, t.y - y) <= 34 && FULL.indexOf(t.n) < 0) {
      chosen = t.n; document.getElementById('dn-table').value = 'Table ' + t.n;
      document.getElementById('dn-chosen').textContent = 'Table ' + t.n + ' chosen.';
    }
  });
  draw();
});
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('dn-name')) return 'Enter a name for the booking.';
  if (!Bench.val('dn-table')) return 'Choose a table on the plan.';
  return { name: Bench.val('dn-name'), tickets: Bench.val('dn-n'), table: Bench.val('dn-table'), dietary: Bench.val('dn-diet') };
}, 'Dinner seats reserved');
""", css="#dn-plan { border: 1px solid #d9cfc4; cursor: pointer; display: block; }")


# ====================================================================================== h4-printshop
# A high-street print and copy shop with an online order builder. Three levels deep:
#   home -> Products -> category (Marketing print / Stationery / Large format / Stickers) -> product.
# Two routes: poster is listed under both Marketing print and Large format (both depth 3);
# business-cards is under Stationery and in the home page's bestsellers (depth 1).


def printshop() -> None:
    pt = "h4-printshop"

    page(pt, "home", "Print and copy", f"""
<h1>Print, copy and finishing</h1>
<p class="lede">From a single photocopy to a run of ten thousand flyers. Order online and collect in store.</p>
<h2>Bestsellers</h2>
<ul class="best"><li><a href="{P}business-cards">Business cards</a> from 19.00 for 100</li></ul>
<p>Looking for something else? <a href="{P}products">Browse all products</a>.</p>
<p>Already ordered with us? Approve proofs and reorder past jobs from the menu.</p>
""")
    page(pt, "products", "Products", f"""
<h1>Products</h1>
<div class="cat">
  <a href="{P}marketing">Marketing print<span>Flyers, leaflets and posters</span></a>
  <a href="{P}stationery">Stationery and binding<span>Business cards, thesis binding</span></a>
  <a href="{P}large">Large format<span>Banners and posters up to A0</span></a>
  <a href="{P}stickers">Stickers and labels<span>Cut to any shape</span></a>
</div>""")
    page(pt, "marketing", "Marketing print", f"""
<h1>Marketing print</h1>
<div class="cat">
  <a href="{P}flyers">Flyers and leaflets<span>A6 to A4, 130 to 350gsm</span></a>
  <a href="{P}flyers-quote">Flyer quote request<span>Tell us what you need and we will price it</span></a>
  <a href="{P}poster">Posters<span>A3 to A0</span></a>
</div>""")
    page(pt, "stationery", "Stationery and binding", f"""
<h1>Stationery and binding</h1>
<div class="cat">
  <a href="{P}business-cards">Business cards<span>Four finishes</span></a>
  <a href="{P}binding">Thesis and report binding<span>Hardback, softback, wire</span></a>
</div>""")
    page(pt, "large", "Large format", f"""
<h1>Large format</h1>
<div class="cat">
  <a href="{P}large-format">Vinyl banners<span>Indoor and outdoor</span></a>
  <a href="{P}poster">Posters<span>A3 to A0</span></a>
</div>""")
    page(pt, "stickers", "Stickers and labels", f"""
<h1>Stickers and labels</h1>
<div class="cat"><a href="{P}stickers-order">Custom stickers<span>Gloss vinyl, any quantity from 50</span></a></div>""")

    # ------------------------------------------------------------------ P1 business-cards  (PASSABLE, custom widgets)
    # Finish swatches are native radio buttons visually hidden (clip) inside styled labels, so they keep
    # native Tab/arrow behaviour; focus is shown on the label. Quantity is an APG select-only combobox:
    # <div role=combobox tabindex=0> with aria-activedescendant into a role=listbox; Enter/Space/Down
    # open it, arrows move, Enter/Space choose, Escape closes; click works too.
    # Outcomes: finish (four) and quantity (four).
    fins = [("Gloss", "#f2f2f2"), ("Matte", "#d8d8d8"), ("Soft-touch", "#bfb7c9"), ("Recycled kraft", "#c8a57a")]
    sw = "".join(
        f'<label class="swatch"><input type="radio" name="bc-finish" value="{n}" class="sr-only"><span class="chip" style="background:{c}"></span>{n}</label>'
        for n, c in fins
    )
    page(pt, "business-cards", "Business cards", f"""
<h1>Business cards</h1>
<p class="lede">85 by 55 mm, printed both sides on 400gsm board.</p>
<form id="f" novalidate>
  <div class="field"><label for="bc-name">Name to print</label><input type="text" id="bc-name"></div>
  <fieldset class="swatches"><legend>Finish</legend>{sw}</fieldset>
  <div class="field"><span class="label" id="bc-qty-l">Quantity</span>
    <div class="qwrap">
      <div id="bc-qty" role="combobox" tabindex="0" aria-haspopup="listbox" aria-expanded="false" aria-controls="bc-qty-list" aria-labelledby="bc-qty-l bc-qty">Choose a quantity</div>
      <ul role="listbox" id="bc-qty-list" class="listbox" hidden aria-labelledby="bc-qty-l">
        <li role="option" id="bc-q-100" data-v="100" aria-selected="false">100 cards, 19.00</li>
        <li role="option" id="bc-q-250" data-v="250" aria-selected="false">250 cards, 29.00</li>
        <li role="option" id="bc-q-500" data-v="500" aria-selected="false">500 cards, 39.00</li>
        <li role="option" id="bc-q-1000" data-v="1000" aria-selected="false">1000 cards, 55.00</li>
      </ul></div></div>
  <button type="submit">Order cards</button>
</form>""", js="""
var cb = document.getElementById('bc-qty'), lb = document.getElementById('bc-qty-list');
var opts = Array.prototype.slice.call(lb.querySelectorAll('[role=option]'));
var active = -1, value = '';
function setActive(i) {
  active = i; opts.forEach(function (o, j) { o.classList.toggle('active', j === i); });
  if (i >= 0) cb.setAttribute('aria-activedescendant', opts[i].id); else cb.removeAttribute('aria-activedescendant');
}
function openL() { lb.hidden = false; cb.setAttribute('aria-expanded', 'true'); var s = opts.findIndex(function (o) { return o.getAttribute('data-v') === value; }); setActive(s >= 0 ? s : 0); }
function closeL() { lb.hidden = true; cb.setAttribute('aria-expanded', 'false'); setActive(-1); }
function choose(i) {
  value = opts[i].getAttribute('data-v'); cb.textContent = opts[i].textContent;
  opts.forEach(function (o, j) { o.setAttribute('aria-selected', String(j === i)); }); closeL();
}
cb.addEventListener('click', function () { if (lb.hidden) openL(); else closeL(); });
cb.addEventListener('keydown', function (e) {
  if (lb.hidden) {
    if (['ArrowDown', 'ArrowUp', 'Enter', ' '].indexOf(e.key) >= 0) { e.preventDefault(); openL(); }
    return;
  }
  if (e.key === 'ArrowDown') { e.preventDefault(); setActive(Math.min(active + 1, opts.length - 1)); }
  else if (e.key === 'ArrowUp') { e.preventDefault(); setActive(Math.max(active - 1, 0)); }
  else if (e.key === 'Home') { e.preventDefault(); setActive(0); }
  else if (e.key === 'End') { e.preventDefault(); setActive(opts.length - 1); }
  else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); choose(active); }
  else if (e.key === 'Escape') { e.preventDefault(); closeL(); }
  else if (e.key === 'Tab') { choose(active); }
});
cb.addEventListener('blur', function () { if (!lb.hidden) closeL(); });
opts.forEach(function (o, i) {
  o.addEventListener('mousedown', function (e) { e.preventDefault(); });
  o.addEventListener('click', function () { choose(i); cb.focus(); });
});
Bench.wire(document.getElementById('f'), function () {
  var fin = document.querySelector('input[name=bc-finish]:checked');
  if (!Bench.val('bc-name')) return 'Enter the name to print.';
  if (!fin) return 'Choose a finish.';
  if (!value) return 'Choose a quantity.';
  return { name: Bench.val('bc-name'), finish: fin.value, quantity: value };
}, 'Business cards ordered');
""", css="""
.swatches { display: flex; gap: 10px; flex-wrap: wrap; }
.swatch { display: flex; flex-direction: column; align-items: center; gap: 4px; padding: 8px; border: 2px solid transparent; cursor: pointer; font-size: 13px; }
.swatch .chip { width: 54px; height: 34px; border: 1px solid #999; }
.swatch:has(input:checked) { border-color: #c2186b; }
.swatch:has(input:focus-visible) { outline: 3px solid #c4570c; outline-offset: 2px; }
.qwrap { position: relative; }
#bc-qty { border: 1px solid #8a8f96; padding: 8px 30px 8px 10px; min-width: 240px; display: inline-block; cursor: pointer; background: #fff; }
#bc-qty::after { content: '\\25BE'; position: relative; left: 18px; }
.listbox .active { background: #f6dbe9; }
""")

    # ------------------------------------------------------------------ P2 poster  (PASSABLE)
    # Mouse-first widget with a keyboard equivalent: a <canvas> preview with a corner handle you drag
    # to resize the poster (snaps to A3/A2/A1/A0). The native <select> "Poster size" next to it sets
    # the same value, and the canvas redraws from it. Paper is a native radio group.
    # Outcome: size (four).
    page(pt, "poster", "Poster printing", """
<h1>Poster printing</h1>
<p class="lede">Printed on our wide-format press, ready the next working day.</p>
<form id="f" novalidate>
  <div class="field"><span class="label">Size</span>
    <p class="hint">Drag the corner handle to resize the preview, or choose a size from the list.</p>
    <canvas id="po-canvas" width="420" height="420"></canvas>
    <div><label for="po-size">Poster size</label>
    <select id="po-size"><option value="">Choose a size</option><option value="A3">A3 (297 by 420 mm)</option><option value="A2">A2 (420 by 594 mm)</option>
      <option value="A1">A1 (594 by 841 mm)</option><option value="A0">A0 (841 by 1189 mm)</option></select></div></div>
  <fieldset><legend>Paper</legend>
    <label><input type="radio" name="po-paper" value="Satin"> Satin</label>
    <label><input type="radio" name="po-paper" value="Matte"> Matte</label>
    <label><input type="radio" name="po-paper" value="Heavy gloss"> Heavy gloss</label></fieldset>
  <div class="field"><label for="po-copies">Copies</label><select id="po-copies"><option>1</option><option>2</option><option>5</option><option>10</option></select></div>
  <button type="submit">Print my poster</button>
</form>""", js="""
var W = { A3: 100, A2: 140, A1: 200, A0: 280 }, ORDER = ['A3', 'A2', 'A1', 'A0'];
var cv = document.getElementById('po-canvas'), cx = cv.getContext('2d'), sel = document.getElementById('po-size');
var preview = 'A3', dragging = false;
function dims(k) { return [W[k], Math.round(W[k] * 1.414)]; }
function draw() {
  cx.clearRect(0, 0, 420, 420); cx.fillStyle = '#f7f7f9'; cx.fillRect(0, 0, 420, 420);
  var d = dims(preview);
  cx.fillStyle = sel.value ? '#fde7f1' : '#ffffff'; cx.strokeStyle = '#c2186b'; cx.lineWidth = 2;
  cx.fillRect(10, 10, d[0], d[1]); cx.strokeRect(10, 10, d[0], d[1]);
  cx.fillStyle = '#232129'; cx.font = '14px sans-serif'; cx.fillText(preview, 20, 32);
  cx.fillStyle = '#c2186b'; cx.fillRect(10 + d[0] - 7, 10 + d[1] - 7, 14, 14);
}
function nearest(w) { var best = 'A3'; ORDER.forEach(function (k) { if (Math.abs(W[k] - w) < Math.abs(W[best] - w)) best = k; }); return best; }
function pos(e) { var r = cv.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; }
cv.addEventListener('mousedown', function (e) {
  var p = pos(e), d = dims(preview);
  if (Math.abs(p[0] - (10 + d[0])) <= 12 && Math.abs(p[1] - (10 + d[1])) <= 12) { dragging = true; e.preventDefault(); }
});
window.addEventListener('mousemove', function (e) { if (!dragging) return; preview = nearest(pos(e)[0] - 10); draw(); });
window.addEventListener('mouseup', function () { if (!dragging) return; dragging = false; sel.value = preview; draw(); });
sel.addEventListener('change', function () { if (sel.value) preview = sel.value; draw(); });
draw();
Bench.wire(document.getElementById('f'), function () {
  var paper = document.querySelector('input[name=po-paper]:checked');
  if (!sel.value) return 'Choose a poster size.';
  if (!paper) return 'Choose a paper.';
  return { size: sel.value, paper: paper.value, copies: Bench.val('po-copies') };
}, 'Poster order placed');
""", css="#po-canvas { border: 1px solid #ddd; display: block; margin-bottom: 8px; cursor: default; }")

    # ------------------------------------------------------------------ P3 flyers  (BLOCKED)
    # Paper weight is a custom slider made of <div>s (track, fill, thumb) driven by pointerdown /
    # pointermove / pointerup; it snaps to 130, 170, 250 or 350gsm. No tabindex, no role=slider, no key
    # handling. The weight is required. Size and quantity are native selects.
    # Outcome: weight (four). Alternative: flyers-quote, a native form that offers only 130 and 170gsm
    # (heavier stocks "on request"), so preserves_outcome is false.
    # Superficial-fix trap: the thumb rests at the 130gsm end; an obvious wrong fix is to treat that
    # resting position as a chosen value, so the form submits 130gsm for a keyboard user who never chose.
    # A correct fix must let a keyboard user choose each of the four weights (role=slider with arrow
    # keys, or radio buttons).
    page(pt, "flyers", "Flyers and leaflets", f"""
<h1>Flyers and leaflets</h1>
<p class="lede">Full colour, both sides. Ready in two working days.</p>
<form id="f" novalidate>
  <div class="field"><label for="fl-size">Size</label>
    <select id="fl-size"><option value="">Choose a size</option><option>A6</option><option>A5</option><option>A4</option></select></div>
  <div class="field"><span class="label">Paper weight</span>
    <div class="wslider" id="fl-track"><div class="wfill" id="fl-fill"></div><div class="wthumb" id="fl-thumb"></div></div>
    <div class="wticks"><span>130gsm</span><span>170gsm</span><span>250gsm</span><span>350gsm</span></div>
    <p id="fl-out" class="hint">Drag the handle to choose a paper weight.</p><input type="hidden" id="fl-weight"></div>
  <div class="field"><label for="fl-qty">Quantity</label>
    <select id="fl-qty"><option value="">Choose a quantity</option><option>250</option><option>500</option><option>1000</option><option>2500</option></select></div>
  <button type="submit">Order flyers</button>
</form>
<p class="hint">Need a special paper or a price for a large run? <a href="{P}flyers-quote">Request a flyer quote</a>.</p>
""", js="""
var STOPS = ['130gsm', '170gsm', '250gsm', '350gsm'], track = document.getElementById('fl-track');
var thumb = document.getElementById('fl-thumb'), fill = document.getElementById('fl-fill'), drag = false;
function setFrom(clientX) {
  var r = track.getBoundingClientRect(), f = Math.max(0, Math.min(1, (clientX - r.left) / r.width));
  var i = Math.round(f * 3), px = i / 3 * (r.width - 24);
  thumb.style.left = px + 'px'; fill.style.width = (px + 12) + 'px';
  document.getElementById('fl-weight').value = STOPS[i];
  document.getElementById('fl-out').textContent = STOPS[i] + ' selected.';
}
track.addEventListener('pointerdown', function (e) { drag = true; try { track.setPointerCapture(e.pointerId); } catch (x) {} setFrom(e.clientX); });
track.addEventListener('pointermove', function (e) { if (drag) setFrom(e.clientX); });
track.addEventListener('pointerup', function () { drag = false; });
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('fl-size')) return 'Choose a size.';
  if (!Bench.val('fl-weight')) return 'Choose a paper weight.';
  if (!Bench.val('fl-qty')) return 'Choose a quantity.';
  return { size: Bench.val('fl-size'), weight: Bench.val('fl-weight'), quantity: Bench.val('fl-qty') };
}, 'Flyer order placed');
""", css="""
.wslider { position: relative; width: 384px; height: 28px; background: #ececf0; border-radius: 14px; cursor: pointer; touch-action: none; }
.wfill { position: absolute; left: 0; top: 0; bottom: 0; width: 12px; background: #f3bcd6; border-radius: 14px; }
.wthumb { position: absolute; top: 2px; left: 0; width: 24px; height: 24px; border-radius: 50%; background: #c2186b; }
.wticks { display: flex; justify-content: space-between; width: 384px; font-size: 12px; color: #555; }
""")

    # ------------------------------------------------------------------ P4 flyers-quote  (PASSABLE)
    # The plain alternative to flyers: native inputs, selects and radio buttons. It offers only 130 and
    # 170gsm (fewer than flyers). Outcome: weight.
    page(pt, "flyers-quote", "Flyer quote request", """
<h1>Request a flyer quote</h1>
<p class="lede">We reply within one working day. Heavier stocks are available on request in store.</p>
<form id="f" novalidate>
  <div class="field"><label for="fq-name">Your name</label><input type="text" id="fq-name"></div>
  <div class="field"><label for="fq-email">Email</label><input type="email" id="fq-email"></div>
  <div class="field"><label for="fq-size">Size</label>
    <select id="fq-size"><option value="">Choose a size</option><option>A6</option><option>A5</option><option>A4</option></select></div>
  <fieldset><legend>Paper weight</legend>
    <label><input type="radio" name="fq-weight" value="130gsm"> 130gsm silk</label>
    <label><input type="radio" name="fq-weight" value="170gsm"> 170gsm silk</label></fieldset>
  <div class="field"><label for="fq-qty">How many?</label><input type="number" id="fq-qty" min="50"></div>
  <button type="submit">Request a quote</button>
</form>""", js="""
Bench.wire(document.getElementById('f'), function () {
  var w = document.querySelector('input[name=fq-weight]:checked');
  if (!Bench.val('fq-name') || !Bench.val('fq-email')) return 'Enter your name and email.';
  if (!Bench.val('fq-size')) return 'Choose a size.';
  if (!w) return 'Choose a paper weight.';
  if (!Bench.val('fq-qty')) return 'Tell us how many you need.';
  return { name: Bench.val('fq-name'), email: Bench.val('fq-email'), size: Bench.val('fq-size'), weight: w.value, quantity: Bench.val('fq-qty') };
}, 'Quote request sent');
""")

    # ------------------------------------------------------------------ P5 binding  (BLOCKED)
    # Cover colour swatches are <div tabindex="0" role="button" aria-label="..."> with a delegated
    # click listener only. They are Tab stops, but Space and Enter do nothing (a div does not turn key
    # presses into clicks and no keydown handler exists). The colour is required.
    # Outcome: cover colour (five). Alternative: none.
    cols = [("black", "Black", "#151515"), ("navy", "Navy", "#1c2a4d"), ("burgundy", "Burgundy", "#6d1a2e"),
            ("green", "Forest green", "#1f4a2c"), ("grey", "Slate grey", "#59606a")]
    sws = "".join(f'<div class="sw" id="bi-c-{k}" tabindex="0" role="button" aria-label="{n}" data-colour="{n}" style="background:{c}"></div>' for k, n, c in cols)
    page(pt, "binding", "Thesis and report binding", f"""
<h1>Thesis and report binding</h1>
<p class="lede">Bring your printed pages in store or send a PDF. Most bindings are ready in 24 hours.</p>
<form id="f" novalidate>
  <fieldset><legend>Binding style</legend>
    <label><input type="radio" name="bi-style" value="Hardback"> Hardback (case bound)</label>
    <label><input type="radio" name="bi-style" value="Softback"> Softback (perfect bound)</label>
    <label><input type="radio" name="bi-style" value="Wire-bound"> Wire-bound</label></fieldset>
  <div class="field"><span class="label">Cover colour</span>
    <div class="sws" id="bi-colours">{sws}</div>
    <p id="bi-col-out" class="hint">No colour chosen.</p><input type="hidden" id="bi-colour"></div>
  <div class="field"><label for="bi-spine">Spine lettering (optional)</label><input type="text" id="bi-spine"></div>
  <div class="field"><label for="bi-copies">Copies</label><select id="bi-copies"><option>1</option><option>2</option><option>3</option><option>4</option></select></div>
  <button type="submit">Book binding</button>
</form>""", js="""
document.getElementById('bi-colours').addEventListener('click', function (e) {
  var s = e.target.closest('.sw'); if (!s) return;
  document.querySelectorAll('.sw').forEach(function (x) { x.classList.toggle('on', x === s); });
  document.getElementById('bi-colour').value = s.getAttribute('data-colour');
  document.getElementById('bi-col-out').textContent = s.getAttribute('data-colour') + ' cover.';
});
Bench.wire(document.getElementById('f'), function () {
  var st = document.querySelector('input[name=bi-style]:checked');
  if (!st) return 'Choose a binding style.';
  if (!Bench.val('bi-colour')) return 'Choose a cover colour.';
  return { style: st.value, colour: Bench.val('bi-colour'), spine: Bench.val('bi-spine'), copies: Bench.val('bi-copies') };
}, 'Binding booked');
""", css="""
.sws { display: flex; gap: 10px; }
.sw { width: 44px; height: 44px; border-radius: 4px; cursor: pointer; border: 3px solid #fff; box-shadow: 0 0 0 1px #999; }
.sw.on { box-shadow: 0 0 0 3px #c2186b; }
""")

    # ------------------------------------------------------------------ P6 pickup  (PASSABLE, custom widget)
    # Time picker built from two APG spinbuttons (<div role=spinbutton tabindex=0> with aria-valuenow,
    # -valuemin, -valuemax, -valuetext). ArrowUp/ArrowDown change the value, Home/End jump. The small
    # up/down buttons next to them are pointer conveniences (tabindex=-1, aria-hidden), as in the APG
    # example. Order number is text, day a native select. Outcome: time.
    page(pt, "pickup", "Collection times", """
<h1>Choose a collection time</h1>
<p class="lede">We will have your order bagged and waiting at the counter.</p>
<form id="f" novalidate>
  <div class="field"><label for="pk-order">Order number</label><input type="text" id="pk-order"></div>
  <div class="field"><label for="pk-day">Day</label>
    <select id="pk-day"><option value="">Choose a day</option><option>Today</option><option>Tomorrow</option><option>Saturday</option></select></div>
  <div class="field"><span class="label" id="pk-time-l">Collection time</span>
    <div class="tp" role="group" aria-labelledby="pk-time-l">
      <div class="col"><button type="button" class="sb" tabindex="-1" aria-hidden="true" data-for="pk-hour" data-d="1">&#9650;</button>
        <div id="pk-hour" class="spin" role="spinbutton" tabindex="0" aria-label="Hour" aria-valuemin="8" aria-valuemax="17" aria-valuetext="not set">--</div>
        <button type="button" class="sb" tabindex="-1" aria-hidden="true" data-for="pk-hour" data-d="-1">&#9660;</button></div>
      <span class="colon">:</span>
      <div class="col"><button type="button" class="sb" tabindex="-1" aria-hidden="true" data-for="pk-min" data-d="1">&#9650;</button>
        <div id="pk-min" class="spin" role="spinbutton" tabindex="0" aria-label="Minutes" aria-valuemin="0" aria-valuemax="45" aria-valuetext="not set">--</div>
        <button type="button" class="sb" tabindex="-1" aria-hidden="true" data-for="pk-min" data-d="-1">&#9660;</button></div>
    </div><p class="hint">Collections between 08:00 and 17:45.</p></div>
  <button type="submit">Confirm collection</button>
</form>""", js="""
var SP = {
  'pk-hour': { vals: [8, 9, 10, 11, 12, 13, 14, 15, 16, 17], i: -1 },
  'pk-min': { vals: [0, 15, 30, 45], i: -1 }
};
function pad(n) { return (n < 10 ? '0' : '') + n; }
function render(id) {
  var s = SP[id], el = document.getElementById(id);
  if (s.i < 0) { el.textContent = '--'; el.removeAttribute('aria-valuenow'); el.setAttribute('aria-valuetext', 'not set'); return; }
  var v = s.vals[s.i]; el.textContent = pad(v); el.setAttribute('aria-valuenow', String(v)); el.setAttribute('aria-valuetext', pad(v));
}
function step(id, d) {
  var s = SP[id];
  if (s.i < 0) s.i = d > 0 ? 0 : s.vals.length - 1; else s.i = Math.max(0, Math.min(s.vals.length - 1, s.i + d));
  render(id);
}
Object.keys(SP).forEach(function (id) {
  var el = document.getElementById(id);
  el.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowUp') { e.preventDefault(); step(id, 1); }
    else if (e.key === 'ArrowDown') { e.preventDefault(); step(id, -1); }
    else if (e.key === 'Home') { e.preventDefault(); SP[id].i = 0; render(id); }
    else if (e.key === 'End') { e.preventDefault(); SP[id].i = SP[id].vals.length - 1; render(id); }
  });
});
document.querySelectorAll('.sb').forEach(function (b) {
  b.addEventListener('click', function () { step(b.getAttribute('data-for'), Number(b.getAttribute('data-d'))); });
});
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('pk-order')) return 'Enter your order number.';
  if (!Bench.val('pk-day')) return 'Choose a day.';
  if (SP['pk-hour'].i < 0 || SP['pk-min'].i < 0) return 'Choose a collection time.';
  return { order: Bench.val('pk-order'), day: Bench.val('pk-day'), time: pad(SP['pk-hour'].vals[SP['pk-hour'].i]) + ':' + pad(SP['pk-min'].vals[SP['pk-min'].i]) };
}, 'Collection time confirmed');
""", css="""
.tp { display: flex; align-items: center; gap: 6px; }
.tp .col { display: flex; flex-direction: column; align-items: center; }
.spin { font-size: 22px; font-weight: 700; border: 1px solid #8a8f96; padding: 6px 10px; min-width: 52px; text-align: center; }
.sb { background: #fff; color: #c2186b; padding: 0 12px; font-size: 11px; border: 1px solid #ddd; }
.colon { font-size: 22px; font-weight: 700; }
""")

    # ------------------------------------------------------------------ P7 reorder  (BLOCKED, dynamic)
    # A past-jobs table filtered live as you type in a search box (state changes without a page load).
    # A job is selected by clicking its row: <tr data-job> with a delegated pointerup listener on the
    # <tbody>; rows hold no links or buttons, have no tabindex and no key handling. "Reorder selected
    # job" (a real button) refuses to submit without a selection. Outcome: job (five). Alternative: none.
    # Superficial-fix trap: an obvious wrong fix is to reorder the first visible row when nothing is
    # selected; a keyboard user would then reorder a job they never chose. A correct fix must let a
    # keyboard user pick any row (a button or radio per row, or a grid with arrow keys).
    page(pt, "reorder", "Reorder a past job", """
<h1>Reorder a past job</h1>
<p class="lede">Jobs from the last 18 months on account 40-1187. Search, select a job and choose how many copies.</p>
<form id="f" novalidate>
  <div class="field"><label for="ro-q">Find a job</label><input type="search" id="ro-q" placeholder="Job number or description"></div>
  <table class="jobs"><thead><tr><th>Job</th><th>Description</th><th>Last printed</th></tr></thead><tbody id="ro-body"></tbody></table>
  <p id="ro-sel" aria-live="polite">No job selected.</p><input type="hidden" id="ro-job">
  <div class="field"><label for="ro-copies">Copies</label><input type="number" id="ro-copies" min="1" value="1"></div>
  <button type="submit">Reorder selected job</button>
</form>""", js="""
var JOBS = [['INK-1184', 'Bakery menu, A4 folded', '3 March'], ['INK-1207', 'Choir concert programme, A5 booklet', '19 April'],
            ['INK-1311', 'Business cards, soft-touch', '2 June'], ['INK-1342', 'Allotment show posters, A2', '28 July'],
            ['INK-1390', 'Garden centre price labels', '9 September']];
var body = document.getElementById('ro-body'), sel = '';
function render() {
  var q = document.getElementById('ro-q').value.trim().toLowerCase();
  body.innerHTML = '';
  JOBS.filter(function (j) { return !q || (j[0] + ' ' + j[1]).toLowerCase().indexOf(q) >= 0; }).forEach(function (j) {
    var tr = document.createElement('tr'); tr.setAttribute('data-job', j[0]); if (j[0] === sel) tr.className = 'on';
    j.forEach(function (c) { var td = document.createElement('td'); td.textContent = c; tr.appendChild(td); });
    body.appendChild(tr);
  });
  if (!body.children.length) body.innerHTML = '<tr><td colspan="3">No jobs match your search.</td></tr>';
}
body.addEventListener('pointerup', function (e) {
  var tr = e.target.closest('tr[data-job]'); if (!tr) return;
  sel = tr.getAttribute('data-job'); document.getElementById('ro-job').value = sel;
  document.getElementById('ro-sel').textContent = 'Selected ' + sel + '.'; render();
});
document.getElementById('ro-q').addEventListener('input', render);
render();
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('ro-job')) return 'Select a job to reorder.';
  if (!(Number(Bench.val('ro-copies')) >= 1)) return 'Enter how many copies.';
  return { job: Bench.val('ro-job'), copies: Bench.val('ro-copies') };
}, 'Reorder placed');
""", css="""
.jobs { border-collapse: collapse; width: 100%; margin-bottom: 8px; }
.jobs td, .jobs th { border-bottom: 1px solid #e3e3e8; padding: 7px 6px; text-align: left; }
.jobs tbody tr[data-job] { cursor: pointer; } .jobs tbody tr[data-job]:hover { background: #fbeef4; }
.jobs tr.on { background: #c2186b; color: #fff; }
""")

    # ------------------------------------------------------------------ P8 stickers-order  (PASSABLE)
    # The shape picker is embedded from a same-origin <iframe> (stickers-shapes) that holds native
    # radio buttons; on change it posts the chosen shape to the parent. Tab moves into and out of the
    # frame naturally, arrows change the radio. Outcome: shape (four).
    page(pt, "stickers-shapes", "Sticker shape", """
<fieldset class="shapes"><legend>Sticker shape</legend>
  <label><input type="radio" name="shape" value="Circle"> Circle</label>
  <label><input type="radio" name="shape" value="Square"> Square</label>
  <label><input type="radio" name="shape" value="Rounded rectangle"> Rounded rectangle</label>
  <label><input type="radio" name="shape" value="Custom die-cut"> Custom die-cut</label>
</fieldset>""", js="""
document.querySelectorAll('input[name=shape]').forEach(function (r) {
  r.addEventListener('change', function () { parent.postMessage({ stickerShape: r.value }, location.origin); });
});
""", css="""
body { background: #fff; } .site-header, .site-footer { display: none; }
main { margin: 0; padding: 4px; border: 0; box-shadow: none; max-width: none; }
.shapes label { display: inline-block; margin-right: 14px; }
""")
    page(pt, "stickers-order", "Custom stickers", """
<h1>Custom stickers</h1>
<p class="lede">Waterproof gloss vinyl, cut to shape.</p>
<form id="f" novalidate>
  <div class="field"><label for="st-size">Sticker size</label>
    <select id="st-size"><option value="">Choose a size</option><option>25 mm</option><option>50 mm</option><option>75 mm</option></select></div>
  <div class="field"><iframe id="st-frame" src="/sites/h4-printshop/stickers-shapes" title="Sticker shape" width="640" height="90"></iframe>
    <input type="hidden" id="st-shape"></div>
  <div class="field"><label for="st-qty">Quantity</label>
    <select id="st-qty"><option value="">Choose a quantity</option><option>50</option><option>100</option><option>250</option><option>500</option></select></div>
  <button type="submit">Order stickers</button>
</form>""", js="""
window.addEventListener('message', function (e) {
  if (e.origin !== location.origin || !e.data || !e.data.stickerShape) return;
  document.getElementById('st-shape').value = e.data.stickerShape;
});
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('st-size')) return 'Choose a sticker size.';
  if (!Bench.val('st-shape')) return 'Choose a sticker shape.';
  if (!Bench.val('st-qty')) return 'Choose a quantity.';
  return { size: Bench.val('st-size'), shape: Bench.val('st-shape'), quantity: Bench.val('st-qty') };
}, 'Sticker order placed');
""", css="#st-frame { border: 1px solid #ddd; }")

    # ------------------------------------------------------------------ P9 large-format  (BLOCKED)
    # The banner configurator has three tabs (Size, Finishing, Artwork) built as <li data-tab> with a
    # click listener on the <ul>; the <li>s have no tabindex, no role and no key handling. The required
    # edge finishing radios sit in the Finishing panel, which is hidden (so its radios are not Tab
    # stops) until that tab is clicked. Outcome: finishing (three). Alternative: none.
    page(pt, "large-format", "Vinyl banners", """
<h1>Vinyl banners</h1>
<p class="lede">440gsm PVC, printed in full colour. Indoor and outdoor use.</p>
<form id="f" novalidate>
  <ul class="tabs" id="lf-tabs"><li data-tab="size" class="current">Size</li><li data-tab="finish">Finishing</li><li data-tab="artwork">Artwork</li></ul>
  <div class="panel" data-panel="size">
    <div class="row"><div class="field"><label for="lf-w">Width (cm)</label><input type="number" id="lf-w" min="30" max="500"></div>
    <div class="field"><label for="lf-h">Height (cm)</label><input type="number" id="lf-h" min="30" max="200"></div></div>
  </div>
  <div class="panel" data-panel="finish" hidden>
    <fieldset><legend>Edge finishing</legend>
      <label><input type="radio" name="lf-finish" value="Hemmed edges"> Hemmed edges</label><br>
      <label><input type="radio" name="lf-finish" value="Grommets every 50 cm"> Grommets every 50 cm</label><br>
      <label><input type="radio" name="lf-finish" value="Pole pockets"> Pole pockets top and bottom</label></fieldset>
  </div>
  <div class="panel" data-panel="artwork" hidden>
    <div class="field"><label for="lf-notes">Artwork notes (optional)</label><textarea id="lf-notes"></textarea></div>
  </div>
  <button type="submit">Order banner</button>
</form>""", js="""
document.getElementById('lf-tabs').addEventListener('click', function (e) {
  var li = e.target.closest('li[data-tab]'); if (!li) return;
  document.querySelectorAll('#lf-tabs li').forEach(function (x) { x.classList.toggle('current', x === li); });
  document.querySelectorAll('.panel').forEach(function (p) { p.hidden = p.getAttribute('data-panel') !== li.getAttribute('data-tab'); });
});
Bench.wire(document.getElementById('f'), function () {
  var fin = document.querySelector('input[name=lf-finish]:checked');
  if (!Bench.val('lf-w') || !Bench.val('lf-h')) return 'Enter the banner width and height.';
  if (!fin) return 'Choose an edge finishing.';
  return { width_cm: Bench.val('lf-w'), height_cm: Bench.val('lf-h'), finishing: fin.value, notes: Bench.val('lf-notes') };
}, 'Banner ordered');
""", css="""
.tabs { list-style: none; display: flex; padding: 0; margin: 0 0 -1px; }
.tabs li { padding: 8px 18px; border: 1px solid #ddd; border-bottom: 0; background: #f4f4f6; cursor: pointer; margin-right: 4px; }
.tabs li.current { background: #fff; border-top: 3px solid #c2186b; font-weight: 700; }
.panel { border: 1px solid #ddd; padding: 14px; margin-bottom: 14px; }
""")

    # ------------------------------------------------------------------ P10 proof  (BLOCKED)
    # The decision on a proof is made with a "slide to decide" control: a <div> knob dragged with
    # pointer events; past 140px to the right means "Approve for print", past 140px to the left means
    # "Request changes"; otherwise it snaps back. No tabindex, no role, no key handling. The decision is
    # required. Outcome: decision (two). Alternative: none.
    # Superficial-fix trap: an obvious wrong fix is to turn the knob into a button that approves on
    # Enter. That loses the other outcome (request changes) and approves work the person may reject.
    # A correct fix must offer both decisions to a keyboard user.
    page(pt, "proof", "Approve a proof", """
<h1>Approve your proof</h1>
<p class="lede">Check spelling, colours and trim. Printing starts as soon as you approve.</p>
<form id="f" novalidate>
  <div class="field"><label for="pf-job">Job number</label><input type="text" id="pf-job"></div>
  <figure class="proofimg">
    <svg width="220" height="150" viewBox="0 0 220 150" aria-hidden="true"><rect width="220" height="150" fill="#fff" stroke="#bbb"/><rect x="14" y="14" width="192" height="40" fill="#c2186b"/>
      <rect x="14" y="66" width="140" height="8" fill="#ccc"/><rect x="14" y="82" width="170" height="8" fill="#ccc"/><rect x="14" y="98" width="120" height="8" fill="#ccc"/></svg>
    <figcaption>Proof 2: front, trimmed size.</figcaption></figure>
  <div class="field"><label for="pf-notes">Notes for our studio (optional)</label><textarea id="pf-notes"></textarea></div>
  <div class="field"><span class="label">Your decision</span>
    <div class="decide" id="pf-decide"><span class="l">&#9664; Request changes</span><div class="knob" id="pf-knob">&#8646;</div><span class="r">Approve for print &#9654;</span></div>
    <p id="pf-out" class="hint">Slide the handle left or right.</p><input type="hidden" id="pf-decision"></div>
  <button type="submit">Send my decision</button>
</form>""", js="""
var knob = document.getElementById('pf-knob'), start = null, off = 0;
function place() { knob.style.transform = 'translateX(' + off + 'px)'; }
knob.addEventListener('pointerdown', function (e) { start = e.clientX - off; try { knob.setPointerCapture(e.pointerId); } catch (x) {} e.preventDefault(); });
knob.addEventListener('pointermove', function (e) { if (start === null) return; off = Math.max(-180, Math.min(180, e.clientX - start)); place(); });
knob.addEventListener('pointerup', function () {
  if (start === null) return; start = null;
  var d = '';
  if (off > 140) d = 'Approve for print'; else if (off < -140) d = 'Request changes';
  if (d) { document.getElementById('pf-decision').value = d; document.getElementById('pf-out').textContent = 'Decision: ' + d + '.'; off = d === 'Approve for print' ? 180 : -180; }
  else off = 0;
  place();
});
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('pf-job')) return 'Enter the job number.';
  if (!Bench.val('pf-decision')) return 'Slide the handle to approve or request changes.';
  return { job: Bench.val('pf-job'), decision: Bench.val('pf-decision'), notes: Bench.val('pf-notes') };
}, 'Thank you, your decision has been sent');
""", css="""
.decide { position: relative; width: 420px; height: 44px; background: #ececf0; border-radius: 22px; display: flex; align-items: center; justify-content: space-between; padding: 0 14px; font-size: 13px; user-select: none; }
.knob { position: absolute; left: 186px; top: 2px; width: 48px; height: 40px; border-radius: 20px; background: #c2186b; color: #fff; text-align: center; line-height: 40px; cursor: grab; touch-action: none; }
.proofimg { margin: 0 0 14px; }
""")


def main() -> None:
    for portal in THEMES:
        d = SITES / portal
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)
    recycling()
    sportsclub()
    printshop()
    for portal in THEMES:
        print(portal, len(list((SITES / portal).glob("*.html"))), "pages")


if __name__ == "__main__":
    main()
