"""Generator for heldout6, author d: three fictional portals.

    h6-escape    Lockwell Escape Rooms      (escape-room venue; multi-level navigation, 3 levels)
    h6-farmshop  Hollin Farm Shop           (farm shop with deliveries; dynamic application)
    h6-icerink   Frostgate Ice Rink         (ice rink)

Run:  python benchmark/tools/heldout6_d_portals.py
Writes benchmark/sites/<portal-id>/<page>.html.

Every page's construction and the reason for its label are documented in the comments next to
it. Nothing in the served HTML reveals the label: no label-like class names, no HTML comments,
no comments in the served JavaScript.

Label summary (see benchmark/heldout6_d_truth.yaml):
  blocked (13):  escape/book-vault, escape/book-lighthouse, escape/corporate-enquiry, escape/reschedule,
                 farmshop/delivery-slot, farmshop/turkey, farmshop/hamper, farmshop/feedback,
                 farmshop/pick-your-own, icerink/skate-hire, icerink/lessons, icerink/party,
                 icerink/match-tickets
  passable (14): escape/book, escape/book-lab*, escape/vouchers*, escape/waiver, escape/photos,
                 farmshop/delivery-check, farmshop/veg-box*, farmshop/christmas, farmshop/shop*,
                 farmshop/standing-order*, icerink/sessions*, icerink/skate-public*, icerink/hockey,
                 icerink/season-pass*            (* = correctly built custom widget, a negative control)
  keyboard-unreachable (non-workflow) pages: escape/hall-of-fame, farmshop/recipes, icerink/cafe
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "sites"

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>@@TITLE@@ | @@SITE@@</title>
<link rel="stylesheet" href="/sites/_shared/bench.css">
<style>@@CSS@@
@@PAGECSS@@</style>
</head>
<body>
@@HEADER@@
<main id="main">
@@BODY@@
</main>
@@FOOTER@@
<script src="/sites/_shared/bench.js"></script>
@@EXTRA_SCRIPTS@@<script>
@@SITEJS@@
@@JS@@
</script>
</body>
</html>
"""


def render(theme: dict, title: str, body: str, js: str = "", css: str = "", extra_scripts: str = "") -> str:
    out = PAGE
    for k, v in {
        "@@TITLE@@": title, "@@SITE@@": theme["name"], "@@CSS@@": theme["css"], "@@PAGECSS@@": css,
        "@@HEADER@@": theme["header"], "@@FOOTER@@": theme["footer"], "@@BODY@@": body,
        "@@EXTRA_SCRIPTS@@": extra_scripts, "@@SITEJS@@": theme.get("js", ""), "@@JS@@": js,
    }.items():
        out = out.replace(k, v)
    return out


def write(portal: str, slug: str, html: str) -> None:
    d = ROOT / portal
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{slug}.html").write_text(html, encoding="utf-8")


def opts(values, placeholder=None) -> str:
    out = f'<option value="">{placeholder}</option>' if placeholder else ""
    for v in values:
        if isinstance(v, tuple):
            out += f'<option value="{v[0]}">{v[1]}</option>'
        else:
            out += f"<option>{v}</option>"
    return out


# ====================================================================================================
# h6-escape: Lockwell Escape Rooms
# ====================================================================================================
# Navigation (levels: 3):
#   home -> rooms -> room-vault      -> book-vault        (also: rooms -> "Quick book" -> book-vault: two routes)
#   home -> rooms -> room-lab        -> book-lab          (depth 3)
#   home -> rooms -> room-lighthouse -> book-lighthouse   (depth 3)
#   home -> corporate -> corporate-enquiry                (depth 2)
#   header: rooms, book, vouchers, corporate; footer: photos, waiver, reschedule, help
#   header "More" menu opens only on mouseenter (links are inside a [hidden] list until hover):
#     Hall of fame (only route -> keyboard-unreachable), Team photos and Help (both also in the footer,
#     so those two are NOT keyboard-unreachable).

E = "/sites/h6-escape/"
ESC = {
    "name": "Lockwell Escape Rooms",
    "css": """
body { background: #16131d; color: #1d1a22; }
.lw-top { background: #0e0c13; color: #f2e7c9; display: flex; align-items: center; gap: 28px; padding: 14px 28px; border-bottom: 3px solid #c9a24a; }
.lw-brand { color: #f2e7c9; font: 700 20px Georgia, serif; text-decoration: none; letter-spacing: .5px; }
.lw-brand span { color: #c9a24a; font-weight: 400; }
.lw-top nav { display: flex; gap: 18px; align-items: center; }
.lw-top nav a { color: #e9dfc4; text-decoration: none; }
.lw-top nav a:hover { color: #fff; text-decoration: underline; }
.lw-more { position: relative; color: #e9dfc4; cursor: default; padding: 4px 0; }
.lw-more-menu { position: absolute; top: 100%; left: -10px; list-style: none; margin: 0; padding: 6px 0; background: #0e0c13; border: 1px solid #c9a24a; min-width: 170px; z-index: 40; }
.lw-more-menu a { display: block; padding: 6px 14px; }
main { border: 0; border-top: 6px solid #c9a24a; max-width: 820px; }
h1 { font-family: Georgia, serif; font-size: 26px; }
button, .btn { background: #6b1f2a; border-color: #6b1f2a; }
button.secondary { color: #6b1f2a; background: #fff; }
.lw-foot { max-width: 820px; margin: 0 auto 30px; color: #b9b0c6; font-size: 13px; padding: 10px 0; }
.lw-foot a { color: #e9dfc4; margin-right: 16px; }
.room-cards { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }
.room-card { border: 1px solid #d6cfe0; padding: 12px; background: #faf8fc; }
.room-card h2 { font-size: 17px; margin: 0 0 6px; font-family: Georgia, serif; }
""",
    "header": f"""<header class="lw-top">
  <a class="lw-brand" href="{E}home">Lockwell <span>Escape Rooms</span></a>
  <nav aria-label="Main">
    <a href="{E}rooms">Our rooms</a>
    <a href="{E}book">Book a game</a>
    <a href="{E}vouchers">Gift vouchers</a>
    <a href="{E}corporate">Team building</a>
    <div class="lw-more" id="lw-more"><span>More &#9662;</span>
      <ul class="lw-more-menu" id="lw-more-menu" hidden>
        <li><a href="{E}hall-of-fame">Hall of fame</a></li>
        <li><a href="{E}photos">Team photos</a></li>
        <li><a href="{E}help">Help &amp; FAQs</a></li>
      </ul>
    </div>
  </nav>
</header>""",
    "footer": f"""<footer class="lw-foot">
  <a href="{E}photos">Find your team photo</a>
  <a href="{E}waiver">Sign the player waiver</a>
  <a href="{E}reschedule">Move a booking</a>
  <a href="{E}help">Help</a>
  <p>Lockwell Escape Rooms is a fictional venue on a synthetic test site.</p>
</footer>""",
    "js": """(function () {
  var more = document.getElementById('lw-more'), menu = document.getElementById('lw-more-menu');
  more.addEventListener('mouseenter', function () { menu.hidden = false; });
  more.addEventListener('mouseleave', function () { menu.hidden = true; });
})();""",
}

DAYS = [("Thu 17 Dec", "Thursday 17 December"), ("Fri 18 Dec", "Friday 18 December"),
        ("Sat 19 Dec", "Saturday 19 December"), ("Sun 20 Dec", "Sunday 20 December")]
VAULT_TIMES = ["10:00", "12:30", "15:00", "17:30", "20:00"]


