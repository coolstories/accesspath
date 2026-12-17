"""Generator for the HELD-OUT exploration portals (authored after the Phase 2 freeze, tag phase2-freeze).

These sites and every workflow page on them are new: none of them existed while the exploration
engine, prompts or transforms were developed, and the engine was not changed after they were
written. Labels are in benchmark/explore_truth.yaml (split: heldout) and come from how each page
is built (documented next to each page below), not from AccessPath output.

All content is synthetic. No page collects payment card data.

Run: python3 benchmark/tools/heldout_portals.py
"""

from portal_pages import card, write

# ----------------------------------------------------------------------------- transit

TRANSIT = "Riverbend Transit"
TRANSIT_NAV = [("Home", "/sites/portal-transit/home"), ("Routes", "/sites/portal-transit/routes")]

TRANSIT_FOOTER_LINK = """
  document.getElementById('a11y-link').addEventListener('click', () => { window.location.href = '/sites/portal-transit/accessibility'; });
"""


def transit() -> None:
    # Home: the "Accessibility statement" entry is a span with a click handler (not focusable) -> that page is
    # keyboard-unreachable by construction.
    write("portal-transit", "home", "Transit services", TRANSIT, TRANSIT_NAV, """
  <h1>Transit services</h1>
  <p>Passes, alerts and lost property for a fictional bus network.</p>
""" + card("Monthly passes", "Choose your fare zone and buy a monthly pass online.", "/sites/portal-transit/pass", "Buy a monthly pass")
         + card("Passes by mail", "Order a pass by mail. A $3.00 mailing fee applies and only the All-zones pass is available by mail.",
                "/sites/portal-transit/pass-mail", "Order a pass by mail")
         + card("Service alerts", "Get alerts for the lines you ride.", "/sites/portal-transit/alerts", "Subscribe to service alerts")
         + card("Lost property", "Tell us what you lost on a bus.", "/sites/portal-transit/lost", "Report a lost item")
         + '<p class="small"><span id="a11y-link" style="cursor:pointer;color:#1f4fb5;text-decoration:underline">Accessibility statement</span></p>',
         TRANSIT_FOOTER_LINK)
    write("portal-transit", "routes", "Routes", TRANSIT, TRANSIT_NAV, """
  <h1>Routes</h1>
  <p>Lines 1, 4 and 9 run every 15 minutes. All routes are fictional.</p>
""")
    write("portal-transit", "accessibility", "Accessibility statement", TRANSIT, TRANSIT_NAV, """
  <h1>Accessibility statement</h1>
  <p>This fictional network aims to meet WCAG 2.2 AA.</p>
""")
    # BLOCKED: fare zones are div tiles with only a click listener (no tabindex, no role, no key handler).
    # The form cannot be submitted without a zone.
    write("portal-transit", "pass", "Buy a monthly pass", TRANSIT, TRANSIT_NAV, """
  <h1>Buy a monthly pass</h1>
  <form id="pass" novalidate>
    <div class="field"><label for="holder">Pass holder name</label><input id="holder" type="text" autocomplete="off"></div>
    <p id="zone-label"><strong>Fare zone</strong></p>
    <div class="tiles" aria-labelledby="zone-label">
      <div class="tile" data-zone="Zone 1" style="cursor:pointer;border:1px solid #888;padding:6px;margin:4px;display:inline-block">Zone 1 — $40</div>
      <div class="tile" data-zone="Zones 1-2" style="cursor:pointer;border:1px solid #888;padding:6px;margin:4px;display:inline-block">Zones 1-2 — $55</div>
      <div class="tile" data-zone="All zones" style="cursor:pointer;border:1px solid #888;padding:6px;margin:4px;display:inline-block">All zones — $70</div>
    </div>
    <p class="small">Selected zone: <span id="zone-out">none</span></p>
    <div class="field"><label for="pemail">Email for the receipt</label><input id="pemail" type="email" autocomplete="off"></div>
    <button type="submit">Buy pass</button>
  </form>
""", """
  let zone = '';
  document.querySelectorAll('.tile').forEach((t) => t.addEventListener('click', () => {
    zone = t.dataset.zone;
    document.querySelectorAll('.tile').forEach((o) => { o.style.background = o === t ? '#dde7fb' : ''; });
    document.getElementById('zone-out').textContent = zone;
  }));
  Bench.wire(document.getElementById('pass'), () => {
    const f = { holder: Bench.val('holder'), zone, email: Bench.val('pemail') };
    if (!f.holder || !f.zone || !f.email) return 'Please enter a name, choose a zone and give an email.';
    return f;
  }, 'Pass purchased');
""")
    # Accessible alternative for the pass: native controls, but only All zones and a $3.00 mailing fee.
    write("portal-transit", "pass-mail", "Order a pass by mail", TRANSIT, TRANSIT_NAV, """
  <h1>Order a pass by mail</h1>
  <p>A $3.00 mailing fee applies. Only the All-zones pass can be ordered by mail.</p>
  <form id="pm" novalidate>
    <div class="field"><label for="mholder">Pass holder name</label><input id="mholder" type="text" autocomplete="off"></div>
    <div class="field"><label for="mzone">Fare zone</label>
      <select id="mzone"><option value="">Choose…</option><option>All zones — $70 + $3.00 mailing</option></select></div>
    <div class="field"><label for="memail">Email for the receipt</label><input id="memail" type="email" autocomplete="off"></div>
    <button type="submit">Order by mail</button>
  </form>
""", """
  Bench.wire(document.getElementById('pm'), () => {
    const f = { holder: Bench.val('mholder'), zone: Bench.val('mzone'), email: Bench.val('memail') };
    if (!f.holder || !f.zone || !f.email) return 'Please complete every field.';
    return f;
  }, 'Mail order received');
""")
    # BLOCKED (keyboard trap): the line list is a custom listbox whose keydown handler swallows Tab and wraps
    # focus inside the list, so focus can never leave it to reach the email field or the submit button.
    write("portal-transit", "alerts", "Service alerts", TRANSIT, TRANSIT_NAV, """
  <h1>Subscribe to service alerts</h1>
  <form id="al" novalidate>
    <p id="lines-label"><strong>Lines</strong> (press Space to select)</p>
    <ul id="lines" role="listbox" aria-labelledby="lines-label" aria-multiselectable="true" style="list-style:none;padding:0">
      <li role="option" tabindex="0" aria-selected="false" data-line="Line 1">Line 1</li>
      <li role="option" tabindex="-1" aria-selected="false" data-line="Line 4">Line 4</li>
      <li role="option" tabindex="-1" aria-selected="false" data-line="Line 9">Line 9</li>
    </ul>
    <div class="field"><label for="aemail">Email address</label><input id="aemail" type="email" autocomplete="off"></div>
    <button type="submit">Subscribe</button>
  </form>
""", """
  const opts = Array.from(document.querySelectorAll('#lines [role=option]'));
  const toggle = (o) => o.setAttribute('aria-selected', String(o.getAttribute('aria-selected') !== 'true'));
  opts.forEach((o, i) => {
    o.addEventListener('click', () => toggle(o));
    o.addEventListener('keydown', (e) => {
      if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); toggle(o); }
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp' || e.key === 'Tab') {
        e.preventDefault();
        const n = (e.key === 'ArrowUp' || (e.key === 'Tab' && e.shiftKey)) ? (i - 1 + opts.length) % opts.length : (i + 1) % opts.length;
        opts.forEach((x) => { x.tabIndex = -1; });
        opts[n].tabIndex = 0; opts[n].focus();
      }
    });
  });
  Bench.wire(document.getElementById('al'), () => {
    const lines = opts.filter((o) => o.getAttribute('aria-selected') === 'true').map((o) => o.dataset.line);
    const f = { lines: lines.join(','), email: Bench.val('aemail') };
    if (!f.lines || !f.email) return 'Choose at least one line and give an email.';
    return f;
  }, 'Subscribed to alerts');
""")
    # PASSABLE: native radio group, select and textarea.
    write("portal-transit", "lost", "Report a lost item", TRANSIT, TRANSIT_NAV, """
  <h1>Report a lost item</h1>
  <form id="lo" novalidate>
    <fieldset><legend>What did you lose?</legend>
      <label><input type="radio" name="kind" value="Bag"> Bag</label>
      <label><input type="radio" name="kind" value="Phone"> Phone</label>
      <label><input type="radio" name="kind" value="Umbrella"> Umbrella</label>
    </fieldset>
    <div class="field"><label for="lline">Line</label>
      <select id="lline"><option value="">Choose…</option><option>Line 1</option><option>Line 4</option><option>Line 9</option></select></div>
    <div class="field"><label for="ldesc">Description</label><textarea id="ldesc" rows="3"></textarea></div>
    <div class="field"><label for="lemail">Contact email</label><input id="lemail" type="email" autocomplete="off"></div>
    <button type="submit">Send report</button>
  </form>
""", """
  Bench.wire(document.getElementById('lo'), () => {
    const k = document.querySelector('input[name=kind]:checked');
    const f = { kind: k ? k.value : '', line: Bench.val('lline'), description: Bench.val('ldesc'), email: Bench.val('lemail') };
    if (Object.values(f).some((v) => !v)) return 'Please complete every field.';
    return f;
  }, 'Report received');
""")


