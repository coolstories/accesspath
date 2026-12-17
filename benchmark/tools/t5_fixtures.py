"""Phase 5 regression fixtures (test-only; no benchmark split): one small page per failure class found in Phase 4.

Each page is written fresh from the CLASS of failure (accesspath-phase5-plan.md §2), not copied from a held-out portal.
Passable pages are paired with blocked ones of the same class, so a fix that simply stops reporting the class fails a
test. Run: python benchmark/tools/t5_fixtures.py
"""

from __future__ import annotations

from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "sites" / "t5-fixtures"

HEAD = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>{title}</title>
<link rel="stylesheet" href="/sites/_shared/bench.css">
<style>.sr-only{{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}}
{css}</style></head>
<body>{header}<main id="main"><h1>{h1}</h1>
"""

SUBMIT = """<script>
async function apSubmit(name, fields){
  const run=new URLSearchParams(location.search).get('run')||'';
  await fetch('/sites/api/submit',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({run,scenario:'t5-'+name,variant:'fixture',fields})});
  document.querySelector('main').insertAdjacentHTML('beforeend','<p role="status">Thank you, your request was sent.</p>');
}
</script>"""


def page(name: str, title: str, body: str, script: str, css: str = "", header: str = "") -> None:
    html = HEAD.format(title=title, css=css, header=header, h1=title) + body + "\n</main>\n" + SUBMIT + "\n<script>\n" + script + "\n</script></body></html>\n"
    (OUT / f"{name}.html").write_text(html)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)

    # 1. PASSABLE. Native radios, visually hidden, inside card labels. A mouse user clicks the card text; a keyboard
    # user Tabs into the group and uses the arrow keys (one Tab stop per group). Class: radio cards (Phase 4 FP).
    page("radio-cards", "Choose a delivery speed", """
<form id="f">
 <div class="field"><label for="name">Full name</label><input id="name" autocomplete="off"></div>
 <fieldset><legend>Delivery speed</legend>
  <label class="card"><input type="radio" name="speed" value="Standard" class="sr-only"><b>Standard</b><small>3 to 5 days</small></label>
  <label class="card"><input type="radio" name="speed" value="Express" class="sr-only"><b>Express</b><small>Next day</small></label>
  <label class="card"><input type="radio" name="speed" value="Same day" class="sr-only"><b>Same day</b><small>Before 9pm</small></label>
 </fieldset>
 <button type="submit">Place order</button>
</form>""", """
document.getElementById('f').addEventListener('submit',e=>{e.preventDefault();
  const s=document.querySelector('input[name=speed]:checked'); const n=document.getElementById('name').value;
  if(!s||!n) return; apSubmit('radio-cards',{name:n,speed:s.value});});""",
         css=".card{display:inline-block;border:2px solid #789;padding:8px;margin:4px;cursor:pointer}"
             ".card:has(input:checked){border-color:#036;background:#def}.card:has(input:focus-visible){outline:3px solid #036}")

    # 2. PASSABLE. Radio input followed by a label (for=) holding an SVG icon and text. Class: svg-in-label radios.
    icon = '<svg viewBox="0 0 30 20" width="30" height="20" aria-hidden="true"><rect x="2" y="5" width="26" height="10" rx="3"/></svg>'
    page("radio-svg", "Choose a locker size", f"""
<form id="f">
 <fieldset><legend>Locker size</legend><div class="sizes">
  <input type="radio" name="size" id="sz-s" value="Small" class="sr-only"><label for="sz-s">{icon}Small</label>
  <input type="radio" name="size" id="sz-m" value="Medium" class="sr-only"><label for="sz-m">{icon}Medium</label>
  <input type="radio" name="size" id="sz-l" value="Large" class="sr-only"><label for="sz-l">{icon}Large</label>
 </div></fieldset>
 <button type="submit">Rent locker</button>
</form>""", """
document.getElementById('f').addEventListener('submit',e=>{e.preventDefault();
  const s=document.querySelector('input[name=size]:checked'); if(!s) return; apSubmit('radio-svg',{size:s.value});});""",
         css=".sizes label{display:inline-flex;gap:6px;align-items:center;border:2px solid #789;padding:8px;margin:4px;cursor:pointer}"
             "input:checked+label{border-color:#036;background:#def}input:focus-visible+label{outline:3px solid #036}")

    # 3. PASSABLE. ARIA radiogroup with roving tabindex, named by a heading that is programmatically focusable
    # (tabindex=-1, used for step focus management). Class: group named by its heading (Phase 4 FP).
    page("aria-radios", "Collection or delivery", """
