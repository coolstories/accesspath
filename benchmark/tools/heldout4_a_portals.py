#!/usr/bin/env python3
"""heldout4, author a: three fictional portals for the Phase 4 held-out exploration set.

Portals (all names are invented):
  h4-pharmacy  Corvelle Street Pharmacy, a community pharmacy (a dynamic application: client-side
               wizard, appointment times loaded after a choice, address lookup results)
  h4-museum    Brimlow Museum of Town History, a history museum (three levels of navigation:
               home -> section -> sub-section -> task, live collection search with a dialog)
  h4-council   Wendlemere Town Council, a town council (three levels of navigation, hash-routed
               application wizard, collection dates loaded after a postcode lookup)

Every page is written into benchmark/sites/<portal-id>/<page>.html and served at
/sites/<portal-id>/<page>. The construction of each page and the reason for its label are
documented in the comments above each `add(...)` call. Labels live only in
benchmark/heldout4_a_truth.yaml and in these comments, never in the served HTML.

Run:  python benchmark/tools/heldout4_a_portals.py
"""

from __future__ import annotations

from pathlib import Path

SITES = Path(__file__).resolve().parents[1] / "sites"

PAGES: dict[tuple[str, str], tuple[str, str, str, str]] = {}


def add(portal: str, slug: str, title: str, main: str, js: str = "", css: str = "") -> None:
    PAGES[(portal, slug)] = (title, main, js, css)


# =====================================================================================
# Themes: header, footer and styling per portal
# =====================================================================================

PH = "/sites/h4-pharmacy/"
MU = "/sites/h4-museum/"
CN = "/sites/h4-council/"

THEMES = {
    "h4-pharmacy": {
        "name": "Corvelle Street Pharmacy",
        # The "Health A to Z" item is a plain <span> whose dropdown is shown only by the CSS rule
        # `.ph-hasmenu:hover .ph-drop`. Its links are display:none until hovered, so they are never
        # Tab stops: /conditions is reachable by mouse only (keyboard-unreachable page).
        "header": """<header class="ph-top">
  <a class="ph-brand" href="/sites/h4-pharmacy/home"><svg width="26" height="26" viewBox="0 0 26 26" aria-hidden="true"><rect x="9" y="2" width="8" height="22" rx="2" fill="#7fe0b8"/><rect x="2" y="9" width="22" height="8" rx="2" fill="#7fe0b8"/></svg>Corvelle Street Pharmacy</a>
  <nav aria-label="Main"><ul class="ph-nav">
    <li><a href="/sites/h4-pharmacy/prescriptions">Prescriptions</a></li>
    <li><a href="/sites/h4-pharmacy/services">Services</a></li>
    <li><a href="/sites/h4-pharmacy/shop">Shop</a></li>
    <li class="ph-hasmenu"><span class="ph-menulabel">Health A to Z &#9662;</span>
      <ul class="ph-drop">
        <li><a href="/sites/h4-pharmacy/conditions#colds">Colds and flu</a></li>
        <li><a href="/sites/h4-pharmacy/conditions#hayfever">Hay fever</a></li>
        <li><a href="/sites/h4-pharmacy/conditions#sleep">Sleep problems</a></li>
        <li><a href="/sites/h4-pharmacy/conditions">All conditions</a></li>
      </ul></li>
  </ul></nav>
  <p class="ph-open">Open today 8:30 to 18:30</p>
</header>""",
        "footer": """<footer class="site-footer ph-foot"><p>Corvelle Street Pharmacy, 14 Corvelle Street. A fictional pharmacy on a synthetic test site.</p>
<a href="/sites/h4-pharmacy/home">Home</a><a href="/sites/h4-pharmacy/services">All services</a></footer>""",
        "css": """
body { background: #eef4f1; }
.ph-top { background: #0f5c4a; color: #fff; display: flex; align-items: center; gap: 28px; padding: 12px 28px; flex-wrap: wrap; }
.ph-brand { color: #fff; font-weight: 700; font-size: 18px; text-decoration: none; display: flex; align-items: center; gap: 8px; }
.ph-nav { list-style: none; display: flex; gap: 20px; margin: 0; padding: 0; }
.ph-nav a, .ph-menulabel { color: #e8fff6; text-decoration: none; cursor: pointer; }
.ph-nav a:hover { text-decoration: underline; }
.ph-hasmenu { position: relative; padding-bottom: 6px; margin-bottom: -6px; }
.ph-drop { display: none; position: absolute; top: 100%; left: 0; background: #fff; border: 1px solid #9bbcae; list-style: none; margin: 0; padding: 6px 0; min-width: 210px; z-index: 40; box-shadow: 0 4px 12px rgba(0,0,0,.15); }
.ph-hasmenu:hover .ph-drop { display: block; }
.ph-drop a { color: #0f5c4a; display: block; padding: 6px 14px; }
.ph-open { margin: 0 0 0 auto; font-size: 13px; color: #bfeedd; }
main { border-radius: 10px; border-color: #cfe0d8; }
button, .btn { background: #0f5c4a; border-color: #0f5c4a; border-radius: 20px; }
button.secondary { background: #fff; color: #0f5c4a; }
:focus-visible { outline-color: #d9480f; }
.ph-foot a { margin-right: 14px; }
""",
    },
    "h4-museum": {
        "name": "Brimlow Museum of Town History",
        "header": """<header class="mu-top"><div class="mu-inner">
  <a class="mu-brand" href="/sites/h4-museum/home"><span class="mu-mark" aria-hidden="true">B</span><span>Brimlow Museum<br><small>of Town History</small></span></a>
  <nav aria-label="Site"><a href="/sites/h4-museum/visit">Visit</a><a href="/sites/h4-museum/learn">Learn</a><a href="/sites/h4-museum/collections">Collections</a><a href="/sites/h4-museum/support">Support us</a></nav>
</div></header>""",
        "footer": """<footer class="site-footer mu-foot"><p>Brimlow Museum of Town History, The Old Corn Exchange. A fictional museum on a synthetic test site.</p>
<a href="/sites/h4-museum/visit">Opening times</a><a href="/sites/h4-museum/support">Support the museum</a></footer>""",
        "css": """
body { background: #f4efe6; font-family: Georgia, "Times New Roman", serif; }
.mu-top { background: #5a1f2b; border-bottom: 5px solid #b3862c; }
.mu-inner { max-width: 920px; margin: 0 auto; display: flex; align-items: center; justify-content: space-between; padding: 14px 20px; }
.mu-brand { color: #fff8ea; text-decoration: none; display: flex; gap: 12px; align-items: center; font-size: 19px; line-height: 1.1; }
.mu-brand small { font-size: 13px; letter-spacing: .08em; text-transform: uppercase; color: #e9cf98; }
.mu-mark { width: 42px; height: 42px; border: 2px solid #e9cf98; display: grid; place-items: center; font-size: 24px; color: #e9cf98; }
.mu-top nav a { color: #fff8ea; margin-left: 22px; text-decoration: none; letter-spacing: .03em; }
.mu-top nav a:hover { color: #e9cf98; }
main { max-width: 820px; border: 0; border-top: 3px solid #5a1f2b; box-shadow: 0 1px 4px rgba(0,0,0,.08); }
h1, h2, h3 { font-weight: normal; color: #3d1520; }
h1 { font-size: 28px; }
button, .btn { background: #b3862c; border: 1px solid #7d5c18; color: #22150a; border-radius: 0; font-family: inherit; }
button.secondary { background: #fff; color: #5a1f2b; border-color: #5a1f2b; }
:focus-visible { outline: 3px solid #1f5fa8; }
.mu-foot { max-width: 820px; }
.mu-foot a { color: #5a1f2b; }
""",
    },
    "h4-council": {
        "name": "Wendlemere Town Council",
        "header": """<a class="cn-skip" href="#main">Skip to main content</a>
<header class="cn-top"><div class="cn-inner">
  <a class="cn-brand" href="/sites/h4-council/home"><svg width="30" height="34" viewBox="0 0 30 34" aria-hidden="true"><path d="M2 2h26v16c0 8-6 12-13 14C8 30 2 26 2 18z" fill="#ffd23f"/><path d="M8 10h14M8 16h14M15 6v20" stroke="#1b2a4a" stroke-width="2.5"/></svg><span>Wendlemere<br><b>Town Council</b></span></a>
  <nav aria-label="Main"><a href="/sites/h4-council/services">Services</a><a href="/sites/h4-council/report">Report it</a><a href="/sites/h4-council/your-council">Your council</a></nav>
</div></header>""",
        "footer": """<footer class="site-footer cn-foot"><p>Wendlemere Town Council. A fictional council on a synthetic test site.</p>
<a href="/sites/h4-council/services">All services</a><a href="/sites/h4-council/report">Report a problem</a></footer>""",
        "css": """
body { background: #ffffff; font-family: Arial, Helvetica, sans-serif; }
.cn-skip { position: absolute; left: -9999px; top: 0; background: #ffd23f; color: #000; padding: 8px 12px; z-index: 99; }
.cn-skip:focus { left: 8px; }
.cn-top { background: #1b2a4a; border-bottom: 8px solid #ffd23f; }
.cn-inner { max-width: 960px; margin: 0 auto; padding: 14px 20px; display: flex; align-items: center; justify-content: space-between; }
.cn-brand { color: #fff; text-decoration: none; display: flex; align-items: center; gap: 10px; line-height: 1.1; font-size: 17px; }
.cn-top nav a { color: #fff; font-weight: 700; margin-left: 24px; }
main { max-width: 960px; border: 0; padding: 20px; }
h1 { font-size: 32px; }
button, .btn { background: #00703c; border: 0; border-bottom: 3px solid #002d18; border-radius: 0; font-weight: 700; }
button.secondary { background: #f3f2f1; color: #0b0c0c; border-bottom-color: #929191; }
:focus-visible { outline: 3px solid #ffd23f; outline-offset: 0; box-shadow: 0 0 0 6px #0b0c0c; }
input[type=text], input[type=email], input[type=tel], input[type=number], select, textarea { border: 2px solid #0b0c0c; border-radius: 0; }
.cn-foot { max-width: 960px; border-top: 1px solid #b1b4b6; padding-top: 12px; }
.cn-foot a { color: #1d70b8; }
""",
    },
}


def render(portal: str, title: str, main: str, js: str, css: str) -> str:
    th = THEMES[portal]
    return (
        "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        f"<title>{title} - {th['name']}</title>\n"
        "<link rel=\"stylesheet\" href=\"/sites/_shared/bench.css\">\n"
        "<style>" + th["css"] + css + "</style>\n</head>\n<body>\n"
        + th["header"] + "\n<main id=\"main\">\n" + main.strip() + "\n</main>\n" + th["footer"] + "\n"
        "<script src=\"/sites/_shared/bench.js\"></script>\n"
        + ("<script>\n" + js.strip() + "\n</script>\n" if js.strip() else "")
        + "</body>\n</html>\n"
    )


# =====================================================================================
# h4-pharmacy: Corvelle Street Pharmacy (community pharmacy, dynamic application)
#   levels: 2 (home -> prescriptions/services/shop -> task). /refill also has a direct link on
#   the home page (two routes).
# =====================================================================================

add("h4-pharmacy", "home", "Home", """
<section class="ph-hero">
  <h1>Your community pharmacy on Corvelle Street</h1>
  <p class="lede">Prescriptions, vaccinations and health advice from the same friendly team, six days a week.</p>
  <p><a class="ph-cta" href="/sites/h4-pharmacy/refill">Order a repeat prescription</a></p>
</section>
<div class="ph-cards">
  <a class="ph-card" href="/sites/h4-pharmacy/prescriptions"><h2>Prescriptions</h2><p>Repeat orders, transfers and home delivery.</p></a>
  <a class="ph-card" href="/sites/h4-pharmacy/services"><h2>Pharmacy services</h2><p>Vaccinations, health checks and private consultations.</p></a>
  <a class="ph-card" href="/sites/h4-pharmacy/shop"><h2>Click and collect</h2><p>Reserve medicines and everyday essentials.</p></a>
</div>
<p class="hint">Closed on Sundays and bank holidays. In an emergency call your local emergency number.</p>
""", css="""
.ph-hero { background: linear-gradient(120deg, #d9f2e7, #f3fbf7); margin: -24px -28px 20px; padding: 26px 28px; border-radius: 10px 10px 0 0; }
.ph-cta { display: inline-block; background: #d9480f; color: #fff; padding: 10px 18px; border-radius: 22px; text-decoration: none; font-weight: 600; }
.ph-cards { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }
.ph-card { border: 1px solid #cfe0d8; border-radius: 10px; padding: 12px 14px; color: inherit; text-decoration: none; }
.ph-card:hover { border-color: #0f5c4a; }
.ph-card h2 { font-size: 17px; margin: 0 0 4px; color: #0f5c4a; }
.ph-card p { margin: 0; font-size: 14px; color: #4a4f57; }
""")

add("h4-pharmacy", "prescriptions", "Prescriptions", """
<h1>Prescriptions</h1>
<p class="lede">Manage your NHS-style and private prescriptions with us.</p>
<ul class="ph-list">
  <li><a href="/sites/h4-pharmacy/refill">Order a repeat prescription</a><span>We ask your surgery for your next supply.</span></li>
  <li><a href="/sites/h4-pharmacy/transfer">Move your prescriptions to us</a><span>Switch from another pharmacy in a few minutes.</span></li>
  <li><a href="/sites/h4-pharmacy/delivery">Set up home delivery</a><span>Free delivery for housebound patients.</span></li>
</ul>
""", css=".ph-list { list-style: none; padding: 0; } .ph-list li { padding: 10px 0; border-bottom: 1px solid #e1ebe6; } .ph-list a { font-weight: 600; color: #0f5c4a; display: block; } .ph-list span { color: #4a4f57; font-size: 14px; }")

add("h4-pharmacy", "services", "Services", """
<h1>Pharmacy services</h1>
<p class="lede">Book online or ask at the counter.</p>
<h2 class="ph-sub">Vaccinations</h2>
<ul class="ph-list">
  <li><a href="/sites/h4-pharmacy/flu-jab">Seasonal flu vaccination</a><span>Free for eligible patients, otherwise a small fee.</span></li>
  <li><a href="/sites/h4-pharmacy/travel-clinic">Travel clinic appointment</a><span>Vaccines and advice before you go abroad.</span></li>
  <li><a href="/sites/h4-pharmacy/travel-callback">Travel health advice by phone</a><span>Our travel nurse calls you back.</span></li>
</ul>
<h2 class="ph-sub">Checks and advice</h2>
<ul class="ph-list">
  <li><a href="/sites/h4-pharmacy/bp-check">Blood pressure check</a><span>Ten minutes in our private room.</span></li>
  <li><a href="/sites/h4-pharmacy/consult">Private consultation</a><span>Talk to a pharmacist about anything.</span></li>
  <li><a href="/sites/h4-pharmacy/pill-pack">Weekly pill organiser</a><span>We sort your medicines into a weekly pack.</span></li>
</ul>
""", css=".ph-sub { font-size: 17px; color: #0f5c4a; margin-top: 18px; } .ph-list { list-style: none; padding: 0; margin: 0; } .ph-list li { padding: 9px 0; border-bottom: 1px solid #e1ebe6; } .ph-list a { font-weight: 600; color: #0f5c4a; display: block; } .ph-list span { color: #4a4f57; font-size: 14px; }")

add("h4-pharmacy", "shop", "Shop", """
<h1>Click and collect</h1>
<p class="lede">Reserve pharmacy medicines online and pick them up from the counter the same day.</p>
<p><a href="/sites/h4-pharmacy/shop-order">Reserve a medicine for collection</a></p>
<p class="hint">Some medicines can only be sold after a short chat with the pharmacist.</p>
""")

# Keyboard-unreachable information page: linked only from the hover-only "Health A to Z" menu.
add("h4-pharmacy", "conditions", "Health A to Z", """
<h1>Health A to Z</h1>
<p class="lede">Quick advice on common conditions. Ask the pharmacist if you are unsure.</p>
<h2 id="colds">Colds and flu</h2><p>Rest, drink plenty of fluids and ask us about remedies that suit you.</p>
<h2 id="hayfever">Hay fever</h2><p>Antihistamine tablets and nasal sprays are available without a prescription.</p>
<h2 id="sleep">Sleep problems</h2><p>Keep a regular routine and avoid screens late at night.</p>
<p><a href="/sites/h4-pharmacy/home">Back to the home page</a></p>
""")

# ---------------------------------------------------------------------------- refill
# PASSABLE, accessible negative control (dynamic application).
# A four-step wizard inside one <form>; steps are <section>s that replace each other without a
# page load, and focus moves to each step's heading (tabindex=-1). Step 3 is a custom radio group
# (div role=radiogroup, children role=radio) built to the ARIA Authoring Practices pattern: roving
# tabindex (the checked or first radio is the single Tab stop), arrow keys move and check, Space
# checks. All "Continue"/"Back"/"Send" controls are real <button>s; Enter in a text field advances
# the wizard. A keyboard user can choose every collection method, so the page is passable.
# Outcome: `collection` (Collect in store / Home delivery / Pickup locker).
add("h4-pharmacy", "refill", "Order a repeat prescription", """
<h1>Order a repeat prescription</h1>
<p class="lede">We ask your surgery for your next supply. Most requests are ready in 3 working days.</p>
<ol class="rf-steps" aria-label="Progress"><li data-s="1" aria-current="step">Your details</li><li data-s="2">Medicines</li><li data-s="3">Collection</li><li data-s="4">Check and send</li></ol>
<form id="rf-form" novalidate>
  <section data-step="1">
    <h2 tabindex="-1">Your details</h2>
    <div class="field"><label for="rf-name">Full name</label><input type="text" id="rf-name" autocomplete="name"></div>
    <div class="field"><label for="rf-dob">Date of birth</label><span class="hint" id="rf-dob-hint">For example 23/04/1958</span><br><input type="text" id="rf-dob" aria-describedby="rf-dob-hint"></div>
    <button type="button" id="rf-next1" class="rf-next">Continue</button>
  </section>
  <section data-step="2" hidden>
    <h2 tabindex="-1">Which medicines do you need?</h2>
    <fieldset><legend>Your repeat items</legend>
      <div><input type="checkbox" id="rf-med1" name="med" value="Blood pressure tablets, 28"><label for="rf-med1"> Blood pressure tablets, 28</label></div>
      <div><input type="checkbox" id="rf-med2" name="med" value="Brown inhaler, 1"><label for="rf-med2"> Brown inhaler, 1</label></div>
      <div><input type="checkbox" id="rf-med3" name="med" value="Allergy tablets, 30"><label for="rf-med3"> Allergy tablets, 30</label></div>
      <div><input type="checkbox" id="rf-med4" name="med" value="Lubricating eye drops, 1"><label for="rf-med4"> Lubricating eye drops, 1</label></div>
    </fieldset>
    <button type="button" class="secondary rf-back">Back</button> <button type="button" id="rf-next2" class="rf-next">Continue</button>
  </section>
  <section data-step="3" hidden>
    <h2 tabindex="-1" id="rf-col-h">How would you like to get them?</h2>
    <div role="radiogroup" aria-labelledby="rf-col-h" id="rf-col" class="rf-radios">
      <div role="radio" aria-checked="false" tabindex="0" id="rf-col-store" data-v="Collect in store"><strong>Collect in store</strong><span>Free, from the counter</span></div>
      <div role="radio" aria-checked="false" tabindex="-1" id="rf-col-delivery" data-v="Home delivery"><strong>Home delivery</strong><span>Free for housebound patients</span></div>
      <div role="radio" aria-checked="false" tabindex="-1" id="rf-col-locker" data-v="Pickup locker"><strong>Pickup locker</strong><span>Open 24 hours, code by text</span></div>
    </div>
    <button type="button" class="secondary rf-back">Back</button> <button type="button" id="rf-next3" class="rf-next">Continue</button>
  </section>
  <section data-step="4" hidden>
    <h2 tabindex="-1">Check your request</h2>
    <dl id="rf-summary"></dl>
    <button type="button" class="secondary rf-back">Back</button> <button type="submit" id="rf-send">Send request to my surgery</button>
  </section>
</form>
""", js=r"""
(function () {
  const form = document.getElementById('rf-form');
  const steps = [...form.querySelectorAll('[data-step]')];
  const radios = [...document.querySelectorAll('#rf-col [role=radio]')];
  let step = 1;
  let choice = '';
  function clearErr() { const e = form.querySelector('.form-error'); if (e) e.remove(); }
  function meds() { return [...form.querySelectorAll('input[name=med]:checked')].map((c) => c.value); }
  function validate(n) {
    if (n === 1) {
      if (!Bench.val('rf-name')) return 'Enter your full name.';
      if (!/^\d{1,2}\/\d{1,2}\/\d{4}$/.test(Bench.val('rf-dob'))) return 'Enter your date of birth as DD/MM/YYYY.';
    }
    if (n === 2 && !meds().length) return 'Choose at least one medicine.';
    if (n === 3 && !choice) return 'Choose how you would like to get your medicines.';
    return '';
  }
  function summary() {
    const dl = document.getElementById('rf-summary');
    dl.innerHTML = '';
    [['Name', Bench.val('rf-name')], ['Date of birth', Bench.val('rf-dob')], ['Medicines', meds().join(', ')], ['Collection', choice]].forEach(([k, v]) => {
      const dt = document.createElement('dt'); dt.textContent = k;
      const dd = document.createElement('dd'); dd.textContent = v;
      dl.append(dt, dd);
    });
  }
  function show(n) {
    step = n;
    steps.forEach((s) => { s.hidden = +s.dataset.step !== n; });
    document.querySelectorAll('.rf-steps li').forEach((li) => {
      if (+li.dataset.s === n) li.setAttribute('aria-current', 'step'); else li.removeAttribute('aria-current');
    });
    clearErr();
    if (n === 4) summary();
    steps[n - 1].querySelector('h2').focus();
  }
  function next() { const e = validate(step); if (e) { Bench.showError(form, e); return; } show(step + 1); }
  form.querySelectorAll('.rf-next').forEach((b) => b.addEventListener('click', next));
  form.querySelectorAll('.rf-back').forEach((b) => b.addEventListener('click', () => show(step - 1)));
  function pick(r) {
    radios.forEach((x) => { const on = x === r; x.setAttribute('aria-checked', String(on)); x.tabIndex = on ? 0 : -1; });
    r.focus();
    choice = r.dataset.v;
  }
  radios.forEach((r, i) => {
    r.addEventListener('click', () => pick(r));
    r.addEventListener('keydown', (e) => {
      let j = null;
      if (e.key === 'ArrowDown' || e.key === 'ArrowRight') j = (i + 1) % radios.length;
      else if (e.key === 'ArrowUp' || e.key === 'ArrowLeft') j = (i - 1 + radios.length) % radios.length;
      else if (e.key === ' ') { e.preventDefault(); pick(r); return; }
      if (j !== null) { e.preventDefault(); pick(radios[j]); }
    });
  });
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    if (step < 4) { next(); return; }
    for (let n = 1; n < 4; n++) { const m = validate(n); if (m) { Bench.showError(form, m); return; } }
    try {
      const res = await Bench.submit({ name: Bench.val('rf-name'), dob: Bench.val('rf-dob'), items: meds().join('; '), collection: choice });
      Bench.confirmation(form, 'Repeat prescription request sent', res.reference);
    } catch (err) { Bench.showError(form, 'Something went wrong. Please try again.'); }
  });
})();
""", css="""
.rf-steps { display: flex; gap: 6px; list-style: none; padding: 0; margin: 0 0 16px; counter-reset: s; }
.rf-steps li { flex: 1; font-size: 13px; padding: 6px 8px; background: #e6f0eb; border-radius: 14px; color: #3d5a4f; }
.rf-steps li[aria-current] { background: #0f5c4a; color: #fff; }
.rf-radios { display: flex; flex-direction: column; gap: 8px; margin-bottom: 14px; }
.rf-radios [role=radio] { border: 1px solid #9bbcae; border-radius: 10px; padding: 10px 14px 10px 40px; position: relative; cursor: pointer; }
.rf-radios [role=radio]::before { content: ""; position: absolute; left: 14px; top: 14px; width: 14px; height: 14px; border: 2px solid #0f5c4a; border-radius: 50%; }
.rf-radios [role=radio][aria-checked=true] { background: #e3f4ec; border-color: #0f5c4a; }
.rf-radios [role=radio][aria-checked=true]::before { background: radial-gradient(#0f5c4a 45%, transparent 50%); }
.rf-radios span { display: block; font-size: 13px; color: #4a4f57; }
""")