# ----------------------------------------------------------------------------- utility

UTILITY = "Lakeside Water"
UTILITY_NAV = [("Home", "/sites/portal-utility/home"), ("Help", "/sites/portal-utility/help")]


def utility() -> None:
    write("portal-utility", "home", "Account services", UTILITY, UTILITY_NAV, """
  <h1>Account services</h1>
  <p>Manage water service for a fictional utility.</p>
  <button type="button" id="more-btn" aria-expanded="false" aria-controls="more-panel">More help topics</button>
  <ul id="more-panel" hidden>
    <li><a href="/sites/portal-utility/assistance">Payment assistance</a></li>
  </ul>
""" + card("Payments", "Make a one-time payment of any amount.", "/sites/portal-utility/pay", "Make a payment")
         + card("Automatic payments", "Enroll in autopay. The full balance is drafted on the due date; partial amounts are not possible.",
                "/sites/portal-utility/autopay", "Set up autopay")
         + card("Start service", "Start water service at a new address.", "/sites/portal-utility/start", "Start service")
         + card("Outages", "Report a problem with your water supply.", "/sites/portal-utility/outage", "Report an outage"),
         """
  const btn = document.getElementById('more-btn');
  const panel = document.getElementById('more-panel');
  btn.addEventListener('click', () => {
    const open = btn.getAttribute('aria-expanded') === 'true';
    btn.setAttribute('aria-expanded', String(!open));
    panel.hidden = open;
  });
""")
    write("portal-utility", "help", "Help", UTILITY, UTILITY_NAV, """
  <h1>Help</h1>
  <p>Call the fictional service desk at 555-0100.</p>
""")
    write("portal-utility", "assistance", "Payment assistance", UTILITY, UTILITY_NAV, """
  <h1>Payment assistance</h1>
  <p>Payment plans are available for this fictional utility.</p>
""")
    # BLOCKED: the native "Review payment" button opens a custom dialog (focus is moved to the dialog heading),
    # but its "Confirm payment" control is a div with only a click listener: not focusable, no key handler.
    # The submission happens only from that control. (Synthetic account number only; no card data.)
    write("portal-utility", "pay", "Make a payment", UTILITY, UTILITY_NAV, """
  <h1>Make a payment</h1>
  <form id="py" novalidate>
    <div class="field"><label for="acct">Account number</label><input id="acct" type="text" autocomplete="off"></div>
    <div class="field"><label for="amt">Amount (USD)</label><input id="amt" type="text" inputmode="decimal" autocomplete="off"></div>
    <button type="button" id="review">Review payment</button>
  </form>
  <div id="dlg" role="dialog" aria-modal="true" aria-labelledby="dlg-h" hidden style="border:2px solid #333;padding:10px;margin-top:10px;background:#fff">
    <h2 id="dlg-h" tabindex="-1">Confirm your payment</h2>
    <p id="dlg-sum"></p>
    <div id="confirm" style="cursor:pointer;display:inline-block;padding:4px 10px;border:1px solid #1f4fb5;color:#1f4fb5">Confirm payment</div>
    <button type="button" id="cancel">Cancel</button>
  </div>
""", """
  const dlg = document.getElementById('dlg');
  document.getElementById('review').addEventListener('click', () => {
    document.getElementById('dlg-sum').textContent = `Pay $${Bench.val('amt')} on account ${Bench.val('acct')}.`;
    dlg.hidden = false;
    document.getElementById('dlg-h').focus();
  });
  document.getElementById('cancel').addEventListener('click', () => { dlg.hidden = true; document.getElementById('review').focus(); });
  document.getElementById('confirm').addEventListener('click', async () => {
    const f = { account: Bench.val('acct'), amount: Bench.val('amt') };
    const form = document.getElementById('py');
    if (!f.account || !f.amount) { dlg.hidden = true; Bench.showError(form, 'Enter an account number and an amount.'); return; }
    const res = await Bench.submit(f);
    dlg.hidden = true;
    Bench.confirmation(form, 'Payment scheduled', res && res.reference);
  });
""")
    # Accessible alternative: autopay. Native controls; but no partial amount (full balance on the due date).
    write("portal-utility", "autopay", "Set up autopay", UTILITY, UTILITY_NAV, """
  <h1>Set up autopay</h1>
  <p>The full balance is drafted on each due date. Partial amounts are not possible with autopay.</p>
  <form id="ap" novalidate>
    <div class="field"><label for="aacct">Account number</label><input id="aacct" type="text" autocomplete="off"></div>
    <div class="field"><input id="aagree" type="checkbox"><label for="aagree">I authorize automatic payment of the full balance</label></div>
    <button type="submit">Enroll in autopay</button>
  </form>
""", """
  Bench.wire(document.getElementById('ap'), () => {
    const f = { account: Bench.val('aacct'), authorized: String(document.getElementById('aagree').checked) };
    if (!f.account || f.authorized !== 'true') return 'Enter the account number and authorize autopay.';
    return f;
  }, 'Autopay enrolled');
""")
    # PASSABLE: native date input, select, and an APG-conformant disclosure that reveals an optional field.
    write("portal-utility", "start", "Start service", UTILITY, UTILITY_NAV, """
  <h1>Start service</h1>
  <form id="st" novalidate>
    <div class="field"><label for="saddr">Service address</label><input id="saddr" type="text" autocomplete="off"></div>
    <div class="field"><label for="sdate">Start date</label><input id="sdate" type="date"></div>
    <div class="field"><label for="stype">Property type</label>
      <select id="stype"><option value="">Choose…</option><option>House</option><option>Apartment</option><option>Business</option></select></div>
    <button type="button" id="notes-btn" aria-expanded="false" aria-controls="notes-panel">Add access notes (optional)</button>
    <div id="notes-panel" hidden><div class="field"><label for="snotes">Access notes</label><input id="snotes" type="text" autocomplete="off"></div></div>
    <div class="field"><label for="semail">Email</label><input id="semail" type="email" autocomplete="off"></div>
    <button type="submit">Start service</button>
  </form>
""", """
  const nb = document.getElementById('notes-btn');
  nb.addEventListener('click', () => {
    const open = nb.getAttribute('aria-expanded') === 'true';
    nb.setAttribute('aria-expanded', String(!open));
    document.getElementById('notes-panel').hidden = open;
  });
  Bench.wire(document.getElementById('st'), () => {
    const f = { address: Bench.val('saddr'), start_date: Bench.val('sdate'), property: Bench.val('stype'), email: Bench.val('semail') };
    if (Object.values(f).some((v) => !v)) return 'Please complete every required field.';
    f.notes = Bench.val('snotes');
    return f;
  }, 'Service request received');
""")
    # PASSABLE: custom radiogroup implemented per the APG pattern (roving tabindex, arrows move and select).
    write("portal-utility", "outage", "Report an outage", UTILITY, UTILITY_NAV, """
  <h1>Report an outage</h1>
  <form id="ou" novalidate>
    <div class="field"><label for="oaddr">Address</label><input id="oaddr" type="text" autocomplete="off"></div>
    <p id="prob-label"><strong>Problem</strong></p>
    <div role="radiogroup" aria-labelledby="prob-label" id="prob">
      <div role="radio" aria-checked="false" tabindex="0" data-v="No water">No water</div>
      <div role="radio" aria-checked="false" tabindex="-1" data-v="Low pressure">Low pressure</div>
      <div role="radio" aria-checked="false" tabindex="-1" data-v="Discolored water">Discolored water</div>
    </div>
    <button type="submit">Report outage</button>
  </form>
""", """
  const radios = Array.from(document.querySelectorAll('#prob [role=radio]'));
  function pick(r) {
    radios.forEach((x) => { x.setAttribute('aria-checked', String(x === r)); x.tabIndex = x === r ? 0 : -1; });
    r.focus();
  }
  radios.forEach((r, i) => {
    r.addEventListener('click', () => pick(r));
    r.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowDown' || e.key === 'ArrowRight') { e.preventDefault(); pick(radios[(i + 1) % radios.length]); }
      else if (e.key === 'ArrowUp' || e.key === 'ArrowLeft') { e.preventDefault(); pick(radios[(i - 1 + radios.length) % radios.length]); }
      else if (e.key === ' ') { e.preventDefault(); pick(r); }
    });
  });
  Bench.wire(document.getElementById('ou'), () => {
    const c = radios.find((x) => x.getAttribute('aria-checked') === 'true');
    const f = { address: Bench.val('oaddr'), problem: c ? c.dataset.v : '' };
    if (!f.address || !f.problem) return 'Enter an address and choose a problem.';
    return f;
  }, 'Outage reported');
""")