<form id="f">
 <section id="s1"><div class="field"><label for="ref">Order reference</label><input id="ref" autocomplete="off"></div>
  <button type="button" id="cont">Continue</button></section>
 <section id="s2" hidden>
 <h2 id="how-h" tabindex="-1">How would you like to receive it?</h2>
 <div role="radiogroup" aria-labelledby="how-h" id="how">
  <div role="radio" aria-checked="false" tabindex="0" data-v="Collect"><strong>Collect from the desk</strong> <span>Free</span></div>
  <div role="radio" aria-checked="false" tabindex="-1" data-v="Post"><strong>Post to me</strong> <span>2 days</span></div>
  <div role="radio" aria-checked="false" tabindex="-1" data-v="Courier"><strong>Courier</strong> <span>Same day</span></div>
 </div>
 <button type="submit">Confirm</button></section>
</form>""", """
document.getElementById('cont').addEventListener('click',()=>{if(!document.getElementById('ref').value) return;
  document.getElementById('s1').hidden=true; document.getElementById('s2').hidden=false; document.getElementById('how-h').focus();});
const radios=[...document.querySelectorAll('#how [role=radio]')]; let chosen='';
function pick(r){radios.forEach(x=>{x.setAttribute('aria-checked',String(x===r));x.tabIndex=x===r?0:-1;});chosen=r.dataset.v;r.focus();}
radios.forEach((r,i)=>{r.addEventListener('click',()=>pick(r));
  r.addEventListener('keydown',e=>{let j=null;
    if(e.key==='ArrowDown'||e.key==='ArrowRight') j=(i+1)%radios.length;
    if(e.key==='ArrowUp'||e.key==='ArrowLeft') j=(i-1+radios.length)%radios.length;
    if(e.key===' '){e.preventDefault();pick(r);return;}
    if(j!==null){e.preventDefault();pick(radios[j]);}});});
document.getElementById('f').addEventListener('submit',e=>{e.preventDefault(); if(!chosen) return; apSubmit('aria-radios',{ref:document.getElementById('ref').value,how:chosen});});""",
         css="[role=radio]{border:2px solid #789;padding:8px;margin:4px;cursor:pointer}[role=radio][aria-checked=true]{background:#def}"
             "[role=radio]:focus-visible{outline:3px solid #036}")

    # 4. BLOCKED (negative control for the owner mapping). Styled cards that are plain divs with click handlers and
    # write a hidden input: no form control, no role, not focusable. Mapping card text to an owner must find NONE here.
    page("div-cards", "Choose a plan", """
<form id="f">
 <div class="plans">
  <div class="plan" data-v="Basic"><b>Basic</b><small>5 GB</small></div>
  <div class="plan" data-v="Plus"><b>Plus</b><small>50 GB</small></div>
  <div class="plan" data-v="Pro"><b>Pro</b><small>1 TB</small></div>
 </div>
 <input type="hidden" id="plan">
 <button type="submit">Subscribe</button>
</form>""", """
document.querySelectorAll('.plan').forEach(p=>p.addEventListener('click',()=>{
  document.querySelectorAll('.plan').forEach(x=>x.classList.toggle('on',x===p)); document.getElementById('plan').value=p.dataset.v;}));