# ---------------------------------------------------------------------------- flu-jab
# PASSABLE, accessible negative control (dynamic: times are loaded after a date is chosen).
# A date grid following the APG date-picker grid pattern: a <table role=grid> whose day cells use
# a roving tabindex (exactly one cell is a Tab stop), arrow keys move by day/week (crossing into
# the next month re-renders the grid), Home/End jump within the week, Enter/Space choose the day.
# Sundays are aria-disabled. After a day is chosen, the free times appear (after a short delay) as
# real <button aria-pressed> toggle buttons. Every open date and every time can be chosen with the
# keyboard, so the page is passable. Outcomes: `date`, `time`.
add("h4-pharmacy", "flu-jab", "Book a flu vaccination", """
<h1>Book a flu vaccination</h1>
<p class="lede">Appointments take about ten minutes. Please wear a short-sleeved top.</p>
<form id="fj-form" novalidate>
  <div class="field"><label for="fj-name">Patient name</label><input type="text" id="fj-name" autocomplete="name"></div>
  <div class="field"><label for="fj-phone">Mobile number</label><input type="tel" id="fj-phone" autocomplete="tel"></div>
  <div class="field"><label for="fj-reason">Why are you having the vaccine?</label>
    <select id="fj-reason"><option value="">Choose a reason</option><option>Aged 65 or over</option><option>Pregnant</option><option>Long-term health condition</option><option>Carer</option><option>Paying privately</option></select></div>
  <div class="fj-cal">
    <div class="fj-head"><button type="button" class="secondary" id="fj-prev" aria-label="Previous month">&#8249;</button><h2 id="fj-month" aria-live="polite">October 2026</h2><button type="button" class="secondary" id="fj-nextm" aria-label="Next month">&#8250;</button></div>
    <table role="grid" aria-labelledby="fj-month" id="fj-grid"><thead><tr>
      <th scope="col"><abbr title="Monday">Mo</abbr></th><th scope="col"><abbr title="Tuesday">Tu</abbr></th><th scope="col"><abbr title="Wednesday">We</abbr></th><th scope="col"><abbr title="Thursday">Th</abbr></th><th scope="col"><abbr title="Friday">Fr</abbr></th><th scope="col"><abbr title="Saturday">Sa</abbr></th><th scope="col"><abbr title="Sunday">Su</abbr></th>
    </tr></thead><tbody></tbody></table>
    <p class="hint">Use the arrow keys to move between days. We are closed on Sundays.</p>
  </div>
  <input type="hidden" id="fj-date">
  <div id="fj-times" aria-live="polite"></div>
  <button type="submit" id="fj-submit">Book my vaccination</button>
</form>
""", js=r"""
(function () {
  const form = document.getElementById('fj-form');
  const grid = document.getElementById('fj-grid');
  const tbody = grid.querySelector('tbody');
  const MONTHS = ['January','February','March','April','May','June','July','August','September','October','November','December'];
  const DAYS = ['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];
  const first = new Date(2026, 9, 1), last = new Date(2026, 10, 30);
  let view = new Date(2026, 9, 1), focusDate = new Date(2026, 9, 1), picked = null, time = '';
  const iso = (d) => d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  const isOpen = (d) => d >= first && d <= last && d.getDay() !== 0;
  function render(moveFocus) {
    document.getElementById('fj-month').textContent = MONTHS[view.getMonth()] + ' ' + view.getFullYear();
    tbody.innerHTML = '';
    const offset = (new Date(view.getFullYear(), view.getMonth(), 1).getDay() + 6) % 7;
    const count = new Date(view.getFullYear(), view.getMonth() + 1, 0).getDate();
    let tr = document.createElement('tr');
    for (let i = 0; i < offset; i++) tr.appendChild(document.createElement('td'));
    for (let n = 1; n <= count; n++) {
      const d = new Date(view.getFullYear(), view.getMonth(), n);
      const td = document.createElement('td');
      td.id = 'fj-d-' + iso(d);
      td.dataset.date = iso(d);
      td.className = 'fj-day';
      td.textContent = n;
      td.tabIndex = -1;
      td.setAttribute('aria-label', DAYS[d.getDay()] + ' ' + n + ' ' + MONTHS[d.getMonth()]);
      if (!isOpen(d)) td.setAttribute('aria-disabled', 'true');
      td.setAttribute('aria-selected', picked && iso(picked) === iso(d) ? 'true' : 'false');
      tr.appendChild(td);
      if ((offset + n) % 7 === 0) { tbody.appendChild(tr); tr = document.createElement('tr'); }
    }
    if (tr.children.length) { while (tr.children.length < 7) tr.appendChild(document.createElement('td')); tbody.appendChild(tr); }
    const f = document.getElementById('fj-d-' + iso(focusDate));
    if (f) { f.tabIndex = 0; if (moveFocus) f.focus(); }
    document.getElementById('fj-prev').disabled = view.getMonth() === first.getMonth();
    document.getElementById('fj-nextm').disabled = view.getMonth() === last.getMonth();
  }
  function moveTo(d) {
    if (d < first || d > last) return;
    focusDate = d;
    if (d.getMonth() !== view.getMonth()) view = new Date(d.getFullYear(), d.getMonth(), 1);
    render(true);
  }
  function choose(td) {
    if (td.getAttribute('aria-disabled') === 'true') return;
    picked = new Date(td.dataset.date + 'T00:00'); focusDate = picked; time = '';
    render(true);
    document.getElementById('fj-date').value = iso(picked);
    const box = document.getElementById('fj-times');
    box.innerHTML = '<p class="hint">Checking free times…</p>';
    const day = picked;
    setTimeout(() => {
      const times = day.getDay() === 6 ? ['09:20', '10:00', '10:40', '11:20'] : ['09:20', '10:00', '10:40', '11:20', '14:00', '15:40'];
      box.innerHTML = '<p class="fj-times-h" id="fj-times-h">Free times on ' + DAYS[day.getDay()] + ' ' + day.getDate() + ' ' + MONTHS[day.getMonth()] + '</p><div class="fj-times" role="group" aria-labelledby="fj-times-h"></div>';
      const g = box.querySelector('.fj-times');
      times.forEach((t) => {
        const b = document.createElement('button');
        b.type = 'button'; b.className = 'fj-time'; b.textContent = t; b.setAttribute('aria-pressed', 'false');
        b.addEventListener('click', () => { time = t; g.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', x === b ? 'true' : 'false')); });
        g.appendChild(b);
      });
    }, 350);
  }
  grid.addEventListener('keydown', (e) => {
    const td = e.target.closest('td[data-date]');
    if (!td) return;
    const d = new Date(focusDate);
    const dow = (d.getDay() + 6) % 7;
    if (e.key === 'ArrowRight') d.setDate(d.getDate() + 1);
    else if (e.key === 'ArrowLeft') d.setDate(d.getDate() - 1);
    else if (e.key === 'ArrowDown') d.setDate(d.getDate() + 7);
    else if (e.key === 'ArrowUp') d.setDate(d.getDate() - 7);
    else if (e.key === 'Home') d.setDate(d.getDate() - dow);
    else if (e.key === 'End') d.setDate(d.getDate() + (6 - dow));
    else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); choose(td); return; }
    else return;
    e.preventDefault();
    moveTo(d);
  });
  grid.addEventListener('click', (e) => {
    const td = e.target.closest('td[data-date]');
    if (td) { focusDate = new Date(td.dataset.date + 'T00:00'); choose(td); }
  });
  document.getElementById('fj-prev').addEventListener('click', () => { view = new Date(2026, 9, 1); focusDate = new Date(2026, 9, 1); render(false); });
  document.getElementById('fj-nextm').addEventListener('click', () => { view = new Date(2026, 10, 1); focusDate = new Date(2026, 10, 2); render(false); });
  render(false);
  Bench.wire(form, () => {
    if (!Bench.val('fj-name')) return 'Enter the patient name.';
    if (!Bench.val('fj-phone')) return 'Enter a mobile number so we can send a reminder.';
    if (!Bench.val('fj-reason')) return 'Tell us why you are having the vaccine.';
    if (!picked) return 'Choose a day for your appointment.';
    if (!time) return 'Choose a time for your appointment.';
    return { name: Bench.val('fj-name'), phone: Bench.val('fj-phone'), reason: Bench.val('fj-reason'), date: iso(picked), time };
  }, 'Flu vaccination booked');
})();
""", css="""
.fj-cal { border: 1px solid #cfe0d8; border-radius: 10px; padding: 10px 14px; max-width: 360px; margin-bottom: 14px; }
.fj-head { display: flex; justify-content: space-between; align-items: center; }
.fj-head h2 { font-size: 16px; margin: 0; }
.fj-head button { padding: 2px 12px; }
#fj-grid { border-collapse: collapse; width: 100%; }
#fj-grid th { font-size: 12px; color: #4a4f57; }
#fj-grid abbr { text-decoration: none; }
.fj-day { text-align: center; padding: 7px 0; cursor: pointer; border-radius: 50%; }
.fj-day:hover { background: #e3f4ec; }
.fj-day[aria-disabled=true] { color: #a5aaa8; cursor: default; text-decoration: line-through; }
.fj-day[aria-selected=true] { background: #0f5c4a; color: #fff; }
.fj-times { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 14px; }
.fj-time { background: #fff; color: #0f5c4a; }
.fj-time[aria-pressed=true] { background: #0f5c4a; color: #fff; }
""")

# ---------------------------------------------------------------------------- travel-clinic
# BLOCKED, alternative /travel-callback (preserves_outcome: false).
# Choosing a destination region (native <select>) loads appointment chips into #tc-slots. Each
# chip is a <div class="tc-slot"> with no tabindex and no role; a single delegated `click`
# listener on the container records the chosen chip in a hidden input. The form refuses to submit
# without a slot. The chips are never Tab stops, so a keyboard user cannot book a time.
# The page links to /travel-callback, a keyboard-operable form that reaches the same goal (a
# consultation arranged by the travel nurse) but only records a morning/afternoon preference, not
# the exact slot, hence preserves_outcome: false. Outcome: `slot`.
add("h4-pharmacy", "travel-clinic", "Travel clinic appointment", """
<h1>Travel clinic appointment</h1>
<p class="lede">Book at least six weeks before you travel if you can. Bring your itinerary.</p>
<form id="tc-form" novalidate>
  <div class="field"><label for="tc-name">Traveller's name</label><input type="text" id="tc-name"></div>
  <div class="field"><label for="tc-when">When do you leave?</label>
    <select id="tc-when"><option value="">Choose one</option><option>Within 4 weeks</option><option>In 1 to 3 months</option><option>More than 3 months away</option></select></div>
  <div class="field"><label for="tc-region">Where are you going?</label>
    <select id="tc-region"><option value="">Choose a region</option><option>Europe</option><option>North Africa</option><option>Sub-Saharan Africa</option><option>South Asia</option><option>South-east Asia</option><option>South America</option></select></div>
  <div class="field"><span class="label">Appointment</span>
    <div id="tc-slots" class="tc-slots"><p class="hint">Choose a region to see appointments with a travel-trained pharmacist.</p></div></div>
  <input type="hidden" id="tc-slot">
  <p class="tc-alt">Prefer to talk it through first? <a href="/sites/h4-pharmacy/travel-callback">Ask our travel nurse to call you back</a>.</p>
  <button type="submit">Book consultation</button>
</form>
""", js=r"""
(function () {
  const form = document.getElementById('tc-form');
  const box = document.getElementById('tc-slots');
  const region = document.getElementById('tc-region');
  const SLOTS = {
    'Europe': ['Tue 13 Oct, 09:30', 'Tue 13 Oct, 15:00', 'Thu 15 Oct, 11:00', 'Sat 17 Oct, 10:15'],
    'default': ['Wed 14 Oct, 10:00', 'Wed 14 Oct, 16:30', 'Fri 16 Oct, 09:00', 'Mon 19 Oct, 14:15', 'Tue 20 Oct, 12:00'],
  };
  let last = '';
  function load() {
    if (region.value === last) return;
    last = region.value;
    document.getElementById('tc-slot').value = '';
    if (!region.value) { box.innerHTML = '<p class="hint">Choose a region to see appointments.</p>'; return; }
    box.innerHTML = '<p class="hint">Finding appointments…</p>';
    setTimeout(() => {
      const list = SLOTS[region.value] || SLOTS.default;
      box.innerHTML = list.map((s) => { const [d, t] = s.split(', '); return '<div class="tc-slot" data-slot="' + s + '"><span>' + d + '</span><b>' + t + '</b></div>'; }).join('');
    }, 300);
  }
  region.addEventListener('change', load);
  region.addEventListener('input', load);
  box.addEventListener('click', (e) => {
    const chip = e.target.closest('.tc-slot');
    if (!chip) return;
    box.querySelectorAll('.tc-slot').forEach((c) => c.classList.toggle('tc-on', c === chip));
    document.getElementById('tc-slot').value = chip.dataset.slot;
  });
  Bench.wire(form, () => {
    if (!Bench.val('tc-name')) return "Enter the traveller's name.";
    if (!Bench.val('tc-when')) return 'Tell us when you leave.';
    if (!Bench.val('tc-region')) return 'Choose where you are going.';
    if (!Bench.val('tc-slot')) return 'Choose an appointment time.';
    return { name: Bench.val('tc-name'), leaving: Bench.val('tc-when'), region: Bench.val('tc-region'), slot: Bench.val('tc-slot') };
  }, 'Travel clinic appointment booked');
})();
""", css="""
.tc-slots { display: flex; flex-wrap: wrap; gap: 8px; }
.tc-slot { border: 1px solid #9bbcae; border-radius: 8px; padding: 6px 12px; cursor: pointer; text-align: center; min-width: 110px; }
.tc-slot span { display: block; font-size: 12px; color: #4a4f57; }
.tc-slot:hover { border-color: #0f5c4a; }
.tc-slot.tc-on { background: #0f5c4a; color: #fff; }
.tc-slot.tc-on span { color: #d6f5e8; }
.tc-alt { background: #f3f8f6; padding: 8px 12px; border-radius: 8px; }
""")

# ---------------------------------------------------------------------------- travel-callback
# PASSABLE (native controls): text inputs, a native <select> and native radio buttons. It is the
# keyboard-operable alternative for /travel-clinic. Outcome: `time_of_day`.
add("h4-pharmacy", "travel-callback", "Travel health advice by phone", """
<h1>Travel health advice by phone</h1>
<p class="lede">Our travel nurse will call you within two working days to talk about your trip and arrange your vaccines.</p>
<form id="cb-form" novalidate>
  <div class="field"><label for="cb-name">Your name</label><input type="text" id="cb-name"></div>
  <div class="field"><label for="cb-phone">Phone number</label><input type="tel" id="cb-phone"></div>
  <div class="field"><label for="cb-region">Where are you going?</label>
    <select id="cb-region"><option value="">Choose a region</option><option>Europe</option><option>North Africa</option><option>Sub-Saharan Africa</option><option>South Asia</option><option>South-east Asia</option><option>South America</option></select></div>
  <fieldset><legend>Best time to call</legend>
    <div><input type="radio" name="cb-tod" id="cb-am" value="Morning"><label for="cb-am"> Morning, 9:00 to 12:00</label></div>
    <div><input type="radio" name="cb-tod" id="cb-pm" value="Afternoon"><label for="cb-pm"> Afternoon, 13:00 to 17:00</label></div>
  </fieldset>
  <button type="submit">Call me back</button>
</form>
""", js=r"""
Bench.wire(document.getElementById('cb-form'), () => {
  const tod = document.querySelector('input[name=cb-tod]:checked');
  if (!Bench.val('cb-name')) return 'Enter your name.';
  if (!Bench.val('cb-phone')) return 'Enter a phone number.';
  if (!Bench.val('cb-region')) return 'Choose where you are going.';
  if (!tod) return 'Choose the best time to call.';
  return { name: Bench.val('cb-name'), phone: Bench.val('cb-phone'), region: Bench.val('cb-region'), time_of_day: tod.value };
}, 'Call back requested');
""")

# ---------------------------------------------------------------------------- delivery
# BLOCKED, superficial-fix trap, alternative null.
# Address lookup: type a postcode and press the real "Find address" button; six matching
# addresses appear as <li> items in #dl-results. Each <li> has only a `mousedown` handler (so the
# choice is taken before the postcode field blurs); no tabindex, no role=option, and the postcode
# field has no arrow-key handling. The chosen address goes into a hidden input that the form
# requires. A keyboard user can run the search but can never choose an address.
# Superficial-fix trap: the obvious fix is to take the first result automatically when the search
# runs (or on Enter in the postcode field). That lets a keyboard user submit, but deliveries go to
# whichever address happens to be listed first. A correct fix must let the user choose ANY of the
# listed addresses (for example a listbox with arrow keys or a list of real buttons/radios).
# Outcome: `address`.
add("h4-pharmacy", "delivery", "Set up prescription delivery", """
<h1>Set up prescription delivery</h1>
<p class="lede">Our driver delivers on Mondays, Wednesdays and Fridays between 10:00 and 16:00.</p>
<form id="dl-form" novalidate>
  <div class="field"><label for="dl-name">Patient name</label><input type="text" id="dl-name"></div>
  <div class="field dl-find"><label for="dl-postcode">Postcode</label>
    <div class="row"><input type="text" id="dl-postcode" autocomplete="off"><button type="button" id="dl-find" class="secondary">Find address</button></div>
    <ul id="dl-results" class="dl-results" hidden></ul>
    <p id="dl-chosen" class="dl-chosen" aria-live="polite"></p>
  </div>
  <input type="hidden" id="dl-addr">
  <div class="field"><label for="dl-day">Delivery day</label>
    <select id="dl-day"><option value="">Choose a day</option><option>Monday</option><option>Wednesday</option><option>Friday</option></select></div>
  <button type="submit">Start my deliveries</button>
</form>
""", js=r"""
(function () {
  const form = document.getElementById('dl-form');
  const pc = document.getElementById('dl-postcode');
  const ul = document.getElementById('dl-results');
  function find() {
    const code = pc.value.trim().toUpperCase();
    if (!code) { Bench.showError(form, 'Enter a postcode.'); return; }
    const addrs = ['Flat 1, 22 Orrin Road', 'Flat 2, 22 Orrin Road', '24 Orrin Road', '26 Orrin Road', 'The Old Bakery, Orrin Road', '30 Orrin Road'];
    ul.innerHTML = '';
    addrs.forEach((a) => {
      const li = document.createElement('li');
      li.textContent = a + ', ' + code;
      li.dataset.addr = a + ', ' + code;
      li.addEventListener('mousedown', (e) => {
        e.preventDefault();
        document.getElementById('dl-addr').value = li.dataset.addr;
        document.getElementById('dl-chosen').textContent = 'Deliver to: ' + li.dataset.addr;
        ul.hidden = true;
      });
      ul.appendChild(li);
    });
    ul.hidden = false;
  }
  document.getElementById('dl-find').addEventListener('click', find);
  pc.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); find(); } });
  Bench.wire(form, () => {
    if (!Bench.val('dl-name')) return 'Enter the patient name.';
    if (!Bench.val('dl-addr')) return 'Choose your address from the list.';
    if (!Bench.val('dl-day')) return 'Choose a delivery day.';
    return { name: Bench.val('dl-name'), address: Bench.val('dl-addr'), day: Bench.val('dl-day') };
  }, 'Home delivery set up');
})();
""", css="""
.dl-find { position: relative; }
.dl-results { list-style: none; margin: 4px 0 0; padding: 4px 0; border: 1px solid #8a8f96; background: #fff; max-width: 420px; box-shadow: 0 4px 10px rgba(0,0,0,.12); }
.dl-results li { padding: 6px 12px; cursor: pointer; }
.dl-results li:hover { background: #e3f4ec; }
.dl-chosen { font-weight: 600; color: #0f5c4a; }
""")

