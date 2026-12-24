"""Phase 9: the keyboard flow graph.

The crawl compares, control by control, what the pointer does with what the keyboard does (Crawler._probe). Phase 9
turns that comparison into the detector itself, after KAFE (Chiou, Alotaibi, Halfond, FSE 2021, patent US11886648B2):

- classification: every control is classified from evidence the page already gives (listeners, native semantics,
  CSS :hover rules, the Tab sweep). Native links in the Tab order are keyboard-operable by the browser itself and need no
  probe. Controls with pointer handlers that the keyboard cannot reach, or reaches without any key handler, are
  suspects, and every suspect is probed;
- the key repertoire: when Tab plus Enter/Space on the control fails, a keyboard user's other moves are tried. These
  are the control's own focusable part or its focusable owner, ArrowDown/ArrowRight from the menu trigger before it,
  and the arrow keys on the control itself;
- goal reachability: a function is a barrier only when no keyboard path anywhere in the crawled graph reaches its
  outcome. For a navigation that is the same page; for information shown on hover or click it is the same words in a
  state the keyboard reaches; for an action it is the same outcome from another control on the same page;
- graph verdicts: an edge that fails all of the above is probed again in fresh contexts and confirmed, with no AI.
  Controls that exist only inside a state the keyboard cannot open are reported as dependent on that state's opener.

Nothing here knows any site: it reads only what the page and the crawl recorded."""

from __future__ import annotations

import re
import time as _time
from typing import Any

from accesspath.browser.scripts import wrap

# --------------------------------------------------------------------------------------------- classification

NATIVE_TAGS = {"a", "button", "input", "select", "textarea", "summary", "option"}
# Roles whose keyboard behaviour the browser supplies only on native elements; on a div they need key handlers.
PROVEN = "proven"          # native link in the Tab order, no script on it: Enter follows it (browser behaviour)
UNREACHABLE = "unreachable"  # pointer handler, never in the Tab order
INERT = "inert"            # in the Tab order, not native, click handlers only, no key handler
HOVER = "hover"            # shows something on hover, no keyboard counterpart known
NATIVE = "native"          # native control: probed when budget allows (states it opens are explored)
OTHER = "other"

SUSPECTS = {UNREACHABLE, INERT, HOVER}


def classify(c: Any, reachable: bool | None, link_elsewhere: bool, in_control: bool = False) -> tuple[str, str]:
    """(class, reason) for one snapshot control. `reachable`: the crawl's Tab sweep reached it (None = unknown).
    `link_elsewhere`: an in-scope link to another page. `in_control`: inside another control of the page (a reachable
    one, or a suspect already listed): its pointer cursor is that control's."""
    ev = getattr(c, "evidence", None) or {}
    activate = bool(ev.get("activate")) or bool(ev.get("delegated"))
    keys = bool(ev.get("keys"))
    hover = bool(ev.get("hover")) or getattr(c, "candidate_kind", None) == "hover"
    tag = (getattr(c, "tag", "") or "").lower()
    native = tag in NATIVE_TAGS and not (tag == "a" and not getattr(c, "href", None))
    # Phase 9b (live10 tpgarcdemo "More": a focusable div with aria-haspopup whose menu opens only under the pointer,
    # never probed because the per-state budget went elsewhere): a non-native element that announces a popup is
    # something that shows content; how the keyboard opens it is not known until tried.
    if not native and (getattr(c, "haspopup", None) or "false") not in ("false", "") and not getattr(c, "in_form", False):
        hover = True
    if link_elsewhere and tag == "a" and reachable is True and not activate and not hover:
        return PROVEN, "native link in the Tab order with no script on it: the browser follows it with Enter"
    if getattr(c, "pointer_only", False) or (reachable is False and (activate or hover or getattr(c, "candidate_kind", None))):
        return UNREACHABLE, "operable with the pointer, not in the Tab order"
    if reachable is True and not native and activate and not keys:
        return INERT, "in the Tab order, not a native control, click handler and no key handler"
    if reachable is False and ev.get("cursor") and not in_control and (tag not in NATIVE_TAGS or tag == "a"):
        # Looks clickable (pointer cursor), offers no keyboard semantics, and the Tab order never reaches it. Its
        # handler may be delegated from the document (jQuery .on, a framework root), where no listener is seen on it.
        return UNREACHABLE, "looks clickable (pointer cursor), not in the Tab order (its handler may be delegated)"
    if hover:
        return HOVER, "shows something on hover"
    if native or getattr(c, "role", ""):
        return NATIVE, "native or role-bearing control"
    return OTHER, ""


def evidence_tier(c: Any) -> int:
    """Probe order among suspects, strongest page evidence first (Phase 9b, live10 tpgarcdemo: a page builder puts a
    click listener on every block, and "More" with aria-haspopup came after forty of them):
    0: a non-native element that announces a popup (aria-haspopup / aria-expanded);
    1: a click listener (own or delegated) or pointer-only semantics, with a pointer cursor;
    2: a hover listener or CSS hover rule; or a pointer cursor alone (a handler delegated from the document);
    3: a click listener on something that does not look clickable (no pointer cursor)."""
    ev = getattr(c, "evidence", None) or {}
    tag = (getattr(c, "tag", "") or "").lower()
    native = tag in NATIVE_TAGS and not (tag == "a" and not getattr(c, "href", None))
    popup = (getattr(c, "haspopup", None) or "false") not in ("false", "") or getattr(c, "expanded", None) not in (None, "")
    if popup and not native:
        return 0
    clicky = ev.get("activate") or ev.get("delegated") or getattr(c, "pointer_only", False)
    if clicky and ev.get("cursor"):
        return 1
    if ev.get("hover") or getattr(c, "candidate_kind", None) or ev.get("cursor"):
        return 2
    return 3


# --------------------------------------------------------------------------------------------- key repertoire

