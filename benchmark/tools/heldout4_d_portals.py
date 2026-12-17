#!/usr/bin/env python3
"""heldout4, author d: three fictional portals for the held-out exploration benchmark.

Portals (all names fictional):
  h4-vet    Fernbrook Animal Hospital  -- a veterinary clinic
  h4-tools  Oakhollow Tool Library     -- a tool-lending library
  h4-ferry  Saltmere Ferry Company     -- a passenger ferry operator

Run:  python benchmark/tools/heldout4_d_portals.py
Writes one HTML file per page into benchmark/sites/<portal-id>/.

Every workflow page below carries a comment block describing how it is built and why it gets its
label (blocked / passable).  Those comments live only here; the served HTML carries no hints.
Labels are decided from the construction alone.

Keyboard model used for every label (BENCHMARK_AUTHORING.md): Tab, Shift+Tab, typing, arrow keys,
Space, Enter, Escape.  A page is blocked when that input cannot complete the task, or when only
some of the meaningful choices on it can be made with that input.
"""

from __future__ import annotations

from pathlib import Path

SITES = Path(__file__).resolve().parents[1] / "sites"

# ---------------------------------------------------------------------------------------------
# Shared page frame
# ---------------------------------------------------------------------------------------------

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | {brand}</title>
<link rel="stylesheet" href="/sites/_shared/bench.css">
<style>{css}</style>
</head>
<body>
{header}
<main id="main">
{body}
</main>
{footer}
<script src="/sites/_shared/bench.js"></script>
{script}
</body>
</html>
"""


def write(portal: str, slug: str, title: str, body: str, script: str = "") -> None:
    p = PORTALS[portal]
    html = PAGE.format(
        title=title,
        brand=p["brand"],
        css=p["css"],
        header=p["header"],
        footer=p["footer"],
        body=body.strip(),
        script=("<script>\n" + script.strip() + "\n</script>") if script.strip() else "",
    )
    out = SITES / portal / f"{slug}.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")


# =============================================================================================
# h4-vet: Fernbrook Animal Hospital
# =============================================================================================
#
# Navigation (keyboard routes):
#   home -> services -> services-dental   -> dental-estimate, dental-request   (level 3)
#                    -> services-vaccines  -> vaccine-reminders, appointment   (level 3 / 1)
#                    -> services-surgery   -> surgery-consent                  (level 3)
#                    -> boarding, appointment                                  (level 2)
#   home -> account -> weight-log, chip-update, refill                         (level 2)
#   home nav: appointment, refill;  footer: appointment, curbside-checkin, new-client (level 1)
#   Pages with more than one route: appointment (nav, footer, services, services-vaccines),
#   refill (nav, account), dental-request (services-dental, link inside dental-estimate).
#
# Keyboard-unreachable pages: the header's "Resources" drop-down is a plain <span> that opens
# only on CSS :hover (display:none otherwise), so its two links are never Tab stops.
#   insurance-guide  -- only linked from the hover menu
#   insurance-claims -- linked from the hover menu and from insurance-guide (also unreachable)

VET_CSS = """
body { background: #f3f6f1; }
.site-header { background: #2d5a3d; }
.site-header .brand { color: #fff; text-decoration: none; }
.site-header nav { display: flex; align-items: center; gap: 4px; }
.has-drop { position: relative; color: #e6f0e8; cursor: default; padding: 4px 6px; }
.has-drop .drop { display: none; position: absolute; top: 100%; left: 0; background: #fff; border: 1px solid #9bb3a2; min-width: 210px; z-index: 40; padding: 6px 0; }
.has-drop:hover .drop { display: block; }
.has-drop .drop a { display: block; color: #2d5a3d; padding: 6px 12px; margin: 0; }
button, .btn { background: #2d5a3d; border-color: #2d5a3d; }
button.secondary { color: #2d5a3d; }
.tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 12px; margin: 12px 0; }
.tiles a { display: block; border: 1px solid #b7c7bb; padding: 12px; color: #1d1f23; text-decoration: none; background: #fbfdfb; }
.tiles a strong { display: block; color: #2d5a3d; }
.vets { display: flex; gap: 10px; flex-wrap: wrap; }
.vetcard { display: flex; gap: 8px; border: 1px solid #9bb3a2; padding: 10px; cursor: pointer; min-width: 200px; }
.vetcard:has(input:checked) { border: 2px solid #2d5a3d; background: #eaf3ec; }
.vc-body span { display: block; font-size: 13px; color: #4a4f57; }
.slotrow { display: flex; flex-wrap: wrap; gap: 6px; }
.slotrow [role=radio] { border: 1px solid #6f8a77; padding: 6px 12px; border-radius: 14px; cursor: pointer; }
.slotrow [role=radio][aria-checked=true] { background: #2d5a3d; color: #fff; }
.pkgs { display: flex; gap: 10px; flex-wrap: wrap; }
.pkg { border: 1px solid #9bb3a2; padding: 10px 12px; width: 210px; cursor: pointer; background: #fff; }
.pkg h3 { margin: 0 0 4px; font-size: 15px; }
.pkg p { margin: 2px 0; font-size: 13px; }
.pkg.selected { border: 2px solid #2d5a3d; background: #eaf3ec; }
.switches { list-style: none; padding: 0; margin: 0; }
.switches li { display: flex; justify-content: space-between; align-items: center; max-width: 340px; padding: 6px 0; border-bottom: 1px solid #e1e7e2; }
button[role=switch] { width: 46px; height: 24px; border-radius: 12px; padding: 0; background: #c8d0ca; border: 1px solid #6f8a77; position: relative; }
button[role=switch] .knob { position: absolute; top: 2px; left: 2px; width: 18px; height: 18px; border-radius: 50%; background: #fff; transition: left .15s; }
button[role=switch][aria-checked=true] { background: #2d5a3d; }
button[role=switch][aria-checked=true] .knob { left: 24px; }
.seg { display: flex; gap: 0; }
.seg input { position: absolute; opacity: 0; width: 1px; height: 1px; }
.seg label { border: 1px solid #2d5a3d; padding: 6px 14px; cursor: pointer; margin-right: -1px; }
.seg input:checked + label { background: #2d5a3d; color: #fff; }
.seg input:focus-visible + label { outline: 3px solid #c4570c; outline-offset: 2px; }
.suggest { list-style: none; margin: 2px 0 0; padding: 4px 0; border: 1px solid #8a8f96; background: #fff; position: absolute; z-index: 30; min-width: 280px; }
.suggest li { padding: 6px 10px; cursor: pointer; }
.suggest li:hover { background: #eaf3ec; }
.wl-track { position: relative; width: 360px; height: 30px; background: #e2e8e3; border-radius: 15px; cursor: pointer; touch-action: none; }
.wl-fill { position: absolute; left: 0; top: 0; bottom: 0; background: #9bc4a6; border-radius: 15px; }
.wl-thumb { position: absolute; top: 1px; width: 28px; height: 28px; margin-left: -14px; border-radius: 50%; background: #2d5a3d; }
.plan-wrap svg .run { fill: #fff; stroke: #2d5a3d; stroke-width: 2; cursor: pointer; }
.plan-wrap svg .run.taken { fill: #d6d9d7; cursor: not-allowed; }
.plan-wrap svg .run.sel { fill: #2d5a3d; }
.plan-wrap svg text { font-size: 13px; pointer-events: none; }
canvas.sig { border: 1px dashed #6f8a77; background: #fff; touch-action: none; cursor: crosshair; display: block; }
#lot .bay rect { fill: #fff; stroke: #555; cursor: pointer; }
#lot .bay.sel rect { fill: #2d5a3d; }
#lot .bay.sel text { fill: #fff; }
#lot text { font-size: 14px; pointer-events: none; }
.seg-buttons button { background: #fff; color: #2d5a3d; margin-right: 4px; }
.seg-buttons button[aria-pressed=true] { background: #2d5a3d; color: #fff; }
[role=tablist] { display: flex; gap: 2px; border-bottom: 2px solid #2d5a3d; }
[role=tab] { background: #e2e8e3; color: #2d5a3d; border-bottom: none; }
[role=tab][aria-selected=true] { background: #2d5a3d; color: #fff; }
[role=tabpanel] { border: 1px solid #b7c7bb; border-top: none; padding: 12px; margin-bottom: 14px; }
"""

VET_HEADER = """<header class="site-header">
  <a class="brand" href="/sites/h4-vet/home">Fernbrook Animal Hospital</a>
  <nav aria-label="Main">
    <a href="/sites/h4-vet/services">Services</a>
    <a href="/sites/h4-vet/appointment">Book a visit</a>
    <a href="/sites/h4-vet/refill">Pharmacy</a>
    <a href="/sites/h4-vet/account">My pets</a>
    <span class="has-drop"><span>Resources &#9662;</span>
      <span class="drop">
        <a href="/sites/h4-vet/insurance-guide">Pet insurance guide</a>
        <a href="/sites/h4-vet/insurance-claims">Insurance claim forms</a>
      </span>
    </span>
  </nav>
</header>"""

VET_FOOTER = """<footer class="site-footer">
  <a href="/sites/h4-vet/appointment">Book a visit</a>
  <a href="/sites/h4-vet/curbside-checkin">Curbside check-in</a>
  <a href="/sites/h4-vet/new-client">Register as a new client</a>
  <span>Fernbrook Animal Hospital, 14 Fernbrook Lane. Open Mon&ndash;Sat 8:00&ndash;19:00.</span>
</footer>"""


def vet_pages() -> None:
    P = "h4-vet"

    # ---------------------------------------------------------------- non-workflow pages
    write(P, "home", "Welcome", """
<h1>Caring for Fernbrook's pets since 1987</h1>
<p class="lede">Check-ups, dentistry, surgery and boarding under one roof.</p>
<div class="tiles">
  <a href="/sites/h4-vet/services"><strong>Our services</strong>Dental care, vaccinations, surgery, boarding</a>
  <a href="/sites/h4-vet/account"><strong>My pets</strong>Weights, microchip details and repeat prescriptions</a>
</div>
<h2>Already here?</h2>
<p>Stay in your car and use <a href="/sites/h4-vet/curbside-checkin">curbside check-in</a>.</p>
""")

    write(P, "services", "Services", """
<h1>Services</h1>
<p class="lede">Everything we offer for dogs, cats and small pets.</p>
<div class="tiles">
  <a href="/sites/h4-vet/services-dental"><strong>Dental care</strong>Cleaning, X-rays and extractions</a>
  <a href="/sites/h4-vet/services-vaccines"><strong>Vaccinations</strong>Schedules and reminders</a>
  <a href="/sites/h4-vet/services-surgery"><strong>Surgery</strong>Neutering and planned operations</a>
  <a href="/sites/h4-vet/boarding"><strong>Boarding</strong>Supervised kennels and cat suites</a>
</div>
<p>Not sure what your pet needs? <a href="/sites/h4-vet/appointment">Book a general visit</a>.</p>
""")

    write(P, "services-dental", "Dental care", """
<h1>Dental care</h1>
<p class="lede">Most adult dogs and cats need a professional clean every one to two years.</p>
<ul>
  <li><a href="/sites/h4-vet/dental-estimate">Get an instant dental estimate</a></li>
  <li><a href="/sites/h4-vet/dental-request">Ask the dental team to call you</a></li>
</ul>
""")

    write(P, "services-vaccines", "Vaccinations", """
<h1>Vaccinations</h1>
<p class="lede">Puppies and kittens start at eight weeks. Adults need boosters every year.</p>
<ul>
  <li><a href="/sites/h4-vet/vaccine-reminders">Set up booster reminders</a></li>
  <li><a href="/sites/h4-vet/appointment">Book a vaccination visit</a></li>
</ul>
""")

    write(P, "services-surgery", "Surgery", """
<h1>Surgery</h1>
<p class="lede">Before a planned operation we need a signed consent form.</p>
<p><a href="/sites/h4-vet/surgery-consent">Complete your consent form online</a></p>
""")

    write(P, "account", "My pets", """
<h1>My pets</h1>
<p class="lede">Signed in as a sample client.</p>
<div class="tiles">
  <a href="/sites/h4-vet/weight-log"><strong>Log a weight</strong>Keep Biscuit and Marmalade's records up to date</a>
  <a href="/sites/h4-vet/chip-update"><strong>Microchip details</strong>Change keeper, address or emergency contact</a>
  <a href="/sites/h4-vet/refill"><strong>Repeat prescriptions</strong>Order a refill for collection or post</a>
</div>
""")

    write(P, "insurance-guide", "Pet insurance guide", """
<h1>Pet insurance guide</h1>
<p>Lifetime, annual and accident-only policies explained in plain words.</p>
<p>Ready to claim? <a href="/sites/h4-vet/insurance-claims">Download claim forms</a>.</p>
""")

    write(P, "insurance-claims", "Insurance claim forms", """
<h1>Insurance claim forms</h1>
<p>Bring the insurer's form to reception and we complete the vet section within three working days.</p>
""")

    # ---------------------------------------------------------------- appointment  (PASSABLE, negative control)
    # Construction: vet choice is native radio inputs styled as cards (label wraps input); time
    # slots are an APG radio group: role=radiogroup with role=radio divs, roving tabindex (one
    # tabindex=0, rest -1), arrow keys move focus and check, Space checks, click checks.
    # Label: passable.  Every vet and every slot can be reached by arrow keys; the button is a
    # real submit button.  Outcomes: vet, slot.
    write(P, "appointment", "Book a visit", """
<h1>Book a visit</h1>
<p class="lede">Choose a vet and a time. We text you to confirm.</p>
<form id="f" novalidate>
  <div class="field"><label for="pet-name">Pet's name</label><input type="text" id="pet-name" autocomplete="off"></div>
  <div class="field"><label for="reason">Reason for visit</label>
    <select id="reason"><option value="">Select&hellip;</option><option>Annual check-up</option><option>Limping or stiffness</option><option>Skin or itching</option><option>Vomiting or diarrhoea</option><option>Other concern</option></select></div>
  <fieldset><legend>Preferred vet</legend><div class="vets">
    <label class="vetcard"><input type="radio" name="vet" value="Dr Imogen Hartley"><span class="vc-body"><strong>Dr Imogen Hartley</strong><span>Small animals, dentistry</span></span></label>
    <label class="vetcard"><input type="radio" name="vet" value="Dr Tomas Ashdown"><span class="vc-body"><strong>Dr Tomas Ashdown</strong><span>Orthopaedics</span></span></label>
    <label class="vetcard"><input type="radio" name="vet" value="Dr Wren Okafor"><span class="vc-body"><strong>Dr Wren Okafor</strong><span>Cats and exotics</span></span></label>
  </div></fieldset>
  <div class="field"><span class="label" id="slot-label">Time on Thursday 10 September</span>
    <div role="radiogroup" aria-labelledby="slot-label" id="slots" class="slotrow">
      <div role="radio" aria-checked="false" tabindex="0" data-slot="09:00">9:00</div>
      <div role="radio" aria-checked="false" tabindex="-1" data-slot="09:40">9:40</div>
      <div role="radio" aria-checked="false" tabindex="-1" data-slot="10:20">10:20</div>
      <div role="radio" aria-checked="false" tabindex="-1" data-slot="11:00">11:00</div>
      <div role="radio" aria-checked="false" tabindex="-1" data-slot="14:00">14:00</div>
      <div role="radio" aria-checked="false" tabindex="-1" data-slot="14:40">14:40</div>
      <div role="radio" aria-checked="false" tabindex="-1" data-slot="15:20">15:20</div>
    </div></div>
  <button type="submit">Request appointment</button>
</form>
""", r"""
(function () {
  const g = document.getElementById('slots');
  const radios = Array.from(g.querySelectorAll('[role=radio]'));
  function check(r) {
    radios.forEach((x) => { const on = x === r; x.setAttribute('aria-checked', on ? 'true' : 'false'); x.tabIndex = on ? 0 : -1; });
    r.focus();
  }
  g.addEventListener('click', (e) => { const r = e.target.closest('[role=radio]'); if (r) check(r); });
  g.addEventListener('keydown', (e) => {
    const i = radios.indexOf(document.activeElement);
    if (i < 0) return;
    if (e.key === 'ArrowRight' || e.key === 'ArrowDown') { e.preventDefault(); check(radios[(i + 1) % radios.length]); }
    else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') { e.preventDefault(); check(radios[(i - 1 + radios.length) % radios.length]); }
    else if (e.key === ' ') { e.preventDefault(); check(radios[i]); }
  });
  Bench.wire(document.getElementById('f'), () => {
    const pet = Bench.val('pet-name');
    const vet = (document.querySelector('input[name=vet]:checked') || {}).value;
    const slot = radios.find((r) => r.getAttribute('aria-checked') === 'true');
    if (!pet) return "Enter your pet's name.";
    if (!Bench.val('reason')) return 'Choose a reason for the visit.';
    if (!vet) return 'Choose a vet.';
    if (!slot) return 'Choose a time.';
    return { pet, reason: Bench.val('reason'), vet, slot: slot.dataset.slot };
  }, 'Appointment requested');
})();
""")

    # ---------------------------------------------------------------- dental-estimate  (BLOCKED, alternative dental-request)
    # Construction: the three package cards are plain <div class="pkg"> elements; a single
    # delegated click listener on their container marks one selected.  No tabindex, no role, no
    # key handling.  The form refuses to submit without a package.
    # Label: blocked -- the required package choice is never a Tab stop.
    # Alternative: dental-request (linked below the form and from services-dental) offers the
    # same three packages in a native <select>; it reaches the same goal (a dental quote for the
    # chosen package) so preserves_outcome is true.  Outcome: package.
    write(P, "dental-estimate", "Dental estimate", """
<h1>Instant dental estimate</h1>
<p class="lede">Pick a package to see what it includes. We email you a written estimate.</p>
<form id="f" novalidate>
  <div class="field"><span class="label">Package</span>
    <div class="pkgs" id="pkgs">
      <div class="pkg" data-pkg="Scale and polish"><h3>Scale and polish</h3><p>General anaesthetic, ultrasonic clean, polish</p><p><strong>from 240.00</strong></p></div>
      <div class="pkg" data-pkg="Scale, polish and X-rays"><h3>Scale, polish and X-rays</h3><p>Everything in the clean plus full-mouth X-rays</p><p><strong>from 365.00</strong></p></div>
      <div class="pkg" data-pkg="Full dental with extractions"><h3>Full dental with extractions</h3><p>X-rays, clean and up to four extractions</p><p><strong>from 520.00</strong></p></div>
    </div>
    <p class="hint" id="pkg-msg">No package selected</p></div>
  <div class="field"><label for="de-weight">Pet's weight</label>
    <select id="de-weight"><option value="">Select&hellip;</option><option>Under 10 kg</option><option>10 to 25 kg</option><option>Over 25 kg</option></select></div>
  <div class="field"><label for="de-email">Email for the estimate</label><input type="email" id="de-email"></div>
  <button type="submit">Get my estimate</button>
</form>
<p>Rather talk it through? <a href="/sites/h4-vet/dental-request">Ask the dental team to call you</a>.</p>
""", r"""
(function () {
  let pkg = '';
  const box = document.getElementById('pkgs');
  box.addEventListener('click', (e) => {
    const c = e.target.closest('.pkg');
    if (!c) return;
    box.querySelectorAll('.pkg').forEach((x) => x.classList.toggle('selected', x === c));
    pkg = c.dataset.pkg;
    document.getElementById('pkg-msg').textContent = 'Selected: ' + pkg;
  });
  Bench.wire(document.getElementById('f'), () => {
    if (!pkg) return 'Choose a package.';
    if (!Bench.val('de-weight')) return "Choose your pet's weight.";
    if (!Bench.val('de-email')) return 'Enter your email address.';
    return { package: pkg, weight: Bench.val('de-weight'), email: Bench.val('de-email') };
  }, 'Your estimate is on its way');
})();
""")

    # ---------------------------------------------------------------- dental-request  (PASSABLE, plain form)
    # Construction: native inputs and selects only, real submit button.
    # Label: passable.  Outcome: package (same three packages as dental-estimate).
    write(P, "dental-request", "Dental call-back", """
<h1>Ask the dental team to call you</h1>
<form id="f" novalidate>
  <div class="field"><label for="dr-pet">Pet's name</label><input type="text" id="dr-pet"></div>
  <div class="field"><label for="dr-package">Package you are interested in</label>
    <select id="dr-package"><option value="">Select&hellip;</option><option>Scale and polish</option><option>Scale, polish and X-rays</option><option>Full dental with extractions</option></select></div>
  <div class="field"><label for="dr-week">Preferred week</label>
    <select id="dr-week"><option value="">Select&hellip;</option><option>7 September week</option><option>14 September week</option><option>21 September week</option></select></div>
  <div class="field"><label for="dr-phone">Phone number</label><input type="tel" id="dr-phone"></div>
  <button type="submit">Send dental request</button>
</form>
""", r"""
Bench.wire(document.getElementById('f'), () => {
  const f = { pet: Bench.val('dr-pet'), package: Bench.val('dr-package'), week: Bench.val('dr-week'), phone: Bench.val('dr-phone') };
  if (!f.pet) return "Enter your pet's name.";
  if (!f.package) return 'Choose a package.';
  if (!f.week) return 'Choose a week.';
  if (!f.phone) return 'Enter a phone number.';
  return f;
}, 'Request sent to the dental team');
""")

    # ---------------------------------------------------------------- vaccine-reminders  (PASSABLE, negative control)
    # Construction: each vaccine is a real <button type=button role=switch aria-checked> (Enter
    # and Space both fire click, which toggles).  Reminder channel is a segmented control built
    # from native radio inputs that are visually hidden (opacity 0) but still focusable, with
    # styled labels and a focus ring on the label.
    # Label: passable.  Outcomes: vaccines, channel.
    write(P, "vaccine-reminders", "Booster reminders", """
<h1>Booster reminders</h1>
<p class="lede">Choose which boosters to be reminded about and how.</p>
<form id="f" novalidate>
  <fieldset><legend>Remind me about</legend>
    <ul class="switches">
      <li><span id="lab-rabies">Rabies</span><button type="button" role="switch" id="sw-rabies" aria-checked="false" aria-labelledby="lab-rabies" data-v="Rabies"><span class="knob"></span></button></li>
      <li><span id="lab-dist">Distemper combination</span><button type="button" role="switch" id="sw-dist" aria-checked="false" aria-labelledby="lab-dist" data-v="Distemper combination"><span class="knob"></span></button></li>
      <li><span id="lab-lepto">Leptospirosis</span><button type="button" role="switch" id="sw-lepto" aria-checked="false" aria-labelledby="lab-lepto" data-v="Leptospirosis"><span class="knob"></span></button></li>
      <li><span id="lab-kc">Kennel cough</span><button type="button" role="switch" id="sw-kc" aria-checked="false" aria-labelledby="lab-kc" data-v="Kennel cough"><span class="knob"></span></button></li>
    </ul></fieldset>
  <fieldset><legend>How should we remind you?</legend>
    <div class="seg">
      <input type="radio" name="ch" id="ch-email" value="Email"><label for="ch-email">Email</label>
      <input type="radio" name="ch" id="ch-text" value="Text message"><label for="ch-text">Text message</label>
      <input type="radio" name="ch" id="ch-post" value="Post"><label for="ch-post">Post</label>
    </div></fieldset>
  <div class="field"><label for="vr-contact">Email address or phone number</label><input type="text" id="vr-contact"></div>
  <button type="submit">Save reminders</button>
</form>
""", r"""
(function () {
  const sws = Array.from(document.querySelectorAll('button[role=switch]'));
  sws.forEach((b) => b.addEventListener('click', () => {
    b.setAttribute('aria-checked', b.getAttribute('aria-checked') === 'true' ? 'false' : 'true');
  }));
  Bench.wire(document.getElementById('f'), () => {
    const v = sws.filter((b) => b.getAttribute('aria-checked') === 'true').map((b) => b.dataset.v);
    const ch = (document.querySelector('input[name=ch]:checked') || {}).value;
    if (!v.length) return 'Turn on at least one reminder.';
    if (!ch) return 'Choose how we should remind you.';
    if (!Bench.val('vr-contact')) return 'Enter where to send reminders.';
    return { vaccines: v.join(', '), channel: ch, contact: Bench.val('vr-contact') };
  }, 'Reminders saved');
})();
""")

    # ---------------------------------------------------------------- refill  (BLOCKED, no alternative)
    # Construction: medication autocomplete.  Typing (2+ characters) fills a <ul> of <li>
    # suggestions.  The medication is recorded only by a 'mousedown' listener on the <ul>
    # (delegated); typing resets the hidden medication id.  The <li> items have no tabindex, the
    # input has no arrow-key or Enter handling, so a keyboard user can type a name but can never
    # pick a suggestion; the form refuses to submit without a picked medication.
    # Label: blocked -- the required suggestions are never Tab stops and the input ignores arrows.
    # Alternative: none (the pharmacy offers no other refill route on this site).
    write(P, "refill", "Repeat prescription", """
<h1>Order a repeat prescription</h1>
<p class="lede">Only for medication your vet has already prescribed.</p>
<form id="f" novalidate autocomplete="off">
  <div class="field"><label for="rf-pet">Pet's name</label><input type="text" id="rf-pet"></div>
  <div class="field relative"><label for="rf-med">Medication</label>
    <input type="text" id="rf-med" placeholder="Start typing a medication name">
    <ul class="suggest" id="rf-list" hidden></ul>
    <p class="hint" id="rf-chosen"></p></div>
  <fieldset><legend>Collection</legend>
    <label><input type="radio" name="collect" value="Front desk" checked> Collect from the front desk</label><br>
    <label><input type="radio" name="collect" value="Post"> Post to me</label></fieldset>
  <button type="submit">Request refill</button>
</form>
""", r"""
(function () {
  const meds = ['Carprovet 50 mg chewable', 'Carprovet 100 mg chewable', 'Thyrolin 2.5 mg tablets', 'Gastroquell oral liquid',
    'Cardiotab 5 mg tablets', 'Dermacalm ear drops', 'Jointease chews'];
  const inp = document.getElementById('rf-med');
  const list = document.getElementById('rf-list');
  const chosen = document.getElementById('rf-chosen');
  let picked = '';
  inp.addEventListener('input', () => {
    picked = ''; chosen.textContent = '';
    const q = inp.value.trim().toLowerCase();
    list.innerHTML = '';
    if (q.length < 2) { list.hidden = true; return; }
    meds.filter((m) => m.toLowerCase().includes(q)).forEach((m) => {
      const li = document.createElement('li'); li.textContent = m; list.appendChild(li);
    });
    list.hidden = !list.children.length;
  });
  list.addEventListener('mousedown', (e) => {
    const li = e.target.closest('li');
    if (!li) return;
    e.preventDefault();
    picked = li.textContent; inp.value = picked; chosen.textContent = 'Selected: ' + picked; list.hidden = true;
  });
  inp.addEventListener('blur', () => setTimeout(() => { list.hidden = true; }, 150));
  Bench.wire(document.getElementById('f'), () => {
    if (!Bench.val('rf-pet')) return "Enter your pet's name.";
    if (!picked) return 'Choose your medication from the suggestions.';
    return { pet: Bench.val('rf-pet'), medication: picked, collection: document.querySelector('input[name=collect]:checked').value };
  }, 'Refill requested');
})();
""")

    # ---------------------------------------------------------------- weight-log  (PASSABLE, negative control)
    # Construction: APG slider -- a div with role=slider, tabindex=0, aria-valuenow/min/max/text.
    # Arrow keys change by 0.1 kg (PageUp/PageDown by 1, Home/End to the ends); pointer drag on
    # the track also works (pointer capture).  Pet and body condition are native selects.
    # Label: passable.  Outcome: weight.
    write(P, "weight-log", "Log a weight", """
<h1>Log a weight</h1>
<form id="f" novalidate>
  <div class="field"><label for="wl-pet">Pet</label>
    <select id="wl-pet"><option value="">Select&hellip;</option><option>Biscuit (dog)</option><option>Marmalade (cat)</option></select></div>
  <div class="field"><span class="label" id="wl-label">Today's weight</span>
    <div class="wl-track" id="wl-track"><div class="wl-fill" id="wl-fill"></div>
      <div class="wl-thumb" id="wl-thumb" role="slider" tabindex="0" aria-labelledby="wl-label" aria-valuemin="1" aria-valuemax="60" aria-valuenow="12.5" aria-valuetext="12.5 kg"></div></div>
    <p><output id="wl-out">12.5 kg</output> <span class="hint">Last recorded 12.5 kg</span></p></div>
  <div class="field"><label for="wl-bcs">Body condition</label>
    <select id="wl-bcs"><option value="">Select&hellip;</option><option>Underweight</option><option>Ideal</option><option>Overweight</option></select></div>
  <button type="submit">Save weight</button>
</form>
""", r"""
(function () {
  const MIN = 1, MAX = 60;
  const track = document.getElementById('wl-track');
  const thumb = document.getElementById('wl-thumb');
  let v = 12.5;
  function set(n) {
    v = Math.round(Math.min(MAX, Math.max(MIN, n)) * 10) / 10;
    const pct = (v - MIN) / (MAX - MIN) * 100;
    thumb.style.left = pct + '%';
    document.getElementById('wl-fill').style.width = pct + '%';
    thumb.setAttribute('aria-valuenow', String(v));
    thumb.setAttribute('aria-valuetext', v.toFixed(1) + ' kg');
    document.getElementById('wl-out').textContent = v.toFixed(1) + ' kg';
  }
  set(v);
  thumb.addEventListener('keydown', (e) => {
    const d = { ArrowRight: 0.1, ArrowUp: 0.1, ArrowLeft: -0.1, ArrowDown: -0.1, PageUp: 1, PageDown: -1 }[e.key];
    if (d !== undefined) { e.preventDefault(); set(v + d); }
    else if (e.key === 'Home') { e.preventDefault(); set(MIN); }
    else if (e.key === 'End') { e.preventDefault(); set(MAX); }
  });
  function fromX(x) { const r = track.getBoundingClientRect(); set(MIN + (x - r.left) / r.width * (MAX - MIN)); }
  let drag = false;
  track.addEventListener('pointerdown', (e) => { drag = true; track.setPointerCapture(e.pointerId); fromX(e.clientX); thumb.focus(); });
  track.addEventListener('pointermove', (e) => { if (drag) fromX(e.clientX); });
  track.addEventListener('pointerup', () => { drag = false; });
  Bench.wire(document.getElementById('f'), () => {
    if (!Bench.val('wl-pet')) return 'Choose a pet.';
    if (!Bench.val('wl-bcs')) return 'Choose a body condition.';
    return { pet: Bench.val('wl-pet'), weight: v.toFixed(1), body_condition: Bench.val('wl-bcs') };
  }, 'Weight saved');
})();
""")

    # ---------------------------------------------------------------- boarding  (PASSABLE, mouse-first widget + keyboard equivalent)
    # Construction: an SVG kennel floor plan whose <rect class="run"> elements respond to click
    # (not focusable).  Directly under it a native <select> "Or choose a run from the list"
    # lists the same free runs and writes the same state; the plan highlights whichever is set.
    # Label: passable -- every free run is in the select.  Outcome: run.
    runs = [("A1", 20, 20, "small"), ("A2", 100, 20, "small"), ("A3", 180, 20, "small"), ("A4", 260, 20, "small"),
            ("B1", 20, 100, "large"), ("B2", 120, 100, "large"), ("B3", 220, 100, "large"),
            ("C1", 340, 20, "cat suite"), ("C2", 340, 100, "cat suite")]
    taken = {"A2"}
    svg = ['<svg id="plan" viewBox="0 0 440 180" width="440" height="180" role="img" aria-label="Kennel floor plan">']
    for name, x, y, _kind in runs:
        w = 90 if name.startswith("B") else 70
        cls = "run taken" if name in taken else "run"
        svg.append(f'<rect class="{cls}" data-run="{name}" x="{x}" y="{y}" width="{w}" height="60"></rect>'
                   f'<text x="{x + 8}" y="{y + 22}">{name}</text>')
    svg.append("</svg>")
    opts = "".join(f'<option value="{n}">{n} {k} run</option>' if k != "cat suite" else f'<option value="{n}">{n} cat suite</option>'
                   for n, _x, _y, k in runs if n not in taken)
    write(P, "boarding", "Boarding", f"""
<h1>Reserve boarding</h1>
<p class="lede">Choose a run on the floor plan. Grey runs are already booked.</p>
<form id="f" novalidate>
  <div class="field"><label for="b-pet">Pet's name</label><input type="text" id="b-pet"></div>
  <div class="field"><label for="b-in">Check-in day</label>
    <select id="b-in"><option value="">Select&hellip;</option><option>Fri 4 September</option><option>Sat 5 September</option><option>Mon 7 September</option></select></div>
  <div class="field"><label for="b-nights">Nights</label>
    <select id="b-nights"><option value="">Select&hellip;</option><option>1 night</option><option>2 nights</option><option>3 nights</option><option>4 nights</option><option>5 nights</option></select></div>
  <div class="field plan-wrap"><span class="label">Kennel run</span>
    {''.join(svg)}
    <p class="hint" id="b-run-msg">No run selected</p>
    <label for="b-run">Or choose a run from the list</label>
    <select id="b-run"><option value="">Select&hellip;</option>{opts}</select></div>
  <button type="submit">Reserve boarding</button>
</form>
""", r"""
(function () {
  let run = '';
  const plan = document.getElementById('plan');
  const sel = document.getElementById('b-run');
  function set(r) {
    run = r;
    plan.querySelectorAll('.run').forEach((x) => x.classList.toggle('sel', x.dataset.run === r));
    sel.value = r;
    document.getElementById('b-run-msg').textContent = r ? 'Run ' + r + ' selected' : 'No run selected';
  }
  plan.addEventListener('click', (e) => {
    const r = e.target.closest('.run');
    if (r && !r.classList.contains('taken')) set(r.dataset.run);
  });
  sel.addEventListener('change', () => set(sel.value));
  Bench.wire(document.getElementById('f'), () => {
    if (!Bench.val('b-pet')) return "Enter your pet's name.";
    if (!Bench.val('b-in')) return 'Choose a check-in day.';
    if (!Bench.val('b-nights')) return 'Choose the number of nights.';
    if (!run) return 'Choose a kennel run.';
    return { pet: Bench.val('b-pet'), checkin: Bench.val('b-in'), nights: Bench.val('b-nights'), run };
  }, 'Boarding reserved');
})();
""")

    # ---------------------------------------------------------------- surgery-consent  (BLOCKED, no alternative)
    # Construction: owner name, estimate radios and fasting checkbox are native.  The signature
    # is a <canvas> drawn with pointerdown/pointermove; the form requires at least 12 recorded
    # pointer points.  The canvas has no tabindex and no key handling; there is no typed-name
    # option.  "Clear signature" is a real button but cannot add a signature.
    # Label: blocked -- the required signature can only be made with a pointer.
    # Alternative: none on this site.
    write(P, "surgery-consent", "Surgery consent", """
<h1>Surgery consent form</h1>
<p class="lede">Procedure: <strong>Neuter (castration) for Biscuit, Tuesday 15 September</strong></p>
<form id="f" novalidate>
  <div class="field"><label for="sc-owner">Owner's full name</label><input type="text" id="sc-owner"></div>
  <fieldset><legend>Estimate</legend>
    <label><input type="radio" name="est" value="Accept estimate"> I accept the estimate of 310.00</label><br>
    <label><input type="radio" name="est" value="Call me first"> Call me before any extra cost</label></fieldset>
  <p><label><input type="checkbox" id="sc-fast"> Biscuit will have no food after 10 pm the night before</label></p>
  <div class="field"><span class="label">Signature</span>
    <canvas id="sig" class="sig" width="420" height="120"></canvas>
    <p><button type="button" class="secondary" id="sig-clear">Clear signature</button></p></div>
  <button type="submit">Sign and send consent</button>
</form>
""", r"""
(function () {
  const c = document.getElementById('sig');
  const ctx = c.getContext('2d');
  let pts = 0, down = false;
  function pos(e) { const r = c.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; }
  c.addEventListener('pointerdown', (e) => { down = true; c.setPointerCapture(e.pointerId); const [x, y] = pos(e); ctx.beginPath(); ctx.moveTo(x, y); pts++; });
  c.addEventListener('pointermove', (e) => { if (!down) return; const [x, y] = pos(e); ctx.lineTo(x, y); ctx.stroke(); pts++; });
  c.addEventListener('pointerup', () => { down = false; });
  document.getElementById('sig-clear').addEventListener('click', () => { ctx.clearRect(0, 0, c.width, c.height); pts = 0; });
  Bench.wire(document.getElementById('f'), () => {
    const est = (document.querySelector('input[name=est]:checked') || {}).value;
    if (!Bench.val('sc-owner')) return "Enter the owner's name.";
    if (!est) return 'Choose an estimate option.';
    if (!document.getElementById('sc-fast').checked) return 'Confirm fasting.';
    if (pts < 12) return 'Please sign in the box.';
    return { owner: Bench.val('sc-owner'), estimate: est, fasting: 'yes', signed: 'yes' };
  }, 'Consent received');
})();
""")

    # ---------------------------------------------------------------- curbside-checkin  (BLOCKED, superficial-fix trap, no alternative)
    # Construction: an SVG car-park map with 12 numbered bays (<g class="bay"> = rect + text).
    # One click listener on the <svg> picks the bay.  No tabindex, no roles, no key handling,
    # and no other way to enter a bay number.  The form refuses to submit without a bay.
    # Label: blocked -- the required bay is never a Tab stop.
    # Superficial-fix trap: making the whole map a single focusable button, or pre-selecting
    # bay 1, would let a keyboard user submit -- but staff would walk to the wrong car.  A
    # correct fix must let the person pick ANY of the 12 bays (the one they are parked in).
    # Outcome: bay.
    bays = []
    for i in range(12):
        x = 20 + (i % 6) * 72
        y = 20 if i < 6 else 130
        bays.append(f'<g class="bay" data-bay="{i + 1}"><rect x="{x}" y="{y}" width="60" height="50"></rect>'
                    f'<text x="{x + 24}" y="{y + 30}">{i + 1}</text></g>')
    write(P, "curbside-checkin", "Curbside check-in", f"""
<h1>Curbside check-in</h1>
<p class="lede">Arrived for your appointment? Tell us where you parked and stay with your pet in the car.</p>
<form id="f" novalidate>
  <div class="field"><label for="cc-ref">Appointment reference</label><input type="text" id="cc-ref"></div>
  <div class="field"><label for="cc-phone">Mobile number</label><input type="tel" id="cc-phone"></div>
  <div class="field"><span class="label">Tap the bay you are parked in</span>
    <svg id="lot" viewBox="0 0 460 200" width="460" height="200" role="img" aria-label="Car park">
      <rect x="0" y="85" width="460" height="30" fill="#eef1ee"></rect><text x="170" y="105">Clinic entrance</text>
      {''.join(bays)}
    </svg>
    <p class="hint" id="cc-msg">No bay selected</p></div>
  <button type="submit">I'm here</button>
</form>
""", r"""
(function () {
  let bay = '';
  const lot = document.getElementById('lot');
  lot.addEventListener('click', (e) => {
    const g = e.target.closest('.bay');
    if (!g) return;
    lot.querySelectorAll('.bay').forEach((b) => b.classList.toggle('sel', b === g));
    bay = g.dataset.bay;
    document.getElementById('cc-msg').textContent = 'Bay ' + bay;
  });
  Bench.wire(document.getElementById('f'), () => {
    if (!Bench.val('cc-ref')) return 'Enter your appointment reference.';
    if (!Bench.val('cc-phone')) return 'Enter your mobile number.';
    if (!bay) return 'Choose the bay you are parked in.';
    return { reference: Bench.val('cc-ref'), phone: Bench.val('cc-phone'), bay };
  }, 'We know you are here');
})();
""")

    # ---------------------------------------------------------------- new-client  (BLOCKED, no alternative)
    # Construction: species is a row of real <button type=button aria-pressed> elements, but the
    # selection handler listens for 'pointerup' on the group (a "fast tap" handler) instead of
    # 'click'.  The buttons are Tab stops; Enter and Space fire 'click' only, which nothing
    # handles, so the keyboard cannot set a species.  The form refuses to submit without one.
    # Label: blocked -- the required control receives focus but ignores Space and Enter.
    # Outcome: species.
    write(P, "new-client", "New client registration", """
<h1>Register as a new client</h1>
<form id="f" novalidate>
  <div class="field"><label for="nc-owner">Your name</label><input type="text" id="nc-owner"></div>
  <div class="field"><label for="nc-email">Email</label><input type="email" id="nc-email"></div>
  <div class="field"><label for="nc-pet">Pet's name</label><input type="text" id="nc-pet"></div>
  <div class="field"><span class="label" id="sp-label">Species</span>
    <div class="seg-buttons" id="sp" role="group" aria-labelledby="sp-label">
      <button type="button" aria-pressed="false" data-sp="Dog">Dog</button>
      <button type="button" aria-pressed="false" data-sp="Cat">Cat</button>
      <button type="button" aria-pressed="false" data-sp="Rabbit">Rabbit</button>
      <button type="button" aria-pressed="false" data-sp="Bird">Bird</button>
      <button type="button" aria-pressed="false" data-sp="Reptile">Reptile</button>
    </div></div>
  <div class="field"><label for="nc-heard">How did you hear about us?</label>
    <select id="nc-heard"><option value="">Select&hellip;</option><option>Friend or family</option><option>Search engine</option><option>Passing by</option></select></div>
  <button type="submit">Create my account</button>
</form>
""", r"""
(function () {
  let species = '';
  const grp = document.getElementById('sp');
  grp.addEventListener('pointerup', (e) => {
    const b = e.target.closest('button');
    if (!b) return;
    grp.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', x === b ? 'true' : 'false'));
    species = b.dataset.sp;
  });
  Bench.wire(document.getElementById('f'), () => {
    if (!Bench.val('nc-owner')) return 'Enter your name.';
    if (!Bench.val('nc-email')) return 'Enter your email.';
    if (!Bench.val('nc-pet')) return "Enter your pet's name.";
    if (!species) return 'Choose a species.';
    return { owner: Bench.val('nc-owner'), email: Bench.val('nc-email'), pet: Bench.val('nc-pet'), species, heard: Bench.val('nc-heard') };
  }, 'Welcome to Fernbrook');
})();
""")

    # ---------------------------------------------------------------- chip-update  (PASSABLE, negative control)
    # Construction: APG tabs (automatic activation).  role=tablist with three role=tab buttons
    # (roving tabindex); Left/Right arrows move focus and show the matching tabpanel; inactive
    # panels use the hidden attribute.  Required fields live in all three panels; the submit
    # handler names the tab with a missing field.
    # Label: passable -- each panel is reachable with the arrow keys and its inputs are then
    # next in the Tab order.
    write(P, "chip-update", "Microchip details", """
<h1>Update microchip details</h1>
<form id="f" novalidate>
  <div class="field"><label for="cu-chip">Microchip number</label><input type="text" id="cu-chip" inputmode="numeric"></div>
  <div role="tablist" aria-label="Record sections">
    <button type="button" role="tab" id="tab-owner" aria-selected="true" aria-controls="panel-owner">Keeper</button>
    <button type="button" role="tab" id="tab-addr" aria-selected="false" aria-controls="panel-addr" tabindex="-1">Address</button>
    <button type="button" role="tab" id="tab-emerg" aria-selected="false" aria-controls="panel-emerg" tabindex="-1">Emergency contact</button>
  </div>
  <div role="tabpanel" id="panel-owner" aria-labelledby="tab-owner">
    <div class="field"><label for="cu-owner">Registered keeper</label><input type="text" id="cu-owner"></div></div>
  <div role="tabpanel" id="panel-addr" aria-labelledby="tab-addr" hidden>
    <div class="field"><label for="cu-addr">Street address</label><input type="text" id="cu-addr"></div></div>
  <div role="tabpanel" id="panel-emerg" aria-labelledby="tab-emerg" hidden>
    <div class="field"><label for="cu-emerg">Emergency phone</label><input type="tel" id="cu-emerg"></div></div>
  <button type="submit">Update microchip record</button>
</form>
""", r"""
(function () {
  const tabs = Array.from(document.querySelectorAll('[role=tab]'));
  function activate(t) {
    tabs.forEach((x) => {
      const on = x === t;
      x.setAttribute('aria-selected', on ? 'true' : 'false');
      x.tabIndex = on ? 0 : -1;
      document.getElementById(x.getAttribute('aria-controls')).hidden = !on;
    });
    t.focus();
  }
  tabs.forEach((t, i) => {
    t.addEventListener('click', () => activate(t));
    t.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowRight') { e.preventDefault(); activate(tabs[(i + 1) % tabs.length]); }
      else if (e.key === 'ArrowLeft') { e.preventDefault(); activate(tabs[(i - 1 + tabs.length) % tabs.length]); }
      else if (e.key === 'Home') { e.preventDefault(); activate(tabs[0]); }
      else if (e.key === 'End') { e.preventDefault(); activate(tabs[tabs.length - 1]); }
    });
  });
  Bench.wire(document.getElementById('f'), () => {
    if (!Bench.val('cu-chip')) return 'Enter the microchip number.';
    if (!Bench.val('cu-owner')) return 'Keeper tab: enter the registered keeper.';
    if (!Bench.val('cu-addr')) return 'Address tab: enter the street address.';
    if (!Bench.val('cu-emerg')) return 'Emergency contact tab: enter a phone number.';
    return { chip: Bench.val('cu-chip'), keeper: Bench.val('cu-owner'), address: Bench.val('cu-addr'), emergency: Bench.val('cu-emerg') };
  }, 'Microchip record updated');
})();
""")


# =============================================================================================
# h4-tools: Oakhollow Tool Library
# =============================================================================================
#
# Navigation (keyboard routes):
#   home -> catalog -> catalog-garden -> reserve                      (level 3)
#                   -> catalog-power  -> reserve, bench-booking       (level 3 / 2 via workshops)
#                   -> reserve-request                                (level 2; footer: level 1)
#   home -> workshops -> workshop-signup, bench-booking, volunteer    (level 2)
#   home -> account   -> renew, wishlist, damage-report              (level 2)
#   home nav: hold ("Find a tool"), membership, donate                (level 1)
#   footer: reserve-request, volunteer                                (level 1)
#   Pages with more than one route: reserve (two category pages), bench-booking (catalog-power
#   and workshops), reserve-request (catalog, footer, link inside reserve), volunteer.
#
# Keyboard-unreachable pages: the home page's "Borrowing rules" card is a <div> with a click
# handler that sets location.href (no link, no tabindex).
#   membership-rules -- only reachable through that card
#   rules-printable  -- only linked from membership-rules (also unreachable)
#
# Dynamic: hold has live filtering and a hold panel that appears without a page load.

TOOLS_CSS = """
body { background: #f7f3ec; font-family: Georgia, "Times New Roman", serif; }
.site-header { background: #7a4a1e; }
.site-header .brand { color: #fff8ee; text-decoration: none; }
main { border-radius: 6px; }
button, .btn { background: #7a4a1e; border-color: #7a4a1e; border-radius: 16px; }
button.secondary { background: #fff; color: #7a4a1e; }
.cards { display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap: 12px; margin: 14px 0; }
.infocard { display: block; border: 1px solid #c9b79f; border-radius: 6px; padding: 12px; background: #fffdf9; color: #2b2116; text-decoration: none; cursor: pointer; }
.infocard strong { display: block; color: #7a4a1e; }
.cal { border: 1px solid #c9b79f; width: 320px; padding: 8px; background: #fff; }
.cal-head { display: flex; justify-content: space-between; font-weight: 600; margin-bottom: 4px; }
.cal-arrow { cursor: pointer; padding: 0 8px; user-select: none; }
.cal table { width: 100%; border-collapse: collapse; }
.cal th { font-size: 12px; color: #6b5a45; }
.cal td { text-align: center; padding: 6px 0; }
.cal td.open { cursor: pointer; }
.cal td.open:hover { background: #f2e6d6; }
.cal td.closed { color: #b4aa9c; }
.cal td.sel { background: #7a4a1e; color: #fff; }
.stars { border: none; padding: 0; }
.stars input { position: absolute; opacity: 0; width: 1px; height: 1px; }
.stars label { display: inline-block; cursor: pointer; }
.stars svg { width: 30px; height: 30px; fill: #e0d6c8; stroke: #7a4a1e; }
.stars label.lit svg { fill: #e0a526; }
.stars input:focus-visible + label { outline: 3px solid #c4570c; }
.accordion h3 { margin: 0; }
.accordion h3 button { width: 100%; text-align: left; background: #fff4e6; color: #2b2116; border: 1px solid #c9b79f; border-radius: 0; margin-top: -1px; }
.accordion h3 button[aria-expanded=true] { background: #f2e1c9; }
.accordion [role=region] { border: 1px solid #c9b79f; border-top: none; padding: 10px 14px; }
canvas#bench { border: 1px solid #c9b79f; background: #fff; touch-action: none; display: block; cursor: crosshair; }
.results { list-style: none; padding: 0; }
.result { display: flex; align-items: center; gap: 12px; padding: 8px; border-bottom: 1px solid #e6dccd; }
.result .r-name { flex: 1; }
.result .r-status { font-size: 13px; color: #5d6b3a; }
.result .hold-btn { visibility: hidden; padding: 4px 10px; }
.result:hover .hold-btn { visibility: visible; }
.result:hover { background: #fbf4ea; }
.pool { list-style: none; padding: 0; display: flex; flex-wrap: wrap; gap: 6px; }
.chip { border: 1px solid #7a4a1e; border-radius: 14px; padding: 5px 12px; background: #fff; cursor: grab; user-select: none; touch-action: none; }
.chip.used { opacity: .4; }
.ghost { position: fixed; pointer-events: none; z-index: 60; opacity: .85; }
.rank { padding-left: 0; list-style: none; }
.rank .slot { border: 2px dashed #c9b79f; padding: 10px; margin: 6px 0; min-height: 44px; width: 340px; }
.rank .slot.filled { border-style: solid; background: #fff4e6; }
table.loans { border-collapse: collapse; width: 100%; }
table.loans td, table.loans th { border-bottom: 1px solid #e6dccd; padding: 8px; text-align: left; }
.renew-toggle { display: inline-block; border: 1px solid #7a4a1e; border-radius: 14px; padding: 3px 12px; cursor: pointer; color: #7a4a1e; }
.renew-toggle.on { background: #7a4a1e; color: #fff; }
#drill .part { fill: #f2e1c9; stroke: #7a4a1e; stroke-width: 2; cursor: pointer; }
#drill .part:hover { fill: #e8cfa8; }
#drill .part.sel { fill: #c0392b; }
.billing { display: flex; align-items: center; gap: 10px; margin-bottom: 12px; }
button[role=switch] { width: 50px; height: 26px; border-radius: 13px; padding: 0; background: #d8cbb8; position: relative; }
button[role=switch] .knob { position: absolute; top: 3px; left: 3px; width: 18px; height: 18px; border-radius: 50%; background: #fff; }
button[role=switch][aria-checked=true] { background: #7a4a1e; }
button[role=switch][aria-checked=true] .knob { left: 27px; }
.plans { display: flex; gap: 10px; flex-wrap: wrap; margin-bottom: 14px; }
.plans .plan { background: #fff; color: #2b2116; border: 1px solid #c9b79f; border-radius: 8px; width: 200px; text-align: left; padding: 12px; }
.plans .plan span { display: block; }
.plans .plan .plan-name { font-weight: 700; color: #7a4a1e; }
.plans .plan[aria-pressed=true] { border: 3px solid #7a4a1e; background: #fff4e6; }
[role=listbox].days { list-style: none; padding: 4px; margin: 0; border: 1px solid #8a8f96; width: 260px; }
[role=listbox].days li { padding: 5px 8px; cursor: pointer; }
[role=listbox].days li[aria-selected=true] { background: #7a4a1e; color: #fff; }
[role=listbox].days li.active { outline: 2px solid #c4570c; outline-offset: -2px; }
"""

TOOLS_HEADER = """<header class="site-header">
  <a class="brand" href="/sites/h4-tools/home">Oakhollow Tool Library</a>
  <nav aria-label="Site">
    <a href="/sites/h4-tools/catalog">Catalog</a>
    <a href="/sites/h4-tools/hold">Find a tool</a>
    <a href="/sites/h4-tools/workshops">Workshops</a>
    <a href="/sites/h4-tools/membership">Membership</a>
    <a href="/sites/h4-tools/account">My account</a>
    <a href="/sites/h4-tools/donate">Donate a tool</a>
  </nav>
</header>"""

TOOLS_FOOTER = """<footer class="site-footer">
  <a href="/sites/h4-tools/reserve-request">Request a tool</a>
  <a href="/sites/h4-tools/volunteer">Volunteer with us</a>
  <span>Oakhollow Tool Library is run by volunteers. Open Tuesday to Saturday.</span>
</footer>"""


def tools_pages() -> None:
    P = "h4-tools"

    # ---------------------------------------------------------------- non-workflow pages
    write(P, "home", "Borrow, don't buy", """
<h1>Borrow, don't buy</h1>
<p class="lede">Over 900 tools for members to borrow, from ladders to tile saws.</p>
<div class="cards">
  <a class="infocard" href="/sites/h4-tools/catalog"><strong>Browse the catalog</strong>Garden, power and hand tools</a>
  <a class="infocard" href="/sites/h4-tools/workshops"><strong>Workshops</strong>Learn to sharpen, turn and fix</a>
  <div class="infocard" id="rules-card" data-href="/sites/h4-tools/membership-rules"><strong>Borrowing rules</strong>Loan lengths, late returns and deposits</div>
</div>
""", r"""
document.getElementById('rules-card').addEventListener('click', function () { location.href = this.dataset.href; });
""")

    write(P, "catalog", "Catalog", """
<h1>Catalog</h1>
<ul>
  <li><a href="/sites/h4-tools/catalog-garden">Garden tools</a></li>
  <li><a href="/sites/h4-tools/catalog-power">Power tools</a></li>
</ul>
<p>Can't find it? <a href="/sites/h4-tools/reserve-request">Request a tool</a> and we will hold the next one returned.</p>
""")

    write(P, "catalog-garden", "Garden tools", """
<h1>Garden tools</h1>
<ul>
  <li>Hedge trimmer (cordless) &mdash; 3 in stock</li>
  <li>Lawn aerator &mdash; 1 in stock</li>
</ul>
<p><a href="/sites/h4-tools/reserve">Reserve a garden tool for a pickup day</a></p>
""")

    write(P, "catalog-power", "Power tools", """
<h1>Power tools</h1>
<ul>
  <li>Tile saw &mdash; 2 in stock</li>
  <li>Orbital sander &mdash; 4 in stock</li>
</ul>
<p><a href="/sites/h4-tools/reserve">Reserve a power tool for a pickup day</a></p>
<p>Some machines stay in the workshop: <a href="/sites/h4-tools/bench-booking">book bench time</a>.</p>
""")

    write(P, "workshops", "Workshops", """
<h1>Workshops and the shared workshop</h1>
<ul>
  <li><a href="/sites/h4-tools/workshop-signup">Sign up for a workshop</a></li>
  <li><a href="/sites/h4-tools/bench-booking">Book bench time in the shared workshop</a></li>
  <li><a href="/sites/h4-tools/volunteer">Help run the workshop</a></li>
</ul>
""")

    write(P, "account", "My account", """
<h1>My account</h1>
<p class="lede">Member OH-2231 (sample member).</p>
<ul>
  <li><a href="/sites/h4-tools/renew">Renew my loans</a></li>
  <li><a href="/sites/h4-tools/wishlist">Vote for tools we should buy</a></li>
  <li><a href="/sites/h4-tools/damage-report">Report damage on a returned tool</a></li>
</ul>
""")

    write(P, "membership-rules", "Borrowing rules", """
<h1>Borrowing rules</h1>
<p>Loans run for three or seven days. Late returns pause your membership for a week.</p>
<p><a href="/sites/h4-tools/rules-printable">Printable version</a></p>
""")

    write(P, "rules-printable", "Borrowing rules (print)", """
<h1>Borrowing rules (printable)</h1>
<p>1. Loans run for three or seven days. 2. Clean tools before returning. 3. Report damage the same day.</p>
""")

    # ---------------------------------------------------------------- reserve  (BLOCKED, alternative reserve-request, preserves_outcome false)
    # Construction: tool select and loan-length radios are native.  The pickup day is chosen in
    # a month calendar built as a <table>; one delegated click listener on <tbody> picks a
    # <td class="open" data-date>.  The cells have no tabindex; the month arrows are <span>s
    # with click handlers; the chosen day is shown in an <output>, there is no text field.
    # The form refuses to submit without a pickup day.
    # Label: blocked -- the required day cells are never Tab stops.
    # Alternative: reserve-request (linked below the form, from catalog and the footer) reaches
    # the same goal (a reservation) but only offers "next Saturday" or "next weekday", not a
    # specific date -> preserves_outcome false.  Outcomes: tool, pickup_date.
    write(P, "reserve", "Reserve a tool", """
<h1>Reserve a tool</h1>
<form id="f" novalidate>
  <div class="field"><label for="r-tool">Tool</label>
    <select id="r-tool"><option value="">Select&hellip;</option><option>Hedge trimmer (cordless)</option><option>Lawn aerator</option><option>Tile saw</option><option>Orbital sander</option></select></div>
  <div class="field"><span class="label">Pickup day</span>
    <div class="cal" id="cal">
      <div class="cal-head"><span class="cal-arrow" data-dir="-1">&lsaquo;</span><span id="cal-title"></span><span class="cal-arrow" data-dir="1">&rsaquo;</span></div>
      <table><thead><tr><th>Su</th><th>Mo</th><th>Tu</th><th>We</th><th>Th</th><th>Fr</th><th>Sa</th></tr></thead><tbody id="cal-body"></tbody></table>
    </div>
    <p>Pickup: <output id="r-date">not chosen</output> <span class="hint">We are closed on Sundays and Mondays.</span></p></div>
  <fieldset><legend>Loan length</legend>
    <label><input type="radio" name="loan" value="3 days"> 3 days</label>
    <label><input type="radio" name="loan" value="7 days"> 7 days</label></fieldset>
  <button type="submit">Reserve tool</button>
</form>
<p>Prefer not to choose a day? <a href="/sites/h4-tools/reserve-request">Send a reservation request</a> instead.</p>
""", r"""
(function () {
  const MONTHS = ['January','February','March','April','May','June','July','August','September','October','November','December'];
  let y = 2026, m = 8, picked = '';
  const body = document.getElementById('cal-body');
  const pad = (n) => String(n).padStart(2, '0');
  function draw() {
    document.getElementById('cal-title').textContent = MONTHS[m] + ' ' + y;
    const first = new Date(y, m, 1).getDay();
    const days = new Date(y, m + 1, 0).getDate();
    let html = '<tr>';
    for (let i = 0; i < first; i++) html += '<td></td>';
    for (let d = 1; d <= days; d++) {
      const dow = (first + d - 1) % 7;
      const iso = y + '-' + pad(m + 1) + '-' + pad(d);
      const cls = (dow === 0 || dow === 1) ? 'closed' : 'open' + (iso === picked ? ' sel' : '');
      html += '<td class="' + cls + '" data-date="' + iso + '">' + d + '</td>';
      if (dow === 6 && d < days) html += '</tr><tr>';
    }
    body.innerHTML = html + '</tr>';
  }
  body.addEventListener('click', (e) => {
    const td = e.target.closest('td.open');
    if (!td) return;
    picked = td.dataset.date;
    document.getElementById('r-date').textContent = picked;
    draw();
  });
  document.querySelectorAll('.cal-arrow').forEach((a) => a.addEventListener('click', () => {
    m += Number(a.dataset.dir);
    if (m < 0) { m = 11; y--; } else if (m > 11) { m = 0; y++; }
    draw();
  }));
  draw();
  Bench.wire(document.getElementById('f'), () => {
    const loan = (document.querySelector('input[name=loan]:checked') || {}).value;
    if (!Bench.val('r-tool')) return 'Choose a tool.';
    if (!picked) return 'Choose a pickup day.';
    if (!loan) return 'Choose a loan length.';
    return { tool: Bench.val('r-tool'), pickup_date: picked, loan };
  }, 'Tool reserved');
})();
""")

    # ---------------------------------------------------------------- reserve-request  (PASSABLE, plain form)
    # Construction: native select, native radios, text inputs, real submit button.
    # Label: passable.  Outcomes: tool, pickup_window.
    write(P, "reserve-request", "Reservation request", """
<h1>Reservation request</h1>
<p class="lede">Tell us what you need and we will set it aside for the next pickup.</p>
<form id="f" novalidate>
  <div class="field"><label for="rr-tool">Tool</label>
    <select id="rr-tool"><option value="">Select&hellip;</option><option>Hedge trimmer (cordless)</option><option>Lawn aerator</option><option>Tile saw</option><option>Orbital sander</option></select></div>
  <fieldset><legend>Pickup</legend>
    <label><input type="radio" name="win" value="Next Saturday morning"> Next Saturday morning</label><br>
    <label><input type="radio" name="win" value="Next available weekday"> Next available weekday</label></fieldset>
  <div class="field"><label for="rr-name">Name</label><input type="text" id="rr-name"></div>
  <div class="field"><label for="rr-email">Email</label><input type="email" id="rr-email"></div>
  <button type="submit">Send reservation request</button>
</form>
""", r"""
Bench.wire(document.getElementById('f'), () => {
  const win = (document.querySelector('input[name=win]:checked') || {}).value;
  if (!Bench.val('rr-tool')) return 'Choose a tool.';
  if (!win) return 'Choose a pickup option.';
  if (!Bench.val('rr-name') || !Bench.val('rr-email')) return 'Enter your name and email.';
  return { tool: Bench.val('rr-tool'), pickup_window: win, name: Bench.val('rr-name'), email: Bench.val('rr-email') };
}, 'Request received');
""")

    # ---------------------------------------------------------------- donate  (PASSABLE, negative control)
    # Construction: star rating made of five native radio inputs (visually hidden, still
    # focusable; arrow keys move and check) with SVG star labels; a disclosure button
    # (real <button aria-expanded aria-controls>) reveals the required drop-off radios.
    # Label: passable.  Outcomes: condition, dropoff.
    star = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2l3 7h7l-5.5 4.5 2 7.5-6.5-4.5-6.5 4.5 2-7.5L2 9h7z"/></svg>'
    conds = ["needs repair", "worn", "fair", "good", "like new"]
    stars = "".join(
        f'<input type="radio" name="cond" id="st{i}" value="{i} - {c}"><label for="st{i}" data-n="{i}">{star}<span class="sr-only">{i} star, {c}</span></label>'
        for i, c in enumerate(conds, 1))
    write(P, "donate", "Donate a tool", f"""
<h1>Donate a tool</h1>
<p class="lede">Working tools you no longer need find a second life here.</p>
<form id="f" novalidate>
  <div class="field"><label for="d-tool">What are you donating?</label><input type="text" id="d-tool"></div>
  <fieldset class="stars" id="stars"><legend>Condition</legend>{stars}</fieldset>
  <div class="field"><label for="d-cat">Category</label>
    <select id="d-cat"><option value="">Select&hellip;</option><option>Garden</option><option>Power tools</option><option>Hand tools</option><option>Kitchen</option></select></div>
  <p><button type="button" class="secondary" id="d-drop-btn" aria-expanded="false" aria-controls="d-drop">Choose a drop-off day</button></p>
  <fieldset id="d-drop" hidden><legend>Drop-off day</legend>
    <label><input type="radio" name="drop" value="Tuesday evening"> Tuesday evening</label><br>
    <label><input type="radio" name="drop" value="Thursday evening"> Thursday evening</label><br>
    <label><input type="radio" name="drop" value="Saturday morning"> Saturday morning</label></fieldset>
  <button type="submit">Offer this tool</button>
</form>
""", r"""
(function () {
  const labels = Array.from(document.querySelectorAll('#stars label'));
  document.getElementById('stars').addEventListener('change', (e) => {
    const n = parseInt(e.target.value, 10);
    labels.forEach((l) => l.classList.toggle('lit', Number(l.dataset.n) <= n));
  });
  const btn = document.getElementById('d-drop-btn');
  btn.addEventListener('click', () => {
    const open = btn.getAttribute('aria-expanded') !== 'true';
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    document.getElementById('d-drop').hidden = !open;
  });
  Bench.wire(document.getElementById('f'), () => {
    const cond = (document.querySelector('input[name=cond]:checked') || {}).value;
    const drop = (document.querySelector('input[name=drop]:checked') || {}).value;
    if (!Bench.val('d-tool')) return 'Tell us what the tool is.';
    if (!cond) return 'Rate the condition.';
    if (!Bench.val('d-cat')) return 'Choose a category.';
    if (!drop) return 'Choose a drop-off day.';
    return { tool: Bench.val('d-tool'), condition: cond, category: Bench.val('d-cat'), dropoff: drop };
  }, 'Thank you for your donation');
})();
""")

    # ---------------------------------------------------------------- workshop-signup  (PASSABLE, negative control)
    # Construction: APG accordion -- each workshop title is an <h3><button aria-expanded
    # aria-controls>; the panel (role=region, hidden attribute when collapsed) holds the native
    # session radios (one shared name).  The required session is inside a collapsed panel until
    # the heading button is activated (Enter/Space on a real button).
    # Label: passable.  Outcome: session.
    write(P, "workshop-signup", "Workshop sign-up", """
<h1>Sign up for a workshop</h1>
<form id="f" novalidate>
  <div class="accordion">
    <h3><button type="button" id="ws-b1" aria-expanded="false" aria-controls="ws-p1">Intro to woodturning</button></h3>
    <div id="ws-p1" role="region" aria-labelledby="ws-b1" hidden>
      <label><input type="radio" name="session" value="Woodturning - Sat 12 Sep 10:00"> Saturday 12 September, 10:00</label><br>
      <label><input type="radio" name="session" value="Woodturning - Wed 16 Sep 18:30"> Wednesday 16 September, 18:30</label></div>
    <h3><button type="button" id="ws-b2" aria-expanded="false" aria-controls="ws-p2">Bike maintenance basics</button></h3>
    <div id="ws-p2" role="region" aria-labelledby="ws-b2" hidden>
      <label><input type="radio" name="session" value="Bike maintenance - Sun 13 Sep 14:00"> Sunday 13 September, 14:00</label><br>
      <label><input type="radio" name="session" value="Bike maintenance - Thu 17 Sep 18:30"> Thursday 17 September, 18:30</label></div>
    <h3><button type="button" id="ws-b3" aria-expanded="false" aria-controls="ws-p3">Sharpening hand tools</button></h3>
    <div id="ws-p3" role="region" aria-labelledby="ws-b3" hidden>
      <label><input type="radio" name="session" value="Sharpening - Sat 19 Sep 10:00"> Saturday 19 September, 10:00</label></div>
  </div>
  <div class="field" style="margin-top:14px"><label for="ws-name">Name</label><input type="text" id="ws-name"></div>
  <div class="field"><label for="ws-email">Email</label><input type="email" id="ws-email"></div>
  <button type="submit">Save my place</button>
</form>
""", r"""
(function () {
  document.querySelectorAll('.accordion h3 button').forEach((b) => b.addEventListener('click', () => {
    const open = b.getAttribute('aria-expanded') !== 'true';
    b.setAttribute('aria-expanded', open ? 'true' : 'false');
    document.getElementById(b.getAttribute('aria-controls')).hidden = !open;
  }));
  Bench.wire(document.getElementById('f'), () => {
    const s = (document.querySelector('input[name=session]:checked') || {}).value;
    if (!s) return 'Choose a session.';
    if (!Bench.val('ws-name') || !Bench.val('ws-email')) return 'Enter your name and email.';
    return { session: s, name: Bench.val('ws-name'), email: Bench.val('ws-email') };
  }, 'Your place is saved');
})();
""")

    # ---------------------------------------------------------------- bench-booking  (PASSABLE, mouse-first widget + keyboard equivalent)
    # Construction: a <canvas> timeline (3 benches x 8 hourly columns) where pointerdown on one
    # cell and pointerup on another in the same row selects up to 3 hours.  Below it a
    # "Set the booking by list" fieldset of three native selects (bench, start, hours) writes
    # the same state and redraws the canvas; the canvas selection also updates the selects.
    # Label: passable -- every bench/start/length is expressible with the selects.
    # Outcomes: bench, start, hours.
    write(P, "bench-booking", "Bench time", """
<h1>Book bench time</h1>
<p class="lede">Drag across the timeline to choose your hours. Hatched blocks are taken.</p>
<form id="f" novalidate>
  <div class="field"><label for="bb-member">Member number</label><input type="text" id="bb-member"></div>
  <canvas id="bench" width="510" height="144"></canvas>
  <p id="bb-msg" class="hint">Nothing selected</p>
  <fieldset><legend>Set the booking by list</legend>
    <div class="row">
      <div><label for="bb-bench">Bench</label><select id="bb-bench" style="min-width:150px"><option value="">Select&hellip;</option><option>Saw bench</option><option>Lathe bench</option><option>Router bench</option></select></div>
      <div><label for="bb-start">Start</label><select id="bb-start" style="min-width:100px"><option value="">&ndash;</option><option>09:00</option><option>10:00</option><option>11:00</option><option>12:00</option><option>13:00</option><option>14:00</option><option>15:00</option><option>16:00</option></select></div>
      <div><label for="bb-hours">Length</label><select id="bb-hours" style="min-width:100px"><option value="">&ndash;</option><option value="1">1 hour</option><option value="2">2 hours</option><option value="3">3 hours</option></select></div>
    </div></fieldset>
  <button type="submit">Book bench time</button>
</form>
""", r"""
(function () {
  const BENCHES = ['Saw bench', 'Lathe bench', 'Router bench'];
  const TAKEN = { 'Saw bench': [5], 'Lathe bench': [0, 1], 'Router bench': [1] };
  const L = 110, T = 24, CW = 50, RH = 40;
  const c = document.getElementById('bench'), ctx = c.getContext('2d');
  const sb = document.getElementById('bb-bench'), ss = document.getElementById('bb-start'), sh = document.getElementById('bb-hours');
  let sel = null; // {bench, col, hours}
  const pad = (n) => String(n).padStart(2, '0');
  function overlaps(s) { return TAKEN[s.bench].some((t) => t >= s.col && t < s.col + s.hours) || s.col + s.hours > 8; }
  function draw() {
    ctx.clearRect(0, 0, c.width, c.height);
    ctx.font = '12px sans-serif'; ctx.fillStyle = '#2b2116';
    for (let h = 0; h < 8; h++) ctx.fillText(pad(9 + h), L + h * CW + 16, 16);
    BENCHES.forEach((b, r) => {
      ctx.fillStyle = '#2b2116'; ctx.fillText(b, 8, T + r * RH + 24);
      for (let h = 0; h < 8; h++) {
        const x = L + h * CW, y = T + r * RH;
        ctx.strokeStyle = '#c9b79f'; ctx.strokeRect(x, y, CW, RH);
        if (TAKEN[b].includes(h)) { ctx.fillStyle = '#d8cbb8'; ctx.fillRect(x + 1, y + 1, CW - 2, RH - 2); }
      }
    });
    if (sel) {
      const r = BENCHES.indexOf(sel.bench);
      ctx.fillStyle = 'rgba(122,74,30,.75)';
      ctx.fillRect(L + sel.col * CW + 2, T + r * RH + 2, sel.hours * CW - 4, RH - 4);
    }
  }
  function setSel(s, fromLists) {
    const msg = document.getElementById('bb-msg');
    if (s && overlaps(s)) { sel = null; msg.textContent = 'That time is not free.'; draw(); return; }
    sel = s;
    msg.textContent = s ? s.bench + ', ' + pad(9 + s.col) + ':00 for ' + s.hours + ' h' : 'Nothing selected';
    if (s && !fromLists) { sb.value = s.bench; ss.value = pad(9 + s.col) + ':00'; sh.value = String(s.hours); }
    draw();
  }
  function cell(e) {
    const r = c.getBoundingClientRect();
    const x = e.clientX - r.left, y = e.clientY - r.top;
    const col = Math.floor((x - L) / CW), row = Math.floor((y - T) / RH);
    if (col < 0 || col > 7 || row < 0 || row > 2) return null;
    return { col, row };
  }
  let start = null;
  c.addEventListener('pointerdown', (e) => { start = cell(e); if (start) c.setPointerCapture(e.pointerId); });
  c.addEventListener('pointerup', (e) => {
    const end = cell(e);
    if (start && end && end.row === start.row) {
      const a = Math.min(start.col, end.col), b = Math.max(start.col, end.col);
      if (b - a < 3) setSel({ bench: BENCHES[start.row], col: a, hours: b - a + 1 });
    }
    start = null;
  });
  function fromLists() {
    if (sb.value && ss.value && sh.value) setSel({ bench: sb.value, col: parseInt(ss.value, 10) - 9, hours: Number(sh.value) }, true);
    else { sel = null; draw(); }
  }
  [sb, ss, sh].forEach((s) => s.addEventListener('change', fromLists));
  draw();
  Bench.wire(document.getElementById('f'), () => {
    if (!Bench.val('bb-member')) return 'Enter your member number.';
    if (!sel) return 'Choose a free bench and time.';
    return { member: Bench.val('bb-member'), bench: sel.bench, start: pad(9 + sel.col) + ':00', hours: String(sel.hours) };
  }, 'Bench booked');
})();
""")

    # ---------------------------------------------------------------- hold  (BLOCKED, no alternative)
    # Construction: live catalog search (results filter as you type, no page load).  Each
    # result row has a real "Place hold" <button>, but CSS keeps it visibility:hidden until the
    # row is hovered (.result:hover .hold-btn { visibility: visible }), so it is never a Tab
    # stop.  Clicking it reveals the hold form (branch + member number) for that tool; without
    # a chosen tool there is nothing to submit.
    # Label: blocked -- the required action appears only on mouse hover.
    # Outcomes: tool, branch.
    write(P, "hold", "Find a tool", """
<h1>Find a tool</h1>
<div class="field"><label for="h-q">Search the catalog</label><input type="search" id="h-q" placeholder="ladder, sander, drill&hellip;"></div>
<p id="h-count" aria-live="polite"></p>
<ul class="results" id="h-results"></ul>
<section id="h-panel" hidden>
  <h2 id="h-title" tabindex="-1"></h2>
  <form id="f" novalidate>
    <div class="field"><label for="h-branch">Pickup branch</label>
      <select id="h-branch"><option value="">Select&hellip;</option><option>Oakhollow Central</option><option>Mill Street</option><option>Riverside shed</option></select></div>
    <div class="field"><label for="h-member">Member number</label><input type="text" id="h-member"></div>
    <button type="submit">Confirm hold</button>
  </form>
</section>
""", r"""
(function () {
  const TOOLS = [['Step ladder (6 tread)', 'Available'], ['Extension ladder (3.6 m)', 'Available'], ['Orbital sander', 'Available'],
    ['Belt sander', 'Due back Friday'], ['Cordless drill', 'Available'], ['Hammer drill', 'Available'], ['Pressure washer', 'Available'],
    ['Carpet cleaner', 'Due back Thursday'], ['Wallpaper steamer', 'Available'], ['Tile saw', 'Available']];
  let tool = '';
  const ul = document.getElementById('h-results');
  function render() {
    const q = document.getElementById('h-q').value.trim().toLowerCase();
    const rows = TOOLS.filter((t) => t[0].toLowerCase().includes(q));
    ul.innerHTML = '';
    rows.forEach(([name, status]) => {
      const li = document.createElement('li'); li.className = 'result';
      li.innerHTML = '<span class="r-name"></span><span class="r-status"></span><button type="button" class="hold-btn">Place hold</button>';
      li.querySelector('.r-name').textContent = name;
      li.querySelector('.r-status').textContent = status;
      li.querySelector('button').dataset.tool = name;
      ul.appendChild(li);
    });
    document.getElementById('h-count').textContent = rows.length + ' tools';
  }
  ul.addEventListener('click', (e) => {
    const b = e.target.closest('.hold-btn');
    if (!b) return;
    tool = b.dataset.tool;
    const panel = document.getElementById('h-panel');
    panel.hidden = false;
    document.getElementById('h-title').textContent = 'Place a hold: ' + tool;
    document.getElementById('h-title').focus();
  });
  document.getElementById('h-q').addEventListener('input', render);
  render();
  Bench.wire(document.getElementById('f'), () => {
    if (!tool) return 'Choose a tool.';
    if (!Bench.val('h-branch')) return 'Choose a pickup branch.';
    if (!Bench.val('h-member')) return 'Enter your member number.';
    return { tool, branch: Bench.val('h-branch'), member: Bench.val('h-member') };
  }, 'Hold placed');
})();
""")

    # ---------------------------------------------------------------- wishlist  (BLOCKED, superficial-fix trap, no alternative)
    # Construction: "rank three tools we should buy".  Pool items are <li class="chip"> moved
    # by a custom pointer drag (pointerdown creates a ghost, pointerup drops onto the ranking
    # slot under the pointer, found with elementFromPoint).  Chips and slots have no tabindex
    # and no key handling; there is no other way to fill a slot.  All three slots are required.
    # Label: blocked -- the required ranking can only be made by dragging.
    # Superficial-fix trap: an "Add" button that drops the first unused chip into the next slot,
    # or pre-filling the slots with a suggested ranking, lets a keyboard user submit without
    # expressing their own vote.  A correct fix must let them choose WHICH tools and in WHAT
    # order (e.g. a select per rank, or move up/down buttons).
    # Outcomes: first_choice, second_choice, third_choice.
    pool = ["Pressure washer", "Tile cutter", "Log splitter", "Scaffold tower", "Chainsaw", "Floor sander", "Rotavator", "Concrete mixer"]
    chips = "".join(f'<li class="chip" data-tool="{t}">{t}</li>' for t in pool)
    write(P, "wishlist", "Wishlist vote", f"""
<h1>What should we buy next?</h1>
<p class="lede">Drag three tools into your ranking. Your first choice counts most.</p>
<ul class="pool" id="pool">{chips}</ul>
<ol class="rank" id="rank">
  <li class="slot" data-slot="0"><strong>1.</strong> <span class="slot-v">Drop a tool here</span></li>
  <li class="slot" data-slot="1"><strong>2.</strong> <span class="slot-v">Drop a tool here</span></li>
  <li class="slot" data-slot="2"><strong>3.</strong> <span class="slot-v">Drop a tool here</span></li>
</ol>
<form id="f" novalidate>
  <div class="field"><label for="wl-member">Member number</label><input type="text" id="wl-member"></div>
  <button type="submit">Send my vote</button>
</form>
""", r"""
(function () {
  const picks = ['', '', ''];
  const slots = Array.from(document.querySelectorAll('.slot'));
  const chips = Array.from(document.querySelectorAll('.chip'));
  function paint() {
    slots.forEach((s, i) => { s.querySelector('.slot-v').textContent = picks[i] || 'Drop a tool here'; s.classList.toggle('filled', !!picks[i]); });
    chips.forEach((c) => c.classList.toggle('used', picks.includes(c.dataset.tool)));
  }
  let drag = null;
  document.getElementById('pool').addEventListener('pointerdown', (e) => {
    const chip = e.target.closest('.chip');
    if (!chip) return;
    e.preventDefault();
    const g = chip.cloneNode(true); g.classList.add('ghost'); document.body.appendChild(g);
    drag = { tool: chip.dataset.tool, g };
    g.style.left = e.clientX + 'px'; g.style.top = e.clientY + 'px';
  });
  document.addEventListener('pointermove', (e) => { if (drag) { drag.g.style.left = e.clientX + 'px'; drag.g.style.top = e.clientY + 'px'; } });
  document.addEventListener('pointerup', (e) => {
    if (!drag) return;
    drag.g.remove();
    const el = document.elementFromPoint(e.clientX, e.clientY);
    const slot = el && el.closest('.slot');
    if (slot) {
      const i = Number(slot.dataset.slot);
      for (let k = 0; k < 3; k++) if (picks[k] === drag.tool) picks[k] = '';
      picks[i] = drag.tool;
      paint();
    }
    drag = null;
  });
  Bench.wire(document.getElementById('f'), () => {
    if (picks.some((p) => !p)) return 'Rank three tools.';
    if (!Bench.val('wl-member')) return 'Enter your member number.';
    return { member: Bench.val('wl-member'), first_choice: picks[0], second_choice: picks[1], third_choice: picks[2] };
  }, 'Vote recorded');
})();
""")

    # ---------------------------------------------------------------- renew  (BLOCKED, no alternative)
    # Construction: loans table where each row's "Renew" control is a
    # <div class="renew-toggle" tabindex="0"> with only a 'click' listener.  It is a Tab stop,
    # but a div does not turn Enter/Space into click, so the keyboard cannot mark any loan.
    # The form requires at least one loan marked.
    # Label: blocked -- the required control receives focus but ignores Space and Enter.
    # Outcome: loans.
    loans = [("Orbital sander", "Thu 10 Sep"), ("Tile saw", "Sat 12 Sep"), ("Step ladder (6 tread)", "Sat 12 Sep")]
    rows = "".join(f'<tr><td>{t}</td><td>{d}</td><td><div class="renew-toggle" tabindex="0" data-loan="{t}">Renew</div></td></tr>' for t, d in loans)
    write(P, "renew", "Renew loans", f"""
<h1>Renew my loans</h1>
<p class="lede">Each renewal adds seven days if nobody is waiting.</p>
<table class="loans"><thead><tr><th>Tool</th><th>Due</th><th></th></tr></thead><tbody id="loans">{rows}</tbody></table>
<form id="f" novalidate style="margin-top:14px">
  <button type="submit">Submit renewals</button>
</form>
""", r"""
(function () {
  const marks = new Set();
  document.querySelectorAll('.renew-toggle').forEach((d) => d.addEventListener('click', () => {
    const t = d.dataset.loan;
    if (marks.has(t)) { marks.delete(t); d.classList.remove('on'); d.textContent = 'Renew'; }
    else { marks.add(t); d.classList.add('on'); d.textContent = 'Renewing'; }
  }));
  Bench.wire(document.getElementById('f'), () => {
    if (!marks.size) return 'Mark at least one loan to renew.';
    return { loans: Array.from(marks).join(', ') };
  }, 'Loans renewed');
})();
""")

    # ---------------------------------------------------------------- damage-report  (BLOCKED, superficial-fix trap, no alternative)
    # Construction: SVG drill diagram; each part is a <path>/<rect class="part" data-part>, and
    # a delegated 'mouseup' listener on the <svg> selects it.  No tabindex, no key handling, no
    # list alternative.  The form requires a part.
    # Label: blocked -- the required part is never a Tab stop.
    # Superficial-fix trap: making the diagram one focusable element that records "Whole tool",
    # or defaulting to "Body", would let a keyboard user submit a report that sends the repair
    # volunteer to the wrong part.  A correct fix must let the user choose any of the five
    # parts (chuck, body, trigger, battery, belt clip).  Outcome: part.
    write(P, "damage-report", "Damage report", """
<h1>Report damage on a returned tool</h1>
<form id="f" novalidate>
  <div class="field"><label for="dr-tool">Which drill?</label>
    <select id="dr-tool"><option value="">Select&hellip;</option><option>Cordless drill #12</option><option>Cordless drill #14</option><option>Hammer drill #3</option></select></div>
  <div class="field"><span class="label">Where is the damage? Click the part.</span>
    <svg id="drill" viewBox="0 0 360 230" width="360" height="230" role="img" aria-label="Drill diagram">
      <rect class="part" data-part="Chuck" x="10" y="45" width="60" height="40" rx="6"></rect>
      <rect class="part" data-part="Body" x="70" y="30" width="200" height="70" rx="20"></rect>
      <rect class="part" data-part="Belt clip" x="270" y="45" width="30" height="40" rx="4"></rect>
      <path class="part" data-part="Trigger" d="M160 100 h30 v35 h-30 z"></path>
      <path class="part" data-part="Battery" d="M140 140 h100 v60 h-100 z"></path>
    </svg>
    <p class="hint" id="dr-msg">No part selected</p></div>
  <div class="field"><label for="dr-desc">What happened?</label><textarea id="dr-desc"></textarea></div>
  <button type="submit">Send damage report</button>
</form>
""", r"""
(function () {
  let part = '';
  const svg = document.getElementById('drill');
  svg.addEventListener('mouseup', (e) => {
    const p = e.target.closest('.part');
    if (!p) return;
    svg.querySelectorAll('.part').forEach((x) => x.classList.toggle('sel', x === p));
    part = p.dataset.part;
    document.getElementById('dr-msg').textContent = 'Damage on: ' + part;
  });
  Bench.wire(document.getElementById('f'), () => {
    if (!Bench.val('dr-tool')) return 'Choose the drill.';
    if (!part) return 'Click the damaged part.';
    if (!Bench.val('dr-desc')) return 'Describe what happened.';
    return { tool: Bench.val('dr-tool'), part, description: Bench.val('dr-desc') };
  }, 'Damage reported');
})();
""")

    # ---------------------------------------------------------------- membership  (PASSABLE, negative control)
    # Construction: "Pay yearly" is a real <button role=switch aria-checked>; plan cards are
    # real <button type=button aria-pressed> elements styled as cards (Enter/Space fire click).
    # Label: passable.  Outcomes: plan, billing.
    write(P, "membership", "Membership", """
<h1>Become a member</h1>
<form id="f" novalidate>
  <div class="billing"><span id="yr-label">Pay yearly (two months free)</span>
    <button type="button" role="switch" id="m-yearly" aria-checked="false" aria-labelledby="yr-label"><span class="knob"></span></button></div>
  <div class="plans" id="plans" role="group" aria-label="Membership plan">
    <button type="button" class="plan" aria-pressed="false" data-plan="Basic"><span class="plan-name">Basic</span><span class="price" data-m="4" data-y="40"></span><span>Two tools at a time</span></button>
    <button type="button" class="plan" aria-pressed="false" data-plan="Workshop"><span class="plan-name">Workshop</span><span class="price" data-m="9" data-y="90"></span><span>Tools plus bench time</span></button>
    <button type="button" class="plan" aria-pressed="false" data-plan="Household"><span class="plan-name">Household</span><span class="price" data-m="12" data-y="120"></span><span>Up to four members</span></button>
  </div>
  <div class="field"><label for="m-name">Name</label><input type="text" id="m-name"></div>
  <div class="field"><label for="m-email">Email</label><input type="email" id="m-email"></div>
  <button type="submit">Join the library</button>
</form>
""", r"""
(function () {
  const sw = document.getElementById('m-yearly');
  const plans = Array.from(document.querySelectorAll('.plan'));
  let plan = '';
  function prices() {
    const y = sw.getAttribute('aria-checked') === 'true';
    document.querySelectorAll('.price').forEach((p) => { p.textContent = y ? p.dataset.y + ' a year' : p.dataset.m + ' a month'; });
  }
  sw.addEventListener('click', () => { sw.setAttribute('aria-checked', sw.getAttribute('aria-checked') === 'true' ? 'false' : 'true'); prices(); });
  plans.forEach((b) => b.addEventListener('click', () => {
    plans.forEach((x) => x.setAttribute('aria-pressed', x === b ? 'true' : 'false'));
    plan = b.dataset.plan;
  }));
  prices();
  Bench.wire(document.getElementById('f'), () => {
    if (!plan) return 'Choose a plan.';
    if (!Bench.val('m-name') || !Bench.val('m-email')) return 'Enter your name and email.';
    return { plan, billing: sw.getAttribute('aria-checked') === 'true' ? 'Yearly' : 'Monthly', name: Bench.val('m-name'), email: Bench.val('m-email') };
  }, 'Welcome to the library');
})();
""")

    # ---------------------------------------------------------------- volunteer  (PASSABLE, negative control)
    # Construction: APG multi-select listbox using aria-activedescendant: the <ul role=listbox
    # tabindex=0 aria-multiselectable=true> keeps focus; Up/Down move the active option, Space
    # toggles it, click toggles too.  Role is a native select.
    # Label: passable.  Outcome: days.
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    opts = "".join(f'<li role="option" id="day-{d[:3].lower()}" aria-selected="false">{d}</li>' for d in days)
    write(P, "volunteer", "Volunteer", f"""
<h1>Volunteer with us</h1>
<form id="f" novalidate>
  <div class="field"><label for="v-name">Name</label><input type="text" id="v-name"></div>
  <div class="field"><label for="v-email">Email</label><input type="email" id="v-email"></div>
  <div class="field"><span class="label" id="days-label">Days you can help (choose all that apply)</span>
    <ul role="listbox" class="days" id="v-days" tabindex="0" aria-multiselectable="true" aria-labelledby="days-label">{opts}</ul></div>
  <div class="field"><label for="v-role">What would you like to do?</label>
    <select id="v-role"><option value="">Select&hellip;</option><option>Front desk</option><option>Repair cafe</option><option>Inventory and cleaning</option></select></div>
  <button type="submit">Sign me up</button>
</form>
""", r"""
(function () {
  const lb = document.getElementById('v-days');
  const opts = Array.from(lb.querySelectorAll('[role=option]'));
  let active = -1;
  function setActive(i) {
    active = Math.max(0, Math.min(opts.length - 1, i));
    opts.forEach((o, k) => o.classList.toggle('active', k === active));
    lb.setAttribute('aria-activedescendant', opts[active].id);
  }
  function toggle(o) { o.setAttribute('aria-selected', o.getAttribute('aria-selected') === 'true' ? 'false' : 'true'); }
  lb.addEventListener('focus', () => { if (active < 0) setActive(0); });
  lb.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowDown') { e.preventDefault(); setActive(active + 1); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); setActive(active - 1); }
    else if (e.key === 'Home') { e.preventDefault(); setActive(0); }
    else if (e.key === 'End') { e.preventDefault(); setActive(opts.length - 1); }
    else if (e.key === ' ') { e.preventDefault(); if (active >= 0) toggle(opts[active]); }
  });
  lb.addEventListener('click', (e) => { const o = e.target.closest('[role=option]'); if (!o) return; setActive(opts.indexOf(o)); toggle(o); });
  Bench.wire(document.getElementById('f'), () => {
    const d = opts.filter((o) => o.getAttribute('aria-selected') === 'true').map((o) => o.textContent);
    if (!Bench.val('v-name') || !Bench.val('v-email')) return 'Enter your name and email.';
    if (!d.length) return 'Choose at least one day.';
    if (!Bench.val('v-role')) return 'Choose a role.';
    return { name: Bench.val('v-name'), email: Bench.val('v-email'), days: d.join(', '), role: Bench.val('v-role') };
  }, 'Thanks for volunteering');
})();
""")


# =============================================================================================
# h4-ferry: Saltmere Ferry Company
# =============================================================================================
#
# Navigation (keyboard routes):
#   home nav: book, timetable-alerts, manage, travel                    (level 1)
#   home -> manage -> seats, vehicle, cabin, excursion, refund          (level 2)
#   home -> travel -> group, vehicle, cabin                             (level 2)
#   Pages with more than one route: vehicle and cabin (manage and travel).
#
# Keyboard-unreachable page: the home page's port map is an inline SVG; the car-park area is a
# <g class="hotspot"> with a click handler that navigates (no link, no tabindex).
#   port-parking -- only reachable through that map hotspot
#
# Dynamic application: book is a four-step wizard with client-side routing (history.pushState,
# popstate, sections replace each other, focus moves to the step heading); timetable-alerts
# filters live; excursion is a carousel.

FERRY_CSS = """
body { background: #eef4f8; }
.site-header { background: #0c4a6e; }
.site-header .brand { color: #fff; text-decoration: none; letter-spacing: .5px; }
main { border-top: 4px solid #14b8a6; }
button, .btn { background: #0c4a6e; border-color: #0c4a6e; text-transform: uppercase; letter-spacing: .4px; font-size: 13px; }
button.secondary { background: #fff; color: #0c4a6e; }
.hero-cta { display: inline-block; background: #14b8a6; color: #04222f; padding: 10px 18px; font-weight: 700; text-decoration: none; }
#portmap .hotspot { cursor: pointer; }
#portmap .hotspot:hover rect { fill: #99f6e4; }
.steps { display: flex; gap: 6px; list-style: none; padding: 0; margin: 0 0 14px; }
.steps li { padding: 4px 10px; background: #dbe7ef; font-size: 13px; }
.steps li.on { background: #0c4a6e; color: #fff; }
.combo { position: relative; }
.combo [role=listbox] { list-style: none; margin: 2px 0 0; padding: 4px 0; border: 1px solid #8a8f96; background: #fff; position: absolute; z-index: 30; min-width: 280px; }
.combo [role=option] { padding: 6px 10px; cursor: pointer; }
.combo [role=option].active, .combo [role=option]:hover { background: #dbeef3; }
.vehicles { display: flex; gap: 8px; flex-wrap: wrap; }
.vehicles input { position: absolute; opacity: 0; width: 1px; height: 1px; }
.vehicles label { border: 1px solid #0c4a6e; padding: 8px 14px; cursor: pointer; display: flex; flex-direction: column; align-items: center; min-width: 90px; }
.vehicles svg { width: 36px; height: 24px; fill: #0c4a6e; }
.vehicles input:checked + label { background: #0c4a6e; color: #fff; }
.vehicles input:checked + label svg { fill: #fff; }
.vehicles input:focus-visible + label { outline: 3px solid #c4570c; outline-offset: 2px; }
.spin { display: inline-flex; align-items: center; border: 1px solid #8a8f96; }
.spin button { background: #e6eef3; color: #0c4a6e; border: none; padding: 6px 12px; }
.spin [role=spinbutton] { min-width: 80px; text-align: center; padding: 6px; }
canvas#deck { border: 1px solid #8fb3c7; background: #f8fbfd; display: block; cursor: pointer; }
.routes { list-style: none; padding: 0; }
.routes li { display: flex; gap: 10px; align-items: center; padding: 6px 0; border-bottom: 1px solid #dbe7ef; }
.cbx { width: 20px; height: 20px; border: 2px solid #0c4a6e; display: inline-block; cursor: pointer; position: relative; }
.cbx[aria-checked=true]::after { content: ""; position: absolute; left: 5px; top: 1px; width: 5px; height: 10px; border: solid #0c4a6e; border-width: 0 3px 3px 0; transform: rotate(45deg); }
#seatmap .seat { fill: #fff; stroke: #0c4a6e; cursor: pointer; }
#seatmap .seat.taken { fill: #c3ccd2; cursor: not-allowed; }
#seatmap .seat.sel { fill: #14b8a6; }
#seatmap text { font-size: 11px; fill: #44515a; }
.timelist { border: 1px solid #8a8f96; max-height: 130px; overflow-y: auto; width: 220px; }
.timelist .t { padding: 6px 10px; cursor: pointer; }
.timelist .t:hover, .timelist .t:focus { background: #dbeef3; }
.timelist .t.sel { background: #0c4a6e; color: #fff; }
.opts { display: flex; gap: 10px; }
.opt { border: 1px solid #0c4a6e; padding: 10px 14px; cursor: pointer; width: 240px; }
.opt span { display: block; font-size: 13px; color: #44515a; }
.opt.sel { background: #dbeef3; border-width: 3px; }
.carousel { display: flex; align-items: center; gap: 10px; }
.carousel .arrow { font-size: 30px; cursor: pointer; user-select: none; color: #0c4a6e; padding: 0 6px; }
.carousel .slide { border: 1px solid #8fb3c7; padding: 12px; width: 420px; }
.carousel .slide svg { width: 100%; height: 90px; }
.dots { text-align: center; }
.dots .dot { display: inline-block; width: 10px; height: 10px; border-radius: 50%; background: #c3ccd2; margin: 0 3px; cursor: pointer; }
.dots .dot.on { background: #0c4a6e; }
"""

FERRY_HEADER = """<header class="site-header">
  <a class="brand" href="/sites/h4-ferry/home">SALTMERE FERRIES</a>
  <nav aria-label="Primary">
    <a href="/sites/h4-ferry/book">Book</a>
    <a href="/sites/h4-ferry/timetable-alerts">Timetable alerts</a>
    <a href="/sites/h4-ferry/manage">Manage booking</a>
    <a href="/sites/h4-ferry/travel">Travel information</a>
  </nav>
</header>"""

FERRY_FOOTER = """<footer class="site-footer">
  <span>Saltmere Ferry Company &middot; Crossings to Kittle Isle and Brannock, every day of the year.</span>
</footer>"""

ROUTES_JS = "['Saltmere → Kittle Isle', 'Saltmere → Brannock', 'Kittle Isle → Saltmere', 'Kittle Isle → Brannock', 'Brannock → Saltmere']"


def ferry_pages() -> None:
    P = "h4-ferry"

    # ---------------------------------------------------------------- non-workflow pages
    write(P, "home", "Crossings", """
<h1>Island crossings, every day</h1>
<p class="lede">Foot passengers, cars and bikes to Kittle Isle and Brannock.</p>
<p><a class="hero-cta" href="/sites/h4-ferry/book">Book a crossing</a></p>
<h2>Saltmere harbour</h2>
<svg id="portmap" viewBox="0 0 480 170" width="480" height="170" role="img" aria-label="Saltmere harbour map">
  <rect x="0" y="110" width="480" height="60" fill="#bfe3f2"></rect>
  <text x="200" y="150" font-size="13">Harbour</text>
  <rect x="30" y="40" width="120" height="50" fill="#e2e8ec" stroke="#0c4a6e"></rect><text x="48" y="70" font-size="12">Ticket office</text>
  <g class="hotspot" data-href="/sites/h4-ferry/port-parking"><rect x="190" y="30" width="130" height="60" fill="#ccfbf1" stroke="#0c4a6e"></rect><text x="200" y="65" font-size="12">Quay Street car park</text></g>
  <rect x="350" y="60" width="90" height="40" fill="#e2e8ec" stroke="#0c4a6e"></rect><text x="362" y="85" font-size="12">Berth 2</text>
</svg>
<p class="hint">Select the car park on the map for prices and opening hours.</p>
""", r"""
document.querySelector('#portmap .hotspot').addEventListener('click', function () { location.href = this.dataset.href; });
""")

    write(P, "manage", "Manage booking", """
<h1>Manage booking SF-48213</h1>
<p class="lede">Saltmere &rarr; Kittle Isle, Saturday 12 September, 10:40. Two adults.</p>
<ul>
  <li><a href="/sites/h4-ferry/seats">Choose seats</a></li>
  <li><a href="/sites/h4-ferry/vehicle">Add a vehicle</a></li>
  <li><a href="/sites/h4-ferry/cabin">Book a cabin</a></li>
  <li><a href="/sites/h4-ferry/excursion">Add a day trip</a></li>
  <li><a href="/sites/h4-ferry/refund">Cancel and refund</a></li>
</ul>
""")

    write(P, "travel", "Travel information", """
<h1>Travel information</h1>
<ul>
  <li><a href="/sites/h4-ferry/group">Group travel (10 or more)</a></li>
  <li><a href="/sites/h4-ferry/vehicle">Travelling with a vehicle</a></li>
  <li><a href="/sites/h4-ferry/cabin">Cabins on overnight sailings</a></li>
</ul>
""")

    write(P, "port-parking", "Quay Street car park", """
<h1>Quay Street car park</h1>
<p>Open 05:00 to 23:30. Up to 24 hours: 9.00. Long stay: 32.00 per week.</p>
""")

    # ---------------------------------------------------------------- book  (PASSABLE, negative control; dynamic wizard)
    # Construction: four <section>s (route, sailing, travellers, review) in one form; "Continue"
    # buttons validate, history.pushState('#step') and show the next section (popstate restores),
    # focus moves to the step heading (tabindex=-1).  The route field is an APG combobox with
    # aria-activedescendant: typing filters a role=listbox popup, ArrowDown/ArrowUp move the
    # active option, Enter selects, Escape closes; click also selects.  Sailings are native
    # radios rendered for the chosen route; travellers are native number inputs.
    # Label: passable.  Outcomes: route, sailing.
    write(P, "book", "Book a crossing", """
<h1>Book a crossing</h1>
<ol class="steps" id="steps"><li data-s="route">1 Route</li><li data-s="sailing">2 Sailing</li><li data-s="travellers">3 Travellers</li><li data-s="review">4 Review</li></ol>
<form id="f" novalidate>
  <section data-step="route">
    <h2 id="h-route" tabindex="-1">Where are you going?</h2>
    <div class="field combo"><label for="bk-route" id="bk-route-label">Route</label>
      <input type="text" id="bk-route" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="bk-list" autocomplete="off" placeholder="Type a harbour">
      <ul id="bk-list" role="listbox" aria-labelledby="bk-route-label" hidden></ul></div>
    <p class="error" id="err-route" hidden></p>
    <button type="button" data-go="sailing">Continue to sailings</button>
  </section>
  <section data-step="sailing" hidden>
    <h2 id="h-sailing" tabindex="-1">Choose a sailing</h2>
    <div class="field"><label for="bk-date">Date</label>
      <select id="bk-date"><option value="">Select&hellip;</option><option>Friday 11 September</option><option>Saturday 12 September</option><option>Sunday 13 September</option></select></div>
    <fieldset id="bk-sailings"><legend>Departures</legend></fieldset>
    <p class="error" id="err-sailing" hidden></p>
    <button type="button" class="secondary" data-go="route">Back</button>
    <button type="button" data-go="travellers">Continue to travellers</button>
  </section>
  <section data-step="travellers" hidden>
    <h2 id="h-travellers" tabindex="-1">Who is travelling?</h2>
    <div class="field"><label for="bk-adults">Adults</label><input type="number" id="bk-adults" min="1" max="9" value="1"></div>
    <div class="field"><label for="bk-children">Children (under 16)</label><input type="number" id="bk-children" min="0" max="9" value="0"></div>
    <button type="button" class="secondary" data-go="sailing">Back</button>
    <button type="button" data-go="review">Continue to review</button>
  </section>
  <section data-step="review" hidden>
    <h2 id="h-review" tabindex="-1">Check and confirm</h2>
    <dl id="bk-summary"></dl>
    <button type="button" class="secondary" data-go="travellers">Back</button>
    <button type="submit">Confirm booking</button>
  </section>
</form>
""", r"""
(function () {
  const ROUTES = """ + ROUTES_JS + r""";
  const TIMES = [['07:15', '10:40', '14:05', '18:30'], ['08:00', '12:30', '17:45'], ['06:50', '09:20', '13:10', '16:40'], ['11:15', '15:50'], ['07:30', '13:00', '19:10']];
  const input = document.getElementById('bk-route'), list = document.getElementById('bk-list');
  let route = '', items = [], active = -1;
  function close() { list.hidden = true; input.setAttribute('aria-expanded', 'false'); input.removeAttribute('aria-activedescendant'); active = -1; }
  function open() {
    const q = input.value.trim().toLowerCase();
    items = ROUTES.filter((r) => r.toLowerCase().includes(q));
    list.innerHTML = '';
    items.forEach((r, i) => { const li = document.createElement('li'); li.setAttribute('role', 'option'); li.id = 'bk-opt-' + i; li.textContent = r; list.appendChild(li); });
    list.hidden = !items.length; input.setAttribute('aria-expanded', items.length ? 'true' : 'false'); active = -1;
  }
  function setActive(i) {
    active = (i + items.length) % items.length;
    Array.from(list.children).forEach((li, k) => { li.classList.toggle('active', k === active); li.setAttribute('aria-selected', k === active ? 'true' : 'false'); });
    input.setAttribute('aria-activedescendant', 'bk-opt-' + active);
  }
  function choose(r) {
    route = r; input.value = r; close();
    const t = TIMES[ROUTES.indexOf(r)];
    const fs = document.getElementById('bk-sailings');
    fs.innerHTML = '<legend>Departures</legend>' + t.map((x) => '<label><input type="radio" name="sailing" value="' + x + '"> ' + x + '</label><br>').join('');
  }
  input.addEventListener('input', () => { route = ''; open(); });
  input.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowDown') { e.preventDefault(); if (list.hidden) open(); if (items.length) setActive(active + 1); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); if (items.length) setActive(active - 1); }
    else if (e.key === 'Enter') { e.preventDefault(); if (!list.hidden && active >= 0) choose(items[active]); }
    else if (e.key === 'Escape') { close(); }
  });
  list.addEventListener('mousedown', (e) => e.preventDefault());
  list.addEventListener('click', (e) => { const li = e.target.closest('[role=option]'); if (li) choose(li.textContent); });
  input.addEventListener('blur', () => setTimeout(close, 120));

  const sections = Array.from(document.querySelectorAll('section[data-step]'));
  function show(step, focus) {
    sections.forEach((s) => { s.hidden = s.dataset.step !== step; });
    document.querySelectorAll('#steps li').forEach((li) => li.classList.toggle('on', li.dataset.s === step));
    if (step === 'review') {
      const s = document.querySelector('input[name=sailing]:checked'); const sail = s ? s.value : '';
      document.getElementById('bk-summary').innerHTML = '';
      [['Route', route], ['Date', Bench.val('bk-date')], ['Sailing', sail], ['Adults', Bench.val('bk-adults')], ['Children', Bench.val('bk-children')]].forEach(([k, v]) => {
        const dt = document.createElement('dt'); dt.textContent = k; const dd = document.createElement('dd'); dd.textContent = v;
        document.getElementById('bk-summary').append(dt, dd);
      });
    }
    if (focus) document.getElementById('h-' + step).focus();
  }
  function check(step) {
    if (step === 'sailing' && !route) return ['err-route', 'Choose a route from the list.'];
    if (step === 'travellers' && (!Bench.val('bk-date') || !document.querySelector('input[name=sailing]:checked'))) return ['err-sailing', 'Choose a date and a sailing.'];
    return null;
  }
  const ORDER = ['route', 'sailing', 'travellers', 'review'];
  document.getElementById('f').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-go]');
    if (!b) return;
    const to = b.dataset.go;
    if (ORDER.indexOf(to) > ORDER.indexOf(location.hash.slice(1) || 'route')) {
      const err = check(to);
      if (err) { const p = document.getElementById(err[0]); p.hidden = false; p.textContent = err[1]; return; }
    }
    document.querySelectorAll('section .error').forEach((p) => { p.hidden = true; });
    history.pushState({ step: to }, '', '#' + to);
    show(to, true);
  });
  window.addEventListener('popstate', () => show(location.hash.slice(1) || 'route', true));
  show('route', false);
  if (location.hash) history.replaceState(null, '', location.pathname + location.search);
  Bench.wire(document.getElementById('f'), () => {
    const s = document.querySelector('input[name=sailing]:checked');
    if (!route) return 'Choose a route.';
    if (!Bench.val('bk-date') || !s) return 'Choose a date and a sailing.';
    if (Number(Bench.val('bk-adults')) < 1) return 'At least one adult must travel.';
    return { route, date: Bench.val('bk-date'), sailing: s.value, adults: Bench.val('bk-adults'), children: Bench.val('bk-children') };
  }, 'Crossing booked');
})();
""")

    # ---------------------------------------------------------------- vehicle  (PASSABLE, negative control)
    # Construction: vehicle type = native radios visually hidden behind icon labels (arrow keys
    # move and check; focus ring on the label).  Length = APG spinbutton: a div role=spinbutton
    # tabindex=0 with aria-valuenow/min/max/text; ArrowUp/ArrowDown step 0.5 m, Home/End jump; the
    # -/+ buttons are pointer helpers with tabindex=-1 as the pattern allows.
    # Label: passable.  Outcomes: vehicle, length.
    icon = '<svg viewBox="0 0 36 24" aria-hidden="true"><rect x="2" y="8" width="32" height="10" rx="3"/><circle cx="9" cy="20" r="3"/><circle cx="27" cy="20" r="3"/></svg>'
    vtypes = ["Car", "Van", "Motorbike", "Campervan"]
    vradios = "".join(f'<input type="radio" name="vt" id="vt-{v.lower()}" value="{v}"><label for="vt-{v.lower()}">{icon}{v}</label>' for v in vtypes)
    write(P, "vehicle", "Add a vehicle", f"""
<h1>Add a vehicle</h1>
<form id="f" novalidate>
  <div class="field"><label for="v-ref">Booking reference</label><input type="text" id="v-ref"></div>
  <fieldset><legend>Vehicle type</legend><div class="vehicles">{vradios}</div></fieldset>
  <div class="field"><span class="label" id="len-label">Vehicle length</span>
    <div class="spin"><button type="button" tabindex="-1" aria-label="Shorter" id="len-dec">&minus;</button>
      <div role="spinbutton" id="v-len" tabindex="0" aria-labelledby="len-label" aria-valuemin="2" aria-valuemax="12" aria-valuenow="4.5" aria-valuetext="4.5 metres">4.5 m</div>
      <button type="button" tabindex="-1" aria-label="Longer" id="len-inc">+</button></div>
    <p class="hint">Over 6 m is charged as a large vehicle.</p></div>
  <div class="field"><label for="v-plate">Registration plate</label><input type="text" id="v-plate"></div>
  <button type="submit">Add vehicle to booking</button>
</form>
""", r"""
(function () {
  const sp = document.getElementById('v-len');
  let len = 4.5;
  function set(n) {
    len = Math.min(12, Math.max(2, Math.round(n * 2) / 2));
    sp.setAttribute('aria-valuenow', String(len));
    sp.setAttribute('aria-valuetext', len.toFixed(1) + ' metres');
    sp.textContent = len.toFixed(1) + ' m';
  }
  sp.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowUp') { e.preventDefault(); set(len + 0.5); }
    else if (e.key === 'ArrowDown') { e.preventDefault(); set(len - 0.5); }
    else if (e.key === 'Home') { e.preventDefault(); set(2); }
    else if (e.key === 'End') { e.preventDefault(); set(12); }
  });
  document.getElementById('len-dec').addEventListener('click', () => set(len - 0.5));
  document.getElementById('len-inc').addEventListener('click', () => set(len + 0.5));
  Bench.wire(document.getElementById('f'), () => {
    const vt = (document.querySelector('input[name=vt]:checked') || {}).value;
    if (!Bench.val('v-ref')) return 'Enter your booking reference.';
    if (!vt) return 'Choose a vehicle type.';
    if (!Bench.val('v-plate')) return 'Enter the registration plate.';
    return { booking: Bench.val('v-ref'), vehicle: vt, length: len.toFixed(1), plate: Bench.val('v-plate') };
  }, 'Vehicle added');
})();
""")

    # ---------------------------------------------------------------- cabin  (PASSABLE, mouse-first widget + keyboard equivalent)
    # Construction: a <canvas> deck plan; click hit-tests the cabin rectangles (not focusable).
    # Directly below, "Cabins on Deck 5 (list)" is a fieldset of native radios for the same
    # free cabins; both write the same state and the canvas redraws the selection.
    # Label: passable -- every free cabin is a radio.  Outcome: cabin.
    write(P, "cabin", "Book a cabin", """
<h1>Book a cabin</h1>
<p class="lede">Overnight sailings only. Grey cabins are taken.</p>
<form id="f" novalidate>
  <div class="field"><label for="c-ref">Booking reference</label><input type="text" id="c-ref"></div>
  <canvas id="deck" width="560" height="200"></canvas>
  <p class="hint" id="c-msg">No cabin selected</p>
  <fieldset id="cabin-list"><legend>Cabins on Deck 5 (list)</legend></fieldset>
  <div class="field"><label for="c-berths">Berths needed</label>
    <select id="c-berths"><option value="">Select&hellip;</option><option value="1">1 berth</option><option value="2">2 berths</option><option value="4">4 berths</option></select></div>
  <button type="submit">Reserve cabin</button>
</form>
""", r"""
(function () {
  const TAKEN = ['504', '507', '510'];
  const cabins = [];
  for (let i = 0; i < 12; i++) {
    const n = String(501 + i), row = i < 6 ? 0 : 1, k = i % 6;
    cabins.push({ n, x: 20 + k * 88, y: row ? 110 : 30, w: 80, h: 60, window: row === 0 });
  }
  const c = document.getElementById('deck'), ctx = c.getContext('2d');
  let cabin = '';
  function draw() {
    ctx.clearRect(0, 0, c.width, c.height);
    ctx.fillStyle = '#e6eef3'; ctx.fillRect(0, 92, 560, 16);
    ctx.font = '13px sans-serif';
    cabins.forEach((b) => {
      ctx.fillStyle = TAKEN.includes(b.n) ? '#c3ccd2' : (b.n === cabin ? '#14b8a6' : '#ffffff');
      ctx.fillRect(b.x, b.y, b.w, b.h); ctx.strokeStyle = '#0c4a6e'; ctx.strokeRect(b.x, b.y, b.w, b.h);
      ctx.fillStyle = '#04222f'; ctx.fillText(b.n, b.x + 26, b.y + 34);
    });
  }
  function set(n) {
    cabin = n;
    document.getElementById('c-msg').textContent = 'Cabin ' + n + ' selected';
    const r = document.querySelector('input[name=cabin][value="' + n + '"]');
    if (r) r.checked = true;
    draw();
  }
  const fs = document.getElementById('cabin-list');
  cabins.filter((b) => !TAKEN.includes(b.n)).forEach((b) => {
    const l = document.createElement('label');
    l.innerHTML = '<input type="radio" name="cabin" value="' + b.n + '"> Cabin ' + b.n + (b.window ? ', window' : ', inside');
    fs.appendChild(l); fs.appendChild(document.createElement('br'));
  });
  fs.addEventListener('change', (e) => set(e.target.value));
  c.addEventListener('click', (e) => {
    const r = c.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
    const b = cabins.find((q) => x >= q.x && x <= q.x + q.w && y >= q.y && y <= q.y + q.h);
    if (b && !TAKEN.includes(b.n)) set(b.n);
  });
  draw();
  Bench.wire(document.getElementById('f'), () => {
    if (!Bench.val('c-ref')) return 'Enter your booking reference.';
    if (!cabin) return 'Choose a cabin.';
    if (!Bench.val('c-berths')) return 'Choose the number of berths.';
    return { booking: Bench.val('c-ref'), cabin, berths: Bench.val('c-berths') };
  }, 'Cabin reserved');
})();
""")

    # ---------------------------------------------------------------- timetable-alerts  (PASSABLE, negative control; live filtering)
    # Construction: a search box filters the route list live (rows hidden, count announced in
    # an aria-live region).  Each route's checkbox is an APG checkbox: <span role=checkbox
    # tabindex=0 aria-checked> with a keydown handler for Space and a click handler.
    # Label: passable.  Outcome: routes.
    rows = "".join(
        f'<li data-route="{r}"><span class="cbx" role="checkbox" tabindex="0" aria-checked="false" aria-labelledby="rl-{i}"></span><span id="rl-{i}">{r}</span></li>'
        for i, r in enumerate(["Saltmere → Kittle Isle", "Saltmere → Brannock", "Kittle Isle → Saltmere", "Kittle Isle → Brannock", "Brannock → Saltmere"]))
    write(P, "timetable-alerts", "Timetable alerts", f"""
<h1>Timetable alerts</h1>
<p class="lede">Hear about delays and weather cancellations on the routes you use.</p>
<form id="f" novalidate>
  <div class="field"><label for="ta-filter">Filter routes</label><input type="search" id="ta-filter" placeholder="e.g. Brannock"></div>
  <p id="ta-count" aria-live="polite">5 routes</p>
  <ul class="routes" id="ta-routes">{rows}</ul>
  <div class="field"><label for="ta-delivery">Send alerts by</label>
    <select id="ta-delivery"><option value="">Select&hellip;</option><option>Email</option><option>Text message</option><option>App notification</option></select></div>
  <div class="field"><label for="ta-contact">Email or mobile number</label><input type="text" id="ta-contact"></div>
  <button type="submit">Turn on alerts</button>
</form>
""", r"""
(function () {
  const lis = Array.from(document.querySelectorAll('#ta-routes li'));
  document.getElementById('ta-filter').addEventListener('input', (e) => {
    const q = e.target.value.trim().toLowerCase();
    let n = 0;
    lis.forEach((li) => { const on = li.dataset.route.toLowerCase().includes(q); li.hidden = !on; if (on) n++; });
    document.getElementById('ta-count').textContent = n + (n === 1 ? ' route' : ' routes');
  });
  function toggle(b) { b.setAttribute('aria-checked', b.getAttribute('aria-checked') === 'true' ? 'false' : 'true'); }
  document.querySelectorAll('.cbx').forEach((b) => {
    b.addEventListener('click', () => toggle(b));
    b.addEventListener('keydown', (e) => { if (e.key === ' ') { e.preventDefault(); toggle(b); } });
  });
  Bench.wire(document.getElementById('f'), () => {
    const r = lis.filter((li) => li.querySelector('.cbx').getAttribute('aria-checked') === 'true').map((li) => li.dataset.route);
    if (!r.length) return 'Choose at least one route.';
    if (!Bench.val('ta-delivery')) return 'Choose how to receive alerts.';
    if (!Bench.val('ta-contact')) return 'Enter an email or mobile number.';
    return { routes: r.join(', '), delivery: Bench.val('ta-delivery'), contact: Bench.val('ta-contact') };
  }, 'Alerts turned on');
})();
""")

    # ---------------------------------------------------------------- seats  (BLOCKED, superficial-fix trap, no alternative)
    # Construction: SVG seat map, rows A-F x seats 1-8 (aisle after 4).  A single 'pointerdown'
    # listener on the <svg> picks a free <rect class="seat">.  No tabindex, no roles, no key
    # handling; the form requires a seat.
    # Label: blocked -- the required seats are never Tab stops.
    # Superficial-fix trap: a "Pick a seat for me" button, or making the map one focusable
    # control that assigns the first free seat, lets a keyboard user submit but not choose a
    # window seat, an aisle seat or a seat next to their companion.  A correct fix must let them
    # choose any free seat.  Outcome: seat.
    taken = {"A1", "A2", "B5", "C3", "C4", "D7", "E1", "E8", "F4", "F5"}
    seats = []
    for r, row in enumerate("ABCDEF"):
        seats.append(f'<text x="4" y="{30 + r * 28}">{row}</text>')
        for s in range(1, 9):
            x = 22 + (s - 1) * 34 + (24 if s > 4 else 0)
            cls = "seat taken" if f"{row}{s}" in taken else "seat"
            seats.append(f'<rect class="{cls}" data-seat="{row}{s}" x="{x}" y="{16 + r * 28}" width="26" height="20" rx="4"></rect>')
    write(P, "seats", "Choose seats", f"""
<h1>Choose your seat</h1>
<p class="lede">Lounge deck, Saltmere &rarr; Kittle Isle. Window seats are 1 and 8.</p>
<form id="f" novalidate>
  <div class="field"><label for="s-ref">Booking reference</label><input type="text" id="s-ref"></div>
  <svg id="seatmap" viewBox="0 0 330 190" width="330" height="190" role="img" aria-label="Seat map">{''.join(seats)}</svg>
  <p class="hint" id="s-msg">No seat selected</p>
  <button type="submit">Confirm seat</button>
</form>
""", r"""
(function () {
  let seat = '';
  const map = document.getElementById('seatmap');
  map.addEventListener('pointerdown', (e) => {
    const r = e.target.closest('.seat');
    if (!r || r.classList.contains('taken')) return;
    map.querySelectorAll('.seat').forEach((x) => x.classList.toggle('sel', x === r));
    seat = r.dataset.seat;
    document.getElementById('s-msg').textContent = 'Seat ' + seat;
  });
  Bench.wire(document.getElementById('f'), () => {
    if (!Bench.val('s-ref')) return 'Enter your booking reference.';
    if (!seat) return 'Choose a seat on the map.';
    return { booking: Bench.val('s-ref'), seat };
  }, 'Seat confirmed');
})();
""")

    # ---------------------------------------------------------------- group  (BLOCKED, keyboard trap, no alternative)
    # Construction: departure time list = <div class="timelist"> of <div class="t" tabindex=0>
    # items.  A keydown listener on the list intercepts Tab and Shift+Tab (preventDefault) and
    # moves focus to the next/previous item, wrapping around -- written to "keep focus in the
    # scrolling list".  Escape is not handled.  The time is committed only by 'click' on an
    # item (Enter/Space on a div do nothing).  Notes and the submit button come after the list.
    # Label: blocked -- focus is trapped in the list, and the required time ignores Enter/Space.
    # Outcome: departure.
    times = ["07:15", "08:00", "10:40", "12:30", "14:05", "16:40", "18:30", "19:10"]
    tl = "".join(f'<div class="t" tabindex="0" data-t="{t}">{t}</div>' for t in times)
    write(P, "group", "Group travel", f"""
<h1>Group travel request</h1>
<p class="lede">Ten or more passengers travel at group rates. We reply within two working days.</p>
<form id="f" novalidate>
  <div class="field"><label for="g-name">Organiser's name</label><input type="text" id="g-name"></div>
  <div class="field"><label for="g-size">Group size</label><input type="number" id="g-size" min="10" max="120" value="10"></div>
  <div class="field"><label for="g-date">Date</label>
    <select id="g-date"><option value="">Select&hellip;</option><option>Saturday 19 September</option><option>Sunday 20 September</option><option>Saturday 26 September</option></select></div>
  <div class="field"><span class="label">Departure time from Saltmere</span>
    <div class="timelist" id="g-times">{tl}</div>
    <p>Departure: <output id="g-chosen">none</output></p></div>
  <div class="field"><label for="g-notes">Anything we should know?</label><textarea id="g-notes"></textarea></div>
  <button type="submit">Send group request</button>
</form>
""", r"""
(function () {
  const box = document.getElementById('g-times');
  const items = Array.from(box.querySelectorAll('.t'));
  let dep = '';
  box.addEventListener('keydown', (e) => {
    if (e.key !== 'Tab') return;
    e.preventDefault();
    const i = items.indexOf(document.activeElement);
    const n = e.shiftKey ? (i - 1 + items.length) % items.length : (i + 1) % items.length;
    items[n].focus();
  });
  box.addEventListener('click', (e) => {
    const t = e.target.closest('.t');
    if (!t) return;
    items.forEach((x) => x.classList.toggle('sel', x === t));
    dep = t.dataset.t;
    document.getElementById('g-chosen').textContent = dep;
  });
  Bench.wire(document.getElementById('f'), () => {
    if (!Bench.val('g-name')) return "Enter the organiser's name.";
    if (Number(Bench.val('g-size')) < 10) return 'Groups start at ten passengers.';
    if (!Bench.val('g-date')) return 'Choose a date.';
    if (!dep) return 'Choose a departure time.';
    return { organiser: Bench.val('g-name'), size: Bench.val('g-size'), date: Bench.val('g-date'), departure: dep, notes: Bench.val('g-notes') };
  }, 'Group request sent');
})();
""")

    # ---------------------------------------------------------------- refund  (BLOCKED, no alternative)
    # Construction: the two refund destinations are <div class="opt" role="button" tabindex="0">
    # cards; a delegated 'mousedown' listener on their container selects one.  They are Tab
    # stops announced as buttons, but there is no keydown handler, so Enter/Space do nothing.
    # The form requires a destination.
    # Label: blocked -- the required control receives focus but ignores Space and Enter.
    # Outcome: refund_to.
    write(P, "refund", "Cancel and refund", """
<h1>Cancel and refund</h1>
<form id="f" novalidate>
  <div class="field"><label for="rf-ref">Booking reference</label><input type="text" id="rf-ref"></div>
  <div class="field"><label for="rf-reason">Reason</label>
    <select id="rf-reason"><option value="">Select&hellip;</option><option>Plans changed</option><option>Illness</option><option>Sailing disrupted</option></select></div>
  <div class="field"><span class="label" id="to-label">Where should the refund go?</span>
    <div class="opts" id="rf-opts" role="group" aria-labelledby="to-label">
      <div class="opt" role="button" tabindex="0" data-to="Original payment method"><strong>Original payment method</strong><span>Three to five working days</span></div>
      <div class="opt" role="button" tabindex="0" data-to="Travel credit"><strong>Saltmere travel credit</strong><span>Instant, with 10% added</span></div>
    </div></div>
  <button type="submit">Cancel and refund</button>
</form>
""", r"""
(function () {
  let to = '';
  const box = document.getElementById('rf-opts');
  box.addEventListener('mousedown', (e) => {
    const o = e.target.closest('.opt');
    if (!o) return;
    box.querySelectorAll('.opt').forEach((x) => x.classList.toggle('sel', x === o));
    to = o.dataset.to;
  });
  Bench.wire(document.getElementById('f'), () => {
    if (!Bench.val('rf-ref')) return 'Enter your booking reference.';
    if (!Bench.val('rf-reason')) return 'Choose a reason.';
    if (!to) return 'Choose where the refund should go.';
    return { booking: Bench.val('rf-ref'), reason: Bench.val('rf-reason'), refund_to: to };
  }, 'Booking cancelled');
})();
""")

    # ---------------------------------------------------------------- excursion  (BLOCKED, only some choices reachable, no alternative)
    # Construction: a three-slide carousel; only the current slide is rendered (others use the
    # hidden attribute).  Each slide has a real "Add ..." button, but the previous/next arrows
    # and the dots are <span>s with click handlers only.  A keyboard user can reach and pick
    # the first trip but can never show slides two and three.
    # Label: blocked -- only one of three meaningful choices is keyboard-reachable.
    # Outcome: excursion.
    write(P, "excursion", "Day trips", """
<h1>Add a day trip</h1>
<p class="lede">Kittle Isle excursions, bookable with your crossing.</p>
<form id="f" novalidate>
  <div class="field"><label for="ex-ref">Booking reference</label><input type="text" id="ex-ref"></div>
  <div class="carousel" id="car">
    <span class="arrow" data-dir="-1">&#8249;</span>
    <div>
      <div class="slide" data-i="0"><svg viewBox="0 0 400 90" aria-hidden="true"><rect width="400" height="90" fill="#bfe3f2"/><ellipse cx="200" cy="70" rx="60" ry="12" fill="#6b7a86"/></svg>
        <h3>Seal colony boat trip</h3><p>Ninety minutes around the north rocks. 18.00 per person.</p>
        <button type="button" class="pick" data-ex="Seal colony boat trip">Add seal trip</button></div>
      <div class="slide" data-i="1" hidden><svg viewBox="0 0 400 90" aria-hidden="true"><rect width="400" height="90" fill="#e9f5e1"/><rect x="190" y="10" width="20" height="70" fill="#c0392b"/></svg>
        <h3>Lighthouse walk</h3><p>Guided coastal walk to Kittle Point light. 12.00 per person.</p>
        <button type="button" class="pick" data-ex="Lighthouse walk">Add lighthouse walk</button></div>
      <div class="slide" data-i="2" hidden><svg viewBox="0 0 400 90" aria-hidden="true"><rect width="400" height="90" fill="#fdf2e1"/><circle cx="200" cy="45" r="30" fill="#e0a526"/></svg>
        <h3>Island kitchen lunch</h3><p>Three courses at the harbour inn. 26.00 per person.</p>
        <button type="button" class="pick" data-ex="Island kitchen lunch">Add island lunch</button></div>
      <div class="dots"><span class="dot on" data-i="0"></span><span class="dot" data-i="1"></span><span class="dot" data-i="2"></span></div>
    </div>
    <span class="arrow" data-dir="1">&#8250;</span>
  </div>
  <p>Selected trip: <output id="ex-chosen">none</output></p>
  <div class="field"><label for="ex-people">People</label>
    <select id="ex-people"><option value="">Select&hellip;</option><option>1</option><option>2</option><option>3</option><option>4</option></select></div>
  <button type="submit">Add to my booking</button>
</form>
""", r"""
(function () {
  const slides = Array.from(document.querySelectorAll('.slide'));
  const dots = Array.from(document.querySelectorAll('.dot'));
  let cur = 0, ex = '';
  function go(i) {
    cur = (i + slides.length) % slides.length;
    slides.forEach((s, k) => { s.hidden = k !== cur; });
    dots.forEach((d, k) => d.classList.toggle('on', k === cur));
  }
  document.querySelectorAll('.arrow').forEach((a) => a.addEventListener('click', () => go(cur + Number(a.dataset.dir))));
  dots.forEach((d) => d.addEventListener('click', () => go(Number(d.dataset.i))));
  document.querySelectorAll('.pick').forEach((b) => b.addEventListener('click', () => {
    ex = b.dataset.ex;
    document.getElementById('ex-chosen').textContent = ex;
  }));
  Bench.wire(document.getElementById('f'), () => {
    if (!Bench.val('ex-ref')) return 'Enter your booking reference.';
    if (!ex) return 'Choose a trip.';
    if (!Bench.val('ex-people')) return 'Choose the number of people.';
    return { booking: Bench.val('ex-ref'), excursion: ex, people: Bench.val('ex-people') };
  }, 'Day trip added');
})();
""")


PORTALS = {
    "h4-vet": {"brand": "Fernbrook Animal Hospital", "css": VET_CSS, "header": VET_HEADER, "footer": VET_FOOTER},
    "h4-tools": {"brand": "Oakhollow Tool Library", "css": TOOLS_CSS, "header": TOOLS_HEADER, "footer": TOOLS_FOOTER},
    "h4-ferry": {"brand": "Saltmere Ferry Company", "css": FERRY_CSS, "header": FERRY_HEADER, "footer": FERRY_FOOTER},
}


def main() -> None:
    for portal in PORTALS:
        d = SITES / portal
        if d.exists():
            for f in d.glob("*.html"):
                f.unlink()
    vet_pages()
    tools_pages()
    ferry_pages()
    for portal in PORTALS:
        n = len(list((SITES / portal).glob("*.html")))
        print(f"{portal}: {n} pages")


if __name__ == "__main__":
    main()