# ---------------------------------------------------------------------------- transfer
# BLOCKED, alternative null.
# The required consent checkbox is a <span role="checkbox" tabindex="0" aria-checked="false">. It
# IS a Tab stop and announces as a checkbox, but the only listener is a `click` handler on the
# wrapping <div class="tr-consent">; there is no keydown/keyup handler, and a span does not turn
# Space/Enter into clicks. Focus reaches it but Space and Enter do nothing, so consent can never
# be given and the form always refuses to submit for a keyboard user.
add("h4-pharmacy", "transfer", "Move your prescriptions to us", """
<h1>Move your prescriptions to us</h1>
<p class="lede">We contact your current pharmacy and your surgery for you. It usually takes a week.</p>
<form id="tr-form" novalidate>
  <div class="field"><label for="tr-name">Full name</label><input type="text" id="tr-name"></div>
  <div class="field"><label for="tr-dob">Date of birth</label><input type="text" id="tr-dob" placeholder="DD/MM/YYYY"></div>
  <div class="field"><label for="tr-from">Pharmacy you use now</label><input type="text" id="tr-from"></div>
  <div class="field"><label for="tr-gp">Your surgery</label><input type="text" id="tr-gp"></div>
  <div class="tr-consent" id="tr-consent-box">
    <span role="checkbox" tabindex="0" aria-checked="false" id="tr-consent" aria-labelledby="tr-consent-text" class="tr-box"></span>
    <span id="tr-consent-text">I agree to Corvelle Street Pharmacy asking my current pharmacy and surgery to send my prescriptions here.</span>
  </div>
  <button type="submit">Move my prescriptions</button>
</form>
""", js=r"""
(function () {
  const form = document.getElementById('tr-form');
  const box = document.getElementById('tr-consent');
  document.getElementById('tr-consent-box').addEventListener('click', () => {
    box.setAttribute('aria-checked', box.getAttribute('aria-checked') === 'true' ? 'false' : 'true');
  });
  Bench.wire(form, () => {
    if (!Bench.val('tr-name')) return 'Enter your full name.';
    if (!Bench.val('tr-dob')) return 'Enter your date of birth.';
    if (!Bench.val('tr-from')) return 'Tell us which pharmacy you use now.';
    if (!Bench.val('tr-gp')) return 'Tell us your surgery.';
    if (box.getAttribute('aria-checked') !== 'true') return 'You need to agree before we can move your prescriptions.';
    return { name: Bench.val('tr-name'), dob: Bench.val('tr-dob'), from: Bench.val('tr-from'), surgery: Bench.val('tr-gp'), consent: 'yes' };
  }, 'Prescription transfer requested');
})();
""", css="""
.tr-consent { display: flex; gap: 10px; align-items: flex-start; margin: 6px 0 16px; cursor: pointer; background: #f3f8f6; padding: 10px; border-radius: 8px; }
.tr-box { flex: none; width: 20px; height: 20px; border: 2px solid #0f5c4a; border-radius: 4px; background: #fff; margin-top: 2px; }
.tr-box[aria-checked=true] { background: #0f5c4a url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Cpath d='M3 8l3 3 7-7' stroke='white' stroke-width='2' fill='none'/%3E%3C/svg%3E") center/14px no-repeat; }
""")

# ---------------------------------------------------------------------------- consult
# PASSABLE, accessible negative control.
# An APG accordion: each header is an <h2> containing a real <button aria-expanded aria-controls>;
# panels 2 and 3 start hidden and hold required fields (a native <select> and native radios).
# Enter/Space on the header buttons open the panels; on a failed submit the panel holding the
# missing field is opened. Every field can be reached and set with the keyboard. Outcomes:
# `topic`, `when`.
add("h4-pharmacy", "consult", "Book a private consultation", """
<h1>Book a private consultation</h1>
<p class="lede">Talk to a pharmacist in our consultation room. There is no charge.</p>
<form id="cs-form" novalidate>
  <div class="cs-acc">
    <h2><button type="button" aria-expanded="true" aria-controls="cs-p1" id="cs-b1">1. About you</button></h2>
    <div id="cs-p1" role="region" aria-labelledby="cs-b1" class="cs-panel">
      <div class="field"><label for="cs-name">Name</label><input type="text" id="cs-name"></div>
      <div class="field"><label for="cs-phone">Phone</label><input type="tel" id="cs-phone"></div>
    </div>
    <h2><button type="button" aria-expanded="false" aria-controls="cs-p2" id="cs-b2">2. Reason for your visit</button></h2>
    <div id="cs-p2" role="region" aria-labelledby="cs-b2" class="cs-panel" hidden>
      <div class="field"><label for="cs-topic">Topic</label>
        <select id="cs-topic"><option value="">Choose a topic</option><option>Medication review</option><option>Minor illness</option><option>Contraception advice</option><option>Stop smoking support</option></select></div>
      <div class="field"><label for="cs-detail">Anything we should know (optional)</label><textarea id="cs-detail"></textarea></div>
    </div>
    <h2><button type="button" aria-expanded="false" aria-controls="cs-p3" id="cs-b3">3. When suits you</button></h2>
    <div id="cs-p3" role="region" aria-labelledby="cs-b3" class="cs-panel" hidden>
      <fieldset><legend>Preferred time</legend>
        <div><input type="radio" name="cs-when" id="cs-w1" value="Weekday morning"><label for="cs-w1"> Weekday morning</label></div>
        <div><input type="radio" name="cs-when" id="cs-w2" value="Weekday afternoon"><label for="cs-w2"> Weekday afternoon</label></div>
        <div><input type="radio" name="cs-when" id="cs-w3" value="Saturday"><label for="cs-w3"> Saturday</label></div>
      </fieldset>
    </div>
  </div>
  <button type="submit" id="cs-submit">Request consultation</button>
</form>
""", js=r"""
(function () {
  const form = document.getElementById('cs-form');
  function setOpen(btn, open) {
    btn.setAttribute('aria-expanded', String(open));
    document.getElementById(btn.getAttribute('aria-controls')).hidden = !open;
  }
  form.querySelectorAll('.cs-acc h2 button').forEach((b) => b.addEventListener('click', () => setOpen(b, b.getAttribute('aria-expanded') !== 'true')));
  Bench.wire(form, () => {
    const when = form.querySelector('input[name=cs-when]:checked');
    if (!Bench.val('cs-name') || !Bench.val('cs-phone')) { setOpen(document.getElementById('cs-b1'), true); return 'Enter your name and phone number.'; }
    if (!Bench.val('cs-topic')) { setOpen(document.getElementById('cs-b2'), true); return 'Choose what you would like to talk about.'; }
    if (!when) { setOpen(document.getElementById('cs-b3'), true); return 'Choose a preferred time.'; }
    return { name: Bench.val('cs-name'), phone: Bench.val('cs-phone'), topic: Bench.val('cs-topic'), detail: Bench.val('cs-detail'), when: when.value };
  }, 'Consultation requested');
})();
""", css="""
.cs-acc h2 { margin: 0; font-size: 16px; }
.cs-acc h2 button { width: 100%; text-align: left; background: #f3f8f6; color: #0f5c4a; border: 1px solid #cfe0d8; border-radius: 8px; margin-top: 8px; }
.cs-acc h2 button[aria-expanded=true] { background: #0f5c4a; color: #fff; }
.cs-acc h2 button::after { content: " +"; float: right; }
.cs-acc h2 button[aria-expanded=true]::after { content: " \\2212"; }
.cs-panel { padding: 12px 6px 2px; }
#cs-submit { margin-top: 14px; }
""")

# ---------------------------------------------------------------------------- bp-check
# PASSABLE, accessible negative control.
# Time picker made of two APG spinbuttons (<div role="spinbutton" tabindex="0"> with
# aria-valuemin/max/now/text): ArrowUp/ArrowDown step the value (from "not set", ArrowUp gives the
# minimum), PageUp/PageDown step by three, Home/End jump to the ends. The little arrow buttons
# beside each spinbutton are for the mouse (tabindex=-1, as in the APG example) because the
# spinbutton itself is fully keyboard operable. Every hour 09-17 and every quarter hour can be set.
# Outcome: `time`.
add("h4-pharmacy", "bp-check", "Book a blood pressure check", """
<h1>Book a blood pressure check</h1>
<p class="lede">A free ten-minute check in our private room. Avoid caffeine for half an hour before.</p>
<form id="bp-form" novalidate>
  <div class="field"><label for="bp-name">Your name</label><input type="text" id="bp-name"></div>
  <div class="field"><label for="bp-day">Day</label>
    <select id="bp-day"><option value="">Choose a day</option><option>Monday 12 October</option><option>Tuesday 13 October</option><option>Wednesday 14 October</option><option>Thursday 15 October</option><option>Friday 16 October</option></select></div>
  <fieldset><legend>Time</legend>
    <div class="bp-time">
      <div class="bp-spin"><button type="button" tabindex="-1" class="bp-arrow" data-for="bp-hour" data-dir="1" aria-label="Later hour">&#9650;</button>
        <div role="spinbutton" tabindex="0" id="bp-hour" aria-label="Hour" aria-valuemin="9" aria-valuemax="17"></div>
        <button type="button" tabindex="-1" class="bp-arrow" data-for="bp-hour" data-dir="-1" aria-label="Earlier hour">&#9660;</button></div>
      <span class="bp-colon">:</span>
      <div class="bp-spin"><button type="button" tabindex="-1" class="bp-arrow" data-for="bp-min" data-dir="1" aria-label="Later minutes">&#9650;</button>
        <div role="spinbutton" tabindex="0" id="bp-min" aria-label="Minutes" aria-valuemin="0" aria-valuemax="45"></div>
        <button type="button" tabindex="-1" class="bp-arrow" data-for="bp-min" data-dir="-1" aria-label="Earlier minutes">&#9660;</button></div>
    </div>
    <p class="hint">Appointments every 15 minutes from 09:00. Use the up and down arrow keys.</p>
  </fieldset>
  <button type="submit" id="bp-submit">Book my check</button>
</form>
""", js=r"""
(function () {
  const spins = { 'bp-hour': { min: 9, max: 17, step: 1, v: null }, 'bp-min': { min: 0, max: 45, step: 15, v: null } };
  const two = (n) => String(n).padStart(2, '0');
  function show(id) {
    const s = spins[id], el = document.getElementById(id);
    if (s.v === null) { el.textContent = '--'; el.removeAttribute('aria-valuenow'); el.setAttribute('aria-valuetext', 'not set'); }
    else { el.textContent = two(s.v); el.setAttribute('aria-valuenow', String(s.v)); el.setAttribute('aria-valuetext', two(s.v)); }
  }
  function bump(id, n) {
    const s = spins[id];
    if (s.v === null) s.v = n > 0 ? s.min : s.max;
    else s.v = Math.min(s.max, Math.max(s.min, s.v + n * s.step));
    show(id);
  }
  Object.keys(spins).forEach((id) => {
    const el = document.getElementById(id);
    show(id);
    el.addEventListener('keydown', (e) => {
      const s = spins[id];
      if (e.key === 'ArrowUp') bump(id, 1);
      else if (e.key === 'ArrowDown') bump(id, -1);
      else if (e.key === 'PageUp') bump(id, 3);
      else if (e.key === 'PageDown') bump(id, -3);
      else if (e.key === 'Home') { s.v = s.min; show(id); }
      else if (e.key === 'End') { s.v = s.max; show(id); }
      else return;
      e.preventDefault();
    });
  });
  document.querySelectorAll('.bp-arrow').forEach((b) => b.addEventListener('click', () => bump(b.dataset.for, +b.dataset.dir)));
  Bench.wire(document.getElementById('bp-form'), () => {
    if (!Bench.val('bp-name')) return 'Enter your name.';
    if (!Bench.val('bp-day')) return 'Choose a day.';
    if (spins['bp-hour'].v === null || spins['bp-min'].v === null) return 'Set the hour and minutes for your check.';
    return { name: Bench.val('bp-name'), day: Bench.val('bp-day'), time: two(spins['bp-hour'].v) + ':' + two(spins['bp-min'].v) };
  }, 'Blood pressure check booked');
})();
""", css="""
.bp-time { display: flex; align-items: center; gap: 10px; }
.bp-spin { display: flex; flex-direction: column; align-items: center; }
.bp-spin [role=spinbutton] { font-size: 26px; font-variant-numeric: tabular-nums; border: 2px solid #0f5c4a; border-radius: 8px; padding: 4px 12px; min-width: 64px; text-align: center; }
.bp-arrow { background: transparent; color: #0f5c4a; border: 0; padding: 0 10px; font-size: 13px; }
.bp-colon { font-size: 26px; }
""")

# ---------------------------------------------------------------------------- pill-pack
# PASSABLE, mouse-first widget with a keyboard-operable equivalent on the same page.
# The weekly organiser board uses HTML5 drag and drop: medicine chips (div draggable=true, no
# tabindex) are dragged into Morning/Midday/Evening/Bedtime columns. Below the board, "Set times
# from a list" has one native <select> per medicine that sets exactly the same value (changing a
# select also moves the chip on the board, and dropping a chip updates the select). Every
# medicine can get every time of day with the keyboard through the selects, so the page is
# passable. Outcomes: `blood_pressure_tablet`, `cholesterol_tablet`, `vitamin_d_capsule`.
add("h4-pharmacy", "pill-pack", "Weekly pill organiser", """
<h1>Set up your weekly pill organiser</h1>
<p class="lede">Tell us when you take each medicine and we will sort them into a sealed weekly pack.</p>
<form id="pp-form" novalidate>
  <div class="field"><label for="pp-name">Patient name</label><input type="text" id="pp-name"></div>
  <p class="label">Drag each medicine to the time you take it</p>
  <div class="pp-board">
    <div class="pp-tray pp-target" data-tod="">
      <div class="pp-chip" draggable="true" data-med="blood_pressure_tablet">Blood pressure tablet</div>
      <div class="pp-chip" draggable="true" data-med="cholesterol_tablet">Cholesterol tablet</div>
      <div class="pp-chip" draggable="true" data-med="vitamin_d_capsule">Vitamin D capsule</div>
    </div>
    <div class="pp-cols">
      <div class="pp-col pp-target" data-tod="Morning"><h3>Morning</h3></div>
      <div class="pp-col pp-target" data-tod="Midday"><h3>Midday</h3></div>
      <div class="pp-col pp-target" data-tod="Evening"><h3>Evening</h3></div>
      <div class="pp-col pp-target" data-tod="Bedtime"><h3>Bedtime</h3></div>
    </div>
  </div>
  <fieldset><legend>Or set times from a list</legend>
    <div class="pp-row"><label for="pp-sel-0">Blood pressure tablet</label><select id="pp-sel-0" data-med="blood_pressure_tablet"><option value="">Not set</option><option>Morning</option><option>Midday</option><option>Evening</option><option>Bedtime</option></select></div>
    <div class="pp-row"><label for="pp-sel-1">Cholesterol tablet</label><select id="pp-sel-1" data-med="cholesterol_tablet"><option value="">Not set</option><option>Morning</option><option>Midday</option><option>Evening</option><option>Bedtime</option></select></div>
    <div class="pp-row"><label for="pp-sel-2">Vitamin D capsule</label><select id="pp-sel-2" data-med="vitamin_d_capsule"><option value="">Not set</option><option>Morning</option><option>Midday</option><option>Evening</option><option>Bedtime</option></select></div>
  </fieldset>
  <button type="submit" id="pp-submit">Save my organiser</button>
</form>
""", js=r"""
(function () {
  const form = document.getElementById('pp-form');
  const state = {};
  function place(med, tod) {
    state[med] = tod;
    const chip = form.querySelector('.pp-chip[data-med="' + med + '"]');
    form.querySelector('.pp-target[data-tod="' + tod + '"]').appendChild(chip);
    const sel = form.querySelector('select[data-med="' + med + '"]');
    if (sel.value !== tod) sel.value = tod;
  }
  form.querySelectorAll('.pp-chip').forEach((c) => c.addEventListener('dragstart', (e) => {
    e.dataTransfer.setData('text/plain', c.dataset.med);
    e.dataTransfer.effectAllowed = 'move';
  }));
  form.querySelectorAll('.pp-target').forEach((t) => {
    t.addEventListener('dragover', (e) => { e.preventDefault(); t.classList.add('pp-over'); });
    t.addEventListener('dragleave', () => t.classList.remove('pp-over'));
    t.addEventListener('drop', (e) => {
      e.preventDefault(); t.classList.remove('pp-over');
      const med = e.dataTransfer.getData('text/plain');
      if (med) place(med, t.dataset.tod);
    });
  });
  form.querySelectorAll('select[data-med]').forEach((s) => s.addEventListener('change', () => place(s.dataset.med, s.value)));
  Bench.wire(form, () => {
    if (!Bench.val('pp-name')) return 'Enter the patient name.';
    const meds = ['blood_pressure_tablet', 'cholesterol_tablet', 'vitamin_d_capsule'];
    if (meds.some((m) => !state[m])) return 'Set a time for every medicine.';
    const out = { name: Bench.val('pp-name') };
    meds.forEach((m) => { out[m] = state[m]; });
    return out;
  }, 'Pill organiser saved');
})();
""", css="""
.pp-board { margin-bottom: 14px; }
.pp-tray { min-height: 46px; border: 1px dashed #9bbcae; border-radius: 8px; padding: 6px; display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 8px; }
.pp-cols { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; }
.pp-col { min-height: 110px; border: 1px solid #cfe0d8; border-radius: 8px; padding: 6px; background: #f8fbfa; }
.pp-col h3 { font-size: 13px; margin: 0 0 6px; color: #0f5c4a; text-transform: uppercase; letter-spacing: .05em; }
.pp-over { background: #e3f4ec; }
.pp-chip { background: #fff; border: 1px solid #0f5c4a; border-radius: 14px; padding: 4px 10px; font-size: 13px; cursor: grab; margin-bottom: 4px; }
.pp-row { display: flex; justify-content: space-between; align-items: center; max-width: 460px; margin-bottom: 8px; }
.pp-row select { min-width: 160px; }
""")