def escape_pages() -> None:
    T = ESC
    # ---- non-workflow pages -----------------------------------------------------------------------
    write("h6-escape", "home", render(T, "Home", f"""
<h1>Sixty minutes. One way out.</h1>
<p class="lede">Three handcrafted rooms for two to eight players, open every day until late.</p>
<p><a class="btn" href="{E}rooms">Browse the rooms</a> <a class="btn secondary" href="{E}book">Book a game</a></p>
<h2>Gifts and groups</h2>
<ul>
  <li><a href="{E}vouchers">Give the gift of getting locked in</a></li>
  <li><a href="{E}corporate">Team building for 6 to 40 people</a></li>
</ul>"""))

    write("h6-escape", "rooms", render(T, "Our rooms", f"""
<h1>Our rooms</h1>
<p class="lede">Each room has its own story, puzzles and difficulty.</p>
<div class="room-cards">
  <div class="room-card"><h2>The Vault</h2><p>Crack a bank vault before the night guard returns. 60 minutes, 2 to 6 players.</p><a href="{E}room-vault">Explore The Vault</a></div>
  <div class="room-card"><h2>The Lab</h2><p>A professor has vanished mid-experiment. 75 minutes, 2 to 6 players.</p><a href="{E}room-lab">Explore The Lab</a></div>
  <div class="room-card"><h2>The Lighthouse</h2><p>Relight the lamp before the storm hits. 90 minutes, 3 to 8 players.</p><a href="{E}room-lighthouse">Explore The Lighthouse</a></div>
</div>
<h2>Tonight</h2>
<p>Places still free in The Vault this week. <a href="{E}book-vault">Quick book The Vault</a></p>"""))

    write("h6-escape", "room-vault", render(T, "The Vault", f"""
<h1>The Vault</h1>
<p class="lede">Difficulty 3 of 5. Best for groups of 3 to 5. Not suitable for under-10s.</p>
<p>The night guard does his rounds every hour. You have sixty minutes to find the combination, open the
deposit boxes and get the bearer bonds out before he is back.</p>
<p><a class="btn" href="{E}book-vault">See start times for The Vault</a></p>"""))

    write("h6-escape", "room-lab", render(T, "The Lab", f"""
<h1>The Lab</h1>
<p class="lede">Difficulty 4 of 5. Best for groups of 4 to 6.</p>
<p>Professor Marrow's notes stop mid-sentence. Rebuild her experiment and work out where she went.</p>
<p><a class="btn" href="{E}book-lab">Book The Lab</a></p>"""))

    write("h6-escape", "room-lighthouse", render(T, "The Lighthouse", f"""
<h1>The Lighthouse</h1>
<p class="lede">Our longest game. Three ways to play: standard, hard (no hints) or junior (ages 8 to 12).</p>
<p><a class="btn" href="{E}book-lighthouse">Book The Lighthouse</a></p>"""))

    write("h6-escape", "corporate", render(T, "Team building", f"""
<h1>Team building</h1>
<p class="lede">Private hire of all three rooms, a debrief host and refreshments.</p>
<p>Packages run from a two-hour sprint to a full day. Tell us about your team and we will send a quote.</p>
<p><a class="btn" href="{E}corporate-enquiry">Request a team quote</a></p>"""))

    write("h6-escape", "help", render(T, "Help", f"""
<h1>Help &amp; FAQs</h1>
<h2>Do all players need a waiver?</h2><p>Yes. <a href="{E}waiver">Sign the waiver online</a> before you arrive.</p>
<h2>Can I change my time?</h2><p>Up to 24 hours before your game: <a href="{E}reschedule">move your booking</a>.</p>
<h2>Where are our photos?</h2><p><a href="{E}photos">Look up your team photo</a> with your booking code.</p>"""))

    # hall-of-fame: KEYBOARD-UNREACHABLE. Its only link is inside the header "More" menu, a <ul hidden>
    # that is shown only on mouseenter of the "More" span (no focus, keydown or click handler). Hidden
    # links are not Tab stops, so no keyboard route exists from the start page.
    write("h6-escape", "hall-of-fame", render(T, "Hall of fame", """
<h1>Hall of fame</h1>
<p class="lede">The fastest escapes this season.</p>
<ol><li>The Vault: Team Paperclip, 31:12</li><li>The Lab: Night Owls, 44:50</li><li>The Lighthouse: Keepers, 61:03</li></ol>"""))

    # ---- book: PASSABLE (plain native controls). The general booking form; every field is a native
    # <select> or <input>, so Tab, typing and Enter complete it. It offers every room, day, start time
    # and player count of the room-specific pages, which makes it the alternative for book-vault
    # (keeps every choice) and book-lighthouse (cannot express the play mode).
    write("h6-escape", "book", render(T, "Book a game", f"""
<h1>Book a game</h1>
<p class="lede">Choose a room, a day and a start time. You pay on arrival.</p>
<form id="f" novalidate>
  <div class="field"><label for="bk-name">Lead booker</label><input type="text" id="bk-name" autocomplete="name"></div>
  <div class="field"><label for="bk-room">Room</label><select id="bk-room">{opts([("Vault", "Vault (60 min)"), ("Lab", "Lab (75 min)"), ("Lighthouse", "Lighthouse (90 min)")], "Choose a room")}</select></div>
  <div class="field"><label for="bk-day">Day</label><select id="bk-day">{opts(DAYS, "Choose a day")}</select></div>
  <div class="field"><label for="bk-time">Start time</label><select id="bk-time">{opts(VAULT_TIMES, "Choose a time")}</select></div>
  <div class="field"><label for="bk-players">Players</label><select id="bk-players">{opts([(str(n), f"{n} players") for n in range(2, 9)], "How many?")}</select></div>
  <div class="field"><label for="bk-email">Email for the confirmation</label><input type="email" id="bk-email"></div>
  <button type="submit">Reserve game</button>
</form>""", js="""
Bench.wire(document.getElementById('f'), function () {
  var f = {name: Bench.val('bk-name'), room: Bench.val('bk-room'), day: Bench.val('bk-day'), time: Bench.val('bk-time'), players: Bench.val('bk-players'), email: Bench.val('bk-email')};
  if (!f.name) return 'Please enter the lead booker.';
  if (!f.room) return 'Please choose a room.';
  if (!f.day || !f.time) return 'Please choose a day and a start time.';
  if (!f.players) return 'Please say how many are playing.';
  if (!/.+@.+/.test(f.email)) return 'Please enter an email address.';
  return f;
}, 'Your game is reserved');"""))

    # ---- book-vault: BLOCKED. Start times are <div class="cell"> tiles on a board; selection is a
    # delegated `pointerdown` listener on the board container. The tiles have no tabindex, no role and
    # no key handler, so they are never Tab stops; the time lives in a hidden input and the form
    # refuses to submit without it. A mouse user clicks a tile.
    # Alternative: /book offers The Vault with the same days, times and player counts -> preserves_outcome true.
    cells = "".join(
        f'<div class="cell" data-time="{t}"><b>{t}</b><small>{n} places left</small></div>'
        for t, n in zip(VAULT_TIMES, [6, 4, 6, 2, 5]))
    write("h6-escape", "book-vault", render(T, "The Vault: start times", f"""
<h1>The Vault</h1>
<p class="lede">Pick a start time on the board, then tell us who is coming.</p>
<form id="f" novalidate>
  <div class="field"><label for="bv-day">Day</label><select id="bv-day">{opts(DAYS)}</select></div>
  <div class="field"><span class="label">Start time</span>
    <div class="board" id="bv-board">{cells}</div>
    <input type="hidden" id="bv-time">
  </div>
  <div class="field"><label for="bv-players">Players</label><select id="bv-players">{opts([(str(n), f"{n} players") for n in range(2, 7)])}</select></div>
  <div class="field"><label for="bv-name">Your name</label><input type="text" id="bv-name"></div>
  <div class="field"><label for="bv-email">Email</label><input type="email" id="bv-email"></div>
  <button type="submit">Hold my places</button>
</form>""", css="""
.board { display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px; }
.board .cell { border: 1px solid #8f86a0; padding: 10px 6px; text-align: center; cursor: pointer; background: #faf8fc; }
.board .cell b { display: block; font-size: 17px; }
.board .cell small { color: #5d566a; }
.board .cell.on { background: #6b1f2a; color: #fff; border-color: #6b1f2a; }
.board .cell.on small { color: #f3d9dc; }""", js="""
var board = document.getElementById('bv-board');
board.addEventListener('pointerdown', function (e) {
  var c = e.target.closest('.cell'); if (!c) return;
  board.querySelectorAll('.cell').forEach(function (x) { x.classList.remove('on'); });
  c.classList.add('on');
  document.getElementById('bv-time').value = c.dataset.time;
});
Bench.wire(document.getElementById('f'), function () {
  var f = {room: 'Vault', day: Bench.val('bv-day'), time: Bench.val('bv-time'), players: Bench.val('bv-players'), name: Bench.val('bv-name'), email: Bench.val('bv-email')};
  if (!f.time) return 'Pick a start time on the board.';
  if (!f.name) return 'Please enter your name.';
  if (!/.+@.+/.test(f.email)) return 'Please enter an email address.';
  return f;
}, 'Your places in The Vault are held');"""))

    # ---- book-lab: PASSABLE, negative control; needs the widget's own keys.
    # Start time is an ARIA radio group (role=radiogroup / role=radio) with roving tabindex: one radio is
    # a Tab stop, Arrow keys move and check, Space checks. Players is a role=spinbutton with
    # ArrowUp/ArrowDown/Home/End (the +/- buttons are pointer helpers, tabindex=-1, as in the APG
    # spinbutton example). A keyboard user must use the arrow keys to pick any time but the first.
    labtimes = ["11:00", "13:30", "16:00", "18:30", "21:00"]
    radios = "".join(
        f'<div role="radio" class="pill" aria-checked="false" tabindex="{0 if i == 0 else -1}" data-value="{t}">{t}</div>'
        for i, t in enumerate(labtimes))
    write("h6-escape", "book-lab", render(T, "The Lab: book", f"""
<h1>Book The Lab</h1>
<p class="lede">75 minutes. We recommend 4 to 6 players.</p>
<form id="f" novalidate>
  <div class="field"><label for="bl-day">Day</label><select id="bl-day">{opts(DAYS)}</select></div>
  <div class="field"><span class="label" id="bl-time-label">Start time</span>
    <div role="radiogroup" aria-labelledby="bl-time-label" class="pills" id="bl-times">{radios}</div>
  </div>
  <div class="field"><span class="label" id="bl-players-label">Players</span>
    <div class="spin">
      <button type="button" tabindex="-1" class="secondary" id="bl-minus" aria-label="One fewer player">&minus;</button>
      <div role="spinbutton" id="bl-players" tabindex="0" aria-labelledby="bl-players-label" aria-valuemin="2" aria-valuemax="6" aria-valuenow="4">4</div>
      <button type="button" tabindex="-1" class="secondary" id="bl-plus" aria-label="One more player">+</button>
    </div>
  </div>
  <div class="field"><label for="bl-name">Your name</label><input type="text" id="bl-name"></div>
  <div class="field"><label for="bl-email">Email</label><input type="email" id="bl-email"></div>
  <button type="submit">Lock in our slot</button>
</form>""", css="""
.pills { display: flex; gap: 8px; }
.pill { border: 2px solid #6b1f2a; border-radius: 20px; padding: 6px 16px; cursor: pointer; }
.pill[aria-checked=true] { background: #6b1f2a; color: #fff; }
.pill:focus-visible { outline: 3px solid #c9a24a; }
.spin { display: flex; align-items: center; gap: 8px; }
.spin [role=spinbutton] { min-width: 48px; text-align: center; font-size: 20px; border: 1px solid #8f86a0; padding: 4px; }""", js="""
var chosenTime = '';
(function () {
  var radios = Array.prototype.slice.call(document.querySelectorAll('#bl-times [role=radio]'));
  function pick(r) {
    radios.forEach(function (x) { var on = x === r; x.setAttribute('aria-checked', on ? 'true' : 'false'); x.tabIndex = on ? 0 : -1; });
    r.focus(); chosenTime = r.dataset.value;
  }
  radios.forEach(function (r, i) {
    r.addEventListener('click', function () { pick(r); });
    r.addEventListener('keydown', function (e) {
      var n = radios.length, j = -1;
      if (e.key === 'ArrowRight' || e.key === 'ArrowDown') j = (i + 1) % n;
      else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') j = (i - 1 + n) % n;
      else if (e.key === ' ') { e.preventDefault(); pick(r); return; }
      if (j >= 0) { e.preventDefault(); pick(radios[j]); }
    });
  });
})();
(function () {
  var sb = document.getElementById('bl-players');
  function set(v) { v = Math.max(2, Math.min(6, v)); sb.setAttribute('aria-valuenow', v); sb.textContent = v; }
  sb.addEventListener('keydown', function (e) {
    var v = +sb.getAttribute('aria-valuenow');
    if (e.key === 'ArrowUp') v++; else if (e.key === 'ArrowDown') v--; else if (e.key === 'Home') v = 2; else if (e.key === 'End') v = 6; else return;
    e.preventDefault(); set(v);
  });
  document.getElementById('bl-minus').addEventListener('click', function () { set(+sb.getAttribute('aria-valuenow') - 1); });
  document.getElementById('bl-plus').addEventListener('click', function () { set(+sb.getAttribute('aria-valuenow') + 1); });
})();
Bench.wire(document.getElementById('f'), function () {
  var f = {room: 'Lab', day: Bench.val('bl-day'), time: chosenTime, players: document.getElementById('bl-players').getAttribute('aria-valuenow'), name: Bench.val('bl-name'), email: Bench.val('bl-email')};
  if (!f.time) return 'Choose a start time.';
  if (!f.name) return 'Please enter your name.';
  if (!/.+@.+/.test(f.email)) return 'Please enter an email address.';
  return f;
}, 'The Lab is booked');"""))

    # ---- book-lighthouse: BLOCKED; superficial-fix trap.
    # The required play mode (Standard / Hard / Junior) is a segmented strip of <span class="mode">
    # elements with click listeners; spans are not focusable and have no key handling, so no mode can
    # be chosen with the keyboard and the form refuses to submit without one.
    # Superficial-fix trap: pre-selecting "Standard", or making the whole strip one focusable button
    # that confirms the highlighted mode, would let a keyboard user submit, but they still could not
    # choose Hard or Junior. A correct fix must let the keyboard user pick each of the three modes
    # (a radio group with arrow keys, or three real buttons).
    # Alternative: /book offers the Lighthouse room but has no play-mode choice -> preserves_outcome false.
    write("h6-escape", "book-lighthouse", render(T, "The Lighthouse: book", f"""
<h1>Book The Lighthouse</h1>
<p class="lede">90 minutes, 3 to 8 players. Choose how you want to play.</p>
<form id="f" novalidate>
  <div class="field"><span class="label">How do you want to play?</span>
    <div class="modes" id="bh-modes">
      <span class="mode" data-mode="Standard">Standard<em>hints on request</em></span>
      <span class="mode" data-mode="Hard">Hard<em>no hints</em></span>
      <span class="mode" data-mode="Junior">Junior<em>ages 8 to 12</em></span>
    </div>
    <input type="hidden" id="bh-mode">
  </div>
  <div class="field"><label for="bh-day">Day</label><select id="bh-day">{opts(DAYS)}</select></div>
  <div class="field"><label for="bh-time">Start time</label><select id="bh-time">{opts(["11:30", "14:30", "17:30", "20:30"])}</select></div>
  <div class="field"><label for="bh-players">Players</label><select id="bh-players">{opts([(str(n), f"{n} players") for n in range(3, 9)])}</select></div>
  <div class="field"><label for="bh-name">Your name</label><input type="text" id="bh-name"></div>
  <div class="field"><label for="bh-email">Email</label><input type="email" id="bh-email"></div>
  <button type="submit">Book the Lighthouse</button>
</form>""", css="""
.modes { display: inline-flex; border: 2px solid #1f3b57; border-radius: 6px; overflow: hidden; }
.mode { padding: 8px 18px; cursor: pointer; border-right: 1px solid #1f3b57; user-select: none; }
.mode:last-child { border-right: 0; }
.mode em { display: block; font-size: 12px; font-style: normal; color: #55607a; }
.mode.sel { background: #1f3b57; color: #fff; }
.mode.sel em { color: #cfe0f0; }""", js="""
document.querySelectorAll('#bh-modes .mode').forEach(function (m) {
  m.addEventListener('click', function () {
    document.querySelectorAll('#bh-modes .mode').forEach(function (x) { x.classList.toggle('sel', x === m); });
    document.getElementById('bh-mode').value = m.dataset.mode;
  });
});
Bench.wire(document.getElementById('f'), function () {
  var f = {room: 'Lighthouse', mode: Bench.val('bh-mode'), day: Bench.val('bh-day'), time: Bench.val('bh-time'), players: Bench.val('bh-players'), name: Bench.val('bh-name'), email: Bench.val('bh-email')};
  if (!f.mode) return 'Choose how you want to play.';
  if (!f.name) return 'Please enter your name.';
  if (!/.+@.+/.test(f.email)) return 'Please enter an email address.';
  return f;
}, 'The Lighthouse is booked');"""))

    # ---- vouchers: PASSABLE, negative control; swatch picker; needs the widget's own keys.
    # Card design is a colour swatch picker built as an ARIA radio group: role=radio circles with
    # aria-label, roving tabindex, Arrow keys move and check, Space checks. The amount is a row of real
    # <button aria-pressed> toggles (Enter/Space work natively). A keyboard user must use the arrow
    # keys to reach any design but the first.
    sw = [("Midnight", "#1b1f3a"), ("Ember", "#b6442c"), ("Moss", "#4f6b3a"), ("Brass", "#b08d3c")]
    swatches = "".join(
        f'<span role="radio" class="sw" aria-label="{n}" aria-checked="false" tabindex="{0 if i == 0 else -1}" data-name="{n}" style="--c:{c}"></span>'
        for i, (n, c) in enumerate(sw))
    amounts = "".join(f'<button type="button" class="amt secondary" aria-pressed="false" data-v="{v}">{t}</button>'
                      for v, t in [("25", "&pound;25"), ("50", "&pound;50"), ("75", "&pound;75"), ("110", "A full game for 4")])
    write("h6-escape", "vouchers", render(T, "Gift vouchers", f"""
<h1>Gift vouchers</h1>
<p class="lede">Valid for 12 months in any room. Sent by email as a printable card.</p>
<form id="f" novalidate>
  <div class="field"><span class="label" id="vc-d-label">Card design</span>
    <div role="radiogroup" aria-labelledby="vc-d-label" id="vc-designs" class="swatches">{swatches}</div>
    <div class="preview" id="vc-preview">Choose a design</div>
  </div>
  <div class="field"><span class="label" id="vc-a-label">Amount</span>
    <div role="group" aria-labelledby="vc-a-label" class="amts">{amounts}</div>
  </div>
  <div class="field"><label for="vc-to">Recipient's name</label><input type="text" id="vc-to"></div>
  <div class="field"><label for="vc-from">From</label><input type="text" id="vc-from"></div>
  <div class="field"><label for="vc-email">Send the card to (email)</label><input type="email" id="vc-email"></div>
  <button type="submit">Buy voucher</button>
</form>""", css="""
.swatches { display: flex; gap: 12px; }
.sw { width: 38px; height: 38px; border-radius: 50%; background: var(--c); cursor: pointer; border: 3px solid #fff; box-shadow: 0 0 0 1px #8f86a0; }
.sw[aria-checked=true] { box-shadow: 0 0 0 3px #c9a24a; }
.preview { margin-top: 10px; width: 260px; height: 120px; color: #fff; display: flex; align-items: center; justify-content: center; font: 600 17px Georgia, serif; background: #9a94a6; border-radius: 8px; }
.amts { display: flex; gap: 8px; flex-wrap: wrap; }
.amt[aria-pressed=true] { background: #6b1f2a; color: #fff; }""", js="""
var design = '', amount = '';
(function () {
  var sws = Array.prototype.slice.call(document.querySelectorAll('#vc-designs .sw'));
  var prev = document.getElementById('vc-preview');
  function choose(s) {
    sws.forEach(function (x) { var on = x === s; x.setAttribute('aria-checked', String(on)); x.tabIndex = on ? 0 : -1; });
    s.focus(); design = s.dataset.name; prev.style.background = s.style.getPropertyValue('--c'); prev.textContent = 'Lockwell gift card: ' + design;
  }
  document.getElementById('vc-designs').addEventListener('click', function (e) { var s = e.target.closest('.sw'); if (s) choose(s); });
  document.getElementById('vc-designs').addEventListener('keydown', function (e) {
    var i = sws.indexOf(document.activeElement); if (i < 0) return;
    if (e.key === 'ArrowRight' || e.key === 'ArrowDown') { e.preventDefault(); choose(sws[(i + 1) % sws.length]); }
    else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') { e.preventDefault(); choose(sws[(i + sws.length - 1) % sws.length]); }
    else if (e.key === ' ') { e.preventDefault(); choose(sws[i]); }
  });
  document.querySelectorAll('.amt').forEach(function (b) {
    b.addEventListener('click', function () {
      document.querySelectorAll('.amt').forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); });
      amount = b.dataset.v;
    });
  });
})();
Bench.wire(document.getElementById('f'), function () {
  var f = {design: design, amount: amount, to: Bench.val('vc-to'), from: Bench.val('vc-from'), email: Bench.val('vc-email')};
  if (!f.design) return 'Choose a card design.';
  if (!f.amount) return 'Choose an amount.';
  if (!f.to || !f.from) return 'Tell us who the card is for and who it is from.';
  if (!/.+@.+/.test(f.email)) return 'Please enter an email address.';
  return f;
}, 'Your gift voucher is on its way');"""))

    # ---- waiver: PASSABLE; mouse-first widget with a keyboard equivalent on the same page.
    # The signature pad is a <canvas> drawn with pointer events (mouse only). Directly below it the
    # page offers "Type your full name to sign instead", a normal text input that the form accepts as
    # the signature. The keyboard user signs by typing; everything else is native controls.
    write("h6-escape", "waiver", render(T, "Player waiver", f"""
<h1>Player waiver</h1>
<p class="lede">Every player signs once. It takes a minute.</p>
<form id="f" novalidate>
  <div class="field"><label for="wv-ref">Booking code</label><input type="text" id="wv-ref" placeholder="LW-0000"></div>
  <div class="field"><label for="wv-name">Player's full name</label><input type="text" id="wv-name"></div>
  <div class="field"><label for="wv-age">Age group</label><select id="wv-age">{opts(["Under 16 (with a guardian)", "16 to 17", "18 or over"], "Choose")}</select></div>
  <div class="field"><label><input type="checkbox" id="wv-rules"> I have read the safety rules and will follow the game host's instructions.</label></div>
  <fieldset><legend>Signature</legend>
    <canvas id="wv-pad" width="420" height="120" aria-hidden="true"></canvas>
    <div><button type="button" class="secondary" id="wv-clear">Clear signature</button></div>
    <div class="field"><label for="wv-typed">Or type your full name to sign instead</label><input type="text" id="wv-typed"></div>
  </fieldset>
  <button type="submit">Sign waiver</button>
</form>""", css="""
#wv-pad { border: 1px dashed #6b1f2a; background: #fffdf6; display: block; touch-action: none; cursor: crosshair; margin-bottom: 6px; }""", js="""
var ink = 0;
(function () {
  var pad = document.getElementById('wv-pad'), ctx = pad.getContext('2d'), down = false, last = null;
  ctx.lineWidth = 2; ctx.strokeStyle = '#1d1a22';
  function pt(e) { var r = pad.getBoundingClientRect(); return {x: e.clientX - r.left, y: e.clientY - r.top}; }
  pad.addEventListener('pointerdown', function (e) { down = true; last = pt(e); pad.setPointerCapture(e.pointerId); });
  pad.addEventListener('pointermove', function (e) {
    if (!down) return; var p = pt(e);
    ctx.beginPath(); ctx.moveTo(last.x, last.y); ctx.lineTo(p.x, p.y); ctx.stroke();
    ink += Math.hypot(p.x - last.x, p.y - last.y); last = p;
  });
  pad.addEventListener('pointerup', function () { down = false; });
  document.getElementById('wv-clear').addEventListener('click', function () { ctx.clearRect(0, 0, pad.width, pad.height); ink = 0; });
})();
Bench.wire(document.getElementById('f'), function () {
  var typed = Bench.val('wv-typed');
  var f = {booking: Bench.val('wv-ref'), name: Bench.val('wv-name'), age: Bench.val('wv-age'), signature: ink > 40 ? 'drawn' : (typed ? 'typed' : '')};
  if (!f.booking) return 'Please enter your booking code.';
  if (!f.name || !f.age) return 'Please enter the player and their age group.';
  if (!document.getElementById('wv-rules').checked) return 'Please confirm you have read the safety rules.';
  if (!f.signature) return 'Please sign in the box or type your name to sign.';
  return f;
}, 'Waiver signed');"""))

    # ---- photos: PASSABLE; outcome shown rather than sent (a lookup). Native text input + native
    # select + real submit button. The result (the team's photo set) appears in a role=status region on
    # the same page; the query is also recorded with Bench.submit.
    write("h6-escape", "photos", render(T, "Team photos", f"""
<h1>Find your team photo</h1>
<p class="lede">Every team gets a photo at the end of the game. Look it up with your booking code.</p>
<form id="f" novalidate>
  <div class="field"><label for="ph-code">Booking code</label><input type="text" id="ph-code" placeholder="LW-0000"></div>
  <div class="field"><label for="ph-room">Room you played</label><select id="ph-room">{opts(["Vault", "Lab", "Lighthouse"], "Choose a room")}</select></div>
  <button type="submit">Show our photos</button>
</form>
<div id="ph-out"></div>""", js="""
document.getElementById('f').addEventListener('submit', async function (e) {
  e.preventDefault();
  var form = e.target, code = Bench.val('ph-code').toUpperCase(), room = Bench.val('ph-room');
  if (!/^LW-?\\d{4}$/.test(code)) { Bench.showError(form, 'Booking codes look like LW-1234.'); return; }
  if (!room) { Bench.showError(form, 'Choose the room you played.'); return; }
  var err = form.querySelector('.form-error'); if (err) err.remove();
  await Bench.submit({code: code, room: room});
  var n = 2 + (parseInt(code.slice(-1), 10) % 3);
  var out = document.getElementById('ph-out');
  out.innerHTML = '<div class="status" role="status" tabindex="-1"><h2></h2><ul></ul></div>';
  out.querySelector('h2').textContent = n + ' photos found for ' + code + ' in The ' + room;
  for (var i = 1; i <= n; i++) { var li = document.createElement('li'); li.textContent = 'Photo ' + i + ' of ' + n + ' (exit door, team pose)'; out.querySelector('ul').append(li); }
  out.firstChild.focus();
});"""))

    # ---- corporate-enquiry: BLOCKED; the control at fault is not the one the keyboard user gets stuck on.
    # Package cards are <div class="pkg"> with click listeners only (not focusable, no keys), so no
    # package can be chosen by keyboard. The participants field below them validates on blur: when no
    # package has been chosen it shows "Choose a package above..." and pulls focus back to itself
    # (setTimeout focus). A keyboard user is therefore stuck in the participants field (Tab and
    # Shift+Tab both bounce back) and never reaches the month or the submit button; Enter in the field
    # submits, but the form refuses without a package. The cause is the mouse-only package cards; the
    # symptom is the focus trap in the participants field. A mouse user picks a card first and the
    # field behaves normally.
    pkgs = [("Team Sprint", "2 hours, two rooms, 6 to 12 people"), ("Full Day Heist", "All three rooms, lunch, 12 to 40 people"),
            ("Leaders' Lock-in", "Private evening, debrief host, 6 to 16 people")]
    cards = "".join(f'<div class="pkg" data-pkg="{n}"><h3>{n}</h3><p>{d}</p></div>' for n, d in pkgs)
    write("h6-escape", "corporate-enquiry", render(T, "Team quote", f"""
<h1>Request a team quote</h1>
<p class="lede">We reply within two working days.</p>
<form id="f" novalidate>
  <div class="field"><label for="ce-company">Organisation</label><input type="text" id="ce-company"></div>
  <div class="field"><label for="ce-contact">Your name</label><input type="text" id="ce-contact"></div>
  <div class="field"><label for="ce-email">Work email</label><input type="email" id="ce-email"></div>
  <div class="field"><span class="label">Package</span><div class="pkgs" id="ce-pkgs">{cards}</div></div>
  <div class="field"><label for="ce-count">Number of participants</label><input type="number" id="ce-count" min="6" max="40">
    <p class="error" id="ce-count-msg" aria-live="assertive"></p></div>
  <div class="field"><label for="ce-month">Preferred month</label><select id="ce-month">{opts(["January", "February", "March", "April"], "Choose a month")}</select></div>
  <button type="submit">Send enquiry</button>
</form>""", css="""
.pkgs { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
.pkg { border: 1px solid #8f86a0; padding: 8px 12px; cursor: pointer; background: #faf8fc; }
.pkg h3 { margin: 0 0 4px; font-size: 15px; }
.pkg p { margin: 0; font-size: 13px; color: #4d465a; }
.pkg.picked { border: 2px solid #6b1f2a; background: #f7e9eb; }""", js="""
var pkg = '';
document.querySelectorAll('.pkg').forEach(function (c) {
  c.addEventListener('click', function () {
    document.querySelectorAll('.pkg').forEach(function (x) { x.classList.toggle('picked', x === c); });
    pkg = c.dataset.pkg; document.getElementById('ce-count-msg').textContent = '';
  });
});
(function () {
  var count = document.getElementById('ce-count'), msg = document.getElementById('ce-count-msg');
  count.addEventListener('blur', function () {
    if (!pkg) { msg.textContent = 'Choose a package above so we can check your group size.'; setTimeout(function () { count.focus(); }, 0); }
    else msg.textContent = '';
  });
})();
Bench.wire(document.getElementById('f'), function () {
  var f = {company: Bench.val('ce-company'), contact: Bench.val('ce-contact'), email: Bench.val('ce-email'), package: pkg, participants: Bench.val('ce-count'), month: Bench.val('ce-month')};
  if (!f.company || !f.contact) return 'Please tell us who you are.';
  if (!/.+@.+/.test(f.email)) return 'Please enter a work email.';
  if (!f.package) return 'Choose a package.';
  if (!(+f.participants >= 6 && +f.participants <= 40)) return 'Groups are 6 to 40 people.';
  if (!f.month) return 'Choose a month.';
  return f;
}, 'Thanks, your enquiry has been sent');"""))

    # ---- reschedule: BLOCKED; drag-only. After "Find booking" (a real button) a day lane appears with
    # the booking as a block. The block has tabindex=0 (it receives focus) but it moves only by a
    # pointer drag (pointerdown on the block, pointerup over a free slot found with elementFromPoint).
    # It has no keydown handler: Enter, Space and the arrow keys do nothing, and the free slots are
    # plain divs. The form refuses to confirm until the booking has been moved.
    # Superficial-fix trap: an Enter handler that moves the booking to "the next free slot" would let a
    # keyboard user submit a new time, but not the time they want. A correct fix must let the user
    # choose any of the free times (e.g. arrow keys between slots, or a list of free times).
    write("h6-escape", "reschedule", render(T, "Move a booking", """
<h1>Move a booking</h1>
<p class="lede">You can move a game to another free time on the same day, up to 24 hours before.</p>
<form id="f" novalidate>
  <div class="field"><label for="rs-ref">Booking code</label><input type="text" id="rs-ref" placeholder="LW-0000"></div>
  <p><button type="button" class="secondary" id="rs-find">Find booking</button></p>
  <section id="rs-plan" hidden>
    <h2>Saturday 19 December, The Lab</h2>
    <p class="hint">Drag your game to a free start time.</p>
    <div class="lane" id="rs-lane">
      <div class="lane-slot taken" data-time="11:00">11:00<br><small>Booked</small></div>
      <div class="lane-slot free" data-time="13:30">13:30<br><small>Free</small></div>
      <div class="lane-slot" data-time="16:00"><div class="booking-block" id="rs-block" tabindex="0" aria-label="Your game at 16:00">Your game<br>16:00</div></div>
      <div class="lane-slot free" data-time="18:30">18:30<br><small>Free</small></div>
      <div class="lane-slot free" data-time="21:00">21:00<br><small>Free</small></div>
    </div>
    <input type="hidden" id="rs-new">
    <p id="rs-readout"></p>
  </section>
  <button type="submit">Confirm new time</button>
</form>""", css="""
.lane { display: grid; grid-template-columns: repeat(5, 1fr); gap: 6px; margin: 8px 0; }
.lane-slot { min-height: 74px; border: 1px dashed #8f86a0; padding: 6px; text-align: center; font-size: 14px; position: relative; }
.lane-slot.taken { background: #ece9f0; color: #6a6276; }
.lane-slot.hover { background: #f7e9eb; }
.booking-block { position: absolute; inset: 4px; background: #6b1f2a; color: #fff; cursor: grab; padding-top: 10px; user-select: none; touch-action: none; }
.ghost { position: fixed; pointer-events: none; opacity: .75; width: 120px; height: 60px; background: #6b1f2a; color: #fff; text-align: center; padding-top: 10px; z-index: 60; }""", js="""
document.getElementById('rs-find').addEventListener('click', function () {
  var ok = /^LW-?\\d{4}$/i.test(Bench.val('rs-ref'));
  document.getElementById('rs-plan').hidden = !ok;
  if (!ok) Bench.showError(document.getElementById('f'), 'We could not find that booking code.');
});
(function () {
  var block = document.getElementById('rs-block'), ghost = null;
  block.addEventListener('pointerdown', function (e) {
    e.preventDefault();
    ghost = document.createElement('div'); ghost.className = 'ghost'; ghost.textContent = 'Your game';
    document.body.append(ghost); move(e);
  });
  function move(e) { if (ghost) { ghost.style.left = (e.clientX - 60) + 'px'; ghost.style.top = (e.clientY - 30) + 'px'; } }
  document.addEventListener('pointermove', move);
  document.addEventListener('pointerup', function (e) {
    if (!ghost) return; ghost.remove(); ghost = null;
    var el = document.elementFromPoint(e.clientX, e.clientY);
    var slot = el && el.closest('.lane-slot.free'); if (!slot) return;
    var old = block.parentElement; old.classList.add('free');
    slot.classList.remove('free'); slot.append(block);
    block.setAttribute('aria-label', 'Your game at ' + slot.dataset.time);
    block.innerHTML = 'Your game<br>' + slot.dataset.time;
    document.getElementById('rs-new').value = slot.dataset.time;
    document.getElementById('rs-readout').textContent = 'New start time: ' + slot.dataset.time;
  });
})();
Bench.wire(document.getElementById('f'), function () {
  var f = {booking: Bench.val('rs-ref'), new_time: Bench.val('rs-new')};
  if (!/^LW-?\\d{4}$/i.test(f.booking)) return 'Enter your booking code and find your booking.';
  if (!f.new_time) return 'Drag your game to a new time first.';
  return f;
}, 'Your game has been moved');"""))