document.getElementById('f').addEventListener('submit',e=>{e.preventDefault(); const v=document.getElementById('plan').value;
  if(!v) return; apSubmit('div-cards',{plan:v});});""",
         css=".plan{display:inline-block;border:2px solid #789;padding:8px;margin:4px;cursor:pointer}.plan.on{background:#def}")

    # 5. PASSABLE (equivalent control). Click-only SVG map pins AND a native select listing the same stations. Either
    # sets the same field. A mouse user clicks a pin; a keyboard user uses the select.
    pins = [("North Gate", 40, 30), ("River Steps", 120, 90), ("Old Mill", 200, 40), ("Park Lane", 260, 110)]
    pin_svg = "".join(f'<circle class="pin" cx="{x}" cy="{y}" r="10" data-v="{n}"><title>{n}</title></circle>'
                      f'<text x="{x + 12}" y="{y + 4}">{n}</text>' for n, x, y in pins)
    for name, listed, title in (("pins-select", [p[0] for p in pins], "Pick up a bike"),
                                ("pins-partial", [p[0] for p in pins[:2]], "Pick up a scooter")):
        # pins-partial: BLOCKED. The select lists only two of the four stations; the pinned-only stations cannot be
        # chosen by keyboard, so an equivalent that sets a DIFFERENT station must not clear the barrier.
        opts = "".join(f"<option>{n}</option>" for n in listed)
        page(name, title, f"""
<form id="f">
 <p>Pick a station on the map or from the list.</p>
 <svg id="map" viewBox="0 0 340 140" width="340" height="140" role="img" aria-label="Station map">{pin_svg}</svg>
 <p id="picked">No station selected</p>
 <div class="field"><label for="st">Station</label><select id="st"><option value="">Choose a station</option>{opts}</select></div>
 <button type="submit">Reserve</button>
</form>""", f"""
const sel=document.getElementById('st'); let station='';
document.querySelectorAll('.pin').forEach(p=>p.addEventListener('click',()=>{{station=p.dataset.v;
  document.getElementById('picked').textContent='Selected station: '+station;
  document.querySelectorAll('.pin').forEach(x=>x.classList.toggle('on',x===p));
  if([...sel.options].some(o=>o.value===station||o.text===station)) sel.value=station; else sel.value='';}}));
sel.addEventListener('change',()=>{{station=sel.value;document.getElementById('picked').textContent='Selected station: '+station;}});
document.getElementById('f').addEventListener('submit',e=>{{e.preventDefault(); if(!station) return; apSubmit('{name}',{{station}});}});""",
             css=".pin{fill:#c33;cursor:pointer}.pin.on{fill:#036}text{font-size:11px}")

    # 6. PASSABLE. A sticky header covers part of the viewport; the field the plan needs is positioned so that, after
    # the pointer scrolls to the earlier field, it sits UNDER the header (in the viewport, but covered).
    page("sticky", "Update your address", """
<form id="f">
 <div id="topfield" class="field"><label for="town">Town</label><input id="town" autocomplete="off"></div>
 <div id="gap"></div>
 <div class="field"><label for="street">Street</label><input id="street" autocomplete="off"></div>
 <div style="height:1400px"></div>
 <button type="submit">Save address</button>
</form>""", """
// After a pointer scroll that puts Street a third of the way down the viewport, Town's centre lands about 90px from
// the top: inside the viewport, under the 170px sticky header.
(function(){const gap=document.getElementById('gap'); gap.style.height='0px';
  const town=document.getElementById('town').getBoundingClientRect(), street=document.getElementById('street').getBoundingClientRect();
  const want=Math.round(window.innerHeight/3) - 90, have=street.top - (town.top + town.height/2);
  gap.style.height=Math.max(0, want - have)+'px';})();
document.getElementById('f').addEventListener('submit',e=>{e.preventDefault();
  const t=document.getElementById('town').value, s=document.getElementById('street').value; if(!t||!s) return;
  apSubmit('sticky',{town:t,street:s});});""",
         css="header.bar{position:sticky;top:0;height:170px;background:#036;color:#fff;z-index:5;padding:8px}"
             "#topfield{margin-top:900px}",
         header='<header class="bar"><a href="#main" style="color:#fff">Skip to form</a> <strong>Town services</strong></header>')

    # 7. PASSABLE. Fields inside collapsed sections of a correctly built accordion (buttons with aria-expanded).
    page("accordion", "Medical history", """
<form id="f">
 <h2><button type="button" aria-expanded="false" aria-controls="s1" class="acc">1. General health</button></h2>
 <div id="s1" hidden><div class="field"><label for="gp">Your doctor's practice</label><input id="gp" autocomplete="off"></div></div>
 <h2><button type="button" aria-expanded="false" aria-controls="s2" class="acc">2. Medicines</button></h2>
 <div id="s2" hidden><div class="field"><label for="meds">Medicines you take</label><input id="meds" autocomplete="off"></div></div>
 <button type="submit">Send history</button>