# The elements through which a keyboard user can operate a control other than the control itself: its own focusable
# part (a tab whose link takes focus), its focusable owner (a card link around a heading), a label for it, and the menu
# trigger before it in its container (a submenu entered with the arrow keys). Read-only.
HANDLES_JS = wrap("""
  const el = __AP.byFp(arg);
  if (!el) return [];
  const SEL = 'a[href],button,input,select,textarea,summary,[tabindex]';
  // Takes focus from Tab: also when transparent or tiny (dev tpgarcdemo: the "More Shop pages" chevron button, Tab x7
  // although invisible), but not when not rendered at all.
  const tab = (t) => {
    try {
      if (__AP.isTabbable(t) && __AP.isVisible(t)) return true;
      if (t.tabIndex < 0 || t.disabled || t.closest('[inert]') || !t.getClientRects().length) return false;
      const st = getComputedStyle(t);
      return st.visibility !== 'hidden' && st.display !== 'none' && t.matches(SEL);
    } catch (e) { return false; }
  };
  const out = [];
  const seen = new Set();
  const add = (t, why) => { const f = __AP.fp(t); if (!seen.has(f)) { seen.add(f); out.push({fp: f, why}); } };
  // The native check box or radio button it stands for: a styled overlay beside an input that is transparent but in
  // the Tab order (live Deque "I caused a grease fire": Space on the input does what the overlay's click does).
  let nat = null;
  const lab = el.closest('label');
  if (lab && lab.control && /^(checkbox|radio)$/.test(lab.control.type || '')) nat = lab.control;
  for (let w = el.parentElement, i = 0; !nat && w && w !== document.body && i < 2; i++, w = w.parentElement) {
    const ins = w.querySelectorAll('input[type=checkbox],input[type=radio]');
    if (ins.length === 1) nat = ins[0];
  }
  if (nat && nat !== el && !nat.disabled && nat.tabIndex >= 0) {
    const st = getComputedStyle(nat);
    if (st.display !== 'none' && st.visibility !== 'hidden' && !nat.closest('[inert],[aria-hidden=true]')) {
      seen.add(__AP.fp(nat)); out.push({fp: __AP.fp(nat), why: 'native', type: nat.type});
    }
  }
  // Its focusable part under the point the pointer pressed (the middle) first (dev innorater: a slider's dot bar,
  // clicked in its middle, moves to that dot; the first dot is the slide already shown).
  const r = el.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2;
  for (const d of el.querySelectorAll(SEL)) {
    if (d === el || !tab(d)) continue;
    const q = d.getBoundingClientRect();
    if (cx >= q.left - 2 && cx <= q.right + 2 && cy >= q.top - 2 && cy <= q.bottom + 2) { add(d, 'inner'); break; }
  }
  for (const d of el.querySelectorAll(SEL)) { if (d !== el && tab(d)) { add(d, 'inner'); if (out.length >= 3) break; } }
  let a = el.parentElement;
  for (let i = 0; a && a !== document.body && i < 6; i++, a = a.parentElement) { if (tab(a)) { add(a, 'owner'); break; } }
  if (el.id) { try { for (const l of document.querySelectorAll('label[for="' + CSS.escape(el.id) + '"]')) if (tab(l)) add(l, 'label'); } catch (e) {} }
  let c = el.parentElement;
  for (let i = 0; c && c !== document.body && i < 6; i++, c = c.parentElement) {
    const before = Array.from(c.querySelectorAll(SEL)).filter((t) => t !== el && !t.contains(el) && !el.contains(t) && tab(t)
      && (t.compareDocumentPosition(el) & Node.DOCUMENT_POSITION_FOLLOWING));
    if (before.length) { add(before[before.length - 1], 'opener'); break; }
  }
  // A member of the same composite (a tab list, menu, list box, radio group, toolbar, tree, grid, or a plain list)
  // that takes focus: with a roving tab stop, the arrow keys move from it to the others.
  const COMPOSITE = '[role=tablist],[role=menu],[role=menubar],[role=listbox],[role=radiogroup],[role=toolbar],[role=tree],[role=grid],ul,ol';
  const comp = el.parentElement && el.parentElement.closest(COMPOSITE);
  if (comp) {
    const sib = Array.from(comp.querySelectorAll(SEL)).find((t) => t !== el && !t.contains(el) && !el.contains(t) && tab(t));
    // Its own entry even when the same element is also the control before it (the arrow keys differ by direction).
    if (sib) out.push({fp: __AP.fp(sib), why: 'sibling', before: !!(sib.compareDocumentPosition(el) & Node.DOCUMENT_POSITION_FOLLOWING)});
  }
  // The element that drives its composite from outside it (a combo box input whose aria-controls or aria-owns names
  // the list box the item is in; DOM focus stays on that input and the arrow keys move through the items).
  const host = el.closest('[role=listbox],[role=grid],[role=tree],[role=menu],[role=tablist],[id]');
  if (host && host.id) {
    try {
      const ctl = document.querySelector('[aria-controls~="' + CSS.escape(host.id) + '"],[aria-owns~="' + CSS.escape(host.id) + '"]');
      if (ctl && ctl !== el && tab(ctl)) out.push({fp: __AP.fp(ctl), why: 'controller', before: true});
    } catch (e) {}
  }
  // Keyboard controls near it, in the same small container (never the page body or main region): another control of
  // the same widget may do the same thing (a video's dot links beside its arrows, a banner's own button).
  let box = el.parentElement;
  for (let i = 0; box && i < 3; i++, box = box.parentElement) {
    if (box === document.body || box === document.documentElement || box.tagName === 'MAIN') break;
    const near = Array.from(box.querySelectorAll(SEL)).filter((t) => t !== el && !el.contains(t) && !t.contains(el) && tab(t));
    if (near.length) {
      for (const t of near.slice(0, 3)) {
        const before = out.length;
        add(t, 'near');
        if (out.length > before) {
          const h = out[out.length - 1];
          const href = t.matches('a[href]') ? t.getAttribute('href') : '';
          h.leaves = !!href && !href.startsWith('#') && !href.startsWith('javascript:') && !(t.getAttribute('target') && t.getAttribute('target') !== '_self' && t.getAttribute('target') !== '_top');
          h.label = (t.getAttribute('aria-label') || t.textContent || '').replace(/\\s+/g, ' ').trim().slice(0, 40);
          h.level = i;  // 0: beside it in its own parent (a menu item's chevron button)
        }
      }
      break;
    }
  }
  // Phase 9b (live10 overlaysdontwork: a search magnifier icon that submits its form): a form is also submitted by
  // Enter in its text field, the browser's own behaviour.
  const form = el.closest('form');
  if (form) {
    const field = Array.from(form.querySelectorAll('input')).find((t) =>
      /^(|text|search|email|url|tel|number|password)$/i.test(t.getAttribute('type') || '') && tab(t));
    if (field) { const f = __AP.fp(field); if (!seen.has(f)) { seen.add(f); out.unshift({fp: f, why: 'field'}); } }
  }
  return out.slice(0, 8);
""")

# For each fingerprint: is the element (or an element around it, within three levels) in the Tab order by the page's
# rules (visible and tabbable)? Read-only.
STATIC_TAB_JS = wrap("""
  return arg.map((f) => {
    let el = __AP.byFp(f);
    for (let i = 0; el && i < 4; i++, el = el.parentElement) {
      try { if (__AP.isTabbable(el) && __AP.isVisible(el)) return true; } catch (e) { return null; }
    }
    return false;
  });
""")

# The links among the given elements (each element, or the link inside it): [address, text]. Read-only.
LINKS_OF_JS = wrap("""
  // [href, text] per shown link; a final ['', 'other'] when something else operable was shown with them (a form
  // field or button: the panel is not only a menu of destinations).
  const out = [];
  let other = false;
  for (const f of arg) {
    const el = __AP.byFp(f);
    if (!el) continue;
    if (el.matches('input:not([type=hidden]),select,textarea,button,[role=button],[role=textbox],[role=combobox],[role=searchbox]')) other = true;
    const a = el.matches('a[href]') ? el : el.querySelector('a[href]');
    if (a && !a.getAttribute('href').startsWith('javascript:') && out.length < 30) out.push([a.href, (a.textContent || '').replace(/\\s+/g, ' ').trim().slice(0, 50)]);
  }
  if (other) out.push(['', 'other']);
  return out;
""")

# Of the controls shown after a widget item was used, those that are items of the same widget (another tab of its tab
# list, another option of its menu). Using an item does not reveal its peers: a peer that "appears" came into view
# (a tab strip that scrolls sideways to show the selected tab, live WET tabs), it was not revealed.
PEERS_JS = wrap("""
  const el = __AP.byFp(arg[0]);
  if (!el) return [];
  const ITEM = ['tab', 'menuitem', 'menuitemradio', 'menuitemcheckbox', 'option', 'radio', 'treeitem'];
  const role = (el.getAttribute('role') || '').toLowerCase();
  if (!ITEM.includes(role)) return [];
  const box = el.closest('[role=tablist],[role=menu],[role=menubar],[role=listbox],[role=radiogroup],[role=tree]');
  if (!box) return [];
  return arg[1].filter((f) => { const t = __AP.byFp(f); return t && t !== el && box.contains(t)
    && (t.getAttribute('role') || '').toLowerCase() === role && t.closest('[role=tablist],[role=menu],[role=menubar],[role=listbox],[role=radiogroup],[role=tree]') === box; });
""")

# The element holding a shown line of text: the smallest visible element whose text contains it, widened to the
# outermost ancestor with the same text (the box that is hidden and shown, not a span inside it).
BOX_JS = wrap("""
  const want = String(arg).replace(/\\s+/g, ' ').trim();
  if (!want) return null;
  const txt = (e) => (e.innerText || '').replace(/\\s+/g, ' ').trim();
  let best = null;
  for (const e of document.body.querySelectorAll('*')) {
    if (!__AP.isVisible(e) || !txt(e).includes(want)) continue;
    if (!best || best.contains(e)) best = e;
  }
  if (!best || best === document.body) return null;
  while (best.parentElement && best.parentElement !== document.body && txt(best.parentElement) === txt(best)) best = best.parentElement;
  return __AP.fp(best);
""")

# Brings the control into view as a pointer user would before using it (centred when it is outside the viewport), so
# that what scrolling alone shows (a sticky header, lazy content) is already on the page before the action.
SCROLL_TO_JS = wrap("""
  const e = __AP.byFp(arg);
  if (!e) return false;
  const r = e.getBoundingClientRect();
  if (r.bottom < 0 || r.top > innerHeight || r.right < 0 || r.left > innerWidth) e.scrollIntoView({block: 'center', inline: 'nearest'});
  return true;
""")