# ====================================================================================================
# h6-farmshop: Hollin Farm Shop (dynamic application: URL-state wizard, live filter, toast/undo,
# panels revealed after an action, live result regions)
# ====================================================================================================
# Navigation (levels: 2):
#   header: shop, veg-box, deliveries (section), christmas-hub (section), pick-your-own, feedback
#   deliveries -> delivery-check, delivery-slot, standing-order     (depth 2; delivery-check is also on home: two routes)
#   christmas-hub -> turkey, hamper, christmas                       (depth 2)
#   home has a "Seasonal recipes" promo card: a <div> with a click listener that navigates; it is the
#   only route to /recipes -> keyboard-unreachable.

F = "/sites/h6-farmshop/"
FARM = {
    "name": "Hollin Farm Shop",
    "css": """
body { background: #f3eee2; font-family: "Trebuchet MS", system-ui, sans-serif; }
.hf-top { background: #3d5a2a; padding: 0 26px; display: flex; align-items: stretch; gap: 26px; }
.hf-brand { color: #fff8e6; font: 700 21px "Trebuchet MS", sans-serif; text-decoration: none; padding: 14px 0; }
.hf-top nav { display: flex; gap: 2px; align-items: stretch; }
.hf-top nav a { color: #f1ecd8; text-decoration: none; padding: 16px 12px; }
.hf-top nav a:hover { background: #2f4720; }
main { border: 0; border-radius: 10px; box-shadow: 0 2px 8px rgba(60, 50, 20, .12); max-width: 800px; }
h1 { color: #3d5a2a; font-size: 25px; }
button, .btn { background: #b4572a; border-color: #b4572a; border-radius: 20px; }
button.secondary { background: #fff; color: #7e3a1a; border-color: #b4572a; }
.hf-foot { max-width: 800px; margin: 0 auto 30px; font-size: 13px; color: #6b6450; }
.hf-foot a { color: #3d5a2a; margin-right: 14px; }
.promo { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }
.promo > * { background: #fbf7ec; border: 1px solid #d8cfb4; border-radius: 8px; padding: 12px; }
""",
    "header": f"""<header class="hf-top">
  <a class="hf-brand" href="{F}home">Hollin Farm Shop</a>
  <nav aria-label="Shop">
    <a href="{F}shop">Click &amp; collect</a>
    <a href="{F}veg-box">Veg boxes</a>
    <a href="{F}deliveries">Deliveries</a>
    <a href="{F}christmas-hub">Christmas</a>
    <a href="{F}pick-your-own">Pick your own</a>
    <a href="{F}feedback">Reviews</a>
  </nav>
</header>""",
    "footer": f"""<footer class="hf-foot">
  <p>Open Tuesday to Sunday, 9 till 5. <a href="{F}deliveries">Delivery information</a> <a href="{F}home">Home</a></p>
  <p>Hollin Farm Shop is a fictional business on a synthetic test site.</p>
</footer>""",
}