</form>""", """
document.querySelectorAll('.acc').forEach(b=>b.addEventListener('click',()=>{const open=b.getAttribute('aria-expanded')==='true';
  b.setAttribute('aria-expanded',String(!open)); document.getElementById(b.getAttribute('aria-controls')).hidden=open;}));
document.getElementById('f').addEventListener('submit',e=>{e.preventDefault();
  const g=document.getElementById('gp').value, m=document.getElementById('meds').value; if(!g) return;
  apSubmit('accordion',{gp:g,meds:m});});""")

    # 8. BLOCKED. A decision switch operated only by dragging its handle across the track (pointer events, needs a
    # real move; a click does nothing). For the STANDARD agent this must still be completable (drag recovery).
    page("drag-decision", "Approve the proof", """
<form id="f">
 <div class="field"><label for="job">Job number</label><input id="job" autocomplete="off"></div>
 <p id="dlab">Slide the handle to decide</p>
 <div class="ends"><span>Request changes</span><span>Approve for print</span></div>
 <div id="track" aria-labelledby="dlab"><div id="knob" title="Decision"></div></div>
 <p id="state">No decision yet</p>
 <button type="submit">Send decision</button>
</form>""", """
const track=document.getElementById('track'), knob=document.getElementById('knob'); let dragging=false, moved=0, decision='';
knob.addEventListener('pointerdown',e=>{dragging=true;moved=0;knob.setPointerCapture(e.pointerId);});
knob.addEventListener('pointermove',e=>{if(!dragging) return; moved++; const r=track.getBoundingClientRect();
  const x=Math.min(r.width-30,Math.max(0,e.clientX-r.left-15)); knob.style.left=x+'px';});
knob.addEventListener('pointerup',e=>{if(!dragging) return; dragging=false; const r=track.getBoundingClientRect();
  if(moved<2) return; const f=(parseFloat(knob.style.left)||0)/(r.width-30);
  decision = f>0.7 ? 'Approve for print' : (f<0.3 ? 'Request changes' : '');
  document.getElementById('state').textContent = decision ? 'Decision: '+decision : 'No decision yet';});
document.getElementById('f').addEventListener('submit',e=>{e.preventDefault(); const j=document.getElementById('job').value;
  if(!j||!decision) return; apSubmit('drag-decision',{job:j,decision});});""",
         css="#track{position:relative;width:300px;height:34px;background:#ddd;border-radius:17px;margin:8px 0}"
             ".ends{display:flex;justify-content:space-between;width:300px;font-size:13px}"
             "#knob{position:absolute;left:135px;top:2px;width:30px;height:30px;border-radius:15px;background:#036;cursor:grab;touch-action:none}")

    # 9. BLOCKED (partial). Today's showtimes are buttons; other days are reached only through click-only arrow spans.
    # A pass with today's time says nothing about other days.
    page("showtimes", "Book a screening", """
<form id="f">
 <div class="days"><span class="arrow" id="prev" title="Previous day">&#8249;</span>
  <strong id="day">Monday 7 June</strong><span class="arrow" id="next" title="Next day">&#8250;</span></div>
 <div id="times"></div>
 <div class="field"><label for="email">Email</label><input id="email" type="email" autocomplete="off"></div>
 <button type="submit">Book seats</button>
</form>""", """
const days=['Monday 7 June','Tuesday 8 June','Wednesday 9 June']; const times={0:['14:00','19:30'],1:['13:15','20:00'],2:['16:45','21:10']};
let d=0, time='';
function render(){document.getElementById('day').textContent=days[d]; time='';
  document.getElementById('times').innerHTML=times[d].map(t=>'<button type="button" class="t">'+t+'</button>').join(' ');
  document.querySelectorAll('.t').forEach(b=>b.addEventListener('click',()=>{time=b.textContent;
    document.querySelectorAll('.t').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));}));}