# The checked state of every check box and radio button: {fp: checked}. What a click on a styled overlay changed.
CHECKED_JS = wrap("""
  const out = {};
  let n = 0;
  for (const i of document.querySelectorAll('input[type=checkbox],input[type=radio]')) {
    out[__AP.fp(i)] = !!i.checked;
    if (++n >= 300) break;
  }
  return out;
""")


# Scroll positions of the page and of every scrolled container: [[fp | "", top, left], ...] ("" = the window).
SCROLLS_JS = wrap("""
  const out = [['', scrollY, scrollX]];
  for (const el of (document.body ? document.body.querySelectorAll('*') : [])) {
    if (el.scrollTop || el.scrollLeft) out.push([__AP.fp(el), el.scrollTop, el.scrollLeft]);
    if (out.length >= 200) break;
  }
  return out;
""")

# Put scroll positions back: arg = [[fp | "", top, left], ...]; containers absent from it go back to 0. What only a
# scroll showed (focus scrolled a dialog's panel, live Deque) is then out of view again, as it was before the action.
SCROLL_RESTORE_JS = wrap("""
  const want = new Map(arg.map(x => [x[0], x]));
  for (const el of (document.body ? document.body.querySelectorAll('*') : [])) {
    if (!(el.scrollTop || el.scrollLeft)) continue;
    const w = want.get(__AP.fp(el));
    el.scrollTop = w ? w[1] : 0; el.scrollLeft = w ? w[2] : 0;
  }
  for (const [fp, top, left] of arg) {
    if (fp === '') { window.scrollTo(left, top); continue; }
    const el = __AP.byFp(fp); if (el) { el.scrollTop = top; el.scrollLeft = left; }
  }
  return true;
""")


# A point of the control that a pointer can reach (the control or a part of it is on top there): its centre may be
# under another layer while the rest shows (live bstackdemo: the cart's "X", half under the site header). Null when
# no point of a 5 x 5 grid inside it is on top.
VISIBLE_POINT_JS = wrap("""
  const e = __AP.byFp(arg);
  if (!e) return null;
  const r = e.getBoundingClientRect();
  if (r.width < 2 || r.height < 2) return null;
  for (const fy of [0.5, 0.7, 0.3, 0.9, 0.1]) for (const fx of [0.5, 0.3, 0.7, 0.1, 0.9]) {
    const x = r.left + r.width * fx, y = r.top + r.height * fy;
    if (x < 0 || y < 0 || x >= innerWidth || y >= innerHeight) continue;
    const t = document.elementFromPoint(x, y);
    if (t && (t === e || e.contains(t))) return {x, y};
  }
  return null;
""")

# Whether the element is shown (visible, with text).
SHOWN_JS = wrap("""
  const e = __AP.byFp(arg);
  return !!e && __AP.isVisible(e) && (e.innerText || '').trim().length > 0;
""")

# Where focus is and where the target is in the Tab sequence: [target index, focus index, length]. Index -1: not in
# it (focus on the document). The target counts as the first tabbable element that is it, holds it, or is inside it.
TAB_DISTANCE_JS = wrap("""
  const el = __AP.byFp(arg);
  const all = Array.from(document.querySelectorAll('*')).filter((t) => { try { return __AP.isTabbable(t); } catch (e) { return false; } });
  const pos = all.filter((t) => t.tabIndex > 0).sort((a, b) => a.tabIndex - b.tabIndex);
  const seq = pos.concat(all.filter((t) => t.tabIndex === 0));
  const ti = el ? seq.findIndex((t) => t === el || t.contains(el) || el.contains(t)) : -1;
  const a = document.activeElement;
  const ci = a && a !== document.body ? seq.findIndex((t) => t === a || t.contains(a)) : -1;
  // The browser's own sequence is longer: it also stops on rendered elements that are transparent, tiny or clipped
  // (a submenu's links at opacity 0, shown by :focus-within). Their count bounds one full Tab cycle.
  const FOC = 'a[href],area[href],button,input:not([type=hidden]),select,textarea,summary,iframe,[tabindex],[contenteditable=""],[contenteditable=true]';
  const rendered = Array.from(document.querySelectorAll(FOC)).filter((t) => t.tabIndex >= 0 && !t.disabled && !t.closest('[inert]')
    && t.getClientRects().length > 0 && getComputedStyle(t).visibility !== 'hidden').length;
  return [ti, ci, seq.length, rendered];
""")

# Is focus on the element, or inside it?
FOCUS_IN_JS = wrap("""
  const el = __AP.byFp(arg); const f = __AP.deepActive();
  if (!(el && f)) return false;
  if (f === el || el.contains(f)) return true;
  // A composite that keeps DOM focus on itself and points at its active item (aria-activedescendant: a list box, a
  // combo box, a grid): the item it points at is where keyboard focus is (WAI-ARIA APG).
  const id = f.getAttribute && f.getAttribute('aria-activedescendant');
  if (!id) return false;
  const act = f.getRootNode().getElementById ? f.getRootNode().getElementById(id) : document.getElementById(id);
  return !!(act && (act === el || el.contains(act) || act.contains(el)));
""")

ARROWS = ("ArrowDown", "ArrowRight")
MAX_ARROWS = 15
MAX_ATTEMPTS = 8


# --------------------------------------------------------------------------------------------- goal reachability

def keyboard_states(graph: Any) -> set[str]:
    """States a keyboard user reaches from the start: the start state, then the target of every keyboard-operable edge
    from a state already reached (a fixed point over the crawl's edges)."""
    if not graph.states:
        return set()
    reached = {graph.states[0].id}
    changed = True
    while changed:
        changed = False
        for e in graph.edges:
            if e.source in reached and e.keyboard_ok and e.target and e.target not in reached:
                reached.add(e.target)
                changed = True
    return reached


def _norm(t: str) -> str:
    return " ".join((t or "").lower().split())


def _added(line: str, before: list[str]) -> str:
    """The words a line adds to what the page showed: a tip shown inline ("Shipping (i)Orders ship ...") minus the
    longest line it grew from ("Shipping (i)")."""
    n = _norm(line)
    grown = max((b for b in (_norm(x) for x in before) if len(b) >= 2 and b in n and b != n), key=len, default="")
    return " ".join(n.replace(grown, " ", 1).split()) if grown else n


def goal_route(graph: Any, e: Any, kb: set[str], lines: dict[str, list[str]]) -> str | None:
    """A keyboard route to the outcome of the pointer edge `e`, if any; else None.

    - navigation: the destination page is reached by keyboard (another link, another page);
    - information (a hover or a click that only shows words): the same words are shown in a state the keyboard reaches;
    - an action (anything else): the same outcome from another keyboard-operable control in the same state."""
    state_url = {s.id: s.url for s in graph.states}
    if e.kind == "navigate":
        dest = _key(e.target_url or "")
        for s in graph.states:
            k = _key(s.url)
            if s.id in kb and s.id != e.source and (k == dest or ("?" not in dest and k.split("?")[0] == dest)
                                                     or (e.target and s.id == e.target)):
                via = next((x for x in graph.edges if x.target == s.id and x.keyboard_ok and x.source in kb), None)
                return f"the same page is reached by keyboard ({'via ' + repr(via.label) if via else 'another route'})"
        return None
    words = [w for w in ([e.effect_text] if e.effect_text else []) + list(e.effect_lines or []) if w and len(w) >= 4]
    # Only what a hover shows is information whose words alone are the goal. A click is an action: other controls'
    # status lines ("onclick Event Fired" from every test control of a demo) are not its outcome.
    info_only = e.how == "hover"
    if words and info_only:
        need = [w for w in (_added(w, lines.get(e.source, [])) for w in dict.fromkeys(words[:6])) if len(w) >= 8]
        for sid in kb:
            if sid == e.target or not need:
                continue
            shown = [_norm(x) for x in lines.get(sid, [])]
            if all(any(w in x for x in shown) for w in need):
                return f"the same words are shown in a state the keyboard reaches ({state_url.get(sid, sid)})"
        # ... or by a keyboard-operable control (a disclosure that shows them) in a state the keyboard reaches.
        for x in graph.edges:
            if x is e or not x.keyboard_ok or x.source not in kb:
                continue
            shown = [_norm(t) for t in ([x.effect_text] if x.effect_text else []) + list(x.effect_lines or [])]
            if shown and all(any(w in t for t in shown) for w in need):
                return f"the same words are shown by '{x.label}', which works by keyboard"
    for x in graph.edges:
        if x is e or x.source != e.source or not x.keyboard_ok or x.kind != e.kind:
            continue
        # For an action, the same outcome means the same revealed state (two controls opening one dialog or menu). Words
        # alone do not make two actions one function: an event of the same kind ("a dialog opened") or the same status
        # line ("onclick Event Fired" from every test control of a demo) would count every control as every other.
        same = e.kind == "reveal" and e.target and x.target == e.target
        if same:
            return f"the same outcome from '{x.label}' by keyboard"
    return None