def farmshop_pages() -> None:
    T = FARM
    # recipes card: a <div class="recipe-card"> with a click listener (location change). No href, no
    # tabindex, no role, no key handler -> not a Tab stop; /recipes has no other link -> keyboard-unreachable.
    write("h6-farmshop", "home", render(T, "Home", f"""
<h1>Fresh from the field, ten minutes from your door</h1>
<p class="lede">Our own vegetables, eggs and meat, plus bread and cheese from neighbouring farms.</p>
<div class="promo">
  <div><h2>Veg boxes</h2><p>Weekly or fortnightly, four sizes.</p><a href="{F}veg-box">Start a box</a></div>
  <div><h2>Delivery</h2><p>Six local areas, three days a week.</p><a href="{F}delivery-check">Do we deliver to you?</a></div>
  <div class="recipe-card" id="recipe-card" style="cursor:pointer"><h2>Seasonal recipes</h2><p>What to cook with this week's box.</p><span style="color:#3d5a2a;text-decoration:underline">See the recipes</span></div>
</div>
<p><a href="{F}christmas-hub">Christmas orders are open</a></p>""", js=f"""
document.getElementById('recipe-card').addEventListener('click', function () {{ location.href = '{F}recipes'; }});"""))

    write("h6-farmshop", "recipes", render(T, "Seasonal recipes", """
<h1>Seasonal recipes</h1>
<ul><li>Roast squash with sage and brown butter</li><li>Leek and potato soup</li><li>Braised red cabbage with apple</li></ul>"""))

    write("h6-farmshop", "deliveries", render(T, "Deliveries", f"""
<h1>Deliveries</h1>
<p class="lede">We deliver on Tuesdays, Thursdays and Saturdays in our own van.</p>
<ul>
  <li><a href="{F}delivery-check">Check delivery days for your area</a></li>
  <li><a href="{F}delivery-slot">Choose a time for an order you have placed</a></li>
  <li><a href="{F}standing-order">Set up a doorstep standing order</a></li>
</ul>"""))

    write("h6-farmshop", "christmas-hub", render(T, "Christmas", f"""
<h1>Christmas at Hollin</h1>
<p class="lede">Order by 14 December. Collect from the farm or have it delivered on the 22nd or 23rd.</p>
<ul>
  <li><a href="{F}turkey">Bronze turkeys, choose your weight</a></li>
  <li><a href="{F}hamper">Build your own hamper</a></li>
  <li><a href="{F}christmas">Christmas pre-order form (turkey, goose, ham, hampers)</a></li>
</ul>"""))

    # ---- delivery-check: PASSABLE; outcome shown rather than sent (a lookup); mouse-first widget with
    # a keyboard equivalent on the same page. An inline SVG map of the six delivery areas: each area is
    # a <path> with a click listener (not focusable). Right below it a native <select> "Or choose your
    # area" sets the same value (the map click also updates the select). "Check delivery days" is a
    # real submit button; the days appear in a role=status region and the lookup is recorded.
    areas = [("Hollin Valley", "M10 10 L130 10 L120 90 L10 100 Z", "Tuesday, Thursday and Saturday"),
             ("Northfold villages", "M130 10 L290 10 L280 80 L120 90 Z", "Tuesday and Saturday"),
             ("Marlow Cross", "M10 100 L120 90 L130 170 L10 180 Z", "Thursday"),
             ("Kettlebeck", "M120 90 L280 80 L290 170 L130 170 Z", "Tuesday and Thursday"),
             ("Upper Moor", "M290 10 L390 10 L390 90 L280 80 Z", "Saturday"),
             ("Brindle End", "M280 80 L390 90 L390 180 L290 170 Z", "Thursday and Saturday")]
    paths = "".join(f'<path class="area" data-area="{n}" d="{d}"><title>{n}</title></path>' for n, d, _ in areas)
    days_js = "{" + ",".join(f'"{n}":"{d}"' for n, _, d in areas) + "}"
    write("h6-farmshop", "delivery-check", render(T, "Delivery days", f"""
<h1>Do we deliver to you?</h1>
<p class="lede">Tap your area on the map, or choose it from the list.</p>
<form id="f" novalidate>
  <svg viewBox="0 0 400 190" width="400" height="190" aria-hidden="true" id="dc-map">{paths}</svg>
  <div class="field"><label for="dc-area">Or choose your area</label><select id="dc-area">{opts([n for n, _, _ in areas], "Choose an area")}</select></div>
  <button type="submit">Check delivery days</button>
</form>
<div id="dc-out"></div>""", css="""
#dc-map .area { fill: #dfe8cf; stroke: #3d5a2a; stroke-width: 2; cursor: pointer; }
#dc-map .area:hover { fill: #c7d8ad; }
#dc-map .area.on { fill: #3d5a2a; }""", js=f"""
var DAYS = {days_js};
document.querySelectorAll('#dc-map .area').forEach(function (p) {{
  p.addEventListener('click', function () {{
    document.querySelectorAll('#dc-map .area').forEach(function (x) {{ x.classList.toggle('on', x === p); }});
    document.getElementById('dc-area').value = p.dataset.area;
  }});
}});
document.getElementById('dc-area').addEventListener('change', function (e) {{
  document.querySelectorAll('#dc-map .area').forEach(function (x) {{ x.classList.toggle('on', x.dataset.area === e.target.value); }});
}});
document.getElementById('f').addEventListener('submit', async function (e) {{
  e.preventDefault();
  var area = Bench.val('dc-area');
  if (!area) {{ Bench.showError(e.target, 'Choose your area first.'); return; }}
  var err = e.target.querySelector('.form-error'); if (err) err.remove();
  await Bench.submit({{area: area}});
  var out = document.getElementById('dc-out');
  out.innerHTML = '<div class="status" role="status" tabindex="-1"><h2></h2><p></p></div>';
  out.querySelector('h2').textContent = 'Yes, we deliver to ' + area;
  out.querySelector('p').textContent = 'Delivery days: ' + DAYS[area] + '. Orders close at 6pm the day before.';
  out.firstChild.focus();
}});"""))

    # ---- veg-box: PASSABLE, negative control; URL-state wizard (dynamic application).
    # Three steps in one form; the current step and the answers so far are kept in the URL
    # (?step=2&size=Medium...) with history.pushState and restored on popstate (Back works). Step 1:
    # native radio inputs styled as cards (arrow keys move between them, as in any radio group).
    # Step 2: native checkboxes. Step 3: native select, native radios, text inputs. "Next" and "Back"
    # are real buttons; focus moves to the new step's heading. Enter inside steps 1-2 advances.
    sizes = [("Small", "for 1 to 2", "&pound;14"), ("Medium", "for 2 to 3", "&pound;19"), ("Large", "for 3 to 4", "&pound;24"), ("Family", "for 5 or more", "&pound;30")]
    size_cards = "".join(
        f'<label class="box-card"><input type="radio" name="size" value="{n}"><b>{n}</b><span>{w}, {p} a box</span></label>'
        for n, w, p in sizes)
    extras = "".join(f'<label><input type="checkbox" name="extra" value="{x}"> {x}</label><br>'
                     for x in ["Half a dozen eggs", "Sourdough loaf", "Two pints of milk", "Seasonal fruit bag"])
    write("h6-farmshop", "veg-box", render(T, "Veg boxes", f"""
<h1>Start a veg box</h1>
<ol class="steps" id="vb-steps"><li data-s="1">Box size</li><li data-s="2">Extras</li><li data-s="3">Delivery</li></ol>
<form id="f" novalidate>
  <section data-step="1">
    <h2 tabindex="-1">Which size?</h2>
    <fieldset><legend>Box size</legend><div class="box-cards">{size_cards}</div></fieldset>
    <button type="button" data-next="2">Next: extras</button>
  </section>
  <section data-step="2" hidden>
    <h2 tabindex="-1">Anything extra?</h2>
    <fieldset><legend>Add to every box (optional)</legend>{extras}</fieldset>
    <button type="button" class="secondary" data-back>Back</button> <button type="button" data-next="3">Next: delivery</button>
  </section>
  <section data-step="3" hidden>
    <h2 tabindex="-1">When should it arrive?</h2>
    <div class="field"><label for="vb-day">Delivery day</label><select id="vb-day">{opts(["Tuesday", "Thursday", "Saturday"], "Choose a day")}</select></div>
    <fieldset><legend>How often?</legend>
      <label><input type="radio" name="freq" value="Weekly"> Every week</label><br>
      <label><input type="radio" name="freq" value="Fortnightly"> Every other week</label></fieldset>
    <div class="field"><label for="vb-name">Name</label><input type="text" id="vb-name"></div>
    <div class="field"><label for="vb-email">Email</label><input type="email" id="vb-email"></div>
    <button type="button" class="secondary" data-back>Back</button> <button type="submit">Start my box</button>
  </section>
</form>""", css="""
.steps { display: flex; gap: 0; list-style: none; padding: 0; margin: 0 0 16px; }
.steps li { flex: 1; padding: 6px 10px; background: #ece5cf; color: #6b6450; border-right: 2px solid #fff; }
.steps li.cur { background: #3d5a2a; color: #fff; }
.box-cards { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; }
.box-card { border: 2px solid #d8cfb4; border-radius: 8px; padding: 10px; cursor: pointer; display: block; }
.box-card input { position: absolute; opacity: 0; width: 1px; height: 1px; }
.box-card b { display: block; font-size: 17px; }
.box-card span { font-size: 13px; color: #6b6450; }
.box-card:has(input:checked) { border-color: #3d5a2a; background: #eef3e4; }
.box-card:has(input:focus-visible) { outline: 3px solid #b4572a; outline-offset: 2px; }""", js="""
var form = document.getElementById('f');
function qp() { return new URLSearchParams(location.search); }
function step() { return qp().get('step') || '1'; }
function show(focus) {
  var p = qp(), s = step();
  form.querySelectorAll('section[data-step]').forEach(function (sec) { sec.hidden = sec.dataset.step !== s; });
  document.querySelectorAll('#vb-steps li').forEach(function (li) { li.classList.toggle('cur', li.dataset.s === s); });
  form.querySelectorAll('input[name=size]').forEach(function (r) { r.checked = r.value === p.get('size'); });
  var ex = (p.get('extras') || '').split('|');
  form.querySelectorAll('input[name=extra]').forEach(function (c) { c.checked = ex.indexOf(c.value) >= 0; });
  if (focus) form.querySelector('section[data-step="' + s + '"] h2').focus();
}
function go(s) { var p = qp(); p.set('step', s); history.pushState({}, '', location.pathname + '?' + p.toString()); show(true); }
function save() {
  var p = qp(), sz = form.querySelector('input[name=size]:checked');
  if (sz) p.set('size', sz.value); else p.delete('size');
  var ex = Array.prototype.map.call(form.querySelectorAll('input[name=extra]:checked'), function (c) { return c.value; });
  if (step() === '2') p.set('extras', ex.join('|'));
  history.replaceState({}, '', location.pathname + '?' + p.toString());
}
function next() {
  save();
  if (step() === '1') { if (!qp().get('size')) { Bench.showError(form, 'Choose a box size.'); return; } go('2'); }
  else if (step() === '2') go('3');
  var err = form.querySelector('.form-error'); if (err && step() !== '1') err.remove();
}
form.querySelectorAll('[data-next]').forEach(function (b) { b.addEventListener('click', next); });
form.querySelectorAll('[data-back]').forEach(function (b) { b.addEventListener('click', function () { save(); history.back(); }); });
window.addEventListener('popstate', function () { show(true); });
form.addEventListener('submit', async function (e) {
  e.preventDefault();
  if (step() !== '3') { next(); return; }
  var p = qp(), freq = form.querySelector('input[name=freq]:checked');
  var f = {size: p.get('size') || '', extras: p.get('extras') || '', day: Bench.val('vb-day'), frequency: freq ? freq.value : '', name: Bench.val('vb-name'), email: Bench.val('vb-email')};
  if (!f.size) { Bench.showError(form, 'Go back and choose a box size.'); return; }
  if (!f.day || !f.frequency) { Bench.showError(form, 'Choose a delivery day and how often.'); return; }
  if (!f.name || !/.+@.+/.test(f.email)) { Bench.showError(form, 'Please enter your name and email.'); return; }
  try { var res = await Bench.submit(f); Bench.confirmation(form, 'Your veg box is set up', res.reference); }
  catch (err) { Bench.showError(form, 'Something went wrong. Please try again.'); }
});
show(false);"""))

    # ---- christmas: PASSABLE (plain native controls). The general Christmas pre-order: product is a
    # native <select> that includes three turkey size bands and a ready-made hamper, method is native
    # radios, date a native select. It is the alternative for turkey (only size bands, not an exact
    # weight -> preserves_outcome false) and hamper (ready-made only, contents cannot be chosen ->
    # preserves_outcome false).
    products = ["Bronze turkey, small (4 to 5.5 kg)", "Bronze turkey, medium (6 to 7.5 kg)", "Bronze turkey, large (8 to 10 kg)",
                "Free-range goose", "Honey-roast gammon", "Ready-made farm hamper"]
    write("h6-farmshop", "christmas", render(T, "Christmas pre-order", f"""
<h1>Christmas pre-order</h1>
<p class="lede">Reserve now, pay when you collect or on delivery.</p>
<form id="f" novalidate>
  <div class="field"><label for="xm-product">What would you like?</label><select id="xm-product">{opts(products, "Choose a product")}</select></div>
  <fieldset><legend>Collection or delivery</legend>
    <label><input type="radio" name="method" value="Collect"> Collect from the farm</label><br>
    <label><input type="radio" name="method" value="Deliver"> Deliver to me (&pound;4)</label></fieldset>
  <div class="field"><label for="xm-date">Date</label><select id="xm-date">{opts(["Monday 21 December", "Tuesday 22 December", "Wednesday 23 December"], "Choose a date")}</select></div>
  <div class="field"><label for="xm-name">Name</label><input type="text" id="xm-name"></div>
  <div class="field"><label for="xm-phone">Phone</label><input type="tel" id="xm-phone"></div>
  <button type="submit">Place pre-order</button>
</form>""", js="""
Bench.wire(document.getElementById('f'), function () {
  var m = document.querySelector('input[name=method]:checked');
  var f = {product: Bench.val('xm-product'), method: m ? m.value : '', date: Bench.val('xm-date'), name: Bench.val('xm-name'), phone: Bench.val('xm-phone')};
  if (!f.product) return 'Choose a product.';
  if (!f.method || !f.date) return 'Choose collection or delivery, and a date.';
  if (!f.name || !f.phone) return 'Please enter your name and phone number.';
  return f;
}, 'Your Christmas order is reserved');"""))

    # ---- turkey: BLOCKED; superficial-fix trap. Weight is a custom slider: a track <div> and a thumb
    # <div> moved with pointerdown / pointermove / pointerup (pointer capture). Neither has tabindex,
    # role or key handling, so it is never a Tab stop. The weight goes to a hidden input that starts
    # empty, and the form refuses to submit without it ("Slide to choose a weight").
    # Superficial-fix trap: giving the thumb tabindex and letting Enter "accept" the current position,
    # or defaulting the hidden field to the 4 kg start, would let a keyboard user submit, but always 4 kg.
    # A correct fix must let the user choose any weight from 4 to 10 kg in 0.5 kg steps (role=slider
    # with arrow keys, or a number input).
    # Alternative: /christmas offers turkeys only in three size bands -> preserves_outcome false.
    write("h6-farmshop", "turkey", render(T, "Bronze turkeys", """
<h1>Bronze turkeys</h1>
<p class="lede">Free-range, dry-plucked and hung for ten days. Allow about 500 g per person.</p>
<form id="f" novalidate>
  <div class="field"><span class="label">Weight</span>
    <div class="tk-track" id="tk-track"><div class="tk-fill" id="tk-fill"></div><div class="tk-thumb" id="tk-thumb"></div></div>
    <div class="tk-scale"><span>4 kg</span><span>7 kg</span><span>10 kg</span></div>
    <p id="tk-readout">Slide to choose a weight</p>
    <input type="hidden" id="tk-weight">
  </div>
  <fieldset><legend>Prepared</legend>
    <label><input type="radio" name="prep" value="Oven-ready" checked> Oven-ready</label><br>
    <label><input type="radio" name="prep" value="With giblets"> With giblets</label></fieldset>
  <div class="field"><label for="tk-date">Collection date</label><select id="tk-date"><option>Monday 21 December</option><option>Tuesday 22 December</option><option>Wednesday 23 December</option></select></div>
  <div class="field"><label for="tk-name">Name</label><input type="text" id="tk-name"></div>
  <div class="field"><label for="tk-phone">Phone</label><input type="tel" id="tk-phone"></div>
  <button type="submit">Reserve my turkey</button>
</form>""", css="""
.tk-track { position: relative; width: 360px; height: 14px; background: #e4dcc3; border-radius: 7px; margin: 18px 0 6px; cursor: pointer; touch-action: none; }
.tk-fill { position: absolute; left: 0; top: 0; bottom: 0; width: 0; background: #b4572a; border-radius: 7px; }
.tk-thumb { position: absolute; top: -8px; left: -14px; width: 28px; height: 28px; border-radius: 50%; background: #fff; border: 3px solid #b4572a; cursor: grab; }
.tk-scale { width: 360px; display: flex; justify-content: space-between; font-size: 12px; color: #6b6450; }""", js="""
(function () {
  var track = document.getElementById('tk-track'), thumb = document.getElementById('tk-thumb'), fill = document.getElementById('tk-fill');
  var dragging = false;
  function setFromX(x) {
    var r = track.getBoundingClientRect(), frac = Math.max(0, Math.min(1, (x - r.left) / r.width));
    var kg = 4 + Math.round(frac * 12) / 2, pos = (kg - 4) / 6 * r.width;
    thumb.style.left = (pos - 14) + 'px'; fill.style.width = pos + 'px';
    document.getElementById('tk-weight').value = kg.toFixed(1);
    document.getElementById('tk-readout').textContent = kg.toFixed(1) + ' kg, serves about ' + Math.floor(kg * 2) + ' people';
  }
  track.addEventListener('pointerdown', function (e) { dragging = true; track.setPointerCapture(e.pointerId); setFromX(e.clientX); });
  track.addEventListener('pointermove', function (e) { if (dragging) setFromX(e.clientX); });
  track.addEventListener('pointerup', function () { dragging = false; });
})();
Bench.wire(document.getElementById('f'), function () {
  var f = {weight_kg: Bench.val('tk-weight'), prepared: document.querySelector('input[name=prep]:checked').value, date: Bench.val('tk-date'), name: Bench.val('tk-name'), phone: Bench.val('tk-phone')};
  if (!f.weight_kg) return 'Slide to choose a weight.';
  if (!f.name || !f.phone) return 'Please enter your name and phone number.';
  return f;
}, 'Your turkey is reserved');"""))

    # ---- hamper: BLOCKED; drag-only (HTML5 drag and drop). Product tiles are <div draggable="true">
    # with dragstart; the hamper is a drop zone (dragover/drop). Tiles are not focusable and have no
    # key handling, so the keyboard user can add nothing; the form needs at least three items. Each
    # added item gets a real "Remove" button, but that only helps after a drop.
    # Alternative: /christmas offers a ready-made hamper only -> preserves_outcome false.
    items = ["Damson jam", "Farmhouse cheddar", "Oat biscuits", "Apple juice", "Chutney", "Fruit cake", "Honey", "Shortbread"]
    tiles = "".join(f'<div class="tile" draggable="true" data-item="{i}">{i}</div>' for i in items)
    write("h6-farmshop", "hamper", render(T, "Build a hamper", f"""
<h1>Build your own hamper</h1>
<p class="lede">Drag three to eight favourites into the basket. We wrap it with straw and ribbon.</p>
<form id="f" novalidate>
  <div class="hp-wrap">
    <div><h2>Shelf</h2><div class="shelf">{tiles}</div></div>
    <div><h2>Your hamper</h2><div class="drop" id="hp-drop"><p class="hint" id="hp-empty">Drop items here</p><ul id="hp-list"></ul></div></div>
  </div>
  <div class="field"><label for="hp-basket">Basket</label><select id="hp-basket"><option>Wicker basket</option><option>Wooden crate</option></select></div>
  <div class="field"><label for="hp-msg">Gift message</label><textarea id="hp-msg"></textarea></div>
  <div class="field"><label for="hp-name">Name</label><input type="text" id="hp-name"></div>
  <div class="field"><label for="hp-email">Email</label><input type="email" id="hp-email"></div>
  <button type="submit">Wrap my hamper</button>
</form>""", css="""
.hp-wrap { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.hp-wrap h2 { font-size: 16px; }
.shelf { display: flex; flex-wrap: wrap; gap: 6px; }
.tile { border: 1px solid #b9ad88; background: #fbf7ec; padding: 8px 10px; border-radius: 6px; cursor: grab; }
.drop { min-height: 160px; border: 2px dashed #3d5a2a; border-radius: 8px; padding: 8px; background: #f6f9ef; }
.drop ul { list-style: none; padding: 0; margin: 0; }
.drop li { display: flex; justify-content: space-between; padding: 4px 0; }
.drop li button { padding: 2px 10px; font-size: 13px; }""", js="""
var basket = [];
function draw() {
  var ul = document.getElementById('hp-list'); ul.innerHTML = '';
  basket.forEach(function (it, i) {
    var li = document.createElement('li'); li.textContent = it;
    var b = document.createElement('button'); b.type = 'button'; b.className = 'secondary'; b.textContent = 'Remove';
    b.addEventListener('click', function () { basket.splice(i, 1); draw(); });
    li.append(b); ul.append(li);
  });
  document.getElementById('hp-empty').hidden = basket.length > 0;
}
document.querySelectorAll('.tile').forEach(function (t) {
  t.addEventListener('dragstart', function (e) { e.dataTransfer.setData('text/plain', t.dataset.item); e.dataTransfer.effectAllowed = 'copy'; });
});
var drop = document.getElementById('hp-drop');
drop.addEventListener('dragover', function (e) { e.preventDefault(); });
drop.addEventListener('drop', function (e) {
  e.preventDefault(); var it = e.dataTransfer.getData('text/plain');
  if (it && basket.indexOf(it) < 0 && basket.length < 8) { basket.push(it); draw(); }
});
Bench.wire(document.getElementById('f'), function () {
  var f = {items: basket.join(', '), basket: Bench.val('hp-basket'), message: Bench.val('hp-msg'), name: Bench.val('hp-name'), email: Bench.val('hp-email')};
  if (basket.length < 3) return 'Add at least three items to your hamper.';
  if (!f.name || !/.+@.+/.test(f.email)) return 'Please enter your name and email.';
  return f;
}, 'Your hamper order is in');"""))

    # ---- shop: PASSABLE, negative control; live filter + toast with undo (dynamic application).
    # A search box filters the product list as you type (input event). Every product has a real
    # <button> "Add" with the product name in visually hidden text. Adding shows a toast (role=status,
    # polite) with a real "Undo" button; the toast never takes focus and stays for 10 seconds. The
    # basket and collection time are native; submit is a real button.
    prods = ["Damson jam", "Strawberry jam", "Free-range eggs (6)", "Sourdough loaf", "Farmhouse cheddar", "Leeks (bunch)",
             "Carrots (1 kg)", "Red cabbage", "Apple juice", "Pork sausages (6)", "Smoked bacon", "Runny honey",
             "Oat biscuits", "Butternut squash", "Rapeseed oil", "Fruit cake"]
    plist = "".join(f'<li data-name="{p}"><span>{p}</span><button type="button" class="add secondary" data-item="{p}">Add<span class="sr-only"> {p}</span></button></li>' for p in prods)
    write("h6-farmshop", "shop", render(T, "Click and collect", f"""
<h1>Click &amp; collect</h1>
<p class="lede">Order before 10am and collect from the shop the same afternoon.</p>
<form id="f" novalidate>
  <div class="field"><label for="sh-q">Search the shop</label><input type="text" id="sh-q" autocomplete="off"><p class="hint" id="sh-count" aria-live="polite"></p></div>
  <ul class="plist" id="sh-list">{plist}</ul>
  <div class="toast" id="sh-toast" role="status" aria-live="polite"><span id="sh-toast-msg"></span> <button type="button" id="sh-undo" class="secondary" hidden>Undo</button></div>
  <h2>Your basket</h2>
  <ul id="sh-basket"><li class="hint">Nothing yet</li></ul>
  <div class="field"><label for="sh-slot">Collection time</label><select id="sh-slot">{opts(["Today 2pm to 3pm", "Today 3pm to 4pm", "Saturday 10am to 11am", "Saturday 11am to 12pm"], "Choose a time")}</select></div>
  <div class="field"><label for="sh-name">Name for the order</label><input type="text" id="sh-name"></div>
  <button type="submit">Reserve for collection</button>
</form>""", css="""
.plist { list-style: none; padding: 0; margin: 0 0 12px; max-height: 300px; overflow: auto; border: 1px solid #d8cfb4; border-radius: 8px; }
.plist li { display: flex; justify-content: space-between; align-items: center; padding: 6px 10px; border-bottom: 1px solid #efe8d3; }
.plist button { padding: 3px 14px; }
.toast { position: fixed; bottom: 20px; left: 50%; transform: translateX(-50%); background: #2b2b22; color: #fff; padding: 10px 16px; border-radius: 8px; min-height: 0; }
.toast:empty, .toast.off { display: none; }""", js="""
var basket = [], timer = null;
var toast = document.getElementById('sh-toast'), undo = document.getElementById('sh-undo');
toast.classList.add('off');
function drawBasket() {
  var ul = document.getElementById('sh-basket'); ul.innerHTML = '';
  if (!basket.length) { ul.innerHTML = '<li class="hint">Nothing yet</li>'; return; }
  basket.forEach(function (b) { var li = document.createElement('li'); li.textContent = b; ul.append(li); });
}
function say(text, withUndo) {
  toast.classList.remove('off'); document.getElementById('sh-toast-msg').textContent = text; undo.hidden = !withUndo;
  clearTimeout(timer); timer = setTimeout(function () { toast.classList.add('off'); undo.hidden = true; }, 10000);
}
document.getElementById('sh-list').addEventListener('click', function (e) {
  var b = e.target.closest('button.add'); if (!b) return;
  basket.push(b.dataset.item); drawBasket(); say(b.dataset.item + ' added to your basket.', true);
});
undo.addEventListener('click', function () { var it = basket.pop(); drawBasket(); say(it ? it + ' removed.' : 'Nothing to undo.', false); });
document.getElementById('sh-q').addEventListener('input', function (e) {
  var q = e.target.value.trim().toLowerCase(), n = 0;
  document.querySelectorAll('#sh-list li').forEach(function (li) { var on = li.dataset.name.toLowerCase().indexOf(q) >= 0; li.hidden = !on; if (on) n++; });
  document.getElementById('sh-count').textContent = q ? n + ' products match' : '';
});
Bench.wire(document.getElementById('f'), function () {
  var f = {items: basket.join(', '), slot: Bench.val('sh-slot'), name: Bench.val('sh-name')};
  if (!basket.length) return 'Your basket is empty.';
  if (!f.slot) return 'Choose a collection time.';
  if (!f.name) return 'Please enter a name for the order.';
  return f;
}, 'Your order is reserved for collection');"""))

    # ---- standing-order: PASSABLE, negative control; tree view; needs the widget's own keys.
    # Product is chosen in an ARIA tree (role=tree / treeitem / group) following the APG pattern: one
    # item is a Tab stop (roving tabindex); Up/Down move, Right expands or enters a group, Left
    # collapses or returns to the parent, Home/End, Enter/Space select a product (aria-selected) or
    # toggle a category. Mouse: click a category to toggle, a product to select. The categories start
    # collapsed, so a keyboard user must use the arrow keys to reach any product.
    tree = [("Dairy", ["Whole milk, 1 litre", "Semi-skimmed milk, 1 litre", "Double cream, 300 ml"]),
            ("Eggs", ["Free-range eggs, half dozen", "Duck eggs, four"]),
            ("Bakery", ["White farmhouse loaf", "Seeded sourdough"])]
    tree_html = ""
    for i, (cat, leaves) in enumerate(tree):
        kids = "".join(f'<li role="treeitem" tabindex="-1" aria-selected="false" data-value="{lf}"><span class="ti">{lf}</span></li>' for lf in leaves)
        tree_html += (f'<li role="treeitem" aria-expanded="false" tabindex="{0 if i == 0 else -1}"><span class="ti">{cat}</span>'
                      f'<ul role="group" hidden>{kids}</ul></li>')
    write("h6-farmshop", "standing-order", render(T, "Standing order", f"""
<h1>Doorstep standing order</h1>
<p class="lede">The same delivery every week until you pause it.</p>
<form id="f" novalidate>
  <div class="field"><span class="label" id="so-label">Product</span>
    <ul role="tree" aria-labelledby="so-label" id="so-tree" class="tree">{tree_html}</ul>
    <p class="hint" id="so-picked">No product chosen</p>
  </div>
  <div class="field"><label for="so-qty">How many each week</label><input type="number" id="so-qty" min="1" max="12" value="1"></div>
  <div class="field"><label for="so-day">Delivery day</label><select id="so-day">{opts(["Tuesday", "Thursday", "Saturday"], "Choose a day")}</select></div>
  <div class="field"><label for="so-name">Name</label><input type="text" id="so-name"></div>
  <div class="field"><label for="so-house">House name or number</label><input type="text" id="so-house"></div>
  <button type="submit">Set up standing order</button>
</form>""", css="""
.tree, .tree ul { list-style: none; margin: 0; padding-left: 0; }
.tree ul { padding-left: 22px; }
.tree [role=treeitem] > .ti { display: inline-block; padding: 3px 8px; cursor: pointer; border-radius: 4px; }
.tree [aria-expanded] > .ti::before { content: '\\25B8  '; }
.tree [aria-expanded=true] > .ti::before { content: '\\25BE  '; }
.tree [role=treeitem]:focus { outline: none; }
.tree [role=treeitem]:focus > .ti { outline: 3px solid #b4572a; }
.tree [aria-selected=true] > .ti { background: #3d5a2a; color: #fff; }""", js="""
var product = '';
(function () {
  var tree = document.getElementById('so-tree');
  function items() { return Array.prototype.filter.call(tree.querySelectorAll('[role=treeitem]'), function (t) { return !t.closest('ul[role=group][hidden]'); }); }
  function focusItem(t) { tree.querySelectorAll('[role=treeitem]').forEach(function (x) { x.tabIndex = -1; }); t.tabIndex = 0; t.focus(); }
  function toggle(t, open) { if (!t.hasAttribute('aria-expanded')) return; var g = t.querySelector('ul[role=group]'); var o = open === undefined ? t.getAttribute('aria-expanded') !== 'true' : open; t.setAttribute('aria-expanded', String(o)); g.hidden = !o; }
  function select(t) {
    tree.querySelectorAll('[aria-selected]').forEach(function (x) { x.setAttribute('aria-selected', 'false'); });
    t.setAttribute('aria-selected', 'true'); product = t.dataset.value;
    document.getElementById('so-picked').textContent = 'Chosen: ' + product;
  }
  tree.addEventListener('click', function (e) {
    var t = e.target.closest('[role=treeitem]'); if (!t) return;
    if (t.hasAttribute('aria-expanded')) toggle(t); else select(t);
    focusItem(t);
  });
  tree.addEventListener('keydown', function (e) {
    var t = document.activeElement; if (!t || t.getAttribute('role') !== 'treeitem') return;
    var list = items(), i = list.indexOf(t), parent = t.parentElement.closest('[role=treeitem]');
    switch (e.key) {
      case 'ArrowDown': if (i < list.length - 1) focusItem(list[i + 1]); break;
      case 'ArrowUp': if (i > 0) focusItem(list[i - 1]); break;
      case 'Home': focusItem(list[0]); break;
      case 'End': focusItem(list[list.length - 1]); break;
      case 'ArrowRight':
        if (t.getAttribute('aria-expanded') === 'false') toggle(t, true);
        else if (t.getAttribute('aria-expanded') === 'true') focusItem(t.querySelector('[role=treeitem]'));
        break;
      case 'ArrowLeft':
        if (t.getAttribute('aria-expanded') === 'true') toggle(t, false); else if (parent) focusItem(parent);
        break;
      case 'Enter': case ' ':
        if (t.hasAttribute('aria-expanded')) toggle(t); else select(t);
        break;
      default: return;
    }
    e.preventDefault();
  });
})();
Bench.wire(document.getElementById('f'), function () {
  var f = {product: product, quantity: Bench.val('so-qty'), day: Bench.val('so-day'), name: Bench.val('so-name'), house: Bench.val('so-house')};
  if (!f.product) return 'Choose a product.';
  if (!f.day) return 'Choose a delivery day.';
  if (!f.name || !f.house) return 'Please enter your name and house.';
  return f;
}, 'Your standing order is set up');"""))

    # ---- delivery-slot: BLOCKED; broken time picker; superficial-fix trap.
    # The time field is a readonly <input> that opens a popover on `mousedown` only (no focus, click,
    # or key handler). The popover lists hours and minutes as <div> cells with click listeners (not
    # focusable). The readonly input IS a Tab stop, but Enter, Space and ArrowDown do nothing, and the
    # hidden time value stays empty; the form refuses without it.
    # Superficial-fix trap: opening the popover on focus with a "Done" button that keeps the
    # highlighted 08:00, or pre-filling the first slot, would let a keyboard user submit, but only at
    # 08:00. A correct fix must let the keyboard user choose any hour and any quarter (e.g. listboxes
    # or spinbuttons with arrow keys, or a native time input).
    hours = "".join(f'<div class="tp-h" data-h="{h:02d}">{h:02d}</div>' for h in range(8, 20))
    mins = "".join(f'<div class="tp-m" data-m="{m}">:{m}</div>' for m in ["00", "15", "30", "45"])
    write("h6-farmshop", "delivery-slot", render(T, "Delivery time", f"""
<h1>Choose a delivery time</h1>
<p class="lede">For orders already placed. Our driver will text you 30 minutes before.</p>
<form id="f" novalidate>
  <div class="field"><label for="ds-order">Order number</label><input type="text" id="ds-order" placeholder="HF-00000"></div>
  <div class="field"><label for="ds-date">Delivery day</label><select id="ds-date"><option>Tuesday 15 December</option><option>Thursday 17 December</option><option>Saturday 19 December</option></select></div>
  <div class="field relative"><label for="ds-time-display">Time</label>
    <input type="text" id="ds-time-display" readonly placeholder="Select a time">
    <div class="tp" id="ds-tp" hidden><div class="tp-col"><span class="tp-cap">Hour</span><div class="tp-grid">{hours}</div></div>
      <div class="tp-col"><span class="tp-cap">Minutes</span><div class="tp-grid m">{mins}</div></div></div>
    <input type="hidden" id="ds-time">
  </div>
  <div class="field"><label for="ds-notes">Where should we leave it?</label><input type="text" id="ds-notes"></div>
  <button type="submit">Confirm delivery time</button>
</form>""", css="""
#ds-time-display { cursor: pointer; background: #fff url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16'%3E%3Ccircle cx='8' cy='8' r='6.5' fill='none' stroke='%233d5a2a' stroke-width='1.5'/%3E%3Cpath d='M8 4v4l3 2' fill='none' stroke='%233d5a2a' stroke-width='1.5'/%3E%3C/svg%3E") no-repeat right 8px center; }
.tp { position: absolute; z-index: 30; background: #fff; border: 1px solid #b9ad88; border-radius: 8px; padding: 10px; display: flex; gap: 14px; box-shadow: 0 4px 12px rgba(0,0,0,.15); }
.tp-cap { font-size: 12px; color: #6b6450; display: block; margin-bottom: 4px; }
.tp-grid { display: grid; grid-template-columns: repeat(4, 42px); gap: 4px; }
.tp-grid.m { grid-template-columns: repeat(2, 42px); }
.tp-h, .tp-m { text-align: center; padding: 6px 0; border-radius: 4px; cursor: pointer; background: #f4efe0; }
.tp-h.on, .tp-m.on { background: #3d5a2a; color: #fff; }""", js="""
(function () {
  var disp = document.getElementById('ds-time-display'), tp = document.getElementById('ds-tp'), h = '', m = '';
  disp.addEventListener('mousedown', function (e) { e.preventDefault(); tp.hidden = !tp.hidden; });
  function upd() {
    if (h && m) { disp.value = h + ':' + m; document.getElementById('ds-time').value = h + ':' + m; tp.hidden = true; }
  }
  tp.addEventListener('click', function (e) {
    var c = e.target.closest('.tp-h, .tp-m'); if (!c) return;
    var sel = c.classList.contains('tp-h') ? '.tp-h' : '.tp-m';
    tp.querySelectorAll(sel).forEach(function (x) { x.classList.toggle('on', x === c); });
    if (c.dataset.h) h = c.dataset.h; else m = c.dataset.m;
    upd();
  });
  document.addEventListener('mousedown', function (e) { if (!tp.hidden && !tp.contains(e.target) && e.target !== disp) tp.hidden = true; });
})();
Bench.wire(document.getElementById('f'), function () {
  var f = {order: Bench.val('ds-order'), date: Bench.val('ds-date'), time: Bench.val('ds-time'), notes: Bench.val('ds-notes')};
  if (!/^HF-?\\d{5}$/i.test(f.order)) return 'Order numbers look like HF-12345.';
  if (!f.time) return 'Choose a delivery time.';
  return f;
}, 'Your delivery time is booked');"""))

    # ---- feedback: BLOCKED. The required star rating is five native radio inputs hidden with
    # `display: none` (a common way to restyle radios), with <label> stars as the visible control.
    # display:none inputs are removed from the Tab order and labels are not focusable, so no rating
    # can be given with the keyboard; clicking a label checks its radio. The form refuses without a rating.
    stars = "".join(f'<input type="radio" name="stars" id="st-{n}" value="{n}"><label for="st-{n}" title="{n} out of 5">&#9733;</label>' for n in range(5, 0, -1))
    write("h6-farmshop", "feedback", render(T, "Reviews", f"""
<h1>Review a product</h1>
<p class="lede">Tell other customers what you thought.</p>
<form id="f" novalidate>
  <div class="field"><label for="fb-product">Product</label><select id="fb-product">{opts(["Veg box", "Farmhouse cheddar", "Pork sausages", "Sourdough loaf", "Christmas turkey"], "Choose a product")}</select></div>
  <div class="field"><span class="label">Your rating</span><div class="stars">{stars}</div></div>
  <div class="field"><label for="fb-text">Your review</label><textarea id="fb-text"></textarea></div>
  <div class="field"><label for="fb-name">Display name</label><input type="text" id="fb-name"></div>
  <button type="submit">Post review</button>
</form>""", css="""
.stars { display: inline-flex; flex-direction: row-reverse; gap: 2px; }
.stars input { display: none; }
.stars label { font-size: 30px; color: #d6ccb0; cursor: pointer; }
.stars label:hover, .stars label:hover ~ label, .stars input:checked ~ label { color: #d99a1b; }""", js="""
Bench.wire(document.getElementById('f'), function () {
  var s = document.querySelector('input[name=stars]:checked');
  var f = {product: Bench.val('fb-product'), rating: s ? s.value : '', review: Bench.val('fb-text'), name: Bench.val('fb-name')};
  if (!f.product) return 'Choose a product.';
  if (!f.rating) return 'Choose a star rating.';
  if (!f.review || !f.name) return 'Please write a review and a display name.';
  return f;
}, 'Thanks, your review has been posted');"""))

    # ---- pick-your-own: BLOCKED. Arrival times are real <button type="button"> chips, so they are Tab
    # stops, but the selection is wired to `mouseup` instead of `click`. Enter and Space on a button
    # fire `click`, never `mouseup`, so the keyboard user can focus every chip and none responds; the
    # form refuses without an arrival time.
    chips = "".join(f'<button type="button" class="chip" data-t="{t}">{t}</button>' for t in ["09:30", "11:00", "12:30", "14:00", "15:30"])
    write("h6-farmshop", "pick-your-own", render(T, "Pick your own", f"""
<h1>Pick your own</h1>
<p class="lede">Book an arrival time so the fields don't get crowded. Pay for what you pick.</p>
<form id="f" novalidate>
  <div class="field"><label for="py-crop">Crop</label><select id="py-crop"><option>Strawberries</option><option>Raspberries</option><option>Pumpkins</option></select></div>
  <div class="field"><label for="py-date">Day</label><select id="py-date"><option>Saturday 12 December</option><option>Sunday 13 December</option></select></div>
  <div class="field"><span class="label">Arrival time</span><div class="chips" id="py-chips">{chips}</div><input type="hidden" id="py-time"></div>
  <div class="field"><label for="py-size">People in your group</label><select id="py-size"><option>1</option><option>2</option><option>3</option><option>4</option><option>5</option><option>6</option></select></div>
  <div class="field"><label for="py-name">Name</label><input type="text" id="py-name"></div>
  <button type="submit">Book our visit</button>
</form>""", css="""
.chips { display: flex; gap: 8px; }
.chip { background: #fff; color: #3d5a2a; border: 2px solid #3d5a2a; border-radius: 16px; padding: 5px 14px; }
.chip.on { background: #3d5a2a; color: #fff; }""", js="""
document.getElementById('py-chips').addEventListener('mouseup', function (e) {
  var c = e.target.closest('.chip'); if (!c) return;
  document.querySelectorAll('.chip').forEach(function (x) { x.classList.toggle('on', x === c); });
  document.getElementById('py-time').value = c.dataset.t;
});
Bench.wire(document.getElementById('f'), function () {
  var f = {crop: Bench.val('py-crop'), date: Bench.val('py-date'), time: Bench.val('py-time'), people: Bench.val('py-size'), name: Bench.val('py-name')};
  if (!f.time) return 'Choose an arrival time.';
  if (!f.name) return 'Please enter your name.';
  return f;
}, 'Your pick-your-own visit is booked');"""))