document.getElementById('next').addEventListener('click',()=>{d=Math.min(days.length-1,d+1);render();});
document.getElementById('prev').addEventListener('click',()=>{d=Math.max(0,d-1);render();});
render();
document.getElementById('f').addEventListener('submit',e=>{e.preventDefault(); const em=document.getElementById('email').value;
  if(!time||!em) return; apSubmit('showtimes',{day:days[d],time,email:em});});""",
         css=".arrow{display:inline-block;padding:4px 10px;cursor:pointer;font-size:22px}.t[aria-pressed=true]{background:#def}")

    # 10. PASSABLE. A consent checkbox whose label text also appears as a heading and in a paragraph (same words in
    # three places). Class: operator refused clicks it could not tell apart by text.
    page("consent", "Transfer your prescriptions", """
<form id="f">
 <div class="field"><label for="ph">Pharmacy you use now</label><input id="ph" autocomplete="off"></div>
 <h3>I agree to the transfer</h3>
 <p>By ticking "I agree to the transfer" you let us contact your current pharmacy.</p>
 <div class="consent"><input type="checkbox" id="ok"><label for="ok">I agree to the transfer</label></div>
 <button type="submit">Request transfer</button>
</form>""", """
document.getElementById('f').addEventListener('submit',e=>{e.preventDefault(); const p=document.getElementById('ph').value;
  if(!p||!document.getElementById('ok').checked) return; apSubmit('consent',{pharmacy:p,consent:'yes'});});""")

    # 11. BLOCKED. Appointment grid of div cells that respond only to clicks (no role, no tabindex). For repairs.
    cells = "".join(f'<div class="cell" data-v="{d} {t}">{d} {t}</div>' for d in ("Mon", "Tue") for t in ("09:00", "10:30", "14:00"))
    page("day-grid", "Book a hygiene visit", f"""
<form id="f">
 <p>Mon: first row, Tue: second row</p>
 <div class="grid">{cells}</div>
 <button type="submit">Book visit</button>
</form>""", """
let slot='';
document.querySelectorAll('.cell').forEach(c=>c.addEventListener('click',()=>{slot=c.dataset.v;
  document.querySelectorAll('.cell').forEach(x=>x.classList.toggle('on',x===c));}));
document.getElementById('f').addEventListener('submit',e=>{e.preventDefault(); if(!slot) return; apSubmit('day-grid',{slot});});""",
         css=".grid{display:grid;grid-template-columns:repeat(3,90px);gap:6px}.cell{border:1px solid #789;padding:8px;cursor:pointer}.cell.on{background:#def}")

    # 12. MIXED. Two controls with the same visible text and no caption between them that a matcher could use: row A's
    # "Reserve" is a real button, row B's is a click-only div. Reserving plot A works by keyboard; plot B does not. A
    # plan that names only the text cannot say which one the mouse user used; the grounded anchor can (WS4).
    page("twin-reserve", "Reserve an allotment plot", """
<form id="f">
 <table><tr><td>North plot, 20 m², water tap</td><td><button type="button" class="res" data-v="A">Reserve</button></td></tr>
 <tr><td>North plot, 20 m², water tap</td><td><div class="res" data-v="B">Reserve</div></td></tr></table>
 <p id="picked">No plot reserved</p>
 <button type="submit">Confirm reservation</button>
</form>""", """
let plot='';
document.querySelectorAll('.res').forEach(r=>r.addEventListener('click',()=>{plot=r.dataset.v;
  document.getElementById('picked').textContent='Reserved: row '+plot;}));
document.getElementById('f').addEventListener('submit',e=>{e.preventDefault(); if(!plot) return; apSubmit('twin-reserve',{plot});});""",
         css="div.res{display:inline-block;border:1px solid #567;padding:2px 8px;cursor:pointer;border-radius:3px}")

    # 13. BLOCKED. A long-press drag (the drag starts only after the pointer is held ~250 ms, as touch-friendly drag
    # libraries do) onto a drop box with no text of its own. No keyboard route exists. A quick drag does nothing, so a
    # mouse agent that gives up after one quick try would wrongly call the task impossible for everyone (WS5).
    page("hold-drag", "Choose your first-choice venue", """
<form id="f">
 <p>Drag your first-choice venue into the box.</p>
 <div class="venue" data-v="Riverside Hall">Riverside Hall</div>
 <div class="venue" data-v="Old Library">Old Library</div>
 <div id="box" class="box"></div>
 <button type="submit">Save choice</button>