INTERACTIVE_TAGS = {"a", "button", "input", "select", "textarea", "summary"}


def native_activation(c: Any, e: Any) -> str | None:
    """Phase 9b (live10 innorater "Get Started"): a native link or button that the keyboard focuses runs the same click
    handler on Enter as on a click (the browser's own behaviour), unless the page listens only for the press itself
    (mousedown, pointerdown). Such a control is not a keyboard barrier, whatever the two runs happened to show."""
    if c is None or e.how != "click" or not e.keyboard_reachable:
        return None
    tag = (getattr(c, "tag", "") or "").lower()
    if not ((tag == "a" and getattr(c, "href", None)) or tag in {"button", "summary"}):
        return None
    ev = getattr(c, "evidence", None) or {}
    own = set(ev.get("activate") or [])
    if own - {"click"}:
        return None  # a press handler (mousedown, pointerdown, touchstart): Enter does not run it
    return f"a native {tag} the keyboard focuses: Enter runs the same click handler (browser behaviour)"


def shown_controls_in_tab_order(crawler: Any, e: Any) -> str | None:
    """Phase 9b (live10 innorater portfolio: a hover overlay whose links are transparent but in the Tab order): when
    every control a reveal shows is already reached by Tab without it, the keyboard user reaches what it offers."""
    tgt = crawler.snapshots.get(e.target) if e.target else None
    src = crawler.snapshots.get(e.source)
    stops = set((getattr(crawler, "stops", {}) or {}).get(e.source) or [])
    if src is None or not stops:
        return None
    before = {c.fp for c in src.controls if c.visible}
    interactive = lambda c: (c.tag or "").lower() in INTERACTIVE_TAGS or (c.role or "") in {"button", "link", "menuitem", "tab"}  # noqa: E731
    if tgt is not None:
        shown = [c for c in shown_controls(crawler, e) or [] if c.fp != e.control_fp and interactive(c)]
        fps = [c.fp for c in shown]
        names = ", ".join(repr(c.label()[:30]) for c in shown[:3])
    else:
        # No state of its own (the state limit, or a hover overlay): the controls the probe saw it show.
        by_fp = {c.fp: c for c in src.controls}
        fps = [f for f in (getattr(e, "shown_fps", None) or []) if f != e.control_fp and f not in before
               and (f not in by_fp or interactive(by_fp[f]))]
        # What it shows of its own (inside it), when it shows any: not a header that came in as the page scrolled.
        inside = [f for f in fps if f.startswith(e.control_fp + " > ")]
        fps = inside or fps
        # The controls themselves, not their parts (a link's icon is reached with the link).
        fps = [f for f in fps if not any(f != g and f.startswith(g + " > ") for g in fps)]
        names = ", ".join(repr(by_fp[f].label()[:30]) if f in by_fp else repr(f[-30:]) for f in fps[:3])
    if not fps or not all(f in stops for f in fps):
        return None
    return f"the controls it shows are reached by Tab without it ({names})"


def pointer_only_states(graph: Any, kb: set[str]) -> dict[str, str]:
    """States the keyboard never reaches, each mapped to the pointer edge that opens it (the root of its dependents)."""
    out: dict[str, str] = {}
    for e in graph.edges:
        if e.target and e.target not in kb and e.kind in ("reveal", "navigate") and e.source in kb and not e.keyboard_ok:
            out.setdefault(e.target, e.id)
    changed = True
    while changed:  # states opened from inside those, by any edge
        changed = False
        for e in graph.edges:
            if e.source in out and e.target and e.target not in kb and e.target not in out:
                out[e.target] = out[e.source]
                changed = True
    return out


# --------------------------------------------------------------------------------------------- route search

# The links a keyboard user can follow on a page: visible, in the Tab order, with an address. Read-only.
LINKS_JS = wrap("""
  const out = [];
  for (const a of document.querySelectorAll('a[href]')) {
    try { if (__AP.isTabbable(a) && __AP.isVisible(a)) out.push([a.href, (a.textContent || '').replace(/\\s+/g, ' ').trim().slice(0, 60)]); } catch (e) {}
    if (out.length >= 1000) break;
  }
  return out;
""")


def _key(url: str) -> str:
    from accesspath.explore.crawler import normalize_url

    return normalize_url(url or "").split("#")[0].rstrip("/")


def _segments(url: str) -> list[str]:
    from urllib.parse import urlsplit

    p = urlsplit(url)
    return [p.hostname or ""] + [x for x in p.path.split("/") if x]


class RouteSearch:
    """Global keyboard reachability of pages (KAFE's whole-graph check), searched on demand: from the pages a keyboard
    user reaches, follow only links a keyboard user can follow (visible, in the Tab order), best first by how much of
    the target's address a page shares, within a budget of page loads shared by all searches of one exploration.

    find(target) -> ("found", route) | ("exhausted", why) | ("budget", why). "exhausted" means every in-scope page a
    keyboard user can reach from the start was read and none links to the target: only then is there no route."""

    def __init__(self, crawler: Any, kb: set[str], budget: int = 30, deadline_s: float = 240.0) -> None:
        import time

        self.c = crawler
        self.budget = budget
        self.until = time.monotonic() + deadline_s
        self.loaded: set[str] = set()
        self.reach: dict[str, tuple[str | None, str]] = {}  # page key -> (the page it is linked from, link text)
        self.url_of: dict[str, str] = {}
        g = crawler.graph
        states = {s.id: s for s in g.states}
        for s in g.states:
            if s.id not in kb or crawler.recipes[s.id].steps:
                continue
            k = _key(s.url)
            self.reach.setdefault(k, (None, ""))
            self.url_of.setdefault(k, s.url)
            self.loaded.add(k)
            for gc in s.controls:
                if gc.href and gc.keyboard_reachable:
                    self._add(gc.href, k, gc.label)
        for e in g.edges:
            if e.kind == "navigate" and e.keyboard_ok and e.source in kb and e.target_url:
                src = states.get(e.source)
                self._add(e.target_url, _key(src.url) if src else None, e.label)

    def _add(self, url: str, src: str | None, text: str) -> None:
        k = _key(url)
        if k and k not in self.reach:
            self.reach[k] = (src, (text or "").strip()[:50])
            self.url_of[k] = url

    def route(self, k: str) -> str:
        hops: list[str] = []
        seen: set[str] = set()
        while k in self.reach and k not in seen:
            seen.add(k)
            src, text = self.reach[k]
            if src is None:
                hops.append(self.url_of.get(k, k))
                break
            hops.append(f"'{text}'")
            k = src
        return " -> ".join(reversed(hops))

    def _loadable(self, k: str) -> bool:
        u = self.url_of.get(k, "")
        return k not in self.loaded and self.c._in_scope(u) and not self.c._denied(u)

    async def find(self, target: str, hint: str | None = None) -> tuple[str, str]:
        import time

        from accesspath.explore.crawler import Recipe

        t = _key(target)
        tseg = _segments(target)
        hk = _key(hint) if hint else None
        while True:
            if t in self.reach:
                return "found", self.route(t)
            if "?" not in t:  # an address with no query: the same page with one counts (a redirect adds one)
                same = next((k for k in self.reach if k.split("?")[0] == t), None)
                if same:
                    return "found", self.route(same)
            todo = [k for k in self.reach if self._loadable(k)]
            if not todo:
                return "exhausted", f"every page a keyboard user reaches in scope ({len(self.loaded)}) was read"
            if self.budget <= 0 or time.monotonic() > self.until:
                return "budget", f"no keyboard route found in the {len(self.loaded)} pages read (search budget reached)"

            def score(k: str) -> tuple[int, int]:
                seg = _segments(self.url_of.get(k, k))
                common = 0
                for a, b in zip(seg, tseg):
                    if a != b:
                        break
                    common += 1
                return (common + (1 if k == hk else 0), -len(seg))

            k = max(todo, key=score)
            self.loaded.add(k)
            self.budget -= 1
            try:
                async with self.c._open(Recipe(url=self.url_of[k]), keyboard=False) as (page, _ex, ok):
                    links = await page.evaluate(LINKS_JS) if ok else []
                    if ok and _key(page.url) != k:  # redirected: the page reached is the one it lands on
                        self._add(page.url, k, "(redirect)")
                        k = _key(page.url)
                        self.loaded.add(k)
            except Exception:  # noqa: BLE001  (a page that cannot be read adds no links)
                links = []
            for href, text in links or []:
                self._add(href, k, text)