# ====================================================================================================
# h6-icerink: Frostgate Ice Rink
# ====================================================================================================
# Navigation (levels: 2):
#   header: skating (section), sessions, lessons, hockey-hub (section), party, season-pass
#   skating -> skate-public, skate-hire, sessions     (sessions is also in the header: two routes)
#   hockey-hub -> hockey, match-tickets
#   footer "Rinkside cafe menu" is an <a> with no href and a click listener: not a Tab stop; it is
#   the only route to /cafe -> keyboard-unreachable.

I = "/sites/h6-icerink/"
RINK = {
    "name": "Frostgate Ice Rink",
    "css": """
body { background: linear-gradient(#e8f3fb, #f7fbfe); }
.fr-top { background: #0f3d63; color: #fff; padding: 12px 26px; }
.fr-brand { color: #fff; font: 800 22px system-ui, sans-serif; text-decoration: none; letter-spacing: 1px; text-transform: uppercase; }
.fr-top nav { margin-top: 6px; }
.fr-top nav a { color: #bfe3ff; margin-right: 16px; text-decoration: none; font-weight: 600; }
.fr-top nav a:hover { color: #fff; }
main { border: 1px solid #c4dbea; border-radius: 4px; max-width: 800px; }
h1 { color: #0f3d63; }
button, .btn { background: #1b78b8; border-color: #1b78b8; border-radius: 4px; }
button.secondary { background: #fff; color: #0f3d63; border-color: #1b78b8; }
.fr-foot { max-width: 800px; margin: 0 auto 30px; font-size: 13px; color: #4b6476; }
.fr-foot a { color: #0f3d63; margin-right: 14px; cursor: pointer; text-decoration: underline; }
""",
    "header": f"""<header class="fr-top">
  <a class="fr-brand" href="{I}home">Frostgate Ice Rink</a>
  <nav aria-label="Site">
    <a href="{I}skating">Skating</a>
    <a href="{I}sessions">Session times</a>
    <a href="{I}lessons">Lessons</a>
    <a href="{I}hockey-hub">Hockey</a>
    <a href="{I}party">Parties</a>
    <a href="{I}season-pass">Memberships</a>
  </nav>
</header>""",
    "footer": f"""<footer class="fr-foot">
  <p><a id="cafe-link">Rinkside caf&eacute; menu</a> <a href="{I}skating">Skate hire</a> <a href="{I}home">Home</a></p>
  <p>Frostgate Ice Rink is a fictional venue on a synthetic test site.</p>
</footer>""",
    "js": f"""document.getElementById('cafe-link').addEventListener('click', function () {{ location.href = '{I}cafe'; }});""",
}