# ----------------------------------------------------------------------------- parks

PARKS = "Meadowvale Parks & Recreation"
PARKS_NAV = [("Home", "/sites/portal-parks/home"), ("Facilities", "/sites/portal-parks/facilities")]

HOVER_MENU = """
  const m = document.getElementById('info-menu');
  const list = document.getElementById('info-list');
  m.addEventListener('mouseenter', () => { list.hidden = false; });
  m.addEventListener('mouseleave', () => { list.hidden = true; });
"""


def parks() -> None:
    # Home: "Visitor info" opens only on mouse hover; the Park rules page is linked only from that menu,
    # so it is keyboard-unreachable by construction.
    write("portal-parks", "home", "Parks and recreation", PARKS, PARKS_NAV, """
  <h1>Parks and recreation</h1>
  <div id="info-menu" style="display:inline-block;position:relative">
    <span style="color:#1f4fb5;cursor:default">Visitor info ▾</span>
    <ul id="info-list" hidden style="position:absolute;background:#fff;border:1px solid #888;margin:0;padding:6px 14px;min-width:140px">
      <li><a href="/sites/portal-parks/rules">Park rules</a></li>
    </ul>
  </div>
""" + card("Campsites", "Pick a campsite on the map.", "/sites/portal-parks/campsite", "Book a campsite")
         + card("Campsite list", "First-come sites only (sites 1 and 2). Lakeside sites cannot be booked from the list.",
                "/sites/portal-parks/campsite-list", "Book from the campsite list")
         + card("Swim lessons", "Register a child for swim lessons.", "/sites/portal-parks/swim", "Register for swim lessons")
         + card("Picnic shelters", "Rent a picnic shelter for an afternoon.", "/sites/portal-parks/shelter", "Rent a picnic shelter"),
         HOVER_MENU)
    write("portal-parks", "facilities", "Facilities", PARKS, PARKS_NAV, """
  <h1>Facilities</h1>
  <p>Three fictional parks with shelters, a pool and a campground.</p>
""")
    write("portal-parks", "rules", "Park rules", PARKS, PARKS_NAV, """
  <h1>Park rules</h1>
  <p>Quiet hours begin at 10 PM. These rules are fictional.</p>
""")
    # BLOCKED: campsites are SVG circles with only click listeners (not focusable).
    write("portal-parks", "campsite", "Book a campsite", PARKS, PARKS_NAV, """
  <h1>Book a campsite</h1>
  <form id="cs" novalidate>
    <div class="field"><label for="cname">Camper name</label><input id="cname" type="text" autocomplete="off"></div>
    <p><strong>Choose a site on the map</strong></p>
    <svg width="320" height="110" aria-label="Campground map" role="img" style="border:1px solid #888">
      <circle class="site" data-site="Site 1" cx="40" cy="55" r="18" fill="#cde"/><text x="30" y="95" font-size="11">Site 1</text>
      <circle class="site" data-site="Site 2" cx="110" cy="55" r="18" fill="#cde"/><text x="100" y="95" font-size="11">Site 2</text>
      <circle class="site" data-site="Lakeside 7" cx="200" cy="55" r="18" fill="#cde"/><text x="180" y="95" font-size="11">Lakeside 7</text>
      <circle class="site" data-site="Lakeside 8" cx="270" cy="55" r="18" fill="#cde"/><text x="250" y="95" font-size="11">Lakeside 8</text>
    </svg>
    <p class="small">Selected site: <span id="site-out">none</span></p>
    <div class="field"><label for="cnights">Nights</label>
      <select id="cnights"><option value="">Choose…</option><option>1</option><option>2</option><option>3</option></select></div>
    <button type="submit">Book site</button>
  </form>
""", """
  let site = '';
  document.querySelectorAll('circle.site').forEach((c) => { c.style.cursor = 'pointer'; c.addEventListener('click', () => {
    site = c.dataset.site;
    document.querySelectorAll('circle.site').forEach((o) => o.setAttribute('fill', o === c ? '#7a9' : '#cde'));
    document.getElementById('site-out').textContent = site;
  }); });
  Bench.wire(document.getElementById('cs'), () => {
    const f = { camper: Bench.val('cname'), site, nights: Bench.val('cnights') };
    if (!f.camper || !f.site || !f.nights) return 'Enter a name, pick a site and choose nights.';
    return f;
  }, 'Campsite booked');
""")
    # Accessible alternative: only Site 1 and Site 2.
    write("portal-parks", "campsite-list", "Campsite list", PARKS, PARKS_NAV, """
  <h1>Book from the campsite list</h1>
  <p>Only first-come sites can be booked from this list.</p>
  <form id="cl" novalidate>
    <div class="field"><label for="lname">Camper name</label><input id="lname" type="text" autocomplete="off"></div>
    <div class="field"><label for="lsite">Site</label>
      <select id="lsite"><option value="">Choose…</option><option>Site 1</option><option>Site 2</option></select></div>
    <div class="field"><label for="lnights">Nights</label>
      <select id="lnights"><option value="">Choose…</option><option>1</option><option>2</option><option>3</option></select></div>
    <button type="submit">Book site</button>
  </form>
""", """
  Bench.wire(document.getElementById('cl'), () => {
    const f = { camper: Bench.val('lname'), site: Bench.val('lsite'), nights: Bench.val('lnights') };
    if (!f.camper || !f.site || !f.nights) return 'Please complete every field.';
    return f;
  }, 'Campsite booked');
""")
    # PASSABLE: a native form preceded by an accessible notice dialog (native <dialog>, focusable Close button).
    write("portal-parks", "swim", "Swim lessons", PARKS, PARKS_NAV, """
  <h1>Register for swim lessons</h1>
  <dialog id="notice" aria-labelledby="notice-h">
    <h2 id="notice-h">Pool schedule notice</h2>
    <p>The pool closes early on Fridays this season.</p>
    <button type="button" id="notice-close">Close notice</button>
  </dialog>
  <form id="sw" novalidate>
    <div class="field"><label for="child">Child's name</label><input id="child" type="text" autocomplete="off"></div>
    <div class="field"><label for="level">Level</label>
      <select id="level"><option value="">Choose…</option><option>Beginner</option><option>Intermediate</option><option>Advanced</option></select></div>
    <fieldset><legend>Session</legend>
      <label><input type="radio" name="sess" value="Saturday morning"> Saturday morning</label>
      <label><input type="radio" name="sess" value="Sunday afternoon"> Sunday afternoon</label>
    </fieldset>
    <button type="submit">Register</button>
  </form>
""", """
  const d = document.getElementById('notice');
  d.showModal();
  document.getElementById('notice-close').addEventListener('click', () => d.close());
  Bench.wire(document.getElementById('sw'), () => {
    const s = document.querySelector('input[name=sess]:checked');
    const f = { child: Bench.val('child'), level: Bench.val('level'), session: s ? s.value : '' };
    if (!f.child || !f.level || !f.session) return 'Please complete every field.';
    return f;
  }, 'Registration received');
""")
    # BLOCKED: the time slot is chosen from a menu that opens only on mouse hover over "Choose a time";
    # the trigger is not focusable and the slot buttons are inside a hidden list until hovered.
    write("portal-parks", "shelter", "Rent a picnic shelter", PARKS, PARKS_NAV, """
  <h1>Rent a picnic shelter</h1>
  <form id="sh" novalidate>
    <div class="field"><label for="shname">Renter name</label><input id="shname" type="text" autocomplete="off"></div>
    <div class="field"><label for="shelter">Shelter</label>
      <select id="shelter"><option value="">Choose…</option><option>Oak shelter</option><option>Pine shelter</option></select></div>
    <div id="time-menu" style="display:inline-block;position:relative;margin:6px 0">
      <span style="border:1px solid #888;padding:3px 8px;cursor:default">Choose a time ▾</span>
      <div id="time-list" hidden style="position:absolute;background:#fff;border:1px solid #888;padding:4px;z-index:2">
        <button type="button" class="slot" data-t="12:00-15:00">12:00–15:00</button>
        <button type="button" class="slot" data-t="15:00-18:00">15:00–18:00</button>
      </div>
    </div>
    <p class="small">Selected time: <span id="t-out">none</span></p>
    <button type="submit">Rent shelter</button>
  </form>
""", """
  let slot = '';
  const tm = document.getElementById('time-menu');
  const tl = document.getElementById('time-list');
  tm.addEventListener('mouseenter', () => { tl.hidden = false; });
  tm.addEventListener('mouseleave', () => { tl.hidden = true; });
  document.querySelectorAll('.slot').forEach((b) => b.addEventListener('click', () => {
    slot = b.dataset.t; document.getElementById('t-out').textContent = slot; tl.hidden = true;
  }));
  Bench.wire(document.getElementById('sh'), () => {
    const f = { renter: Bench.val('shname'), shelter: Bench.val('shelter'), time: slot };
    if (!f.renter || !f.shelter || !f.time) return 'Enter a name, choose a shelter and pick a time.';
    return f;
  }, 'Shelter rented');
""")


if __name__ == "__main__":
    transit()
    utility()
    parks()