OTHER_TAGS = {"input", "select", "textarea", "button"}
OTHER_ROLES = {"button", "textbox", "combobox", "searchbox"}


SHOWN_FPS_CAP = 60  # a probe records at most this many controls it showed (Edge.shown_fps); a full list may be cut


def present_in(controls: Any, visible_only: bool = True) -> tuple[set[str], set[tuple[str, str]]]:
    """What a state shows, for telling what another copy of the page shows anew: the visible controls' fingerprints,
    and for those whose ids carry numbers, (fingerprint with the numbers blanked, label). Ids a script generates at each
    load (a menu plugin's "sm-<clock>-<n>") differ between two copies of one page: the same "Products" anchor has
    another fingerprint in the copy a reveal was replayed in, and was taken for something the reveal showed (live
    bito.ai, 20261215-002139-e9176c: 12 dependents "Use 'Products' in what 'li' opens" behind decorative icons)."""
    from accesspath.explore.crawler import _fp_shape

    fps: set[str] = set()
    keyed: set[tuple[str, str]] = set()
    for c in controls or []:
        if visible_only and not c.visible:
            continue
        fps.add(c.fp)
        shape = _fp_shape(c.fp)
        if shape != c.fp:
            keyed.add((shape, c.label()))
    return fps, keyed


def was_present(c: Any, before: tuple[set[str], set[tuple[str, str]]]) -> bool:
    from accesspath.explore.crawler import _fp_shape

    if c.fp in before[0]:
        return True
    shape = _fp_shape(c.fp)
    return shape != c.fp and (shape, c.label()) in before[1]


def probe_saw(e: Any, c: Any) -> bool:
    """Whether the probe of `e` saw its action show control `c` (of the target state's copy): the same element, an
    element inside one it showed or one holding it, or one of the same shape when its id carries a generated number.
    The probe compares the page with itself after the control was scrolled into view, so what scrolling alone shows
    (a sticky copy of the header, lazy content) is not among what it showed; the target state's own copy is compared
    with the source state's copy, which was never scrolled. With no record (a dialog counted, no control) or a record
    that may be cut, the state's own difference stands."""
    from accesspath.explore.crawler import _fp_shape

    shown = list(getattr(e, "shown_fps", None) or [])
    if not shown or len(shown) >= SHOWN_FPS_CAP:
        return True
    f = c.fp
    if f in shown or any(f.startswith(s + " > ") or s.startswith(f + " > ") for s in shown):
        return True
    shape = _fp_shape(f)
    if shape == f:
        return False
    return any(shape == x or shape.startswith(x + " > ") or x.startswith(shape + " > ")
               for x in (_fp_shape(s) for s in shown))


def shown_controls(crawler: Any, e: Any) -> list[Any] | None:
    """The controls a reveal edge shows, read in its target state: visible there, not shown by the source state (ids
    with generated numbers compared by shape and label), and seen shown by the probe itself. None when the edge has no
    target state."""
    tgt = crawler.snapshots.get(e.target) if e.target else None
    if tgt is None:
        return None
    src = crawler.snapshots.get(e.source)
    before = present_in(src.controls if src else [])
    return [c for c in tgt.controls if c.visible and not was_present(c, before) and probe_saw(e, c)]


def reveals_only_links(crawler: Any, e: Any) -> bool:
    """Whether what a reveal shows is only links (a menu of destinations). A panel that also shows a form field or a
    button (a search form, a dialog) offers more than its links: reaching them elsewhere is not the same outcome."""
    shown = shown_controls(crawler, e)
    if shown is None:
        return not any(not x[0] and x[1] == "other" for x in (e.revealed_links or []) if len(x) == 2)
    # Menu items wrapping their links (li, div) are part of a menu; a form field or a button is something more.
    return not any(c.tag in OTHER_TAGS or (c.role or "") in OTHER_ROLES for c in shown)


def revealed_links(crawler: Any, e: Any) -> list[tuple[str, str]]:
    """The links a reveal edge shows (a menu's items): visible in its target state, not visible in its source."""
    src = crawler.snapshots.get(e.source)
    here = _key(getattr(src, "url", "") or "")
    shown = shown_controls(crawler, e)
    if shown is None:  # no state was made for it: the links recorded by the probe
        return list(dict.fromkeys((h, t) for h, t in (tuple(x) for x in (e.revealed_links or [])) if h and _key(h) != here))
    out = []
    for c in shown:
        # A link to the page itself ("#", a fragment) is an in-page action, not a destination.
        if c.tag == "a" and c.href and not c.href.startswith("javascript:") \
                and _key(c.href) != here:
            out.append((c.href, c.label()[:50]))
    return list(dict.fromkeys(out))


# --------------------------------------------------------------------------------------------- graph verdicts

UNNAMED = {"div", "span", "generic", "control", "group", "section", "li", "img", "svg", "i"}


def _name(e: Any, state: Any = None, root: Any = None) -> str:
    """Task names as earlier phases wrote them, so reports read the same."""
    label = (e.label or e.role or "control").strip()[:60]
    if label.lower() in UNNAMED:
        label = "unnamed control"  # a bare tag or role is not a name a person would use
    if state is not None and getattr(state, "reveal_fp", None) == e.control_fp:
        return f"Use '{label}' again to close it"
    if root is not None:
        rl = (root.label or root.role or "control").strip()[:60]
        return f"Use '{label}' in the '{rl}' menu" if root.how == "hover" else f"Use '{label}' in what '{rl}' opens"
    if e.kind == "reveal":
        return f"Show what '{label}' reveals"
    if e.how == "hover":
        return f"See what hovering '{label}' shows"
    if e.kind == "navigate":
        return f"Follow '{label}'"
    return f"Use '{label}'"


def _record(e: Any, state: Any, verdict: str, reason: str, evidence: dict[str, Any], root: Any = None) -> dict[str, Any]:
    return {
        "workflow": {"id": f"kfg-{e.id}", "name": _name(e, state, root), "kind": "control", "state": e.source,
                     "start_url": getattr(state, "url", ""),
                     "steps": [{"action": "hover" if e.how == "hover" else "activate", "target": e.label, "anchor": e.control_fp}]},
        "verdict": verdict, "confirmed": verdict == "barrier_confirmed", "verdict_reason": reason, "run_id": "",
        "kfg": evidence,
    }


def reconcile(out: list[dict[str, Any]]) -> None:
    """Phase 9c: one control, one verdict (in place). A control confirmed as a barrier by one record and judged no
    barrier by another, used the same way (same action, same kind of outcome) on the same element or on an element
    inside it, in the same state, is not two findings that disagree: the observations of it disagree, so neither
    stands as a confirmed barrier; the record becomes inconclusive and says why. The same element used in two ways
    (hover, click) is two functions: each record's name then says which, so the two verdicts do not read as one."""
    def anchor(r: dict[str, Any]) -> str:
        return r["workflow"]["steps"][0]["anchor"]

    def related(a: str, b: str) -> bool:
        return a == b or a.startswith(b + " > ") or b.startswith(a + " > ")

    clear = [r for r in out if r["verdict"] == "no_barrier"]
    for r in out:
        if r["verdict"] != "barrier_confirmed" or not clear:
            continue
        st, a, kv = r["workflow"]["state"], anchor(r), r.get("kfg") or {}
        same = [k for k in clear if k["workflow"]["state"] == st and related(a, anchor(k))
                and (k.get("kfg") or {}).get("how") == kv.get("how") and (k.get("kfg") or {}).get("kind") == kv.get("kind")]
        if same:
            k = same[0]
            r["verdict"], r["confirmed"] = "inconclusive", False
            r["verdict_reason"] = (f"the same control, used the same way, was also judged no barrier in this audit "
                                   f"('{k['workflow']['name'][:60]}': {str(k.get('verdict_reason') or '')[:120]}): the two "
                                   f"observations disagree. This record: {r.get('verdict_reason') or ''}")[:600]
            kv.setdefault("reconciled_with", k["workflow"]["id"])
            continue
        other_use = [k for k in clear if k["workflow"]["state"] == st and anchor(k) == a
                     and (k.get("kfg") or {}).get("how") != kv.get("how")]
        for k in ([r] + other_use) if other_use else []:
            w = k["workflow"]
            how = (k.get("kfg") or {}).get("how") or "click"
            tag = " (by hover)" if how == "hover" else " (by click)"
            if not w["name"].endswith(tag):
                w["name"] = (w["name"] + tag)[:160]