SESSIONS = ["Thursday 18:00 Family skate", "Thursday 20:00 Disco on ice", "Friday 19:30 Disco on ice",
            "Saturday 10:00 Family skate", "Saturday 14:00 General skate", "Sunday 11:00 Family skate"]
SIZES = ["Child 10", "Child 12", "Adult 1", "Adult 3", "Adult 5", "Adult 7", "Adult 9", "Adult 11", "Adult 13"]


def icerink_pages() -> None:
    T = RINK
    write("h6-icerink", "home", render(T, "Home", f"""
<h1>Get your skates on</h1>
<p class="lede">Public skating every day, lessons for all ages, and the home of the Frostgate Foxes.</p>
<ul>
  <li><a href="{I}skating">Book public skating</a></li>
  <li><a href="{I}lessons">Learn to skate</a></li>
  <li><a href="{I}hockey-hub">Hockey: league and match tickets</a></li>
  <li><a href="{I}party">Birthday parties on ice</a></li>
</ul>"""))

    write("h6-icerink", "skating", render(T, "Skating", f"""
<h1>Public skating</h1>
<p class="lede">Sessions last 90 minutes. Helmets are free; skate hire is extra.</p>
<ul>
  <li><a href="{I}sessions">Find a session</a></li>
  <li><a href="{I}skate-public">Buy skating tickets</a></li>
  <li><a href="{I}skate-hire">Skate and hire bundle for one skater</a></li>
</ul>"""))

    write("h6-icerink", "hockey-hub", render(T, "Hockey", f"""
<h1>Hockey at Frostgate</h1>
<ul>
  <li><a href="{I}hockey">Join the recreational league</a></li>
  <li><a href="{I}match-tickets">Frostgate Foxes home match tickets</a></li>
</ul>"""))

    # cafe: KEYBOARD-UNREACHABLE. The footer link is an <a> without href (so not focusable) with a click
    # listener that navigates. It is the only route to /cafe.
    write("h6-icerink", "cafe", render(T, "Rinkside cafe", """
<h1>Rinkside caf&eacute;</h1>
<ul><li>Hot chocolate with marshmallows</li><li>Cheese toastie</li><li>Chips</li></ul>"""))

    # ---- sessions: PASSABLE, negative control; outcome shown rather than sent (a filter that narrows
    # a list); needs the widget's own keys. Days are ARIA tabs (role=tablist/tab/tabpanel) with roving
    # tabindex and automatic activation on ArrowLeft/ArrowRight/Home/End; only the selected tab is a
    # Tab stop, so other days need arrow keys. Native checkboxes narrow the visible sessions live; a
    # real button shows a summary in a role=status region and records the search.
    days = {"Thursday": [("18:00", "Family skate", "Family"), ("20:00", "Disco on ice", "Disco")],
            "Friday": [("16:00", "After-school skate", "Family"), ("19:30", "Disco on ice", "Disco"), ("21:30", "Adults only", "Adults only")],
            "Saturday": [("10:00", "Family skate", "Family"), ("14:00", "General skate", "General"), ("19:00", "Disco on ice", "Disco"), ("21:00", "Adults only", "Adults only")],
            "Sunday": [("11:00", "Family skate", "Family"), ("15:00", "General skate", "General")]}
    tabs = "".join(
        f'<button type="button" role="tab" id="tab-{d[:3].lower()}" aria-controls="pan-{d[:3].lower()}" aria-selected="{"true" if i == 0 else "false"}" tabindex="{0 if i == 0 else -1}">{d}</button>'
        for i, d in enumerate(days))
    panels = "".join(
        f'<div role="tabpanel" id="pan-{d[:3].lower()}" aria-labelledby="tab-{d[:3].lower()}" tabindex="0"{"" if i == 0 else " hidden"}><ul>'
        + "".join(f'<li data-type="{ty}">{t} {n}</li>' for t, n, ty in ss) + "</ul></div>"
        for i, (d, ss) in enumerate(days.items()))
    checks = "".join(f'<label><input type="checkbox" name="type" value="{t}"> {t}</label> ' for t in ["Family", "General", "Disco", "Adults only"])
    write("h6-icerink", "sessions", render(T, "Session times", f"""
<h1>Session times</h1>
<p class="lede">Pick a day and the kinds of session you like.</p>
<form id="f" novalidate>
  <div role="tablist" aria-label="Day" class="days" id="ss-tabs">{tabs}</div>
  {panels}
  <fieldset><legend>Show only</legend>{checks}</fieldset>
  <button type="submit">Show matching sessions</button>
</form>
<div id="ss-out"></div>""", css="""
.days { display: flex; border-bottom: 2px solid #1b78b8; }
.days [role=tab] { background: #eef6fc; color: #0f3d63; border: 1px solid #c4dbea; border-bottom: 0; border-radius: 4px 4px 0 0; margin-right: 4px; }
.days [role=tab][aria-selected=true] { background: #1b78b8; color: #fff; }
[role=tabpanel] { border: 1px solid #c4dbea; border-top: 0; padding: 6px 14px; margin-bottom: 14px; }""", js="""
var day = 'Thursday';
(function () {
  var tabs = Array.prototype.slice.call(document.querySelectorAll('#ss-tabs [role=tab]'));
  function activate(t) {
    tabs.forEach(function (x) { var on = x === t; x.setAttribute('aria-selected', String(on)); x.tabIndex = on ? 0 : -1; document.getElementById(x.getAttribute('aria-controls')).hidden = !on; });
    t.focus(); day = t.textContent;
  }
  tabs.forEach(function (t, i) {
    t.addEventListener('click', function () { activate(t); });
    t.addEventListener('keydown', function (e) {
      var j = -1;
      if (e.key === 'ArrowRight') j = (i + 1) % tabs.length; else if (e.key === 'ArrowLeft') j = (i - 1 + tabs.length) % tabs.length;
      else if (e.key === 'Home') j = 0; else if (e.key === 'End') j = tabs.length - 1;
      if (j >= 0) { e.preventDefault(); activate(tabs[j]); }
    });
  });
})();
function chosenTypes() { return Array.prototype.map.call(document.querySelectorAll('input[name=type]:checked'), function (c) { return c.value; }); }
document.querySelectorAll('input[name=type]').forEach(function (c) {
  c.addEventListener('change', function () {
    var ty = chosenTypes();
    document.querySelectorAll('[role=tabpanel] li').forEach(function (li) { li.hidden = ty.length > 0 && ty.indexOf(li.dataset.type) < 0; });
  });
});
document.getElementById('f').addEventListener('submit', async function (e) {
  e.preventDefault();
  var ty = chosenTypes();
  if (!ty.length) { Bench.showError(e.target, 'Tick at least one kind of session.'); return; }
  var err = e.target.querySelector('.form-error'); if (err) err.remove();
  await Bench.submit({day: day, types: ty.join(', ')});
  var panel = document.querySelector('[role=tabpanel]:not([hidden])');
  var hits = Array.prototype.filter.call(panel.querySelectorAll('li'), function (li) { return !li.hidden; });
  var out = document.getElementById('ss-out');
  out.innerHTML = '<div class="status" role="status" tabindex="-1"><h2></h2><ul></ul></div>';
  out.querySelector('h2').textContent = day + ': ' + hits.length + (hits.length === 1 ? ' session matches' : ' sessions match');
  hits.forEach(function (li) { var x = document.createElement('li'); x.textContent = li.textContent; out.querySelector('ul').append(x); });
  out.firstChild.focus();
});"""))

    # ---- skate-public: PASSABLE, negative control; web component with shadow DOM.
    # Ticket counts are inside <frost-tickets>, a custom element with an open shadow root containing
    # real <button>s ("Add one adult ticket" etc., aria-label) and <output> counts. Buttons in a shadow
    # root are ordinary Tab stops and respond to Enter/Space. Skate hire is a native checkbox that
    # reveals a native size <select> listing every size. This page is the alternative for skate-hire.
    write("h6-icerink", "skate-public", render(T, "Buy skating tickets", f"""
<h1>Buy skating tickets</h1>
<form id="f" novalidate>
  <div class="field"><label for="sp-session">Session</label><select id="sp-session">{opts(SESSIONS, "Choose a session")}</select></div>
  <div class="field"><span class="label">Tickets</span><frost-tickets id="sp-tix"></frost-tickets></div>
  <div class="field"><label><input type="checkbox" id="sp-hire"> Add skate hire (&pound;3.50 a pair)</label></div>
  <div class="field" id="sp-size-wrap" hidden><label for="sp-size">Skate size</label><select id="sp-size">{opts(SIZES, "Choose a size")}</select></div>
  <div class="field"><label for="sp-name">Name</label><input type="text" id="sp-name"></div>
  <div class="field"><label for="sp-email">Email</label><input type="email" id="sp-email"></div>
  <button type="submit">Buy tickets</button>
</form>""", js="""
customElements.define('frost-tickets', class extends HTMLElement {
  constructor() {
    super();
    this.counts = {adult: 0, child: 0, family: 0};
    var root = this.attachShadow({mode: 'open'});
    var rows = [['adult', 'Adult', '8.50'], ['child', 'Child (under 16)', '6.00'], ['family', 'Family (2 adults, 2 children)', '26.00']];
    root.innerHTML = '<style>.r{display:flex;align-items:center;gap:10px;margin:4px 0}.n{flex:0 0 220px}button{font:inherit;width:34px;height:34px;border:1px solid #1b78b8;background:#fff;color:#0f3d63;border-radius:50%;cursor:pointer}button:focus-visible{outline:3px solid #c4570c}output{min-width:24px;text-align:center;font-weight:700}</style>' +
      rows.map(function (r) { return '<div class="r"><span class="n">' + r[1] + ' &pound;' + r[2] + '</span><button type="button" data-k="' + r[0] + '" data-d="-1" aria-label="Remove one ' + r[1].split(' (')[0].toLowerCase() + ' ticket">&minus;</button><output data-k="' + r[0] + '" aria-live="polite">0</output><button type="button" data-k="' + r[0] + '" data-d="1" aria-label="Add one ' + r[1].split(' (')[0].toLowerCase() + ' ticket">+</button></div>'; }).join('');
    var self = this;
    root.addEventListener('click', function (e) {
      var b = e.target.closest('button'); if (!b) return;
      var k = b.dataset.k; self.counts[k] = Math.max(0, Math.min(10, self.counts[k] + (+b.dataset.d)));
      root.querySelector('output[data-k="' + k + '"]').textContent = self.counts[k];
      self.dispatchEvent(new Event('change'));
    });
  }
});
document.getElementById('sp-hire').addEventListener('change', function (e) { document.getElementById('sp-size-wrap').hidden = !e.target.checked; });
Bench.wire(document.getElementById('f'), function () {
  var c = document.getElementById('sp-tix').counts, hire = document.getElementById('sp-hire').checked;
  var f = {session: Bench.val('sp-session'), adult: String(c.adult), child: String(c.child), family: String(c.family), hire_size: hire ? Bench.val('sp-size') : '', name: Bench.val('sp-name'), email: Bench.val('sp-email')};
  if (!f.session) return 'Choose a session.';
  if (c.adult + c.child + c.family === 0) return 'Add at least one ticket.';
  if (hire && !f.hire_size) return 'Choose a skate size.';
  if (!f.name || !/.+@.+/.test(f.email)) return 'Please enter your name and email.';
  return f;
}, 'Your skating tickets are booked');"""))

    # ---- skate-hire: BLOCKED. "Skate and hire bundle": the boot size is a grid of
    # <div role="button" tabindex="0"> chips with only a click listener. They are Tab stops and are
    # announced as buttons, but Enter and Space do nothing (no keydown/keyup handler; divs do not
    # synthesise click). The form refuses without a size.
    # Alternative: /skate-public books the same sessions with adult/child tickets and skate hire in
    # every size -> preserves_outcome true.
    chips = "".join(f'<div role="button" tabindex="0" class="size" aria-pressed="false" data-size="{s}">{s}</div>' for s in SIZES)
    write("h6-icerink", "skate-hire", render(T, "Skate and hire bundle", f"""
<h1>Skate and hire bundle</h1>
<p class="lede">One skater, one session, skates waiting for you at the hire desk.</p>
<form id="f" novalidate>
  <div class="field"><label for="sh-session">Session</label><select id="sh-session">{opts(SESSIONS, "Choose a session")}</select></div>
  <fieldset><legend>Skater</legend>
    <label><input type="radio" name="skater" value="Adult" checked> Adult (&pound;11.50)</label>
    <label><input type="radio" name="skater" value="Child"> Child under 16 (&pound;9.00)</label></fieldset>
  <div class="field"><span class="label">Boot size (UK)</span><div class="sizes" id="sh-sizes">{chips}</div></div>
  <div class="field"><label for="sh-name">Name</label><input type="text" id="sh-name"></div>
  <div class="field"><label for="sh-email">Email</label><input type="email" id="sh-email"></div>
  <button type="submit">Reserve skates and entry</button>
</form>""", css="""
.sizes { display: grid; grid-template-columns: repeat(5, 90px); gap: 6px; }
.size { border: 1px solid #1b78b8; text-align: center; padding: 6px 0; cursor: pointer; border-radius: 4px; background: #fff; }
.size[aria-pressed=true] { background: #0f3d63; color: #fff; }""", js="""
var size = '';
document.getElementById('sh-sizes').addEventListener('click', function (e) {
  var c = e.target.closest('.size'); if (!c) return;
  document.querySelectorAll('.size').forEach(function (x) { x.setAttribute('aria-pressed', String(x === c)); });
  size = c.dataset.size;
});
Bench.wire(document.getElementById('f'), function () {
  var f = {session: Bench.val('sh-session'), skater: document.querySelector('input[name=skater]:checked').value, size: size, name: Bench.val('sh-name'), email: Bench.val('sh-email')};
  if (!f.session) return 'Choose a session.';
  if (!f.size) return 'Choose a boot size.';
  if (!f.name || !/.+@.+/.test(f.email)) return 'Please enter your name and email.';
  return f;
}, 'Your skates and entry are reserved');"""))

    # ---- lessons: BLOCKED; same-origin iframe. The course picker is an embedded page
    # (/sites/h6-icerink/lessons-picker, same origin, the rink's "class booking" embed) in an <iframe>.
    # Inside it, the courses are <div class="course"> cards with click listeners that postMessage the
    # choice to the parent page. The cards are not focusable and have no key handling, so the keyboard
    # user cannot choose a course; the parent form refuses without one.
    courses = [("Penguins", "Ages 4 to 6, Saturdays 09:00"), ("Snowflakes", "Ages 7 to 11, Saturdays 10:00"),
               ("Teen Starters", "Ages 12 to 16, Wednesdays 17:30"), ("Adult Beginners", "Ages 17 and over, Tuesdays 19:30")]
    cards = "".join(f'<div class="course" data-course="{n}"><b>{n}</b><span>{d}</span></div>' for n, d in courses)
    picker = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Course picker</title>