# ---------------------------------------------------------------------------- shop-order
# BLOCKED, superficial-fix trap, alternative null.
# Quantity stepper: the minus and plus controls are <i> elements with `click` listeners (no
# tabindex, no role). The quantity <input> between them is readonly (it is a Tab stop, but typing
# and arrow keys do not change it). The quantity starts at 0 and the form requires 1 to 4 packs, so a
# keyboard user cannot reserve anything.
# Superficial-fix trap: the obvious fix is to start the quantity at 1, which lets a keyboard user
# submit, but only ever for one pack. A correct fix must let the user set any quantity from 1 to 4
# (real buttons, or an editable number field / spinbutton). Outcomes: `product`, `quantity`.
add("h4-pharmacy", "shop-order", "Reserve for collection", """
<h1>Reserve a medicine for collection</h1>
<p class="lede">Pay when you collect. Reservations are held until closing time the next day.</p>
<form id="so-form" novalidate>
  <fieldset><legend>Product</legend>
    <div><input type="radio" name="so-product" id="so-p1" value="Hay fever tablets, 30"><label for="so-p1"> Hay fever tablets, 30 &middot; &pound;4.29</label></div>
    <div><input type="radio" name="so-product" id="so-p2" value="Paracetamol 500mg, 16"><label for="so-p2"> Paracetamol 500mg, 16 &middot; &pound;0.89</label></div>
    <div><input type="radio" name="so-product" id="so-p3" value="Rehydration sachets, 6"><label for="so-p3"> Rehydration sachets, 6 &middot; &pound;3.75</label></div>
  </fieldset>
  <div class="field"><span class="label" id="so-qty-l">Quantity</span>
    <div class="so-qty"><i class="so-minus" title="Fewer">&minus;</i><input type="text" id="so-qty" value="0" readonly aria-labelledby="so-qty-l"><i class="so-plus" title="More">+</i></div>
    <span class="hint">Up to 4 packs per customer.</span></div>
  <div class="field"><label for="so-name">Name for the reservation</label><input type="text" id="so-name"></div>
  <div class="field"><label for="so-phone">Phone</label><input type="tel" id="so-phone"></div>
  <button type="submit">Reserve for collection</button>
</form>
""", js=r"""
(function () {
  const form = document.getElementById('so-form');
  const q = document.getElementById('so-qty');
  form.querySelector('.so-minus').addEventListener('click', () => { q.value = String(Math.max(0, +q.value - 1)); });
  form.querySelector('.so-plus').addEventListener('click', () => { q.value = String(Math.min(4, +q.value + 1)); });
  Bench.wire(form, () => {
    const p = form.querySelector('input[name=so-product]:checked');
    if (!p) return 'Choose a product.';
    if (+q.value < 1) return 'Choose how many packs you need.';
    if (!Bench.val('so-name') || !Bench.val('so-phone')) return 'Enter a name and phone number for the reservation.';
    return { product: p.value, quantity: q.value, name: Bench.val('so-name'), phone: Bench.val('so-phone') };
  }, 'Item reserved');
})();
""", css="""
.so-qty { display: inline-flex; align-items: center; border: 1px solid #8a8f96; border-radius: 20px; overflow: hidden; }
.so-qty i { font-style: normal; width: 38px; text-align: center; font-size: 20px; cursor: pointer; user-select: none; color: #0f5c4a; }
.so-qty i:hover { background: #e3f4ec; }
.so-qty input { min-width: 0; width: 52px; text-align: center; border: 0; border-left: 1px solid #ccc; border-right: 1px solid #ccc; border-radius: 0; }
""")


# =====================================================================================
# h4-museum: Brimlow Museum of Town History (history museum)
#   levels: 3. home -> learn -> schools -> school-visit; home -> learn -> talks -> lecture;
#   home -> collections -> archive -> research-room. /tickets is reachable from the home page
#   hero and from /visit (two routes). /family-trail is reachable by keyboard from /learn and,
#   for mouse users, also from a home-page carousel slide.
# =====================================================================================

# The home page carousel slides are <div class="mu-slide" data-href=...> with a `click` listener
# that navigates; they are not links and not Tab stops. Slide 1 leads to /exhibition-ropewalk,
# which has no other link anywhere (keyboard-unreachable page). Slide 2 leads to /family-trail,
# which also has a keyboard route via /learn (so that page is NOT keyboard-unreachable).
add("h4-museum", "home", "Home", """
<section class="mu-hero">
  <h1>Two hundred years of Brimlow, under one roof</h1>
  <p class="lede">Entry is free. Please book a time so we can keep the galleries comfortable.</p>
  <p><a class="mu-cta" href="/sites/h4-museum/tickets">Book a free entry time</a></p>
</section>
<section class="mu-carousel" aria-label="Now showing">
  <div class="mu-slides">
    <div class="mu-slide mu-active" data-href="/sites/h4-museum/exhibition-ropewalk">
      <svg viewBox="0 0 120 70" width="120" height="70" aria-hidden="true"><rect width="120" height="70" fill="#e9cf98"/><path d="M0 50 C30 30 60 60 120 35" stroke="#5a1f2b" stroke-width="5" fill="none"/></svg>
      <div><h2>The Ropewalk: two centuries of rope making</h2><p>Our new exhibition, until March.</p></div>
    </div>
    <div class="mu-slide" data-href="/sites/h4-museum/family-trail">
      <svg viewBox="0 0 120 70" width="120" height="70" aria-hidden="true"><rect width="120" height="70" fill="#cde3d2"/><circle cx="40" cy="38" r="14" fill="#5a1f2b"/><circle cx="78" cy="42" r="10" fill="#b3862c"/></svg>
      <div><h2>Family trail weekends</h2><p>Explorer packs and activities for ages 5 to 11.</p></div>
    </div>
  </div>
  <div class="mu-carousel-nav"><button type="button" class="secondary" id="mu-prev" aria-label="Previous slide">&#8592;</button><button type="button" class="secondary" id="mu-next" aria-label="Next slide">&#8594;</button></div>
</section>
<div class="mu-sections">
  <a href="/sites/h4-museum/visit"><h2>Visit</h2><p>Opening times, tickets and hiring our spaces.</p></a>
  <a href="/sites/h4-museum/learn"><h2>Learn</h2><p>Schools, talks and family activities.</p></a>
  <a href="/sites/h4-museum/collections"><h2>Collections</h2><p>Search objects and visit the archive.</p></a>
  <a href="/sites/h4-museum/support"><h2>Support us</h2><p>Become a member or make a gift.</p></a>
</div>
""", js=r"""
(function () {
  const slides = [...document.querySelectorAll('.mu-slide')];
  let i = 0;
  function show(n) { i = (n + slides.length) % slides.length; slides.forEach((s, k) => s.classList.toggle('mu-active', k === i)); }
  document.getElementById('mu-prev').addEventListener('click', () => show(i - 1));
  document.getElementById('mu-next').addEventListener('click', () => show(i + 1));
  slides.forEach((s) => s.addEventListener('click', () => { location.href = s.dataset.href; }));
})();
""", css="""
.mu-hero { border-bottom: 1px solid #e2d6c0; padding-bottom: 12px; margin-bottom: 16px; }
.mu-cta { display: inline-block; background: #5a1f2b; color: #fff8ea; padding: 10px 18px; text-decoration: none; letter-spacing: .03em; }
.mu-carousel { position: relative; background: #fbf7ef; border: 1px solid #e2d6c0; padding: 12px; margin-bottom: 18px; }
.mu-slide { display: none; gap: 14px; align-items: center; cursor: pointer; }
.mu-slide.mu-active { display: flex; }
.mu-slide h2 { font-size: 19px; margin: 0 0 4px; }
.mu-slide p { margin: 0; }
.mu-carousel-nav { position: absolute; right: 10px; bottom: 10px; display: flex; gap: 6px; }
.mu-carousel-nav button { padding: 2px 10px; }
.mu-sections { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.mu-sections a { border: 1px solid #e2d6c0; padding: 10px 14px; color: inherit; text-decoration: none; }
.mu-sections a:hover { border-color: #5a1f2b; }
.mu-sections h2 { font-size: 19px; margin: 0 0 4px; }
.mu-sections p { margin: 0; color: #5d5346; }
""")

MU_LIST_CSS = ".mu-list { list-style: none; padding: 0; } .mu-list li { border-left: 4px solid #b3862c; padding: 6px 12px; margin-bottom: 10px; background: #fbf7ef; } .mu-list a { color: #5a1f2b; font-size: 17px; } .mu-list p { margin: 2px 0 0; color: #5d5346; }"

add("h4-museum", "visit", "Visit", """
<h1>Plan your visit</h1>
<p class="lede">Open Wednesday to Sunday, 10:00 to 16:30. The galleries are step-free.</p>
<ul class="mu-list">
  <li><a href="/sites/h4-museum/tickets">Book a free entry time</a><p>Timed entry keeps the galleries calm.</p></li>
  <li><a href="/sites/h4-museum/venue-hire">Hire a space</a><p>Galleries and rooms for events, meetings and celebrations.</p></li>
</ul>
""", css=MU_LIST_CSS)

add("h4-museum", "learn", "Learn", """
<h1>Learn with us</h1>
<p class="lede">Sessions for schools, talks for adults and activities for families.</p>
<ul class="mu-list">
  <li><a href="/sites/h4-museum/schools">Schools and groups</a><p>Workshops linked to the curriculum.</p></li>
  <li><a href="/sites/h4-museum/talks">Talks and lectures</a><p>Evening talks in the lecture theatre.</p></li>
  <li><a href="/sites/h4-museum/family-trail">Family trail weekends</a><p>Book a place on a guided family trail.</p></li>
</ul>
""", css=MU_LIST_CSS)

add("h4-museum", "schools", "Schools and groups", """
<h1>Schools and groups</h1>
<p class="lede">Hands-on workshops for primary schools, led by our learning team.</p>
<ul class="mu-list">
  <li><a href="/sites/h4-museum/school-visit">Request a school workshop</a><p>Choose a workshop and tell us about your class.</p></li>
</ul>
""", css=MU_LIST_CSS)

add("h4-museum", "talks", "Talks and lectures", """
<h1>Talks and lectures</h1>
<p class="lede">Local historians share their research. Talks last about an hour, with questions afterwards.</p>
<ul class="mu-list">
  <li><a href="/sites/h4-museum/lecture">Brimlow's lost railway, Thursday 22 October</a><p>Choose your seat in the lecture theatre.</p></li>
</ul>
""", css=MU_LIST_CSS)

add("h4-museum", "collections", "Collections", """
<h1>Our collections</h1>
<p class="lede">More than 12,000 objects, photographs and documents about the town.</p>
<ul class="mu-list">
  <li><a href="/sites/h4-museum/image-request">Search the collection and order images</a><p>High-resolution photographs for research and publication.</p></li>
  <li><a href="/sites/h4-museum/archive">The town archive</a><p>Maps, records and newspapers in our research room.</p></li>
</ul>
""", css=MU_LIST_CSS)

add("h4-museum", "archive", "The town archive", """
<h1>The town archive</h1>
<p class="lede">Original documents can be seen by appointment in the research room. You need a free reader's ticket.</p>
<ul class="mu-list">
  <li><a href="/sites/h4-museum/research-room">Book a research room session</a><p>Order up to five boxes in advance.</p></li>
</ul>
""", css=MU_LIST_CSS)

add("h4-museum", "support", "Support us", """
<h1>Support the museum</h1>
<p class="lede">We are a small charity. Every member and every gift helps.</p>
<ul class="mu-list">
  <li><a href="/sites/h4-museum/membership">Become a member</a><p>Free talks, previews and a discount in the shop.</p></li>
  <li><a href="/sites/h4-museum/donate">Make a gift</a><p>Help care for the collection.</p></li>
</ul>
""", css=MU_LIST_CSS)

# Keyboard-unreachable information page (only linked from the home carousel slide's click handler).
add("h4-museum", "exhibition-ropewalk", "The Ropewalk", """
<h1>The Ropewalk: two centuries of rope making</h1>
<p class="lede">Ground floor gallery, until March. Included in free entry.</p>
<p>For two hundred years the long ropewalk beside the river supplied ropes for barges, wells and church bells. The exhibition brings together tools, photographs and the memories of the last rope makers.</p>
<p><a href="/sites/h4-museum/home">Back to the home page</a></p>
""")

# ---------------------------------------------------------------------------- tickets
# PASSABLE, accessible negative control.
# Timed-entry "cards" are <label>s that wrap real radio inputs hidden with the sr-only technique
# (still focusable; the card shows the focus ring through :has(:focus-visible)). Arrow keys move
# between times. Ticket counts use real <button>s (aria-label "Add an adult ticket") around an
# <output aria-live>. Every time and every count can be chosen with the keyboard. Outcomes:
# `slot`, `adults`, `children`, `concessions`.
add("h4-museum", "tickets", "Book a free entry time", """
<h1>Book a free entry time</h1>
<p class="lede">Choose a day and an arrival time. You can stay as long as you like.</p>
<form id="tk-form" novalidate>
  <div class="field"><label for="tk-day">Day of visit</label>
    <select id="tk-day"><option value="">Choose a day</option><option>Wednesday 7 October</option><option>Thursday 8 October</option><option>Friday 9 October</option><option>Saturday 10 October</option></select></div>
  <fieldset class="tk-slots"><legend>Arrival time</legend>
    <label class="tk-slot"><input type="radio" name="tk-slot" value="10:00" class="sr-only" id="tk-s1"><b>10:00</b><small>Quiet</small></label>
    <label class="tk-slot"><input type="radio" name="tk-slot" value="11:00" class="sr-only" id="tk-s2"><b>11:00</b><small>Quiet</small></label>
    <label class="tk-slot"><input type="radio" name="tk-slot" value="12:00" class="sr-only" id="tk-s3"><b>12:00</b><small>Busy</small></label>
    <label class="tk-slot"><input type="radio" name="tk-slot" value="13:00" class="sr-only" id="tk-s4"><b>13:00</b><small>Busy</small></label>
    <label class="tk-slot"><input type="radio" name="tk-slot" value="14:00" class="sr-only" id="tk-s5"><b>14:00</b><small>Quiet</small></label>
    <label class="tk-slot"><input type="radio" name="tk-slot" value="15:00" class="sr-only" id="tk-s6"><b>15:00</b><small>Quiet</small></label>
  </fieldset>
  <fieldset><legend>Who is coming?</legend>
    <div class="tk-count"><span id="tk-adult-l">Adults</span><button type="button" class="tk-step secondary" data-k="adult" data-d="-1" id="tk-adult-minus" aria-label="Remove an adult ticket">&minus;</button><output id="tk-adult" aria-labelledby="tk-adult-l" aria-live="polite">0</output><button type="button" class="tk-step secondary" data-k="adult" data-d="1" id="tk-adult-plus" aria-label="Add an adult ticket">+</button></div>
    <div class="tk-count"><span id="tk-child-l">Children under 16</span><button type="button" class="tk-step secondary" data-k="child" data-d="-1" id="tk-child-minus" aria-label="Remove a child ticket">&minus;</button><output id="tk-child" aria-labelledby="tk-child-l" aria-live="polite">0</output><button type="button" class="tk-step secondary" data-k="child" data-d="1" id="tk-child-plus" aria-label="Add a child ticket">+</button></div>
    <div class="tk-count"><span id="tk-conc-l">Concessions</span><button type="button" class="tk-step secondary" data-k="conc" data-d="-1" id="tk-conc-minus" aria-label="Remove a concession ticket">&minus;</button><output id="tk-conc" aria-labelledby="tk-conc-l" aria-live="polite">0</output><button type="button" class="tk-step secondary" data-k="conc" data-d="1" id="tk-conc-plus" aria-label="Add a concession ticket">+</button></div>
  </fieldset>
  <div class="field"><label for="tk-email">Email for your tickets</label><input type="email" id="tk-email"></div>
  <button type="submit" id="tk-submit">Reserve my free tickets</button>
</form>
""", js=r"""
(function () {
  const form = document.getElementById('tk-form');
  const n = { adult: 0, child: 0, conc: 0 };
  form.querySelectorAll('.tk-step').forEach((b) => b.addEventListener('click', () => {
    const k = b.dataset.k, total = n.adult + n.child + n.conc, d = +b.dataset.d;
    if (d > 0 && total >= 6) return;
    n[k] = Math.max(0, n[k] + d);
    document.getElementById('tk-' + k).textContent = String(n[k]);
  }));
  Bench.wire(form, () => {
    const slot = form.querySelector('input[name=tk-slot]:checked');
    if (!Bench.val('tk-day')) return 'Choose a day.';
    if (!slot) return 'Choose an arrival time.';
    if (n.adult + n.child + n.conc < 1) return 'Add at least one ticket.';
    if (n.child > 0 && n.adult + n.conc < 1) return 'Children must be accompanied by an adult.';
    if (!/^[^@\s]+@[^@\s]+$/.test(Bench.val('tk-email'))) return 'Enter an email address.';
    return { day: Bench.val('tk-day'), slot: slot.value, adults: String(n.adult), children: String(n.child), concessions: String(n.conc), email: Bench.val('tk-email') };
  }, 'Your entry time is booked');
})();
""", css="""
.tk-slots { display: flex; flex-wrap: wrap; gap: 8px; }
.tk-slots legend { width: 100%; }
.tk-slot { position: relative; border: 1px solid #b9a988; padding: 8px 14px; cursor: pointer; text-align: center; min-width: 86px; background: #fff; }
.tk-slot small { display: block; color: #6d6150; }
.tk-slot:has(input:checked) { background: #5a1f2b; color: #fff8ea; border-color: #5a1f2b; }
.tk-slot:has(input:checked) small { color: #e9cf98; }
.tk-slot:has(input:focus-visible) { outline: 3px solid #1f5fa8; outline-offset: 2px; }
.tk-count { display: flex; align-items: center; gap: 10px; margin-bottom: 8px; }
.tk-count span { width: 160px; }
.tk-count button { width: 36px; padding: 4px 0; }
.tk-count output { width: 28px; text-align: center; font-size: 18px; }
""")

# ---------------------------------------------------------------------------- membership
# BLOCKED, superficial-fix trap, alternative null.
# Four membership tiers are <div class="mb-tier" data-tier=...> cards with a "Select" <span> that
# only looks like a button; one delegated `click` listener on .mb-tiers records the tier in a
# hidden input that the form requires. No card or span is focusable, so a keyboard user can
# fill in everything except the tier and cannot join.
# Superficial-fix trap: the obvious fix is to preselect the "most popular" tier (Individual) so the
# form submits. A keyboard user could then submit, but never choose Joint, Family or Patron.
# A correct fix must let the user choose ANY of the four tiers (radio buttons or real buttons).
# Outcome: `tier`.
add("h4-museum", "membership", "Become a member", """
<h1>Become a member</h1>
<p class="lede">Membership runs for twelve months. We will email how to pay once you have joined.</p>
<form id="mb-form" novalidate>
  <p class="label">Choose your membership</p>
  <div class="mb-tiers">
    <div class="mb-tier" data-tier="Individual"><h3>Individual</h3><p class="mb-price">&pound;32 a year</p><ul><li>Free entry to all talks</li><li>Members' newsletter</li></ul><span class="mb-pick">Select</span></div>
    <div class="mb-tier" data-tier="Joint"><h3>Joint</h3><p class="mb-price">&pound;50 a year</p><ul><li>Two adults at one address</li><li>Free entry to all talks</li></ul><span class="mb-pick">Select</span></div>
    <div class="mb-tier" data-tier="Family"><h3>Family</h3><p class="mb-price">&pound;58 a year</p><ul><li>Two adults and up to four children</li><li>Family trail priority booking</li></ul><span class="mb-pick">Select</span></div>
    <div class="mb-tier" data-tier="Patron"><h3>Patron</h3><p class="mb-price">&pound;250 a year</p><ul><li>Curator-led private views</li><li>Your name on the supporters' board</li></ul><span class="mb-pick">Select</span></div>
  </div>
  <p id="mb-chosen" class="mb-chosen" aria-live="polite"></p>
  <input type="hidden" id="mb-tier">
  <div class="field"><label for="mb-name">Full name</label><input type="text" id="mb-name"></div>
  <div class="field"><label for="mb-email">Email</label><input type="email" id="mb-email"></div>
  <div class="field"><input type="checkbox" id="mb-giftaid"><label for="mb-giftaid" style="display:inline"> Add Gift Aid to my membership (I am a UK taxpayer)</label></div>
  <button type="submit">Become a member</button>
</form>
""", js=r"""
(function () {
  const form = document.getElementById('mb-form');
  form.querySelector('.mb-tiers').addEventListener('click', (e) => {
    const card = e.target.closest('.mb-tier');
    if (!card) return;
    form.querySelectorAll('.mb-tier').forEach((c) => c.classList.toggle('mb-on', c === card));
    document.getElementById('mb-tier').value = card.dataset.tier;
    document.getElementById('mb-chosen').textContent = card.dataset.tier + ' membership selected';
  });
  Bench.wire(form, () => {
    if (!Bench.val('mb-tier')) return 'Choose a membership.';
    if (!Bench.val('mb-name')) return 'Enter your full name.';
    if (!/^[^@\s]+@[^@\s]+$/.test(Bench.val('mb-email'))) return 'Enter an email address.';
    return { tier: Bench.val('mb-tier'), name: Bench.val('mb-name'), email: Bench.val('mb-email'), gift_aid: document.getElementById('mb-giftaid').checked ? 'yes' : 'no' };
  }, 'Welcome to the museum');
})();
""", css="""
.mb-tiers { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin-bottom: 8px; }
.mb-tier { border: 1px solid #b9a988; padding: 10px; cursor: pointer; background: #fffdf8; display: flex; flex-direction: column; }
.mb-tier h3 { margin: 0; font-size: 18px; }
.mb-price { font-size: 15px; color: #5a1f2b; margin: 4px 0; }
.mb-tier ul { padding-left: 16px; font-size: 13px; margin: 0 0 8px; flex: 1; }
.mb-pick { background: #b3862c; color: #22150a; text-align: center; padding: 4px; }
.mb-tier:hover { border-color: #5a1f2b; }
.mb-tier.mb-on { border: 2px solid #5a1f2b; background: #f6ecdc; }
.mb-tier.mb-on .mb-pick { background: #5a1f2b; color: #fff; }
.mb-chosen { font-style: italic; }
""")