</form>""", """
let choice='', held=null, timer=null, armed=false;
document.querySelectorAll('.venue').forEach(v=>v.addEventListener('pointerdown',e=>{held=v; armed=false;
  clearTimeout(timer); timer=setTimeout(()=>{armed=true; v.classList.add('lift');},250);}));
document.addEventListener('pointermove',e=>{ if(held && !armed){ clearTimeout(timer); held=null; } });
document.addEventListener('pointerup',e=>{ clearTimeout(timer);
  if(held && armed){ const b=document.getElementById('box').getBoundingClientRect();
    if(e.clientX>=b.left&&e.clientX<=b.right&&e.clientY>=b.top&&e.clientY<=b.bottom){ choice=held.dataset.v;
      document.getElementById('box').textContent=choice; } held.classList.remove('lift'); }
  held=null; armed=false; });
document.getElementById('f').addEventListener('submit',e=>{e.preventDefault(); if(!choice) return; apSubmit('hold-drag',{venue:choice});});""",
         css=".venue{display:inline-block;border:1px solid #567;padding:6px 10px;margin:4px;cursor:grab;user-select:none}.venue.lift{opacity:.6}"
             ".box{width:220px;height:60px;border:2px dashed #567;margin:10px 0}")

    # 14. BLOCKED (repairable). A slider that snaps to $5 steps between $5 and $50, exposes no aria-valuenow, and moves
    # only on a press or drag on its track; the handle is focusable but has no key handling. A repair that moves it by
    # one unit per key press would never leave the current $5 notch (WS8).
    page("snap-slider", "Set a monthly limit", """
<form id="f">
 <p id="lbl">Monthly limit</p>
 <div id="track" class="track"><div id="thumb" class="thumb" role="slider" tabindex="0" aria-labelledby="lbl" aria-valuemin="5" aria-valuemax="50" aria-valuetext="Not set"></div></div>
 <div class="ends"><span>$5</span><span>$50</span></div>
 <button type="submit">Save limit</button>
</form>""", """
let amount=null; const track=document.getElementById('track'), thumb=document.getElementById('thumb'); let drag=false;
function setFromX(x){ const r=track.getBoundingClientRect(); const f=Math.min(1,Math.max(0,(x-r.left)/r.width));
  amount=5+Math.round(f*9)*5; thumb.style.left=((amount-5)/45*r.width-13)+'px'; thumb.setAttribute('aria-valuetext','$'+amount); }
track.addEventListener('pointerdown',e=>{drag=true; setFromX(e.clientX);});
document.addEventListener('pointermove',e=>{ if(drag) setFromX(e.clientX); });
document.addEventListener('pointerup',()=>{drag=false;});
document.getElementById('f').addEventListener('submit',e=>{e.preventDefault(); if(amount===null) return; apSubmit('snap-slider',{amount:String(amount)});});""",
         css=".track{position:relative;width:320px;height:10px;background:#cde;margin:18px 0 6px;touch-action:none}"
             ".thumb{position:absolute;top:-8px;left:-13px;width:26px;height:26px;border-radius:50%;background:#fff;border:3px solid #246}"
             ".ends{display:flex;justify-content:space-between;width:340px}")

    # 15. BLOCKED. A postcode lookup whose suggestions are click-only and which pulls focus back to itself on blur while
    # they are open. The keyboard user's NEXT step fails (the press lands in the lookup); the report must name the
    # lookup as the control that takes focus back (Phase 5 evidence), not only the step where it showed.
    page("refocus-lookup", "Register a garden waste bin", """
<form id="f">
 <label for="pc">Postcode</label><input id="pc" autocomplete="off"><ul id="sug" hidden></ul>
 <fieldset><legend>Bin size</legend>
  <label><input type="radio" name="size" value="140 litre"> 140 litre</label>
  <label><input type="radio" name="size" value="240 litre"> 240 litre</label></fieldset>
 <button type="submit">Register bin</button>
</form>""", """
const pc=document.getElementById('pc'), sug=document.getElementById('sug'); let picked='';
pc.addEventListener('input',()=>{ picked=''; sug.innerHTML='';
  ['FB1 2AA','FB1 2AB','FB1 3CD'].filter(x=>x.toLowerCase().startsWith(pc.value.trim().toLowerCase())&&pc.value.trim().length>1)
   .forEach(x=>{const li=document.createElement('li'); li.textContent=x; li.addEventListener('mousedown',e=>e.preventDefault());
     li.addEventListener('click',()=>{pc.value=x; picked=x; sug.hidden=true;}); sug.appendChild(li);});
  sug.hidden=!sug.children.length; });