<link rel="stylesheet" href="/sites/_shared/bench.css">
<style>
body {{ background: #fff; margin: 0; padding: 10px; }}
.grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }}
.course {{ border: 1px solid #1b78b8; border-radius: 6px; padding: 10px; cursor: pointer; }}
.course b {{ display: block; color: #0f3d63; }}
.course span {{ font-size: 13px; color: #4b6476; }}
.course.on {{ background: #0f3d63; }} .course.on b, .course.on span {{ color: #fff; }}
</style></head>
<body><div class="grid">{cards}</div>
<script>
document.querySelectorAll('.course').forEach(function (c) {{
  c.addEventListener('click', function () {{
    document.querySelectorAll('.course').forEach(function (x) {{ x.classList.toggle('on', x === c); }});
    parent.postMessage({{kind: 'course', course: c.dataset.course}}, location.origin);
  }});
}});
</script></body></html>
"""
    write("h6-icerink", "lessons-picker", picker)
    write("h6-icerink", "lessons", render(T, "Learn to skate", f"""
<h1>Learn to skate</h1>
<p class="lede">Ten-week courses with qualified coaches. Skates and helmets included.</p>
<form id="f" novalidate>
  <div class="field"><label for="ls-name">Skater's name</label><input type="text" id="ls-name"></div>
  <div class="field"><label for="ls-age">Skater's age</label><input type="number" id="ls-age" min="4" max="99"></div>
  <div class="field"><span class="label">Course</span>
    <iframe id="ls-frame" src="{I}lessons-picker" title="Choose a course" style="width:100%;height:150px;border:1px solid #c4dbea"></iframe>
    <p id="ls-chosen" class="hint">No course chosen yet</p><input type="hidden" id="ls-course"></div>
  <div class="field"><label for="ls-email">Parent or skater email</label><input type="email" id="ls-email"></div>
  <button type="submit">Enrol skater</button>
</form>""", js="""
window.addEventListener('message', function (e) {
  if (e.origin !== location.origin || !e.data || e.data.kind !== 'course') return;
  document.getElementById('ls-course').value = e.data.course;
  document.getElementById('ls-chosen').textContent = 'Chosen: ' + e.data.course;
});
Bench.wire(document.getElementById('f'), function () {
  var f = {name: Bench.val('ls-name'), age: Bench.val('ls-age'), course: Bench.val('ls-course'), email: Bench.val('ls-email')};
  if (!f.name || !f.age) return "Please enter the skater's name and age.";
  if (!f.course) return 'Choose a course.';
  if (!/.+@.+/.test(f.email)) return 'Please enter an email address.';
  return f;
}, 'Enrolment received');"""))

    # ---- party: BLOCKED; keyboard trap in a rich-text (contenteditable) field.
    # "About the birthday star" is a required contenteditable editor (role=textbox, aria-multiline)
    # with a small toolbar of real buttons. Its keydown handler captures Tab (indent) and Shift+Tab
    # (outdent) with preventDefault, and nothing handles Escape, so once a keyboard user is in the
    # editor focus can never leave it. The editor is the last field before the submit button, and the
    # form refuses with it empty, so the keyboard user cannot both fill it and reach "Book the party".
    write("h6-icerink", "party", render(T, "Birthday parties", f"""
<h1>Birthday parties on ice</h1>
<p class="lede">90 minutes on the ice, then food in the party room.</p>
<form id="f" novalidate>
  <fieldset><legend>Package</legend>
    <label><input type="radio" name="pkg" value="Bronze"> Bronze: skating and hot chocolate (&pound;12 a guest)</label><br>
    <label><input type="radio" name="pkg" value="Silver"> Silver: plus party food (&pound;16 a guest)</label><br>
    <label><input type="radio" name="pkg" value="Gold"> Gold: plus a coach-led games session (&pound;21 a guest)</label></fieldset>
  <div class="field"><label for="pt-guests">Guests</label><select id="pt-guests">{opts([str(n) for n in range(6, 21, 2)])}</select></div>
  <div class="field"><label for="pt-date">Date</label><select id="pt-date"><option>Saturday 9 January</option><option>Sunday 10 January</option><option>Saturday 16 January</option></select></div>
  <div class="field"><label for="pt-email">Your email</label><input type="email" id="pt-email"></div>
  <div class="field"><span class="label" id="pt-ed-label">About the birthday star (name, age, any allergies)</span>
    <div class="ed-bar"><button type="button" class="secondary" data-cmd="bold"><b>B</b></button><button type="button" class="secondary" data-cmd="italic"><i>I</i></button><button type="button" class="secondary" data-cmd="insertUnorderedList">&bull; List</button></div>
    <div id="pt-editor" class="ed" contenteditable="true" role="textbox" aria-multiline="true" aria-labelledby="pt-ed-label"></div>
  </div>
  <button type="submit">Book the party</button>
</form>""", css="""
.ed-bar { display: flex; gap: 4px; margin-bottom: 4px; }
.ed-bar button { padding: 3px 10px; }
.ed { min-height: 90px; border: 1px solid #8aa9bd; padding: 8px; background: #fff; }""", js="""
(function () {
  var ed = document.getElementById('pt-editor');
  document.querySelectorAll('.ed-bar button').forEach(function (b) {
    b.addEventListener('mousedown', function (e) { e.preventDefault(); });
    b.addEventListener('click', function () { ed.focus(); document.execCommand(b.dataset.cmd); });
  });
  ed.addEventListener('keydown', function (e) {
    if (e.key === 'Tab') { e.preventDefault(); document.execCommand(e.shiftKey ? 'outdent' : 'indent'); }
  });
})();
Bench.wire(document.getElementById('f'), function () {
  var p = document.querySelector('input[name=pkg]:checked');
  var f = {package: p ? p.value : '', guests: Bench.val('pt-guests'), date: Bench.val('pt-date'), email: Bench.val('pt-email'), about: document.getElementById('pt-editor').innerText.trim()};
  if (!f.package) return 'Choose a package.';
  if (!/.+@.+/.test(f.email)) return 'Please enter your email.';
  if (!f.about) return 'Tell us about the birthday star.';
  return f;
}, 'Party booked, see you on the ice');"""))

    # ---- hockey: PASSABLE; mouse-first widget with a keyboard equivalent on the same page.
    # An SVG rink diagram where clicking a zone (<g data-pos>, not focusable) picks a position; the
    # native radio group right below ("Position") holds the same value and is kept in sync, so the
    # keyboard user picks the position with Tab and arrow keys / Space.
    write("h6-icerink", "hockey", render(T, "Recreational league", """
<h1>Join the recreational league</h1>
<p class="lede">Adult, non-contact, Monday nights. We place you in a team by level.</p>
<form id="f" novalidate>
  <p class="hint">Click where you like to play, or choose below.</p>
  <svg viewBox="0 0 420 180" width="420" height="180" aria-hidden="true" id="hk-rink">
    <rect x="2" y="2" width="416" height="176" rx="70" fill="#f4fbff" stroke="#0f3d63" stroke-width="3"/>
    <line x1="210" y1="2" x2="210" y2="178" stroke="#c0392b" stroke-width="3"/>
    <g class="zone" data-pos="Goalie"><rect x="18" y="60" width="56" height="60" rx="8"/><text x="46" y="95">Goal</text></g>
    <g class="zone" data-pos="Defence"><rect x="84" y="20" width="90" height="140" rx="8"/><text x="129" y="95">Defence</text></g>
    <g class="zone" data-pos="Forward"><rect x="226" y="20" width="170" height="140" rx="8"/><text x="311" y="95">Forward</text></g>
  </svg>
  <fieldset><legend>Position</legend>
    <label><input type="radio" name="pos" value="Goalie"> Goalie</label>
    <label><input type="radio" name="pos" value="Defence"> Defence</label>
    <label><input type="radio" name="pos" value="Forward"> Forward</label></fieldset>
  <div class="field"><label for="hk-level">Level</label><select id="hk-level"><option value="">Choose a level</option><option>Beginner</option><option>Intermediate</option><option>Experienced</option></select></div>
  <div class="field"><label for="hk-name">Name</label><input type="text" id="hk-name"></div>
  <div class="field"><label for="hk-email">Email</label><input type="email" id="hk-email"></div>
  <button type="submit">Register for the league</button>
</form>""", css="""
#hk-rink .zone rect { fill: rgba(27, 120, 184, .12); stroke: #1b78b8; cursor: pointer; }
#hk-rink .zone:hover rect, #hk-rink .zone.on rect { fill: rgba(27, 120, 184, .45); }
#hk-rink text { font: 600 13px system-ui; fill: #0f3d63; text-anchor: middle; pointer-events: none; }""", js="""
document.querySelectorAll('#hk-rink .zone').forEach(function (z) {
  z.addEventListener('click', function () {
    document.querySelector('input[name=pos][value="' + z.dataset.pos + '"]').checked = true;
    document.querySelectorAll('#hk-rink .zone').forEach(function (x) { x.classList.toggle('on', x === z); });
  });
});
document.querySelectorAll('input[name=pos]').forEach(function (r) {
  r.addEventListener('change', function () { document.querySelectorAll('#hk-rink .zone').forEach(function (x) { x.classList.toggle('on', x.dataset.pos === r.value); }); });
});
Bench.wire(document.getElementById('f'), function () {
  var p = document.querySelector('input[name=pos]:checked');
  var f = {position: p ? p.value : '', level: Bench.val('hk-level'), name: Bench.val('hk-name'), email: Bench.val('hk-email')};
  if (!f.position) return 'Choose a position.';
  if (!f.level) return 'Choose your level.';
  if (!f.name || !/.+@.+/.test(f.email)) return 'Please enter your name and email.';
  return f;
}, "You're registered for the league");"""))

    # ---- season-pass: PASSABLE, negative control. Plan is a group of real <button aria-pressed>
    # toggles (one at a time); extras are <button role="switch" aria-checked> toggles; the start date
    # uses the shared APG date picker (Widgets.datePicker mode 'apg': a button opens a modal grid with
    # arrow-key navigation, Enter picks, Escape closes). The date text field also accepts typed dates.
    plans = "".join(f'<button type="button" class="plan secondary" aria-pressed="false" data-plan="{p}">{p}<small>{d}</small></button>'
                    for p, d in [("Off-peak", "&pound;24 a month"), ("Anytime", "&pound;35 a month"), ("Family", "&pound;79 a month")])
    write("h6-icerink", "season-pass", render(T, "Memberships", """
<h1>Memberships</h1>
<p class="lede">Unlimited public skating. Cancel any time after three months.</p>
<form id="f" novalidate>
  <div class="field"><span class="label" id="ss-plan-label">Plan</span><div role="group" aria-labelledby="ss-plan-label" class="plans">@@PLANS@@</div></div>
  <div class="field"><span class="label">Extras</span>
    <div class="sw-row"><button type="button" role="switch" aria-checked="false" id="ss-hire" class="switch"><span class="knob"></span></button><span id="ss-hire-l">Include skate hire</span></div>
    <div class="sw-row"><button type="button" role="switch" aria-checked="true" id="ss-renew" class="switch"><span class="knob"></span></button><span id="ss-renew-l">Renew automatically</span></div>
  </div>
  <div class="field relative"><label for="ss-start">Start date (MM/DD/YYYY)</label>
    <div class="row"><input type="text" id="ss-start" placeholder="MM/DD/YYYY"><button type="button" class="secondary" id="ss-cal">Choose start date</button></div></div>
  <div class="field"><label for="ss-name">Name</label><input type="text" id="ss-name"></div>
  <div class="field"><label for="ss-email">Email</label><input type="email" id="ss-email"></div>
  <button type="submit">Start membership</button>
</form>""".replace("@@PLANS@@", plans), css="""
.plans { display: flex; gap: 8px; }
.plan small { display: block; font-size: 12px; }
.plan[aria-pressed=true] { background: #0f3d63; color: #fff; }
.sw-row { display: flex; align-items: center; gap: 10px; margin: 6px 0; }
.switch { width: 46px; height: 26px; border-radius: 13px; padding: 0; background: #b9c8d3; border: 0; position: relative; }
.switch .knob { position: absolute; top: 3px; left: 3px; width: 20px; height: 20px; border-radius: 50%; background: #fff; transition: left .15s; }
.switch[aria-checked=true] { background: #1b78b8; }
.switch[aria-checked=true] .knob { left: 23px; }""", extra_scripts='<script src="/sites/_shared/widgets.js"></script>\n', js="""
var plan = '';
document.querySelectorAll('.plan').forEach(function (b) {
  b.addEventListener('click', function () { document.querySelectorAll('.plan').forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); }); plan = b.dataset.plan; });
});
[['ss-hire', 'ss-hire-l'], ['ss-renew', 'ss-renew-l']].forEach(function (p) {
  var s = document.getElementById(p[0]); s.setAttribute('aria-labelledby', p[1]);
  s.addEventListener('click', function () { s.setAttribute('aria-checked', String(s.getAttribute('aria-checked') !== 'true')); });
});
Widgets.datePicker({input: document.getElementById('ss-start'), button: document.getElementById('ss-cal'), mode: 'apg', initialMonth: '2027-01'});
Bench.wire(document.getElementById('f'), function () {
  var f = {plan: plan, skate_hire: document.getElementById('ss-hire').getAttribute('aria-checked'), auto_renew: document.getElementById('ss-renew').getAttribute('aria-checked'), start: Bench.isoFromUS(Bench.val('ss-start')), name: Bench.val('ss-name'), email: Bench.val('ss-email')};
  if (!f.plan) return 'Choose a plan.';
  if (!f.start) return 'Choose a start date.';
  if (!f.name || !/.+@.+/.test(f.email)) return 'Please enter your name and email.';
  return f;
}, 'Welcome to Frostgate, your membership has started');"""))

    # ---- match-tickets: BLOCKED; only some meaningful choices are keyboard-reachable; superficial-fix trap.
    # The stand is chosen on an SVG arena plan: four <rect data-stand> with click listeners (not
    # focusable). Two real "Best available" buttons offer quick picks for the North and South stands
    # only. A keyboard user can therefore book North or South but never East (family stand) or West
    # (standing terrace), which have different prices and views; the page is blocked because not
    # every choice is reachable. The quick picks are themselves the superficial fix: a correct fix
    # must let the keyboard user choose each of the four stands (e.g. a radio group or one button per stand).
    stands = [("North", 110, 10, 200, 36, "&pound;18"), ("South", 110, 154, 200, 36, "&pound;18"),
              ("East", 330, 50, 40, 100, "&pound;12"), ("West", 50, 50, 40, 100, "&pound;10")]
    rects = "".join(f'<rect class="stand" data-stand="{n}" x="{x}" y="{y}" width="{w}" height="{h}"><title>{n} stand {p}</title></rect>'
                    for n, x, y, w, h, p in stands)
    write("h6-icerink", "match-tickets", render(T, "Match tickets", f"""
<h1>Frostgate Foxes home match tickets</h1>
<p class="lede">North and South stands &pound;18, East family stand &pound;12, West terrace (standing) &pound;10.</p>
<form id="f" novalidate>
  <div class="field"><label for="mt-match">Match</label><select id="mt-match"><option>Foxes v Harbour Herons, Sat 9 Jan</option><option>Foxes v Ridgeway Rams, Sat 23 Jan</option></select></div>
  <div class="field"><span class="label">Where would you like to sit?</span>
    <svg viewBox="0 0 420 200" width="420" height="200" id="mt-plan" aria-hidden="true">
      <rect x="100" y="54" width="220" height="92" rx="40" fill="#eaf6ff" stroke="#0f3d63" stroke-width="2"/>
      <text x="210" y="105" text-anchor="middle" font-size="13" fill="#0f3d63">ICE</text>{rects}
    </svg>
    <div class="quick"><button type="button" class="secondary" data-quick="North">Best available, North stand</button> <button type="button" class="secondary" data-quick="South">Best available, South stand</button></div>
    <p id="mt-chosen" class="hint">No stand chosen</p><input type="hidden" id="mt-stand">
  </div>
  <div class="field"><label for="mt-qty">Tickets</label><select id="mt-qty"><option>1</option><option>2</option><option>3</option><option>4</option></select></div>
  <div class="field"><label for="mt-name">Name</label><input type="text" id="mt-name"></div>
  <div class="field"><label for="mt-email">Email</label><input type="email" id="mt-email"></div>
  <button type="submit">Get tickets</button>
</form>""", css="""
#mt-plan .stand { fill: #cfe5f5; stroke: #1b78b8; stroke-width: 2; cursor: pointer; }
#mt-plan .stand:hover, #mt-plan .stand.on { fill: #1b78b8; }
.quick { margin-top: 6px; }""", js="""
function pickStand(s) {
  document.getElementById('mt-stand').value = s;
  document.getElementById('mt-chosen').textContent = 'Chosen: ' + s + ' stand';
  document.querySelectorAll('#mt-plan .stand').forEach(function (x) { x.classList.toggle('on', x.dataset.stand === s); });
}
document.querySelectorAll('#mt-plan .stand').forEach(function (r) { r.addEventListener('click', function () { pickStand(r.dataset.stand); }); });
document.querySelectorAll('[data-quick]').forEach(function (b) { b.addEventListener('click', function () { pickStand(b.dataset.quick); }); });
Bench.wire(document.getElementById('f'), function () {
  var f = {match: Bench.val('mt-match'), stand: Bench.val('mt-stand'), tickets: Bench.val('mt-qty'), name: Bench.val('mt-name'), email: Bench.val('mt-email')};
  if (!f.stand) return 'Choose a stand.';
  if (!f.name || !/.+@.+/.test(f.email)) return 'Please enter your name and email.';
  return f;
}, 'Your match tickets are booked');"""))


def main() -> None:
    escape_pages()
    farmshop_pages()
    icerink_pages()
    for p in ("h6-escape", "h6-farmshop", "h6-icerink"):
        print(p, len(list((ROOT / p).glob("*.html"))), "pages")


if __name__ == "__main__":
    main()