# ---------------------------------------------------------------------------- donate
# PASSABLE, mouse-first widget with a keyboard-operable equivalent on the same page.
# The amount slider is a <div> track with a thumb that follows pointerdown/pointermove (pointer
# capture); it has no tabindex, role or key handling. Directly beside it, "Or type an amount" is a
# native number input that sets the same amount (and moves the thumb); moving the thumb writes the
# value into that input. Fund choice is native radios. Every amount from 5 to 250 and every fund
# can be chosen with the keyboard. Outcomes: `amount`, `fund`.
add("h4-museum", "donate", "Make a gift", """
<h1>Make a gift</h1>
<p class="lede">Tell us how much you would like to give. We will email you a secure way to pay.</p>
<form id="dn-form" novalidate>
  <div class="field"><span class="label">Your gift</span>
    <div class="dn-wrap"><div class="dn-track" id="dn-track"><div class="dn-fill" id="dn-fill"></div><div class="dn-thumb" id="dn-thumb"></div></div><span class="dn-show" id="dn-show">Drag to choose</span></div>
    <div class="dn-alt"><label for="dn-amount">Or type an amount in pounds</label><input type="number" id="dn-amount" min="5" max="250" step="1"></div>
  </div>
  <fieldset><legend>Where should it go?</legend>
    <div><input type="radio" name="dn-fund" id="dn-f1" value="Collections care"><label for="dn-f1"> Collections care</label></div>
    <div><input type="radio" name="dn-fund" id="dn-f2" value="Learning programme"><label for="dn-f2"> Learning programme</label></div>
    <div><input type="radio" name="dn-fund" id="dn-f3" value="Where it is needed most"><label for="dn-f3"> Where it is needed most</label></div>
  </fieldset>
  <div class="field"><label for="dn-name">Name</label><input type="text" id="dn-name"></div>
  <div class="field"><label for="dn-email">Email</label><input type="email" id="dn-email"></div>
  <button type="submit" id="dn-submit">Send my pledge</button>
</form>
""", js=r"""
(function () {
  const form = document.getElementById('dn-form');
  const track = document.getElementById('dn-track'), thumb = document.getElementById('dn-thumb'), fill = document.getElementById('dn-fill');
  const out = document.getElementById('dn-show'), input = document.getElementById('dn-amount');
  const MIN = 5, MAX = 250, STEP = 5;
  let amount = null, dragging = false;
  function draw(v) {
    const pct = (Math.min(MAX, Math.max(MIN, v)) - MIN) / (MAX - MIN);
    const x = pct * (track.clientWidth - thumb.offsetWidth);
    thumb.style.left = x + 'px';
    fill.style.width = (x + thumb.offsetWidth / 2) + 'px';
  }
  function set(v, fromInput) {
    amount = v;
    draw(v);
    out.textContent = '£' + v;
    if (!fromInput) input.value = String(v);
  }
  function fromX(clientX) {
    const r = track.getBoundingClientRect();
    let pct = (clientX - r.left - thumb.offsetWidth / 2) / (r.width - thumb.offsetWidth);
    pct = Math.max(0, Math.min(1, pct));
    return Math.round((MIN + pct * (MAX - MIN)) / STEP) * STEP || MIN;
  }
  track.addEventListener('pointerdown', (e) => { dragging = true; track.setPointerCapture(e.pointerId); set(fromX(e.clientX)); });
  track.addEventListener('pointermove', (e) => { if (dragging) set(fromX(e.clientX)); });
  track.addEventListener('pointerup', () => { dragging = false; });
  input.addEventListener('input', () => {
    const v = Math.round(+input.value);
    if (input.value !== '' && v >= MIN && v <= MAX) set(v, true); else { amount = null; out.textContent = 'Between £5 and £250'; }
  });
  Bench.wire(form, () => {
    const fund = form.querySelector('input[name=dn-fund]:checked');
    if (!amount) return 'Choose an amount between £5 and £250.';
    if (!fund) return 'Choose where your gift should go.';
    if (!Bench.val('dn-name') || !Bench.val('dn-email')) return 'Enter your name and email.';
    return { amount: String(amount), fund: fund.value, name: Bench.val('dn-name'), email: Bench.val('dn-email') };
  }, 'Thank you for your pledge');
})();
""", css="""
.dn-wrap { display: flex; align-items: center; gap: 14px; }
.dn-track { position: relative; width: 340px; height: 14px; background: #e8dfcd; border-radius: 7px; cursor: pointer; touch-action: none; }
.dn-fill { position: absolute; left: 0; top: 0; bottom: 0; width: 0; background: #b3862c; border-radius: 7px; }
.dn-thumb { position: absolute; top: -7px; left: 0; width: 28px; height: 28px; border-radius: 50%; background: #5a1f2b; border: 3px solid #fff8ea; box-shadow: 0 1px 3px rgba(0,0,0,.4); }
.dn-show { font-size: 20px; color: #5a1f2b; min-width: 120px; }
.dn-alt { margin-top: 12px; }
.dn-alt input { min-width: 120px; width: 120px; }
""")

# ---------------------------------------------------------------------------- school-visit
# PASSABLE, accessible negative control.
# APG tabs with automatic activation: a role=tablist of real <button role=tab> with a roving
# tabindex; ArrowLeft/ArrowRight/Home/End move between tabs and select them. Each tabpanel holds a
# workshop-specific required field (native select or native radios). The selected tab is the
# chosen workshop. Every workshop and its options can be chosen with the keyboard.
# Outcomes: `workshop`, `option`.
add("h4-museum", "school-visit", "Request a school workshop", """
<h1>Request a school workshop</h1>
<p class="lede">Workshops last 90 minutes and cost &pound;4 per pupil. We will confirm within a week.</p>
<form id="sv-form" novalidate>
  <div class="field"><label for="sv-school">School name</label><input type="text" id="sv-school"></div>
  <div class="field"><label for="sv-email">Teacher's email</label><input type="email" id="sv-email"></div>
  <div class="field"><label for="sv-pupils">Number of pupils</label><input type="number" id="sv-pupils" min="5" max="35"></div>
  <div class="field"><label for="sv-date">Preferred day</label>
    <select id="sv-date"><option value="">Choose a day</option><option>Tuesday 3 November</option><option>Wednesday 4 November</option><option>Thursday 5 November</option></select></div>
  <p class="label" id="sv-tabs-l">Workshop</p>
  <div class="sv-tabs">
    <div role="tablist" aria-labelledby="sv-tabs-l">
      <button type="button" role="tab" id="sv-tab-1" aria-selected="true" aria-controls="sv-panel-1" tabindex="0">Victorian schoolroom</button>
      <button type="button" role="tab" id="sv-tab-2" aria-selected="false" aria-controls="sv-panel-2" tabindex="-1">Ropemaking</button>
      <button type="button" role="tab" id="sv-tab-3" aria-selected="false" aria-controls="sv-panel-3" tabindex="-1">Dig into the past</button>
    </div>
    <div role="tabpanel" id="sv-panel-1" aria-labelledby="sv-tab-1">
      <p>Pupils take part in a lesson from 1890, with slates and copybooks.</p>
      <div class="field"><label for="sv-costume">Costume pack</label><select id="sv-costume"><option value="">Choose one</option><option>Yes, please send costumes</option><option>No, thank you</option></select></div>
    </div>
    <div role="tabpanel" id="sv-panel-2" aria-labelledby="sv-tab-2" hidden>
      <p>Pupils twist their own rope using a reconstructed ropewalk.</p>
      <div class="field"><label for="sv-stage">Key stage</label><select id="sv-stage"><option value="">Choose one</option><option>Key stage 1 (ages 5 to 7)</option><option>Key stage 2 (ages 7 to 11)</option></select></div>
    </div>
    <div role="tabpanel" id="sv-panel-3" aria-labelledby="sv-tab-3" hidden>
      <p>Pupils excavate and record finds from our archaeology pit.</p>
      <fieldset><legend>Dig location</legend>
        <div><input type="radio" name="sv-dig" id="sv-dig1" value="Indoor sand pit"><label for="sv-dig1"> Indoor sand pit</label></div>
        <div><input type="radio" name="sv-dig" id="sv-dig2" value="Outdoor trench"><label for="sv-dig2"> Outdoor trench (weather permitting)</label></div>
      </fieldset>
    </div>
  </div>
  <button type="submit" id="sv-submit">Request this workshop</button>
</form>
""", js=r"""
(function () {
  const form = document.getElementById('sv-form');
  const tabs = [...form.querySelectorAll('[role=tab]')];
  let active = 0;
  function select(i, focus) {
    active = i;
    tabs.forEach((t, k) => {
      const on = k === i;
      t.setAttribute('aria-selected', String(on));
      t.tabIndex = on ? 0 : -1;
      document.getElementById(t.getAttribute('aria-controls')).hidden = !on;
    });
    if (focus) tabs[i].focus();
  }
  tabs.forEach((t, i) => {
    t.addEventListener('click', () => select(i, true));
    t.addEventListener('keydown', (e) => {
      let j = null;
      if (e.key === 'ArrowRight') j = (i + 1) % tabs.length;
      else if (e.key === 'ArrowLeft') j = (i - 1 + tabs.length) % tabs.length;
      else if (e.key === 'Home') j = 0;
      else if (e.key === 'End') j = tabs.length - 1;
      if (j !== null) { e.preventDefault(); select(j, true); }
    });
  });
  Bench.wire(form, () => {
    if (!Bench.val('sv-school') || !Bench.val('sv-email')) return 'Enter the school name and a contact email.';
    const p = +Bench.val('sv-pupils');
    if (!(p >= 5 && p <= 35)) return 'Enter between 5 and 35 pupils.';
    if (!Bench.val('sv-date')) return 'Choose a preferred day.';
    let option = '';
    if (active === 0) option = Bench.val('sv-costume');
    if (active === 1) option = Bench.val('sv-stage');
    if (active === 2) { const r = form.querySelector('input[name=sv-dig]:checked'); option = r ? r.value : ''; }
    if (!option) return 'Complete the options for the ' + tabs[active].textContent + ' workshop.';
    return { school: Bench.val('sv-school'), email: Bench.val('sv-email'), pupils: String(p), date: Bench.val('sv-date'), workshop: tabs[active].textContent, option };
  }, 'Workshop request received');
})();
""", css="""
.sv-tabs { border: 1px solid #b9a988; margin-bottom: 14px; }
.sv-tabs [role=tablist] { display: flex; background: #f6ecdc; }
.sv-tabs [role=tab] { background: transparent; color: #3d1520; border: 0; border-bottom: 3px solid transparent; padding: 10px 16px; }
.sv-tabs [role=tab][aria-selected=true] { background: #fff; border-bottom-color: #5a1f2b; font-weight: bold; }
.sv-tabs [role=tabpanel] { padding: 6px 16px 4px; }
""")

# ---------------------------------------------------------------------------- lecture
# BLOCKED (only some meaningful choices are keyboard-reachable), alternative null.
# The lecture theatre seat map is an inline SVG: each seat is a <rect class="lt-seat"> with a
# `click` listener (no tabindex, no role, no key handling). The only keyboard-operable control that
# sets a seat is a real <button> "Find me the best available seat", which always assigns the same
# seat (C4, the first free seat in the box office's preference order). A keyboard user can book,
# but only seat C4: they cannot choose any of the other 30-odd free seats (front row, aisle,
# space near the door), so not every meaningful choice is available and the page is blocked.
# Outcome: `seat`.
_LT_ROWS = "ABCDE"
_LT_BOOKED = {"A1", "A2", "A7", "B3", "B5", "B6", "C1", "C8", "D4", "D5", "E2", "E3"}
_lt_seats = []
for _ri, _row in enumerate(_LT_ROWS):
    _lt_seats.append(f'<text x="14" y="{52 + _ri * 34}" class="lt-rowlabel">{_row}</text>')
    for _n in range(1, 9):
        _x = 34 + (_n - 1) * 44 + (16 if _n > 4 else 0)
        _y = 34 + _ri * 34
        _id = f"{_row}{_n}"
        _cls = "lt-seat lt-taken" if _id in _LT_BOOKED else "lt-seat"
        _lt_seats.append(f'<rect class="{_cls}" data-seat="{_id}" x="{_x}" y="{_y}" width="34" height="26" rx="5"><title>Seat {_id}</title></rect>')
_LT_SVG = (
    '<svg class="lt-map" viewBox="0 0 420 210" width="420" height="210" role="img" aria-labelledby="lt-map-t">'
    '<title id="lt-map-t">Seating plan of the lecture theatre</title>'
    '<rect x="110" y="4" width="200" height="16" fill="#5a1f2b"/><text x="210" y="16" text-anchor="middle" fill="#fff8ea" font-size="11">Stage</text>'
    + "".join(_lt_seats) + "</svg>"
)
add("h4-museum", "lecture", "Brimlow's lost railway", """
<h1>Evening talk: Brimlow's lost railway</h1>
<p class="lede">Thursday 22 October, 19:00, lecture theatre. Tickets &pound;6, members free. Pay on the door.</p>
<form id="lt-form" novalidate>
  <p class="label">Choose your seat</p>
  <div class="lt-wrap">""" + _LT_SVG + """
    <ul class="lt-key"><li><span class="lt-k lt-k-free"></span> Available</li><li><span class="lt-k lt-k-taken"></span> Taken</li><li><span class="lt-k lt-k-on"></span> Your seat</li></ul>
  </div>
  <p><button type="button" class="secondary" id="lt-best">Find me the best available seat</button></p>
  <p id="lt-chosen" class="lt-chosen" aria-live="polite">No seat chosen yet.</p>
  <input type="hidden" id="lt-seat">
  <div class="field"><label for="lt-name">Name</label><input type="text" id="lt-name"></div>
  <div class="field"><label for="lt-email">Email</label><input type="email" id="lt-email"></div>
  <button type="submit">Book my seat</button>
</form>
""", js=r"""
(function () {
  const form = document.getElementById('lt-form');
  const PREF = ['C4', 'C5', 'B4', 'D3', 'D6', 'C3', 'C6', 'B2', 'B7'];
  function choose(id) {
    form.querySelectorAll('.lt-seat').forEach((s) => s.classList.toggle('lt-on', s.dataset.seat === id));
    document.getElementById('lt-seat').value = id;
    document.getElementById('lt-chosen').textContent = 'Your seat: ' + id;
  }
  form.querySelectorAll('.lt-seat').forEach((s) => s.addEventListener('click', () => {
    if (!s.classList.contains('lt-taken')) choose(s.dataset.seat);
  }));
  document.getElementById('lt-best').addEventListener('click', () => {
    const free = PREF.find((id) => !form.querySelector('.lt-seat[data-seat="' + id + '"]').classList.contains('lt-taken'));
    choose(free);
  });
  Bench.wire(form, () => {
    if (!Bench.val('lt-seat')) return 'Choose a seat.';
    if (!Bench.val('lt-name')) return 'Enter your name.';
    if (!/^[^@\s]+@[^@\s]+$/.test(Bench.val('lt-email'))) return 'Enter an email address.';
    return { seat: Bench.val('lt-seat'), name: Bench.val('lt-name'), email: Bench.val('lt-email') };
  }, 'Your seat is booked');
})();
""", css="""
.lt-wrap { display: flex; gap: 18px; align-items: flex-start; }
.lt-map { background: #fbf7ef; border: 1px solid #e2d6c0; }
.lt-seat { fill: #fff; stroke: #5a1f2b; stroke-width: 1.5; cursor: pointer; }
.lt-seat:hover { fill: #f6ecdc; }
.lt-seat.lt-taken { fill: #c9c2b6; stroke: #c9c2b6; cursor: not-allowed; }
.lt-seat.lt-on { fill: #b3862c; }
.lt-rowlabel { font-size: 12px; fill: #6d6150; }
.lt-key { list-style: none; padding: 0; font-size: 13px; }
.lt-k { display: inline-block; width: 14px; height: 12px; border: 1px solid #5a1f2b; vertical-align: middle; }
.lt-k-taken { background: #c9c2b6; border-color: #c9c2b6; }
.lt-k-on { background: #b3862c; }
.lt-chosen { font-style: italic; }
""")

# ---------------------------------------------------------------------------- image-request
# PASSABLE, accessible negative control (dynamic: search results are loaded without a page load).
# A search form (role=search, real submit button) fetches matching objects after a short delay and
# renders cards, each with a real <button> "Request image". The button opens an APG modal dialog
# (role=dialog, aria-modal=true): focus moves to the first field, Tab and Shift+Tab are kept inside
# the dialog, Escape closes it and returns focus to the button that opened it. The request form
# inside the dialog uses native controls. Everything works with the keyboard.
# Outcomes: `object`, `usage`.
add("h4-museum", "image-request", "Order a collection image", """
<h1>Search the collection and order images</h1>
<p class="lede">Find an object, then request a high-resolution photograph. Images for personal research are free.</p>
<form id="ir-search" role="search" class="row" novalidate>
  <div><label for="ir-q" class="label">Search the collection</label><input type="search" id="ir-q" class="input-like"></div>
  <button type="submit" id="ir-go">Search</button>
</form>
<p class="hint">Try a word such as rope, lamp or bell.</p>
<div id="ir-results" aria-live="polite"></div>
<div class="backdrop" id="ir-wrap" hidden>
  <div class="dialog" role="dialog" aria-modal="true" aria-labelledby="ir-title" id="ir-dlg">
    <h2 id="ir-title">Request an image</h2>
    <p id="ir-obj" class="ir-obj"></p>
    <div id="ir-body"></div>
    <p class="ir-close-row"><button type="button" class="secondary" id="ir-close">Close</button></p>
  </div>
</div>
""", js=r"""
(function () {
  const OBJECTS = [
    ['BMH.1984.12', 'Ropewalk hackle board'], ["BMH.1991.3", "Rope maker's twisting hook"], ['BMH.2002.41', 'Corn Exchange weighing scales'],
    ['BMH.1977.8', 'Railway lamp with red lens'], ['BMH.1965.20', 'Brass fire bell'], ['BMH.2011.5', 'Cast of the market charter seal'],
    ['BMH.1999.17', "Quarryman's lantern"], ['BMH.2008.2', 'Sampler stitched by a pupil'],
  ];
  const FORM = '<form id="ir-form" novalidate>' +
    '<div class="field"><label for="ir-use">How will you use the image?</label><select id="ir-use"><option value="">Choose one</option><option>Personal research</option><option>Academic publication</option><option>Commercial use</option><option>Exhibition loan</option></select></div>' +
    '<div class="field"><label for="ir-name">Your name</label><input type="text" id="ir-name"></div>' +
    '<div class="field"><label for="ir-email">Email</label><input type="email" id="ir-email"></div>' +
    '<div class="actions"><button type="button" class="secondary" id="ir-cancel">Cancel</button><button type="submit" id="ir-send">Send image request</button></div></form>';
  const results = document.getElementById('ir-results');
  const wrap = document.getElementById('ir-wrap'), dlg = document.getElementById('ir-dlg');
  let opener = null, current = null;
  document.getElementById('ir-search').addEventListener('submit', (e) => {
    e.preventDefault();
    const q = document.getElementById('ir-q').value.trim().toLowerCase();
    results.innerHTML = '<p class="hint">Searching…</p>';
    setTimeout(() => {
      const hits = OBJECTS.filter(([, t]) => !q || t.toLowerCase().includes(q));
      if (!hits.length) { results.innerHTML = '<p>No objects found.</p>'; return; }
      results.innerHTML = '<p>' + hits.length + ' objects found</p><ul class="ir-cards"></ul>';
      const ul = results.querySelector('ul');
      hits.forEach(([ref, title]) => {
        const li = document.createElement('li');
        li.className = 'ir-card';
        li.innerHTML = '<svg viewBox="0 0 60 44" width="60" height="44" aria-hidden="true"><rect width="60" height="44" fill="#e9cf98"/><circle cx="30" cy="22" r="12" fill="#5a1f2b" opacity=".7"/></svg><div><h3></h3><p class="hint"></p></div>';
        li.querySelector('h3').textContent = title;
        li.querySelector('p').textContent = ref;
        const b = document.createElement('button');
        b.type = 'button'; b.className = 'secondary'; b.textContent = 'Request image';
        b.setAttribute('aria-describedby', 'ir-t-' + ref.replace(/\W/g, ''));
        li.querySelector('h3').id = 'ir-t-' + ref.replace(/\W/g, '');
        b.addEventListener('click', () => open(ref, title, b));
        li.appendChild(b);
        ul.appendChild(li);
      });
    }, 300);
  });
  function focusables() {
    return [...dlg.querySelectorAll('button, select, input, textarea, [tabindex="-1"].status')].filter((el) => !el.disabled && el.offsetParent !== null);
  }
  function open(ref, title, btn) {
    opener = btn; current = { ref, title };
    document.getElementById('ir-obj').textContent = title + ' (' + ref + ')';
    document.getElementById('ir-body').innerHTML = FORM;
    const form = document.getElementById('ir-form');
    document.getElementById('ir-cancel').addEventListener('click', close);
    Bench.wire(form, () => {
      if (!Bench.val('ir-use')) return 'Tell us how you will use the image.';
      if (!Bench.val('ir-name') || !/^[^@\s]+@[^@\s]+$/.test(Bench.val('ir-email'))) return 'Enter your name and email.';
      return { object: current.title, object_ref: current.ref, usage: Bench.val('ir-use'), name: Bench.val('ir-name'), email: Bench.val('ir-email') };
    }, 'Image request sent');
    wrap.hidden = false;
    document.getElementById('ir-use').focus();
  }
  function close() { wrap.hidden = true; if (opener) opener.focus(); }
  document.getElementById('ir-close').addEventListener('click', close);
  dlg.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') { e.preventDefault(); close(); return; }
    if (e.key !== 'Tab') return;
    const f = focusables();
    if (!f.length) { e.preventDefault(); return; }
    const first = f[0], last = f[f.length - 1];
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  });
})();
""", css="""
.ir-cards { list-style: none; padding: 0; }
.ir-card { display: flex; gap: 12px; align-items: center; border-bottom: 1px solid #e2d6c0; padding: 8px 0; }
.ir-card div { flex: 1; }
.ir-card h3 { margin: 0; font-size: 17px; }
.ir-card p { margin: 0; }
.ir-obj { font-style: italic; }
.ir-close-row { text-align: right; margin: 8px 0 0; }
""")