def _related(a: str, b: str) -> bool:
    """The same element, or one inside the other (a menu item and its anchor)."""
    return a == b or a.startswith(b + " > ") or b.startswith(a + " > ")


def merge_same_outcome(out: list[dict[str, Any]], edges: dict[str, Any],
                       not_outcome: dict[str, set[str]] | None = None) -> None:
    """Phase 9c (in place): one element (or an element and one inside it: a menu item and its anchor) whose hover and
    click show the same thing (the same controls, or the same words
    when neither shows a control), both confirmed in the same state, is one finding: a tooltip shown under the pointer
    is shown by a click too, since the pointer rests on the element. The first record is kept and names both actions;
    the other's evidence is kept in it ("same_outcome"). Different elements are never merged, and neither are records
    with different verdicts (each states what was observed).

    `not_outcome`: state -> controls this audit saw shown there without any control's action (after an input that
    targets nothing, or on a copy of the state with no action: Crawler.any_input, Crawler.shown_anyway). They are left
    out of both outcomes compared (unless they are all an outcome holds): content a site's delayed scripts show a moment
    after the first input (live bito.ai: a help beacon's buttons) may land inside one probe's watch and not the other's,
    and the hover and the click of one logo then looked different."""
    from accesspath.explore.crawler import _fp_shape

    def outcome(r: dict[str, Any]) -> tuple[frozenset[str], str] | None:
        e = edges.get((r.get("kfg") or {}).get("edge"))
        if e is None:
            return None
        shown = list(getattr(e, "shown_fps", None) or [])
        anyway = (not_outcome or {}).get(r["workflow"]["state"]) or set()
        own = [f for f in shown if f not in anyway]
        fps = frozenset(_fp_shape(f) for f in (own or shown))
        text = _norm(getattr(e, "effect_text", None) or "")
        return (fps, text) if fps or text else None

    def same(a: tuple[frozenset[str], str], b: tuple[frozenset[str], str]) -> bool:
        if a[0] and b[0]:
            return a[0] == b[0]
        return not a[0] and not b[0] and a[1] == b[1]

    drop: set[int] = set()
    for i, r in enumerate(out):
        kv = r.get("kfg") or {}
        if id(r) in drop or r["verdict"] != "barrier_confirmed" or kv.get("how") not in ("hover", "click"):
            continue
        mine = outcome(r)
        if mine is None:
            continue
        for k in out[i + 1:]:
            kk = k.get("kfg") or {}
            if id(k) in drop or k["verdict"] != r["verdict"] or k["workflow"]["state"] != r["workflow"]["state"] \
                    or not _related(k["workflow"]["steps"][0]["anchor"], r["workflow"]["steps"][0]["anchor"]) \
                    or kk.get("kind") != kv.get("kind") or kk.get("how") in (None, kv.get("how")):
                continue
            theirs = outcome(k)
            if theirs is None or not same(mine, theirs):
                continue
            drop.add(id(k))
            kv.setdefault("same_outcome", []).append(
                {"edge": kk.get("edge"), "how": kk.get("how"), "workflow_id": k["workflow"]["id"],
                 "verdict_reason": k.get("verdict_reason"), "repeat": kk.get("repeat")})
            w = r["workflow"]
            base = re.sub(r" \(by (hover|click)\)$", "", w["name"])
            w["name"] = (base + " (by hover or click)")[:160]
            r["verdict_reason"] = (f"{r.get('verdict_reason') or ''}; the pointer {kk.get('how')} shows the same, and "
                                   f"the keyboard cannot either ({str(k.get('verdict_reason') or '')[:160]})")[:600]
    if drop:
        out[:] = [r for r in out if id(r) not in drop]


MAX_MENU_TARGETS = 12
SLOW_REPEAT = 3.0  # the confirming repeat's wait factor (Crawler.slow)


_WAIT: Any = object()  # graph_verdicts: a keyboard route that depends on repeats still running


def _template(c: Any, e: Any) -> tuple[str, ...]:
    """The control template of a repeat: element path and name with numbers as "#", action, outcome kind."""
    return (re.sub(r"\d+", "#", re.sub(r"\\3([0-9]) ?", r"\1", c.fp)), re.sub(r"\d+", "#", c.label().lower()), e.how,
            e.kind)


def _confirmed(e: Any, dom: bool, inside: Any, evidence: dict[str, Any]) -> tuple[str, str]:
    """The confirmed-barrier verdict and reason of an edge (before its repeat), as graph_verdicts words it."""
    if dom:
        evidence["pointer"] = "the page keeps the mouse from this control (pointer-events: none under the pointer); " \
            "its function was shown by its own click handler, run on it"
    return "barrier_confirmed", ("(the page stops the mouse here too: shown through the control's own "
                                 "click handler) " if dom else "") + f"the pointer {('hover' if e.how == 'hover' else 'click')} " \
        f"{'navigates' if e.kind == 'navigate' else 'reveals content' if e.kind == 'reveal' else 'changes the page'}; " \
        f"the keyboard cannot: {e.note or 'no key reproduced it'}" + (
            f" (tested inside a state that only the pointer opens, through '{inside.label}': set up with the pointer, "
            "then the keyboard alone)" if inside is not None else "")