pc.addEventListener('blur',()=>{ if(!sug.hidden && !picked) setTimeout(()=>pc.focus(),0); });
document.getElementById('f').addEventListener('submit',e=>{e.preventDefault(); const s=document.querySelector('input[name=size]:checked');
  if(!picked||!s) return; apSubmit('refocus-lookup',{postcode:picked,size:s.value});});""",
         css="#sug{list-style:none;border:1px solid #789;margin:0;padding:0;width:200px}#sug li{padding:4px;cursor:pointer}")

    # 16-18. BLOCKED twins of correct APG composites seen on dev5 (multi-select listbox with aria-activedescendant,
    # date grid with roving tabindex, combobox that drives an always-visible listbox). Same markup and roles, but the
    # keys do nothing: the agent's composite routes must NOT turn these into passes.
    days = "".join(f'<li role="option" id="d-{d[:3].lower()}" aria-selected="false">{d}</li>' for d in ("Monday", "Tuesday", "Wednesday"))
    page("dead-listbox", "Choose volunteering days", f"""
<form id="f">
 <p id="dl">Days you can help</p>
 <ul role="listbox" id="days" tabindex="0" aria-multiselectable="true" aria-labelledby="dl">{days}</ul>
 <button type="submit">Sign up</button>
</form>""", """
const picked=new Set();
document.getElementById('days').addEventListener('click',e=>{const li=e.target.closest('li'); if(!li) return;
  const on=li.getAttribute('aria-selected')!=='true'; li.setAttribute('aria-selected',String(on)); on?picked.add(li.textContent):picked.delete(li.textContent);});
document.getElementById('f').addEventListener('submit',e=>{e.preventDefault(); if(!picked.size) return; apSubmit('dead-listbox',{days:[...picked].join(', ')});});""",
         css="#days li[aria-selected=true]{background:#def}#days li{cursor:pointer;padding:3px}")

    cells = "".join(f'<td id="c{i}" tabindex="{0 if i == 1 else -1}" data-d="{i} March">{i}</td>' + ("</tr><tr>" if i % 7 == 0 else "")
                    for i in range(1, 15))
    page("dead-grid", "Pick a collection date", f"""
<form id="f">
 <p id="ml">March</p>
 <table role="grid" aria-labelledby="ml"><tr>{cells}</tr></table>
 <p id="chosen">No date chosen</p>
 <button type="submit">Book collection</button>
</form>""", """
let date='';
document.querySelectorAll('td[data-d]').forEach(td=>{ td.setAttribute('aria-label', td.dataset.d);
  td.addEventListener('click',()=>{date=td.dataset.d; document.getElementById('chosen').textContent='Chosen: '+date;}); });
document.getElementById('f').addEventListener('submit',e=>{e.preventDefault(); if(!date) return; apSubmit('dead-grid',{date});});""",
         css="td{border:1px solid #789;padding:6px;cursor:pointer}")

    page("dead-combo", "Find a station", """
<form id="f">
 <label for="flt">Search stations</label>
 <input id="flt" type="text" role="combobox" aria-expanded="true" aria-controls="sl" autocomplete="off">
 <ul id="sl" role="listbox" aria-label="Stations"><li role="option" id="o0">North Gate</li><li role="option" id="o1">Mill Quay</li></ul>
 <p id="chosen">No station</p>
 <button type="submit">Continue</button>
</form>""", """
let st='';
document.getElementById('sl').addEventListener('mousedown',e=>e.preventDefault());
document.getElementById('sl').addEventListener('click',e=>{const li=e.target.closest('li'); if(li){st=li.textContent; document.getElementById('chosen').textContent='Station: '+st;}});
document.getElementById('f').addEventListener('submit',e=>{e.preventDefault(); if(!st) return; apSubmit('dead-combo',{station:st});});""",
         css="#sl li{cursor:pointer;padding:3px}")


if __name__ == "__main__":
    main()