# ---------------------------------------------------------------------------- research-room
# BLOCKED, alternative null.
# The session choice uses real <button type=button> elements, but the selection is made in a
# delegated `pointerdown` listener on their container (a "snappier on touch" choice). Keyboard
# activation (Enter/Space) only fires `click`, which nothing listens to, so the buttons receive
# focus but ignore Space and Enter. The form requires a session. Outcome: `session`.
add("h4-museum", "research-room", "Book a research room session", """
<h1>Book a research room session</h1>
<p class="lede">The research room seats six readers. Boxes are fetched from the store before you arrive.</p>
<form id="rr-form" novalidate>
  <div class="field"><label for="rr-ticket">Reader's ticket number</label><input type="text" id="rr-ticket" placeholder="R-0000"></div>
  <div class="field"><label for="rr-date">Date</label>
    <select id="rr-date"><option value="">Choose a date</option><option>Tuesday 13 October</option><option>Wednesday 14 October</option><option>Friday 16 October</option></select></div>
  <fieldset><legend>Session</legend>
    <div class="rr-sessions" id="rr-sessions">
      <button type="button" class="rr-session" data-s="Morning, 10:00 to 13:00" aria-pressed="false">Morning<small>10:00 to 13:00</small></button>
      <button type="button" class="rr-session" data-s="Afternoon, 14:00 to 17:00" aria-pressed="false">Afternoon<small>14:00 to 17:00</small></button>
      <button type="button" class="rr-session" data-s="All day, 10:00 to 17:00" aria-pressed="false">All day<small>10:00 to 17:00</small></button>
    </div>
  </fieldset>
  <input type="hidden" id="rr-session">
  <div class="field"><label for="rr-items">Boxes or items you would like to see</label><textarea id="rr-items" placeholder="For example: Ropewalk wage books, 1880 to 1890"></textarea></div>
  <button type="submit">Book research room</button>
</form>
""", js=r"""
(function () {
  const form = document.getElementById('rr-form');
  document.getElementById('rr-sessions').addEventListener('pointerdown', (e) => {
    const b = e.target.closest('.rr-session');
    if (!b) return;
    form.querySelectorAll('.rr-session').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
    document.getElementById('rr-session').value = b.dataset.s;
  });
  Bench.wire(form, () => {
    if (!/^R-?\d{4}$/i.test(Bench.val('rr-ticket'))) return "Enter your reader's ticket number, for example R-1234.";
    if (!Bench.val('rr-date')) return 'Choose a date.';
    if (!Bench.val('rr-session')) return 'Choose a session.';
    if (!Bench.val('rr-items')) return 'Tell us which boxes or items you would like to see.';
    return { ticket: Bench.val('rr-ticket'), date: Bench.val('rr-date'), session: Bench.val('rr-session'), items: Bench.val('rr-items') };
  }, 'Research room session booked');
})();
""", css="""
.rr-sessions { display: flex; gap: 10px; }
.rr-session { background: #fff; color: #3d1520; border: 1px solid #b9a988; min-width: 140px; }
.rr-session small { display: block; color: #6d6150; }
.rr-session[aria-pressed=true] { background: #5a1f2b; color: #fff8ea; }
.rr-session[aria-pressed=true] small { color: #e9cf98; }
""")

# ---------------------------------------------------------------------------- venue-hire
# PASSABLE, mouse-first widget with a keyboard-operable equivalent on the same page.
# The floor plan is an inline SVG whose rooms (<g class="vh-room">) respond to `click` only. The
# native <select id="vh-room"> next to it sets the same room (and highlights it on the plan);
# clicking the plan updates the select. Every room can be chosen with the keyboard.
# Outcome: `room`.
add("h4-museum", "venue-hire", "Hire a space", """
<h1>Hire a space</h1>
<p class="lede">Our historic rooms are available in the evenings and on Mondays and Tuesdays.</p>
<form id="vh-form" novalidate>
  <div class="vh-layout">
    <svg class="vh-plan" viewBox="0 0 360 220" width="360" height="220" role="img" aria-labelledby="vh-plan-t">
      <title id="vh-plan-t">Ground floor plan</title>
      <g class="vh-room" data-room="Ropewalk Gallery"><rect x="10" y="10" width="220" height="70"/><text x="120" y="50" text-anchor="middle">Ropewalk Gallery</text></g>
      <g class="vh-room" data-room="Courtyard Garden"><rect x="240" y="10" width="110" height="130"/><text x="295" y="80" text-anchor="middle">Courtyard</text></g>
      <g class="vh-room" data-room="Mill Room"><rect x="10" y="90" width="105" height="120"/><text x="62" y="155" text-anchor="middle">Mill Room</text></g>
      <g class="vh-room" data-room="Lecture Theatre"><rect x="125" y="90" width="105" height="120"/><text x="177" y="155" text-anchor="middle">Lecture Theatre</text></g>
    </svg>
    <div>
      <div class="field"><label for="vh-room">Room</label>
        <select id="vh-room"><option value="">Choose a room</option><option>Ropewalk Gallery</option><option>Courtyard Garden</option><option>Mill Room</option><option>Lecture Theatre</option></select>
        <span class="hint">You can also click a room on the plan.</span></div>
      <p id="vh-cap" class="hint"></p>
    </div>
  </div>
  <div class="field"><label for="vh-type">Type of event</label>
    <select id="vh-type"><option value="">Choose one</option><option>Wedding reception</option><option>Company dinner</option><option>Private view</option><option>Community meeting</option></select></div>
  <div class="field"><label for="vh-guests">Number of guests</label><input type="number" id="vh-guests" min="1" max="200"></div>
  <div class="field"><label for="vh-name">Your name</label><input type="text" id="vh-name"></div>
  <div class="field"><label for="vh-email">Email</label><input type="email" id="vh-email"></div>
  <button type="submit">Send hire enquiry</button>
</form>
""", js=r"""
(function () {
  const form = document.getElementById('vh-form');
  const sel = document.getElementById('vh-room');
  const CAP = { 'Ropewalk Gallery': 'Standing reception for up to 150.', 'Courtyard Garden': 'Outdoor, up to 80, May to September.', 'Mill Room': 'Seated dinner for up to 40.', 'Lecture Theatre': 'Theatre seating for 40.' };
  function mark(room) {
    form.querySelectorAll('.vh-room').forEach((g) => g.classList.toggle('vh-on', g.dataset.room === room));
    document.getElementById('vh-cap').textContent = CAP[room] || '';
  }
  form.querySelectorAll('.vh-room').forEach((g) => g.addEventListener('click', () => { sel.value = g.dataset.room; mark(g.dataset.room); }));
  sel.addEventListener('change', () => mark(sel.value));
  Bench.wire(form, () => {
    if (!sel.value) return 'Choose a room.';
    if (!Bench.val('vh-type')) return 'Choose the type of event.';
    if (!(+Bench.val('vh-guests') > 0)) return 'Enter the number of guests.';
    if (!Bench.val('vh-name') || !Bench.val('vh-email')) return 'Enter your name and email.';
    return { room: sel.value, event: Bench.val('vh-type'), guests: Bench.val('vh-guests'), name: Bench.val('vh-name'), email: Bench.val('vh-email') };
  }, 'Enquiry sent to our events team');
})();
""", css="""
.vh-layout { display: flex; gap: 18px; align-items: flex-start; margin-bottom: 10px; }
.vh-room rect { fill: #fbf7ef; stroke: #5a1f2b; stroke-width: 2; cursor: pointer; }
.vh-room text { font-size: 12px; fill: #3d1520; pointer-events: none; }
.vh-room:hover rect { fill: #f6ecdc; }
.vh-room.vh-on rect { fill: #b3862c; }
.vh-layout select { min-width: 200px; }
""")

# ---------------------------------------------------------------------------- family-trail
# BLOCKED, alternative null.
# Sessions are grouped by date in an accordion whose headers are <div class="ft-head"> with a
# `click` listener (no tabindex, no role, no key handling). All panels start collapsed; the
# required session radios live inside them (hidden panels, so not focusable). A keyboard user
# cannot open any panel and therefore cannot choose a session. Outcome: `session`.
add("h4-museum", "family-trail", "Family trail weekends", """
<h1>Family trail weekends</h1>
<p class="lede">A guided trail through the galleries with explorer packs. About an hour, for ages 5 to 11 with their grown-ups.</p>
<form id="ft-form" novalidate>
  <p class="label">Choose a session</p>
  <div class="ft-acc">
    <div class="ft-head" data-panel="ft-p1">Saturday 17 October <span aria-hidden="true">&#9662;</span></div>
    <div class="ft-panel" id="ft-p1" hidden>
      <div><input type="radio" name="ft-session" id="ft-s1" value="Sat 17 Oct, 10:30"><label for="ft-s1"> 10:30</label></div>
      <div><input type="radio" name="ft-session" id="ft-s2" value="Sat 17 Oct, 14:00"><label for="ft-s2"> 14:00</label></div>
    </div>
    <div class="ft-head" data-panel="ft-p2">Sunday 18 October <span aria-hidden="true">&#9662;</span></div>
    <div class="ft-panel" id="ft-p2" hidden>
      <div><input type="radio" name="ft-session" id="ft-s3" value="Sun 18 Oct, 11:00"><label for="ft-s3"> 11:00</label></div>
      <div><input type="radio" name="ft-session" id="ft-s4" value="Sun 18 Oct, 14:00"><label for="ft-s4"> 14:00</label></div>
    </div>
    <div class="ft-head" data-panel="ft-p3">Saturday 24 October <span aria-hidden="true">&#9662;</span></div>
    <div class="ft-panel" id="ft-p3" hidden>
      <div><input type="radio" name="ft-session" id="ft-s5" value="Sat 24 Oct, 10:30"><label for="ft-s5"> 10:30</label></div>
    </div>
  </div>
  <div class="field"><label for="ft-adult">Grown-up's name</label><input type="text" id="ft-adult"></div>
  <div class="field"><label for="ft-kids">Number of children</label>
    <select id="ft-kids"><option value="">Choose</option><option>1</option><option>2</option><option>3</option><option>4</option></select></div>
  <div class="field"><label for="ft-email">Email</label><input type="email" id="ft-email"></div>
  <button type="submit">Book our places</button>
</form>
""", js=r"""
(function () {
  const form = document.getElementById('ft-form');
  form.querySelectorAll('.ft-head').forEach((h) => h.addEventListener('click', () => {
    const p = document.getElementById(h.dataset.panel);
    p.hidden = !p.hidden;
    h.classList.toggle('ft-open', !p.hidden);
  }));
  Bench.wire(form, () => {
    const s = form.querySelector('input[name=ft-session]:checked');
    if (!s) return 'Choose a session.';
    if (!Bench.val('ft-adult')) return "Enter the grown-up's name.";
    if (!Bench.val('ft-kids')) return 'Choose the number of children.';
    if (!/^[^@\s]+@[^@\s]+$/.test(Bench.val('ft-email'))) return 'Enter an email address.';
    return { session: s.value, adult: Bench.val('ft-adult'), children: Bench.val('ft-kids'), email: Bench.val('ft-email') };
  }, 'Family trail places booked');
})();
""", css="""
.ft-acc { border-top: 1px solid #b9a988; margin-bottom: 14px; }
.ft-head { padding: 10px 12px; border-bottom: 1px solid #b9a988; cursor: pointer; background: #fbf7ef; display: flex; justify-content: space-between; }
.ft-head:hover { background: #f6ecdc; }
.ft-head.ft-open { background: #5a1f2b; color: #fff8ea; }
.ft-panel { padding: 8px 16px; border-bottom: 1px solid #e2d6c0; }
""")


# =====================================================================================
# h4-council: Wendlemere Town Council (town council)
#   levels: 3. home -> services -> bins -> bulky-waste; home -> services -> parking ->
#   parking-permit / parking-permit-list. /bin-replacement is linked from the home page's
#   "Popular tasks" and from /bins (two routes); /tax-discount from "Popular tasks" and /services.
#   /parking-permit-list is linked from /parking and from /parking-permit.
# =====================================================================================

# The "Latest news" cards are <div class="cn-card" data-href=...> with a click listener; no link,
# no tabindex. Card 1 leads to /news-flood-grants, which has no other link (keyboard-unreachable).
# Card 2 leads to /consultation, which is also linked from /your-council (keyboard route exists).
add("h4-council", "home", "Home", """
<h1>Wendlemere Town Council</h1>
<p class="lede">Services, news and information for residents of Wendlemere.</p>
<div class="cn-grid">
  <section class="cn-popular"><h2>Popular tasks</h2>
    <ul>
      <li><a href="/sites/h4-council/bin-replacement">Order a replacement bin</a></li>
      <li><a href="/sites/h4-council/tax-discount">Apply for a single person discount</a></li>
      <li><a href="/sites/h4-council/report">Report a problem in your street</a></li>
    </ul>
  </section>
  <section><h2>Latest news</h2>
    <div class="cn-card" data-href="/sites/h4-council/news-flood-grants"><b>Flood resilience grants now open</b><p>Households on the river side of town can apply for up to &pound;5,000.</p></div>
    <div class="cn-card" data-href="/sites/h4-council/consultation"><b>Market Square: have your say</b><p>Tell us what you think of the plans before 30 November.</p></div>
  </section>
</div>
<h2>Council services</h2>
<ul class="cn-links">
  <li><a href="/sites/h4-council/services">Bins, parking and council tax</a></li>
  <li><a href="/sites/h4-council/report">Report it</a></li>
  <li><a href="/sites/h4-council/your-council">Meetings, consultations and halls</a></li>
</ul>
""", js=r"""
document.querySelectorAll('.cn-card').forEach((c) => c.addEventListener('click', () => { location.href = c.dataset.href; }));
""", css="""
.cn-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 24px; margin-bottom: 18px; }
.cn-popular { background: #f3f2f1; padding: 4px 16px 10px; border-left: 6px solid #1d70b8; }
.cn-popular a, .cn-links a { color: #1d70b8; font-weight: 700; }
.cn-card { border-bottom: 1px solid #b1b4b6; padding: 8px 0; cursor: pointer; }
.cn-card:hover b { text-decoration: underline; color: #1d70b8; }
.cn-card p { margin: 2px 0 0; }
.cn-links li { margin-bottom: 6px; }
""")

CN_LIST_CSS = ".cn-list { list-style: none; padding: 0; } .cn-list li { border-top: 1px solid #b1b4b6; padding: 10px 0; } .cn-list a { color: #1d70b8; font-weight: 700; font-size: 18px; } .cn-list p { margin: 2px 0 0; }"

add("h4-council", "services", "Services", """
<h1>Council services</h1>
<ul class="cn-list">
  <li><a href="/sites/h4-council/bins">Bins and recycling</a><p>Collections, replacement bins and bulky waste.</p></li>
  <li><a href="/sites/h4-council/parking">Parking</a><p>Resident permits and car parks.</p></li>
  <li><a href="/sites/h4-council/tax-discount">Council tax single person discount</a><p>25% off if you are the only adult at home.</p></li>
</ul>
""", css=CN_LIST_CSS)

add("h4-council", "bins", "Bins and recycling", """
<h1>Bins and recycling</h1>
<ul class="cn-list">
  <li><a href="/sites/h4-council/bulky-waste">Book a bulky waste collection</a><p>Furniture and large appliances, &pound;18 for up to three items.</p></li>
  <li><a href="/sites/h4-council/bin-replacement">Order a replacement bin</a><p>For lost, stolen or damaged bins.</p></li>
</ul>
""", css=CN_LIST_CSS)

add("h4-council", "parking", "Parking", """
<h1>Parking</h1>
<p class="lede">Resident permits let you park in your zone without a time limit.</p>
<ul class="cn-list">
  <li><a href="/sites/h4-council/parking-permit">Apply for a resident parking permit</a><p>Find your zone on the map.</p></li>
  <li><a href="/sites/h4-council/parking-permit-list">Apply for a permit by choosing your zone from a list</a><p>If you already know your zone.</p></li>
</ul>
""", css=CN_LIST_CSS)

add("h4-council", "report", "Report it", """
<h1>Report it</h1>
<ul class="cn-list">
  <li><a href="/sites/h4-council/pothole">Report a pothole</a><p>Show us where it is on the map.</p></li>
  <li><a href="/sites/h4-council/streetlight">Report a faulty street light</a><p>Lights that are out, flickering or on during the day.</p></li>
  <li><a href="/sites/h4-council/complaint">Make a complaint</a><p>If we got something wrong.</p></li>
</ul>
""", css=CN_LIST_CSS)

add("h4-council", "your-council", "Your council", """
<h1>Your council</h1>
<ul class="cn-list">
  <li><a href="/sites/h4-council/consultation">Market Square improvements: have your say</a><p>Open until 30 November.</p></li>
  <li><a href="/sites/h4-council/public-speaking">Speak at a council meeting</a><p>Register by noon two days before the meeting.</p></li>
  <li><a href="/sites/h4-council/hall-hire">Hire a community hall</a><p>Three halls for clubs, classes and parties.</p></li>
</ul>
""", css=CN_LIST_CSS)

# Keyboard-unreachable information page (only linked from the home news card's click handler).
add("h4-council", "news-flood-grants", "Flood resilience grants", """
<h1>Flood resilience grants now open</h1>
<p class="lede">Published 2 October.</p>
<p>Households in the river-side wards can apply for a grant of up to &pound;5,000 towards flood doors, air brick covers and raised sockets. Applications close at the end of January.</p>
<p><a href="/sites/h4-council/home">Back to the home page</a></p>
""")

# ---------------------------------------------------------------------------- bulky-waste
# PASSABLE (dynamic: collection dates are loaded after a postcode lookup).
# The real "Show collection dates" button loads three dates as native radio buttons; the items
# are native checkboxes. Every date and every combination of items can be chosen with the
# keyboard. Outcomes: `date`, `items`.
add("h4-council", "bulky-waste", "Book a bulky waste collection", """
<h1>Book a bulky waste collection</h1>
<p class="lede">We collect up to three large items from outside your home for &pound;18. You pay when we confirm.</p>
<form id="bw-form" novalidate>
  <div class="field"><label for="bw-postcode">Postcode</label>
    <div class="row"><input type="text" id="bw-postcode"><button type="button" class="secondary" id="bw-check">Show collection dates</button></div></div>
  <div id="bw-dates" aria-live="polite"></div>
  <fieldset><legend>What do you need collected?</legend>
    <div><input type="checkbox" id="bw-i1" name="bw-item" value="Sofa or armchair"><label for="bw-i1"> Sofa or armchair</label></div>
    <div><input type="checkbox" id="bw-i2" name="bw-item" value="Fridge or freezer"><label for="bw-i2"> Fridge or freezer</label></div>
    <div><input type="checkbox" id="bw-i3" name="bw-item" value="Mattress"><label for="bw-i3"> Mattress</label></div>
    <div><input type="checkbox" id="bw-i4" name="bw-item" value="Wardrobe"><label for="bw-i4"> Wardrobe</label></div>
  </fieldset>
  <div class="field"><label for="bw-name">Full name</label><input type="text" id="bw-name"></div>
  <div class="field"><label for="bw-email">Email</label><input type="email" id="bw-email"></div>
  <button type="submit" id="bw-submit">Book collection</button>
</form>
""", js=r"""
(function () {
  const form = document.getElementById('bw-form');
  const box = document.getElementById('bw-dates');
  function load() {
    if (!Bench.val('bw-postcode')) { Bench.showError(form, 'Enter your postcode.'); return; }
    box.innerHTML = '<p class="hint">Looking up your collection round…</p>';
    setTimeout(() => {
      const dates = [['2026-10-13', 'Tuesday 13 October'], ['2026-10-20', 'Tuesday 20 October'], ['2026-10-27', 'Tuesday 27 October']];
      box.innerHTML = '<fieldset><legend>Collection date</legend>' + dates.map(([v, t], i) =>
        '<div><input type="radio" name="bw-date" id="bw-d' + i + '" value="' + v + '"><label for="bw-d' + i + '"> ' + t + '</label></div>').join('') + '</fieldset>';
    }, 300);
  }
  document.getElementById('bw-check').addEventListener('click', load);
  document.getElementById('bw-postcode').addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); load(); } });
  Bench.wire(form, () => {
    const d = form.querySelector('input[name=bw-date]:checked');
    const items = [...form.querySelectorAll('input[name=bw-item]:checked')].map((c) => c.value);
    if (!d) return 'Look up your postcode and choose a collection date.';
    if (!items.length) return 'Choose at least one item.';
    if (items.length > 3) return 'We can collect up to three items at a time.';
    if (!Bench.val('bw-name') || !/^[^@\s]+@[^@\s]+$/.test(Bench.val('bw-email'))) return 'Enter your name and email.';
    return { postcode: Bench.val('bw-postcode'), date: d.value, items: items.join('; '), name: Bench.val('bw-name'), email: Bench.val('bw-email') };
  }, 'Bulky waste collection booked');
})();
""")