async def graph_verdicts(crawler: Any, repeat: bool = True, deadline_s: float = 120.0,
                         route_budget: int = 30, rep_budget_s: float = 420.0, parallel: int = 1,
                         stop_by: float | None = None) -> list[dict[str, Any]]:
    """Verdicts from the keyboard flow graph alone (no AI): every pointer edge whose keyboard check and key repertoire
    failed and whose outcome no keyboard path reaches is probed again in fresh contexts. Confirmed when the pointer
    outcome repeats and the keyboard fails again. Edges inside states only the pointer opens are dependents of the edge
    that opens them.

    Perf P4: with `parallel` > 1 the confirming repeats (independent controls, each in fresh contexts at the slow wait
    factor) run up to that many at a time (fewer than the crawler's context limit; one browser-context slot of the host
    each on live sites), while the edges after them are judged. The verdicts are those of one repeat at a time, in
    order: repeats of one control template or one element run one after another, in order (the template's failure
    count, the element's records); each repeat's outcome (an edge found keyboard-operable after all, its skip records,
    the controls it clicked through their own handler) is applied in edge order; and an edge whose keyboard route could
    depend on a repeat still running waits for it (goal_route is evaluated with and without those repeats' edges made
    keyboard-operable: when the two answers differ, it waits)."""
    import asyncio
    import time
    from collections import deque

    from accesspath.browser.pacing import context_slots
    from accesspath.deadline import Stalled, bounded

    g = crawler.graph
    kb = keyboard_states(g)
    deps = pointer_only_states(g, kb)
    states = {s.id: s for s in g.states}
    edges = {e.id: e for e in g.edges}
    out: list[dict[str, Any]] = []
    seen: set[tuple[str, ...]] = set()
    search: RouteSearch | None = None
    rep_fails: dict[tuple[str, ...], int] = {}  # control template -> confirming repeats where every key failed
    rep_spent = [0.0]  # seconds spent trying every key again (bounded by rep_budget_s per site)
    limits = getattr(crawler, "limits", None)
    workers = max(1, min(int(parallel or 1), int(getattr(limits, "concurrency", 2) or 2) - 1))
    sem = asyncio.Semaphore(workers)
    pending: deque[dict[str, Any]] = deque()  # repeats started, not yet applied (edge order)
    lanes: dict[tuple[Any, ...], asyncio.Future[Any]] = {}  # template / element -> its latest repeat
    started: list[asyncio.Future[Any]] = []

    async def run_repeat(e: Any, st: Any, c: Any, after: list[asyncio.Future[Any]]) -> tuple[Any, dict[str, Any]]:
        if after:
            await asyncio.wait(after)  # the template's / element's earlier repeats first, in order
        again, loc = await repeat_once(e, st, c)
        if again is None and not getattr(getattr(crawler, "cancel", None), "cancelled", False) \
                and (stop_by is None or time.monotonic() < stop_by):
            # The repeat returned nothing (its probe stalled or failed, or no slot): that says nothing about the page.
            # It is run once more; only an outcome that then differs counts as "did not repeat".
            again, loc2 = await repeat_once(e, st, c)
            loc2["skips"] = loc["skips"] + loc2["skips"]
            loc2["dom"] = loc["dom"] | loc2["dom"]
            loc = loc2
            loc["retried"] = True
        return again, loc

    async def repeat_once(e: Any, st: Any, c: Any) -> tuple[Any, dict[str, Any]]:
        loc: dict[str, Any] = {"skips": [], "dom": set()}
        again = None
        try:
            async with sem:
                async with context_slots(getattr(st, "url", "") or getattr(crawler, "start_url", ""), 1):
                    with crawler.isolated(slow=SLOW_REPEAT) as loc:
                        if c is not None and st is not None:
                            try:
                                # The plain probe again (pointer, then Tab + Enter/Space): the key repertoire was tried
                                # once.
                                again, _r, again_fps = await bounded(crawler._probe_once(st, e.how, c), deadline_s)
                                # (Phase 9b, it15 deque-mars: a carousel arrow's click read once as showing links, as
                                # another carousel turned by itself, then as changing the page in place: the keys were
                                # tried on the repeat's outcome only with Tab + Enter, and the control near it that does
                                # the same was missed.)
                                same_kind = again is not None and (again.kind == e.kind or {again.kind, e.kind} <= {"reveal", "effect"})
                                if again is not None and again.keyboard_ok is False and same_kind \
                                        and "could not be reproduced" not in (again.note or ""):
                                    # Every keyboard alternative is tried again, slowly and alone: a barrier is confirmed
                                    # only when all of them fail twice (live uic "TOPICS": the arrow keys opened it
                                    # alone, not under the load of a parallel crawl).
                                    tkey = _template(c, e)
                                    unfinished = "did not finish" in (e.note or "")
                                    if rep_fails.get(tkey, 0) < 2 and (unfinished or rep_spent[0] < rep_budget_s):
                                        t0 = _time.monotonic()
                                        await bounded(crawler._kb_repertoire(st, e.how, c, again, again_fps), 4 * deadline_s)
                                        rep_spent[0] += _time.monotonic() - t0
                                        if not again.keyboard_ok:
                                            rep_fails[tkey] = rep_fails.get(tkey, 0) + 1
                                    elif rep_fails.get(tkey, 0) < 2:
                                        # The site's time for second tries of every key is spent: they were tried once
                                        # (above).
                                        again.note = (again.note or "") + "; other keys were tried once (the time for " \
                                            "trying them again on this site was spent)"
                                    else:
                                        again.note = (again.note or "") + "; other keys not tried again: they failed on " \
                                            "this repeat for 2 other controls made from the same template"
                            except Stalled:
                                again = None
                            except Exception:  # noqa: BLE001
                                again = None
        except Exception:  # noqa: BLE001  (no slot could be had: no repeat, as when the probe itself fails)
            again = None
        return again, loc

    def apply(job: dict[str, Any]) -> None:
        """A finished repeat's outcome, in edge order (as if it had run alone at this point)."""
        again, loc = job["task"].result()
        e, st, evidence, inside = job["e"], job["st"], job["evidence"], job["inside"]
        g.unexplored.extend(loc["skips"])
        clicked = getattr(crawler, "_dom_clicked", None)
        dom = e.control_fp in (clicked or set())  # the crawl's and earlier repeats' (not this repeat's own), as before
        if clicked is not None:
            clicked |= loc["dom"]
        verdict, reason = _confirmed(e, dom, inside, evidence)
        in_place = {"reveal", "effect"}
        if again is None:
            verdict, reason = "inconclusive", ("the repeat in a fresh context could not be completed (" +
                                               ("twice" if loc.get("retried") else "once") + "): no second observation")
        elif again.kind != e.kind and not {again.kind, e.kind} <= in_place:
            # (Phase 9b, live10 innorater filters: an animated filter read once as showing items, once as hiding
            # them; both are the page changing in place.)
            verdict, reason = "inconclusive", "the pointer outcome did not repeat in a fresh context"
        elif again.keyboard_ok:
            verdict, reason = "no_barrier", f"the keyboard reached it on the repeat ({again.note})"
            e.keyboard_ok, e.note = True, again.note
            e.kb_evidence = again.kb_evidence or "activated"
        elif "did not finish" in (e.note or "") and "did not finish" in (again.note or ""):
            verdict, reason = "inconclusive", "not every keyboard alternative could be tried in time"
        evidence["repeat"] = None if again is None else {"kind": again.kind, "keyboard_ok": again.keyboard_ok,
                                                         "note": again.note}
        out[job["idx"]] = _record(e, st, verdict, reason, evidence)

    def apply_ready() -> None:
        while pending and pending[0]["task"].done():
            apply(pending.popleft())

    async def drain() -> None:
        while pending:
            await asyncio.wait({pending[0]["task"]})
            apply(pending.popleft())

    def route_of(e: Any) -> Any:
        """goal_route for `e` when no repeat still running can change it; else _WAIT."""
        r0 = goal_route(g, e, kb, getattr(crawler, "state_lines", {}) or {})
        if not pending:
            return r0
        flip = [j["e"] for j in pending if j["e"].keyboard_ok is False]
        for x in flip:
            x.keyboard_ok = True
        try:
            r1 = goal_route(g, e, kb, getattr(crawler, "state_lines", {}) or {})
        finally:
            for x in flip:
                x.keyboard_ok = False
        # goal_route returns the first match, in a fixed order, of conditions that only grow as edges become
        # keyboard-operable: the same answer with none and with all of them made so is the answer for any of them.
        return r0 if r1 == r0 else _WAIT

    try:
        for e in list(g.edges):
            if pending:
                apply_ready()
            if e.keyboard_ok is not False:
                continue
            # One function per control: the same control in a site-wide template (a top menu on every page) is one
            # finding.
            key = (e.control_fp, (e.label or "").strip().lower(), e.how, e.kind)
            if key in seen:
                continue
            seen.add(key)
            st = states.get(e.source)
            cls = (getattr(crawler, "classes", {}) or {}).get((e.source, e.control_fp), ("", ""))
            evidence = {"edge": e.id, "kind": e.kind, "how": e.how, "class": cls[0], "class_reason": cls[1],
                        "keyboard_reachable": e.keyboard_reachable, "note": e.note}
            inside = None
            opener = edges.get(deps[e.source]) if e.source in deps else None
            if opener is not None and getattr(e, "kb_setup", None) == "pointer" and e.control_fp != opener.control_fp \
                    and "could not be reproduced" not in (e.note or ""):
                # (The opener itself, used again inside what it opened, is the same control: already its own finding.)
                # Tested from inside the state (set up with the pointer): the control fails by keyboard there too, so it
                # is a barrier of its own, not only a dependent of its opener.
                inside = edges.get(deps[e.source])
                evidence["root_edge"] = inside.id if inside else None
                evidence["inside_pointer_state"] = inside.label if inside else None
            elif e.source in deps:
                root = edges.get(deps[e.source])
                evidence["root_edge"] = root.id if root else None
                out.append(_record(e, st, "dependent",
                                   f"only inside a state the keyboard cannot open (opened by '{root.label if root else '?'}' with "
                                   f"the pointer)", evidence, root=root))
                continue
            if e.source not in kb and inside is None:
                continue
            if "could not be reproduced" in (e.note or ""):
                # The keyboard failed to replay the state the control is in, not the control: no evidence either way.
                out.append(_record(e, st, "inconclusive", "the keyboard could not reproduce the state the control is in",
                                   evidence))
                continue
            snap0 = crawler.snapshots.get(e.source)
            c0 = next((x for x in (snap0.controls if snap0 else []) if x.fp == e.control_fp), None)
            native_route = native_activation(c0, e)
            if native_route:
                evidence["native"] = native_route
                out.append(_record(e, st, "no_barrier", native_route, evidence))
                continue
            if stop_by is not None and time.monotonic() >= stop_by:
                # `stop_by` (time.monotonic()): no new search or repeat starts after it, so the audit keeps time for
                # its repairs; a control not judged by then has no verdict either way.
                out.append(_record(e, st, "inconclusive", "not re-tested before the audit's time limit (time was kept "
                                   "for repairing the barriers already confirmed)", evidence))
                continue
            route = route_of(e)
            if route is _WAIT:
                await drain()
                route = route_of(e)
            if not route and e.kind == "reveal":
                route = shown_controls_in_tab_order(crawler, e)
            # A navigation goal (a pointer-only link, a menu of links): searched for over the whole site (RouteSearch).
            nav_targets = [(e.target_url, e.label)] if e.kind == "navigate" and e.target_url else \
                (revealed_links(crawler, e) if e.kind == "reveal" and reveals_only_links(crawler, e) else [])
            if not route and nav_targets:
                if search is None:
                    # It reads which links work by keyboard now: a repeat that could change that is applied first.
                    if any(j["e"].kind == "navigate" and j["e"].source in kb and j["e"].target_url for j in pending):
                        await drain()
                    search = RouteSearch(crawler, kb, budget=route_budget)
                snap = crawler.snapshots.get(e.source)
                trigger_href = next((x.href for x in (snap.controls if snap else []) if x.fp == e.control_fp), None)
                found, missing, why = [], [], ""
                for href, text in nav_targets[:MAX_MENU_TARGETS]:
                    if pending:
                        async with context_slots(getattr(st, "url", "") or "", 1):  # beside the repeats (live sites)
                            status, info = await search.find(href, hint=trigger_href)
                    else:
                        status, info = await search.find(href, hint=trigger_href)
                    (found if status == "found" else missing).append((text, info if status == "found" else status))
                    if status != "found":
                        why = info
                evidence["route_search"] = {"found": found[:6], "missing": missing[:6], "pages_read": len(search.loaded)}
                if not missing:
                    route = (f"every destination it leads to is reached by keyboard by another route (e.g. {found[0][1]})"
                             if len(found) > 1 else f"the same page is reached by keyboard: {found[0][1]}")
                elif any(m[1] == "budget" for m in missing):
                    out.append(_record(e, st, "inconclusive",
                                       f"no keyboard route found yet to {', '.join(repr(m[0]) for m in missing[:3])}: {why}; "
                                       "a route elsewhere on the site is not ruled out", evidence))
                    continue
                else:
                    evidence["no_route"] = why
            if route:
                evidence["route"] = route
                rec = _record(e, st, "no_barrier", f"the control fails by keyboard, but {route}", evidence)
                rec["equivalent"] = {"kind": "keyboard_route", "routes": [route]}
                out.append(rec)
                continue
            if not repeat:
                dom = e.control_fp in (getattr(crawler, "_dom_clicked", set()) or set())
                verdict, reason = _confirmed(e, dom, inside, evidence)
                out.append(_record(e, st, verdict, reason, evidence))
                continue
            snap = crawler.snapshots.get(e.source)
            c = next((x for x in (snap.controls if snap else []) if x.fp == e.control_fp), None)
            keys = [("fp", c.fp), ("template", _template(c, e))] if c is not None else []
            task = asyncio.ensure_future(run_repeat(e, st, c, [lanes[k] for k in keys if k in lanes]))
            started.append(task)
            for k in keys:
                lanes[k] = task
            out.append(None)  # type: ignore[arg-type]  # filled in by apply(), in edge order
            pending.append({"task": task, "idx": len(out) - 1, "e": e, "st": st, "evidence": evidence, "inside": inside})
            if workers <= 1:
                await drain()  # one at a time: the sequential loop
        await drain()
    finally:
        for t in started:
            if not t.done():
                t.cancel()
        if started:
            await asyncio.gather(*started, return_exceptions=True)
    # One finding per control: an element inside another finding's element, same state and name, is the same control.
    kept: list[dict[str, Any]] = []
    # Outer elements first, so an inner one meets its outer one whichever was probed first; page order is restored.
    for r in sorted(out, key=lambda x: len(x["workflow"]["steps"][0]["anchor"])):
        a, w = r["workflow"]["steps"][0]["anchor"], r["workflow"]
        # The same control: an element inside another finding's element, in the same state, used the same way with
        # the same kind of outcome (a click on an arrow icon inside its arrow box), whatever each one's name.
        if any(k["workflow"]["state"] == w["state"] and a.startswith(k["workflow"]["steps"][0]["anchor"] + " > ")
               and (k["workflow"]["name"] == w["name"]
                    or (k["kfg"].get("how") == r["kfg"].get("how") and k["kfg"].get("kind") == r["kfg"].get("kind")
                        and k["verdict"] == r["verdict"]))
               for k in kept):
            continue
        kept.append(r)
    keep_ids = {id(r) for r in kept}
    out[:] = [r for r in out if id(r) in keep_ids]
    reconcile(out)
    anyway: dict[str, set[str]] = {}
    for src in (getattr(crawler, "any_input", None) or {}, getattr(crawler, "shown_anyway", None) or {}):
        for st, fps in src.items():
            anyway.setdefault(st, set()).update(fps)
    merge_same_outcome(out, edges, anyway)
    # Every control a confirmed reveal shows is blocked behind it, probed inside its state or not (a hover menu's
    # items): each is a dependent of that root, once.
    named = {(r["workflow"]["state"], r["workflow"]["steps"][0]["anchor"]) for r in out}
    named |= {(r["kfg"].get("root_edge"), r["workflow"]["steps"][0]["anchor"]) for r in out}
    for r in list(out):
        if r["verdict"] != "barrier_confirmed" or r["kfg"]["kind"] != "reveal":
            continue
        # (A finding for a hover and a click that show the same thing: the first of them that opened a state.)
        roots = [edges.get(x) for x in [r["kfg"]["edge"]] + [m["edge"] for m in r["kfg"].get("same_outcome") or []]]
        root = next((x for x in roots if x is not None and x.target and x.target in crawler.snapshots),
                    edges.get(r["kfg"]["edge"]))
        shown = shown_controls(crawler, root) if root else None
        if shown is None:
            continue
        # Phase 9c: controls any input shows on the source page (scripts run on the first click) are not behind it.
        any_input = set((getattr(crawler, "any_input", {}) or {}).get(root.source) or ())
        n = 0
        for c in shown:
            if c.fp in any_input or c.fp == root.control_fp or (root.target, c.fp) in named \
                    or (root.id, c.fp) in named or n >= MAX_MENU_TARGETS:
                continue
            n += 1
            named.add((root.id, c.fp))
            named.add((root.target, c.fp))  # once per state: many openers of one state (live bstackdemo: 14 add buttons)
            fake = type("E", (), {"id": f"{root.id}d{n}", "label": c.label()[:80], "role": c.role or c.tag, "how": "click",
                                  "kind": "effect", "control_fp": c.fp, "source": root.target})()
            out.append(_record(fake, states.get(root.target), "dependent",
                               f"shown only by '{root.label}', which the keyboard cannot use",
                               {"edge": fake.id, "kind": "effect", "how": "click", "root_edge": root.id}, root=root))
    # A dependent stands only behind a confirmed root; otherwise nothing is shown about it.
    confirmed_edges = {x for r in out if r["verdict"] == "barrier_confirmed"
                       for x in [r["kfg"]["edge"]] + [m["edge"] for m in r["kfg"].get("same_outcome") or []]}
    for r in out:
        if r["verdict"] == "dependent" and r["kfg"].get("root_edge") not in confirmed_edges:
            r["verdict"], r["verdict_reason"] = "inconclusive", "inside a state whose opener was not confirmed as a barrier"
    return out