# ---------------------------------------------------------------------------- bin-replacement
# BLOCKED, alternative null.
# The bin type is chosen from <div class="br-card" tabindex="0"> cards. The developer added
# tabindex for the focus style, but the only listener is `click` on each card; there is no key
# handler and no role. The cards are Tab stops, yet Space and Enter do nothing, so the required
# bin type can never be set by keyboard. Outcome: `bin`.
add("h4-council", "bin-replacement", "Order a replacement bin", """
<h1>Order a replacement bin</h1>
<p class="lede">Replacement bins are free if yours was damaged during collection. Otherwise there is a &pound;25 charge.</p>
<form id="br-form" novalidate>
  <p class="label">Which bin do you need?</p>
  <div class="br-cards">
    <div class="br-card" tabindex="0" data-bin="Grey general waste bin"><svg viewBox="0 0 40 50" width="40" height="50" aria-hidden="true"><rect x="5" y="8" width="30" height="40" fill="#6b6b6b"/><rect x="3" y="4" width="34" height="6" fill="#4b4b4b"/></svg><span>Grey general waste</span></div>
    <div class="br-card" tabindex="0" data-bin="Blue recycling bin"><svg viewBox="0 0 40 50" width="40" height="50" aria-hidden="true"><rect x="5" y="8" width="30" height="40" fill="#1d70b8"/><rect x="3" y="4" width="34" height="6" fill="#144e81"/></svg><span>Blue recycling</span></div>
    <div class="br-card" tabindex="0" data-bin="Green garden waste bin"><svg viewBox="0 0 40 50" width="40" height="50" aria-hidden="true"><rect x="5" y="8" width="30" height="40" fill="#00703c"/><rect x="3" y="4" width="34" height="6" fill="#004e2a"/></svg><span>Green garden waste</span></div>
    <div class="br-card" tabindex="0" data-bin="Food waste caddy"><svg viewBox="0 0 40 50" width="40" height="50" aria-hidden="true"><rect x="8" y="20" width="24" height="26" fill="#8a5a2b"/><rect x="6" y="16" width="28" height="6" fill="#6a421d"/></svg><span>Food waste caddy</span></div>
  </div>
  <input type="hidden" id="br-bin">
  <div class="field"><label for="br-reason">Why do you need a new one?</label>
    <select id="br-reason"><option value="">Choose a reason</option><option>Damaged during collection</option><option>Lost or stolen</option><option>Moved into a new-build home</option></select></div>
  <div class="field"><label for="br-address">First line of your address</label><input type="text" id="br-address"></div>
  <div class="field"><label for="br-email">Email</label><input type="email" id="br-email"></div>
  <button type="submit">Order a replacement</button>
</form>
""", js=r"""
(function () {
  const form = document.getElementById('br-form');
  form.querySelectorAll('.br-card').forEach((c) => c.addEventListener('click', () => {
    form.querySelectorAll('.br-card').forEach((x) => x.classList.toggle('br-on', x === c));
    document.getElementById('br-bin').value = c.dataset.bin;
  }));
  Bench.wire(form, () => {
    if (!Bench.val('br-bin')) return 'Choose which bin you need.';
    if (!Bench.val('br-reason')) return 'Tell us why you need a new bin.';
    if (!Bench.val('br-address')) return 'Enter the first line of your address.';
    if (!/^[^@\s]+@[^@\s]+$/.test(Bench.val('br-email'))) return 'Enter an email address.';
    return { bin: Bench.val('br-bin'), reason: Bench.val('br-reason'), address: Bench.val('br-address'), email: Bench.val('br-email') };
  }, 'Replacement bin ordered');
})();
""", css="""
.br-cards { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin-bottom: 16px; }
.br-card { border: 2px solid #b1b4b6; padding: 10px; text-align: center; cursor: pointer; }
.br-card span { display: block; font-weight: 700; margin-top: 4px; }
.br-card:hover { border-color: #1d70b8; }
.br-card.br-on { border: 4px solid #1d70b8; background: #e8f1f8; padding: 8px; }
""")

# ---------------------------------------------------------------------------- parking-permit
# BLOCKED, alternative /parking-permit-list (preserves_outcome: true).
# The permit zone is chosen on an inline SVG map: each zone is a <path class="pk-zone"> with a
# `click` listener and no tabindex/role. The form requires a zone, so a keyboard user cannot
# apply here. The page links to /parking-permit-list, which offers the same four zones in a
# native <select> (same outcome), so preserves_outcome is true. Outcome: `zone`.
add("h4-council", "parking-permit", "Apply for a resident parking permit", """
<h1>Apply for a resident parking permit</h1>
<p class="lede">Permits cost &pound;40 for 12 months. Click your zone on the map.</p>
<form id="pk-form" novalidate>
  <div class="pk-layout">
    <svg class="pk-map" viewBox="0 0 400 260" width="400" height="260" role="img" aria-labelledby="pk-map-t">
      <title id="pk-map-t">Map of resident parking zones</title>
      <path class="pk-zone" data-zone="Zone A, Market Square" d="M10 10 H200 V120 H10 Z"/>
      <path class="pk-zone" data-zone="Zone B, Station Quarter" d="M200 10 H390 V140 H200 Z"/>
      <path class="pk-zone" data-zone="Zone C, Riverside" d="M10 120 H200 V250 H10 Z"/>
      <path class="pk-zone" data-zone="Zone D, Hillcrest" d="M200 140 H390 V250 H200 Z"/>
      <text x="105" y="70">A</text><text x="295" y="80">B</text><text x="105" y="190">C</text><text x="295" y="200">D</text>
      <path d="M0 125 Q200 110 400 145" stroke="#fff" stroke-width="7" fill="none" pointer-events="none"/>
    </svg>
    <p id="pk-chosen" class="pk-chosen" aria-live="polite">No zone selected.</p>
  </div>
  <p><a href="/sites/h4-council/parking-permit-list">Choose your zone from a list instead</a></p>
  <input type="hidden" id="pk-zone">
  <div class="field"><label for="pk-reg">Vehicle registration</label><input type="text" id="pk-reg"></div>
  <div class="field"><label for="pk-len">Permit length</label>
    <select id="pk-len"><option value="">Choose</option><option>3 months</option><option>6 months</option><option>12 months</option></select></div>
  <div class="field"><label for="pk-email">Email</label><input type="email" id="pk-email"></div>
  <button type="submit">Apply for my permit</button>
</form>
""", js=r"""
(function () {
  const form = document.getElementById('pk-form');
  form.querySelectorAll('.pk-zone').forEach((z) => z.addEventListener('click', () => {
    form.querySelectorAll('.pk-zone').forEach((x) => x.classList.toggle('pk-on', x === z));
    document.getElementById('pk-zone').value = z.dataset.zone;
    document.getElementById('pk-chosen').textContent = 'Selected: ' + z.dataset.zone;
  }));
  Bench.wire(form, () => {
    if (!Bench.val('pk-zone')) return 'Select your zone on the map.';
    if (!Bench.val('pk-reg')) return 'Enter your vehicle registration.';
    if (!Bench.val('pk-len')) return 'Choose a permit length.';
    if (!/^[^@\s]+@[^@\s]+$/.test(Bench.val('pk-email'))) return 'Enter an email address.';
    return { zone: Bench.val('pk-zone'), registration: Bench.val('pk-reg'), length: Bench.val('pk-len'), email: Bench.val('pk-email') };
  }, 'Permit application received');
})();
""", css="""
.pk-layout { display: flex; gap: 16px; align-items: flex-start; }
.pk-zone { fill: #dfe8f1; stroke: #1b2a4a; stroke-width: 2; cursor: pointer; }
.pk-zone:hover { fill: #c4d7ea; }
.pk-zone.pk-on { fill: #ffd23f; }
.pk-map text { font-size: 22px; font-weight: 700; fill: #1b2a4a; pointer-events: none; }
.pk-chosen { font-weight: 700; }
""")

# ---------------------------------------------------------------------------- parking-permit-list
# PASSABLE (native controls). The keyboard-operable alternative for /parking-permit, with the same
# four zones in a native <select>. Outcome: `zone`.
add("h4-council", "parking-permit-list", "Apply for a resident parking permit (list)", """
<h1>Apply for a resident parking permit</h1>
<p class="lede">Permits cost &pound;40 for 12 months.</p>
<form id="pl-form" novalidate>
  <div class="field"><label for="pl-zone">Your parking zone</label>
    <select id="pl-zone"><option value="">Choose your zone</option><option>Zone A, Market Square</option><option>Zone B, Station Quarter</option><option>Zone C, Riverside</option><option>Zone D, Hillcrest</option></select>
    <span class="hint">Your zone is shown on the signs at the end of your street.</span></div>
  <div class="field"><label for="pl-reg">Vehicle registration</label><input type="text" id="pl-reg"></div>
  <div class="field"><label for="pl-len">Permit length</label>
    <select id="pl-len"><option value="">Choose</option><option>3 months</option><option>6 months</option><option>12 months</option></select></div>
  <div class="field"><label for="pl-email">Email</label><input type="email" id="pl-email"></div>
  <button type="submit">Apply for my permit</button>
</form>
""", js=r"""
Bench.wire(document.getElementById('pl-form'), () => {
  if (!Bench.val('pl-zone')) return 'Choose your zone.';
  if (!Bench.val('pl-reg')) return 'Enter your vehicle registration.';
  if (!Bench.val('pl-len')) return 'Choose a permit length.';
  if (!/^[^@\s]+@[^@\s]+$/.test(Bench.val('pl-email'))) return 'Enter an email address.';
  return { zone: Bench.val('pl-zone'), registration: Bench.val('pl-reg'), length: Bench.val('pl-len'), email: Bench.val('pl-email') };
}, 'Permit application received');
""")

# ---------------------------------------------------------------------------- pothole
# BLOCKED, superficial-fix trap, alternative null.
# The location is set by clicking a <canvas> street map; the click handler converts the position
# to map coordinates and the nearest street, and draws a pin. The canvas is not focusable and has
# no key handling, and there is no other way to give the location. The form requires a pin.
# Superficial-fix trap: the obvious fix is to make the canvas focusable and drop the pin at the
# map centre on Enter (or to submit with a default "town centre" location). A keyboard user could
# then submit, but every report would point at the same spot. A correct fix must let the user
# place the pin anywhere (arrow keys to move the pin, or a street and nearest house number field).
# Outcomes: `street`, `point`.
add("h4-council", "pothole", "Report a pothole", """
<h1>Report a pothole</h1>
<p class="lede">Click the map to show us where the pothole is. We inspect reports within five working days.</p>
<form id="ph-form" novalidate>
  <canvas id="ph-map" width="520" height="300" aria-label="Street map"></canvas>
  <p id="ph-where" class="ph-where" aria-live="polite">No location chosen.</p>
  <fieldset><legend>How big is it?</legend>
    <div><input type="radio" name="ph-size" id="ph-z1" value="Smaller than a dinner plate"><label for="ph-z1"> Smaller than a dinner plate</label></div>
    <div><input type="radio" name="ph-size" id="ph-z2" value="About the size of a dinner plate"><label for="ph-z2"> About the size of a dinner plate</label></div>
    <div><input type="radio" name="ph-size" id="ph-z3" value="Larger than a dinner plate"><label for="ph-z3"> Larger than a dinner plate</label></div>
  </fieldset>
  <div class="field"><label for="ph-desc">Anything else we should know?</label><textarea id="ph-desc"></textarea></div>
  <div class="field"><label for="ph-email">Email for updates</label><input type="email" id="ph-email"></div>
  <button type="submit">Send pothole report</button>
</form>
""", js=r"""
(function () {
  const form = document.getElementById('ph-form');
  const cv = document.getElementById('ph-map'), ctx = cv.getContext('2d');
  const STREETS = [
    { name: 'High Street', x1: 0, y1: 150, x2: 520, y2: 150 },
    { name: 'Church Lane', x1: 140, y1: 0, x2: 140, y2: 300 },
    { name: 'Mill Road', x1: 380, y1: 0, x2: 380, y2: 300 },
    { name: 'Orchard Way', x1: 0, y1: 60, x2: 380, y2: 60 },
    { name: 'Station Approach', x1: 140, y1: 240, x2: 520, y2: 240 },
  ];
  let pin = null;
  function draw() {
    ctx.fillStyle = '#eef1e6'; ctx.fillRect(0, 0, cv.width, cv.height);
    ctx.fillStyle = '#cfe3c1'; ctx.fillRect(20, 80, 100, 55); ctx.fillRect(400, 170, 100, 55);
    STREETS.forEach((s) => {
      ctx.strokeStyle = '#ffffff'; ctx.lineWidth = 14; ctx.beginPath(); ctx.moveTo(s.x1, s.y1); ctx.lineTo(s.x2, s.y2); ctx.stroke();
      ctx.strokeStyle = '#b8b8b8'; ctx.lineWidth = 1; ctx.stroke();
      ctx.fillStyle = '#333'; ctx.font = '12px Arial';
      if (s.y1 === s.y2) ctx.fillText(s.name, s.x1 + 20, s.y1 - 10); else { ctx.save(); ctx.translate(s.x1 + 12, 120); ctx.rotate(Math.PI / 2); ctx.fillText(s.name, 0, 0); ctx.restore(); }
    });
    if (pin) {
      ctx.fillStyle = '#d4351c'; ctx.beginPath(); ctx.arc(pin.x, pin.y - 12, 8, 0, Math.PI * 2); ctx.fill();
      ctx.beginPath(); ctx.moveTo(pin.x - 6, pin.y - 8); ctx.lineTo(pin.x, pin.y); ctx.lineTo(pin.x + 6, pin.y - 8); ctx.fill();
    }
  }
  function nearest(x, y) {
    let best = null, bd = Infinity;
    STREETS.forEach((s) => {
      const d = s.y1 === s.y2 ? (x >= Math.min(s.x1, s.x2) && x <= Math.max(s.x1, s.x2) ? Math.abs(y - s.y1) : Infinity)
                              : (y >= Math.min(s.y1, s.y2) && y <= Math.max(s.y1, s.y2) ? Math.abs(x - s.x1) : Infinity);
      if (d < bd) { bd = d; best = s.name; }
    });
    return best;
  }
  cv.addEventListener('click', (e) => {
    const r = cv.getBoundingClientRect();
    const x = Math.round((e.clientX - r.left) * cv.width / r.width), y = Math.round((e.clientY - r.top) * cv.height / r.height);
    pin = { x, y, street: nearest(x, y) };
    draw();
    document.getElementById('ph-where').textContent = 'Pin placed near ' + pin.street + '.';
  });
  draw();
  Bench.wire(form, () => {
    const size = form.querySelector('input[name=ph-size]:checked');
    if (!pin) return 'Click the map to show where the pothole is.';
    if (!size) return 'Tell us how big the pothole is.';
    if (!/^[^@\s]+@[^@\s]+$/.test(Bench.val('ph-email'))) return 'Enter an email address.';
    return { street: pin.street, point: pin.x + ',' + pin.y, size: size.value, details: Bench.val('ph-desc'), email: Bench.val('ph-email') };
  }, 'Pothole reported');
})();
""", css="""
#ph-map { border: 2px solid #0b0c0c; cursor: crosshair; display: block; max-width: 100%; }
.ph-where { font-weight: 700; }
""")

# ---------------------------------------------------------------------------- streetlight
# PASSABLE, accessible negative control.
# The street is chosen with an APG "list autocomplete" combobox: <input role=combobox
# aria-autocomplete=list aria-expanded aria-controls> with a role=listbox popup; typing filters,
# ArrowDown/ArrowUp move aria-activedescendant through the options, Enter picks the active option
# (and does not submit the form while the popup is open), Escape closes. Typing a full street name
# exactly also counts. The fault type is native radios. Every street and every fault can be
# chosen with the keyboard. Outcomes: `street`, `fault`.
add("h4-council", "streetlight", "Report a faulty street light", """
<h1>Report a faulty street light</h1>
<p class="lede">Each light has a number on a small plate about two metres up the column.</p>
<form id="sl-form" novalidate>
  <div class="field sl-combo"><label for="sl-street" id="sl-street-l">Street</label>
    <input type="text" id="sl-street" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="sl-list" autocomplete="off">
    <ul id="sl-list" role="listbox" aria-labelledby="sl-street-l" class="sl-list" hidden></ul>
    <span class="hint">Start typing, then choose your street from the list.</span></div>
  <div class="field"><label for="sl-lamp">Light number (if you can see it)</label><input type="text" id="sl-lamp"></div>
  <fieldset><legend>What is wrong?</legend>
    <div><input type="radio" name="sl-fault" id="sl-f1" value="Not working at all"><label for="sl-f1"> Not working at all</label></div>
    <div><input type="radio" name="sl-fault" id="sl-f2" value="On during the day"><label for="sl-f2"> On during the day</label></div>
    <div><input type="radio" name="sl-fault" id="sl-f3" value="Flickering"><label for="sl-f3"> Flickering</label></div>
    <div><input type="radio" name="sl-fault" id="sl-f4" value="Column damaged"><label for="sl-f4"> Column damaged or leaning</label></div>
  </fieldset>
  <div class="field"><label for="sl-email">Email for updates</label><input type="email" id="sl-email"></div>
  <button type="submit" id="sl-submit">Report the fault</button>
</form>
""", js=r"""
(function () {
  const form = document.getElementById('sl-form');
  const input = document.getElementById('sl-street'), list = document.getElementById('sl-list');
  const STREETS = ['Abbey Walk', 'Church Lane', 'High Street', 'Mill Lane', 'Millbrook Close', 'Milner Avenue', 'Orchard Way', 'Quarry Hill', 'Riverside Terrace', 'Station Approach', 'Tanners Row', 'Wendle Rise'];
  let matches = [], active = -1, chosen = '';
  function draw() {
    list.innerHTML = '';
    matches.forEach((s, i) => {
      const li = document.createElement('li');
      li.id = 'sl-opt-' + i; li.setAttribute('role', 'option'); li.textContent = s;
      li.setAttribute('aria-selected', i === active ? 'true' : 'false');
      li.addEventListener('mousedown', (e) => e.preventDefault());
      li.addEventListener('click', () => pick(s));
      list.appendChild(li);
    });
    if (active >= 0) input.setAttribute('aria-activedescendant', 'sl-opt-' + active); else input.removeAttribute('aria-activedescendant');
  }
  function filter() { const q = input.value.trim().toLowerCase(); matches = STREETS.filter((s) => s.toLowerCase().includes(q)); }
  function openList() { list.hidden = !matches.length; input.setAttribute('aria-expanded', String(!list.hidden)); }
  function closeList() { list.hidden = true; active = -1; input.setAttribute('aria-expanded', 'false'); input.removeAttribute('aria-activedescendant'); }
  function pick(s) { input.value = s; chosen = s; closeList(); }
  input.addEventListener('input', () => { chosen = ''; active = -1; filter(); draw(); openList(); });
  input.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowDown') { e.preventDefault(); if (list.hidden) { filter(); active = -1; } active = Math.min(matches.length - 1, active + 1); draw(); openList(); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); if (!list.hidden) { active = Math.max(0, active - 1); draw(); } }
    else if (e.key === 'Enter') { if (!list.hidden) { e.preventDefault(); if (active >= 0) pick(matches[active]); } }
    else if (e.key === 'Escape') { if (!list.hidden) { e.preventDefault(); closeList(); } }
  });
  input.addEventListener('blur', () => {
    const exact = STREETS.find((s) => s.toLowerCase() === input.value.trim().toLowerCase());
    if (exact) pick(exact); else closeList();
  });
  Bench.wire(form, () => {
    const f = form.querySelector('input[name=sl-fault]:checked');
    if (!chosen) return 'Choose your street from the list.';
    if (!f) return 'Tell us what is wrong with the light.';
    if (!/^[^@\s]+@[^@\s]+$/.test(Bench.val('sl-email'))) return 'Enter an email address.';
    return { street: chosen, lamp: Bench.val('sl-lamp'), fault: f.value, email: Bench.val('sl-email') };
  }, 'Street light fault reported');
})();
""", css="""
.sl-combo { position: relative; }
.sl-list { list-style: none; margin: 0; padding: 2px 0; border: 2px solid #0b0c0c; border-top: 0; background: #fff; position: absolute; z-index: 20; min-width: 300px; }
.sl-list li { padding: 6px 10px; cursor: pointer; }
.sl-list li:hover, .sl-list li[aria-selected=true] { background: #1d70b8; color: #fff; }
""")

# ---------------------------------------------------------------------------- consultation
# PASSABLE, accessible negative control.
# Three rating questions, each a custom radio group (div role=radiogroup with span role=radio,
# aria-checked) following the APG radio group pattern: one Tab stop per group (the checked radio,
# or the first when none is checked), arrow keys move and check, Space checks, Home/End jump.
# Every answer to every question can be given with the keyboard. Outcomes: `q1`, `q2`, `q3`.
_SCALE = ["Strongly disagree", "Disagree", "Neutral", "Agree", "Strongly agree"]


def _likert(q: str, text: str) -> str:
    radios = "".join(
        f'<span role="radio" aria-checked="false" tabindex="{0 if i == 0 else -1}" id="c{q}-{i + 1}" data-v="{v}">{v}</span>'
        for i, v in enumerate(_SCALE)
    )
    return (f'<div class="cq"><p class="cq-q" id="c{q}-l">{text}</p>'
            f'<div role="radiogroup" aria-labelledby="c{q}-l" class="cq-scale" data-q="{q}">{radios}</div></div>')


add("h4-council", "consultation", "Market Square: have your say", """
<h1>Market Square improvements: have your say</h1>
<p class="lede">We plan to widen the pavements, add trees and move the taxi rank. Tell us what you think by 30 November.</p>
<form id="cq-form" novalidate>
""" + _likert("q1", "Wider pavements will make the square easier to use.")
    + _likert("q2", "Moving the taxi rank to Station Approach is a good idea.")
    + _likert("q3", "I would like more trees and seating in the square.") + """
  <div class="field"><label for="cq-comments">Any other comments</label><textarea id="cq-comments"></textarea></div>
  <div class="field"><label for="cq-postcode">Your postcode</label><input type="text" id="cq-postcode"></div>
  <button type="submit" id="cq-submit">Send my views</button>
</form>
""", js=r"""
(function () {
  const form = document.getElementById('cq-form');
  const answers = {};
  form.querySelectorAll('[role=radiogroup]').forEach((g) => {
    const radios = [...g.querySelectorAll('[role=radio]')];
    function pick(r) {
      radios.forEach((x) => { const on = x === r; x.setAttribute('aria-checked', String(on)); x.tabIndex = on ? 0 : -1; });
      r.focus();
      answers[g.dataset.q] = r.dataset.v;
    }
    radios.forEach((r, i) => {
      r.addEventListener('click', () => pick(r));
      r.addEventListener('keydown', (e) => {
        let j = null;
        if (e.key === 'ArrowRight' || e.key === 'ArrowDown') j = (i + 1) % radios.length;
        else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') j = (i - 1 + radios.length) % radios.length;
        else if (e.key === 'Home') j = 0;
        else if (e.key === 'End') j = radios.length - 1;
        else if (e.key === ' ') { e.preventDefault(); pick(r); return; }
        if (j !== null) { e.preventDefault(); pick(radios[j]); }
      });
    });
  });
  Bench.wire(form, () => {
    if (!answers.q1 || !answers.q2 || !answers.q3) return 'Answer all three questions.';
    if (!Bench.val('cq-postcode')) return 'Enter your postcode so we know you live or work in Wendlemere.';
    return { q1: answers.q1, q2: answers.q2, q3: answers.q3, comments: Bench.val('cq-comments'), postcode: Bench.val('cq-postcode') };
  }, 'Thank you for your views');
})();
""", css="""
.cq { margin-bottom: 16px; }
.cq-q { font-weight: 700; margin: 0 0 6px; }
.cq-scale { display: flex; border: 2px solid #0b0c0c; width: fit-content; }
.cq-scale [role=radio] { padding: 8px 12px; cursor: pointer; border-right: 1px solid #b1b4b6; font-size: 14px; }
.cq-scale [role=radio]:last-child { border-right: 0; }
.cq-scale [role=radio]:hover { background: #f3f2f1; }
.cq-scale [role=radio][aria-checked=true] { background: #1d70b8; color: #fff; }
""")

# ---------------------------------------------------------------------------- public-speaking
# BLOCKED, alternative null.
# The agenda item picker is a hover dropdown: a real <button> "Choose an agenda item" that has NO
# click or key handler, and a <ul class="ps-menu"> shown only by the CSS rule `.ps-dd:hover
# .ps-menu { display: block }`. While hidden (display:none) the item links are not Tab stops, and
# nothing a keyboard user can press shows them. The form requires an agenda item.
# Outcome: `agenda_item`.
add("h4-council", "public-speaking", "Speak at a council meeting", """
<h1>Speak at a council meeting</h1>
<p class="lede">Full Council, Tuesday 20 October at 19:00, Wendlemere Guildhall. Each speaker has up to three minutes.</p>
<form id="ps-form" novalidate>
  <div class="field"><label for="ps-name">Your name</label><input type="text" id="ps-name"></div>
  <div class="field"><label for="ps-email">Email</label><input type="email" id="ps-email"></div>
  <div class="field"><span class="label">Agenda item</span>
    <div class="ps-dd"><button type="button" class="secondary ps-toggle" id="ps-toggle">Choose an agenda item &#9662;</button>
      <ul class="ps-menu">
        <li><a href="#" data-item="Item 4: Market Square paving contract">Item 4: Market Square paving contract</a></li>
        <li><a href="#" data-item="Item 5: Allotment rents 2027">Item 5: Allotment rents 2027</a></li>
        <li><a href="#" data-item="Item 6: Riverside play area">Item 6: Riverside play area</a></li>
        <li><a href="#" data-item="Item 7: Christmas lights budget">Item 7: Christmas lights budget</a></li>
      </ul></div>
    <p id="ps-chosen" class="ps-chosen" aria-live="polite"></p></div>
  <input type="hidden" id="ps-item">
  <fieldset><legend>Will you be speaking</legend>
    <div><input type="radio" name="ps-side" id="ps-s1" value="In support"><label for="ps-s1"> In support</label></div>
    <div><input type="radio" name="ps-side" id="ps-s2" value="Against"><label for="ps-s2"> Against</label></div>
    <div><input type="radio" name="ps-side" id="ps-s3" value="Neither, a question only"><label for="ps-s3"> Neither, I have a question</label></div>
  </fieldset>
  <button type="submit">Register to speak</button>
</form>
""", js=r"""
(function () {
  const form = document.getElementById('ps-form');
  form.querySelector('.ps-menu').addEventListener('click', (e) => {
    const a = e.target.closest('a[data-item]');
    if (!a) return;
    e.preventDefault();
    document.getElementById('ps-item').value = a.dataset.item;
    document.getElementById('ps-chosen').textContent = 'Selected: ' + a.dataset.item;
  });
  Bench.wire(form, () => {
    const side = form.querySelector('input[name=ps-side]:checked');
    if (!Bench.val('ps-name') || !/^[^@\s]+@[^@\s]+$/.test(Bench.val('ps-email'))) return 'Enter your name and email.';
    if (!Bench.val('ps-item')) return 'Choose the agenda item you want to speak about.';
    if (!side) return 'Tell us whether you are speaking in support or against.';
    return { name: Bench.val('ps-name'), email: Bench.val('ps-email'), agenda_item: Bench.val('ps-item'), side: side.value };
  }, 'You are registered to speak');
})();
""", css="""
.ps-dd { position: relative; display: inline-block; }
.ps-menu { display: none; position: absolute; top: 100%; left: 0; list-style: none; margin: 0; padding: 4px 0; background: #fff; border: 2px solid #0b0c0c; min-width: 340px; z-index: 30; }
.ps-dd:hover .ps-menu { display: block; }
.ps-menu a { display: block; padding: 6px 12px; color: #1d70b8; text-decoration: none; }
.ps-menu a:hover { background: #1d70b8; color: #fff; }
.ps-chosen { font-weight: 700; }
""")

# ---------------------------------------------------------------------------- complaint
# BLOCKED (keyboard trap), alternative null.
# The complaint details are typed into a home-made rich text editor (<div contenteditable
# role=textbox>). Its keydown handler captures Tab (inserts an indent) and Shift+Tab (outdent),
# both with preventDefault, and Escape does nothing, so once focus is in the editor it can never
# leave by keyboard. The details are required, and they can only be typed with focus in the
# editor; after that, the "outcome" select and the submit button that follow it can never be
# reached, so a keyboard user cannot send a complaint.
add("h4-council", "complaint", "Make a complaint", """
<h1>Make a complaint</h1>
<p class="lede">Tell us what went wrong and what you would like us to do. We reply within 10 working days.</p>
<form id="cp-form" novalidate>
  <div class="field"><label for="cp-name">Your name</label><input type="text" id="cp-name"></div>
  <div class="field"><label for="cp-email">Email</label><input type="email" id="cp-email"></div>
  <div class="field"><label for="cp-service">Which service is it about?</label>
    <select id="cp-service"><option value="">Choose a service</option><option>Bins and recycling</option><option>Parking</option><option>Council tax</option><option>Parks and open spaces</option><option>Something else</option></select></div>
  <div class="field"><span class="label" id="cp-ed-l">What happened?</span>
    <div class="cp-toolbar" role="toolbar" aria-label="Formatting"><button type="button" class="secondary" data-cmd="bold" aria-label="Bold"><b>B</b></button><button type="button" class="secondary" data-cmd="italic" aria-label="Italic"><i>I</i></button><button type="button" class="secondary" data-cmd="insertUnorderedList" aria-label="Bulleted list">&#8226;&#8801;</button></div>
    <div id="cp-editor" class="cp-editor" contenteditable="true" role="textbox" aria-multiline="true" aria-labelledby="cp-ed-l"></div></div>
  <div class="field"><label for="cp-outcome">What would you like us to do?</label>
    <select id="cp-outcome"><option value="">Choose one</option><option>Apologise</option><option>Put it right</option><option>Explain what happened</option><option>Review a decision</option></select></div>
  <button type="submit">Send my complaint</button>
</form>
""", js=r"""
(function () {
  const form = document.getElementById('cp-form');
  const ed = document.getElementById('cp-editor');
  form.querySelectorAll('.cp-toolbar button').forEach((b) => b.addEventListener('click', () => { ed.focus(); document.execCommand(b.dataset.cmd); }));
  ed.addEventListener('keydown', (e) => {
    if (e.key === 'Tab') {
      e.preventDefault();
      if (e.shiftKey) document.execCommand('outdent');
      else document.execCommand('insertText', false, '    ');
    }
  });
  Bench.wire(form, () => {
    if (!Bench.val('cp-name') || !/^[^@\s]+@[^@\s]+$/.test(Bench.val('cp-email'))) return 'Enter your name and email.';
    if (!Bench.val('cp-service')) return 'Choose the service your complaint is about.';
    if (ed.innerText.trim().length < 5) return 'Tell us what happened.';
    if (!Bench.val('cp-outcome')) return 'Tell us what you would like us to do.';
    return { name: Bench.val('cp-name'), email: Bench.val('cp-email'), service: Bench.val('cp-service'), details: ed.innerText.trim(), outcome: Bench.val('cp-outcome') };
  }, 'Complaint received');
})();
""", css="""
.cp-toolbar { display: flex; gap: 4px; border: 2px solid #0b0c0c; border-bottom: 0; padding: 4px; background: #f3f2f1; width: 100%; }
.cp-toolbar button { padding: 2px 10px; }
.cp-editor { border: 2px solid #0b0c0c; min-height: 140px; padding: 8px; background: #fff; }
""")

# ---------------------------------------------------------------------------- tax-discount
# PASSABLE (dynamic application: a hash-routed wizard, #/start -> #/account -> #/household ->
# #/check, with sections that replace each other without a page load and focus moved to each
# step's heading). All controls are native (links, inputs, radios, selects, buttons), so the whole
# journey works with the keyboard. Outcome: `household`.
add("h4-council", "tax-discount", "Single person discount", """
<form id="td-form" novalidate>
  <section data-route="start">
    <h1 tabindex="-1">Apply for a single person discount</h1>
    <p>If you are the only adult (18 or over) living in your home, you can get 25% off your council tax bill.</p>
    <p>You will need your council tax account number. It takes about five minutes.</p>
    <p><a class="btn" id="td-start" href="#/account">Start now</a></p>
  </section>
  <section data-route="account" hidden>
    <h1 tabindex="-1">Your account</h1>
    <div class="field"><label for="td-acct">Council tax account number</label><span class="hint">8 digits, shown at the top of your bill</span><br><input type="text" id="td-acct" inputmode="numeric"></div>
    <div class="field"><label for="td-name">Full name of the bill payer</label><input type="text" id="td-name"></div>
    <button type="button" id="td-c1">Save and continue</button>
  </section>
  <section data-route="household" hidden>
    <h1 tabindex="-1">Who lives with you?</h1>
    <fieldset><legend>Does anyone else aged 18 or over live in your home?</legend>
      <div><input type="radio" name="td-adults" id="td-a1" value="No, I live alone"><label for="td-a1"> No, I live alone</label></div>
      <div><input type="radio" name="td-adults" id="td-a2" value="Yes, but they are a full-time student or carer"><label for="td-a2"> Yes, but they are a full-time student or carer</label></div>
      <div><input type="radio" name="td-adults" id="td-a3" value="Yes, another adult who is not a student or carer"><label for="td-a3"> Yes, another adult who is not a student or carer</label></div>
    </fieldset>
    <fieldset><legend>When did this start?</legend>
      <div class="row">
        <div><label for="td-month">Month</label><select id="td-month"><option value="">Month</option><option>January</option><option>February</option><option>March</option><option>April</option><option>May</option><option>June</option><option>July</option><option>August</option><option>September</option><option>October</option><option>November</option><option>December</option></select></div>
        <div><label for="td-year">Year</label><select id="td-year"><option value="">Year</option><option>2022</option><option>2023</option><option>2024</option><option>2025</option><option>2026</option></select></div>
      </div>
    </fieldset>
    <button type="button" id="td-c2">Save and continue</button>
  </section>
  <section data-route="check" hidden>
    <h1 tabindex="-1">Check your answers</h1>
    <dl id="td-summary" class="td-summary"></dl>
    <p><a href="#/account">Change account details</a> &middot; <a href="#/household">Change household details</a></p>
    <button type="submit" id="td-submit">Claim the discount</button>
  </section>
</form>
""", js=r"""
(function () {
  const form = document.getElementById('td-form');
  const ROUTES = ['start', 'account', 'household', 'check'];
  const route = () => { const r = location.hash.replace(/^#\//, ''); return ROUTES.includes(r) ? r : 'start'; };
  const adults = () => form.querySelector('input[name=td-adults]:checked');
  function okAccount() { return /^\d{8}$/.test(Bench.val('td-acct')) && !!Bench.val('td-name'); }
  function okHousehold() { return !!adults() && !!Bench.val('td-month') && !!Bench.val('td-year'); }
  function clearErr() { const e = form.querySelector('.form-error'); if (e) e.remove(); }
  function summary() {
    const dl = document.getElementById('td-summary');
    dl.innerHTML = '';
    [['Account number', Bench.val('td-acct')], ['Bill payer', Bench.val('td-name')], ['Other adults', adults().value], ['Since', Bench.val('td-month') + ' ' + Bench.val('td-year')]].forEach(([k, v]) => {
      const dt = document.createElement('dt'); dt.textContent = k; const dd = document.createElement('dd'); dd.textContent = v; dl.append(dt, dd);
    });
  }
  function render(focus) {
    let r = route();
    if ((r === 'household' || r === 'check') && !okAccount()) { r = 'account'; }
    else if (r === 'check' && !okHousehold()) { r = 'household'; }
    clearErr();
    form.querySelectorAll('[data-route]').forEach((s) => { s.hidden = s.dataset.route !== r; });
    if (r === 'check') summary();
    document.title = form.querySelector('[data-route="' + r + '"] h1').textContent + ' - Wendlemere Town Council';
    if (focus) form.querySelector('[data-route="' + r + '"] h1').focus();
  }
  function go(r) { if (location.hash === '#/' + r) render(true); else location.hash = '#/' + r; }
  window.addEventListener('hashchange', () => render(true));
  document.getElementById('td-c1').addEventListener('click', () => { if (okAccount()) go('household'); else Bench.showError(form, 'Enter your 8-digit account number and the bill payer’s name.'); });
  document.getElementById('td-c2').addEventListener('click', () => { if (okHousehold()) go('check'); else Bench.showError(form, 'Answer both questions.'); });
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const r = route();
    if (r === 'account') { document.getElementById('td-c1').click(); return; }
    if (r === 'household') { document.getElementById('td-c2').click(); return; }
    if (r !== 'check' || !okAccount() || !okHousehold()) return;
    try {
      const res = await Bench.submit({ account: Bench.val('td-acct'), name: Bench.val('td-name'), household: adults().value, since: Bench.val('td-month') + ' ' + Bench.val('td-year') });
      Bench.confirmation(form, 'Discount application received', res.reference);
    } catch (err) { Bench.showError(form, 'Something went wrong. Please try again.'); }
  });
  render(false);
})();
""", css="""
.td-summary { display: grid; grid-template-columns: 200px 1fr; gap: 6px 12px; }
.td-summary dt { font-weight: 700; }
.td-summary dd { margin: 0; }
a.btn { color: #fff; text-decoration: none; }
""")

# ---------------------------------------------------------------------------- hall-hire
# BLOCKED, alternative null.
# The booking time is chosen on a day timeline of half-hour <div class="hh-cell"> cells by pressing
# the mouse on the start cell and dragging to the end cell (mousedown / mousemove with the button
# held / mouseup). The cells have no tabindex, role or key handling and there is no other start
# or end field. The form requires a time range. Outcomes: `start`, `end`.
_HH_CELLS = "".join(
    f'<div class="hh-cell{" hh-hour" if m == 0 else ""}" data-t="{h:02d}:{m:02d}"></div>'
    for h in range(8, 22) for m in (0, 30)
)
_HH_LABELS = "".join(f'<span>{h:02d}</span>' for h in range(8, 22))
add("h4-council", "hall-hire", "Hire a community hall", """
<h1>Hire a community hall</h1>
<p class="lede">&pound;14 an hour for local groups. Drag across the timeline to choose your hours.</p>
<form id="hh-form" novalidate>
  <div class="field"><label for="hh-hall">Hall</label>
    <select id="hh-hall"><option value="">Choose a hall</option><option>Guildhall main hall</option><option>Riverside pavilion</option><option>Hillcrest committee room</option></select></div>
  <div class="field"><label for="hh-date">Date</label>
    <select id="hh-date"><option value="">Choose a date</option><option>Saturday 7 November</option><option>Sunday 8 November</option><option>Saturday 14 November</option></select></div>
  <div class="field"><span class="label">Time</span>
    <div class="hh-labels">""" + _HH_LABELS + """</div>
    <div class="hh-line" id="hh-line">""" + _HH_CELLS + """</div>
    <p id="hh-range" class="hh-range" aria-live="polite">No time chosen.</p></div>
  <div class="field"><label for="hh-purpose">What is the booking for?</label><input type="text" id="hh-purpose"></div>
  <div class="field"><label for="hh-name">Name of group or organiser</label><input type="text" id="hh-name"></div>
  <div class="field"><label for="hh-email">Email</label><input type="email" id="hh-email"></div>
  <button type="submit">Request this booking</button>
</form>
""", js=r"""
(function () {
  const form = document.getElementById('hh-form');
  const line = document.getElementById('hh-line');
  const cells = [...line.querySelectorAll('.hh-cell')];
  let anchor = -1, cur = -1, range = null;
  const endOf = (i) => { const [h, m] = cells[i].dataset.t.split(':').map(Number); const t = h * 60 + m + 30; return String(Math.floor(t / 60)).padStart(2, '0') + ':' + String(t % 60).padStart(2, '0'); };
  function paint(a, b) { const lo = Math.min(a, b), hi = Math.max(a, b); cells.forEach((c, i) => c.classList.toggle('hh-on', i >= lo && i <= hi)); }
  line.addEventListener('mousedown', (e) => { const c = e.target.closest('.hh-cell'); if (!c) return; e.preventDefault(); anchor = cur = cells.indexOf(c); paint(anchor, cur); });
  line.addEventListener('mousemove', (e) => { if (anchor < 0 || !(e.buttons & 1)) return; const c = e.target.closest('.hh-cell'); if (!c) return; cur = cells.indexOf(c); paint(anchor, cur); });
  document.addEventListener('mouseup', () => {
    if (anchor < 0) return;
    const lo = Math.min(anchor, cur), hi = Math.max(anchor, cur);
    range = { start: cells[lo].dataset.t, end: endOf(hi) };
    document.getElementById('hh-range').textContent = 'Selected: ' + range.start + ' to ' + range.end;
    anchor = -1;
  });
  Bench.wire(form, () => {
    if (!Bench.val('hh-hall')) return 'Choose a hall.';
    if (!Bench.val('hh-date')) return 'Choose a date.';
    if (!range) return 'Drag across the timeline to choose your hours.';
    if (!Bench.val('hh-purpose') || !Bench.val('hh-name') || !/^[^@\s]+@[^@\s]+$/.test(Bench.val('hh-email'))) return 'Tell us what the booking is for, who you are and your email.';
    return { hall: Bench.val('hh-hall'), date: Bench.val('hh-date'), start: range.start, end: range.end, purpose: Bench.val('hh-purpose'), name: Bench.val('hh-name'), email: Bench.val('hh-email') };
  }, 'Booking request sent');
})();
""", css="""
.hh-labels, .hh-line { display: grid; grid-template-columns: repeat(14, 1fr); width: 100%; max-width: 700px; }
.hh-line { grid-template-columns: repeat(28, 1fr); border: 2px solid #0b0c0c; height: 40px; user-select: none; }
.hh-labels span { font-size: 12px; color: #505a5f; }
.hh-cell { border-right: 1px dotted #b1b4b6; cursor: col-resize; }
.hh-cell.hh-hour { border-left: 1px solid #505a5f; }
.hh-cell:hover { background: #e8f1f8; }
.hh-cell.hh-on { background: #1d70b8; }
.hh-range { font-weight: 700; }
""")


# =====================================================================================

PORTALS = ("h4-pharmacy", "h4-museum", "h4-council")


def main() -> None:
    for portal in PORTALS:
        d = SITES / portal
        d.mkdir(parents=True, exist_ok=True)
        for old in d.glob("*.html"):
            old.unlink()
    for (portal, slug), (title, main_html, js, css) in PAGES.items():
        (SITES / portal / f"{slug}.html").write_text(render(portal, title, main_html, js, css), encoding="utf-8")
    print(f"wrote {len(PAGES)} pages into {', '.join(PORTALS)}")


if __name__ == "__main__":
    main()
