"""Vetted repair transforms, applied as a runtime overlay inside an isolated browser context.

The JavaScript below is written and reviewed as part of AccessPath; the model never writes code.
It may only choose a transform name from this catalog and supply parameters that are validated
as data (CSS selectors and short labels), which are serialised with json.dumps into a constant.
The overlay runs only in sandbox contexts created for retesting; the site itself is not modified.
"""

from __future__ import annotations

import json
import re
from typing import Any

CATALOG: dict[str, dict[str, Any]] = {
    "make_button": {
        "fixes": ["unreachable", "no_effect"],
        "description": "Element acts as a button for the mouse only: give it role=button, tabindex=0 and Enter/Space activation (calls its click handler).",
        "params": {"label": "optional accessible name if the element has no text"},
    },
    "make_checkbox": {
        "fixes": ["unreachable", "no_effect", "value_not_set"],
        "description": "Custom checkbox: role=checkbox, tabindex=0, aria-checked kept in sync with clicks when the page does not do it itself, Space/Enter toggles (calls its click handler).",
        "params": {"label": "optional accessible name"},
    },
    "make_link": {
        "fixes": ["unreachable", "no_effect"],
        "description": "Anchor without href or clickable text: make it focusable (tabindex=0, role=link if needed) and activate on Enter.",
        "params": {},
    },
    "roving_group": {
        "fixes": ["unreachable", "no_effect", "value_not_set"],
        "description": "Group of options (radio-like slots/cards) operated by mouse only: make items reachable (roving tabindex), arrow keys move, Space/Enter selects (clicks the item). selector = the group container.",
        "params": {"item_selector": "CSS selector of the items inside the container (e.g. [role=radio], .slot, label)"},
    },
    "reveal_hidden_input": {
        "fixes": ["unreachable", "value_not_set"],
        "description": "Native radio/checkbox inputs hidden with display:none behind styled cards: make them visually hidden but focusable so arrow keys/Space work. selector = the hidden inputs.",
        "params": {},
    },
    "release_focus_trap": {
        "fixes": ["trap"],
        "description": "A component intercepts Tab and keeps focus inside: stop page handlers from cancelling Tab/Shift+Tab inside it so focus can leave; inside a modal dialog (which rightly keeps focus), Tab instead cycles through every tabbable control in it, including ones the page's own Tab handler skips. selector = the trapping component (inside a same-origin iframe: 'iframe-selector >>> selector-inside-the-frame').",
        "params": {},
    },
    "escape_closes": {
        "fixes": ["obstructed", "trap"],
        "description": "Overlay/dialog cannot be dismissed by keyboard: make its close control focusable and let Escape activate it. selector = the overlay.",
        "params": {"close_selector": "CSS selector of the close/accept control inside the overlay"},
    },
    "listbox_keys": {
        "fixes": ["no_effect", "value_not_set", "unreachable"],
        "description": "Custom select (button + list of options) that opens/selects with the mouse only: Enter/Space/Alt+Down opens, arrows move, Enter clicks the option (or the link/button inside it). selector = the trigger button. For a text field with suggestions use combobox_keys.",
        "params": {"option_selector": "CSS selector of the options (e.g. #list li, [role=option])"},
    },
    "editable_date": {
        "fixes": ["value_not_set", "unreachable"],
        "description": "Date input made read-only to force a mouse-only picker: remove readonly so a typed date (YYYY-MM-DD or the shown format) is accepted. selector = the input.",
        "params": {},
    },
    "open_on_focus": {
        "fixes": ["unreachable", "no_effect"],
        "description": "Content shown only while the mouse hovers a container (a menu, a tooltip, buttons that appear on hover over a card or tile, by script or by a CSS :hover rule): make its trigger focusable and show the content when keyboard focus enters the container (hidden again when focus leaves). selector = the container that receives the hover (several, e.g. every card, may match).",
        "params": {"trigger_selector": "optional CSS selector of the trigger inside the container"},
    },
    "keyboard_drag": {
        "fixes": ["unreachable", "no_effect"],
        "description": "Items can only be moved by dragging with the mouse: make each item a focusable button (Space/Enter picks it up) and the drop area a focusable button (Space/Enter drops the held item there, replaying the same pointer drag). When the items are also the drop targets, Space on a second item drops the held one there. selector = the draggable items. (For a range dragged across cells use range_drag; for drawing use draw_on_activate.)",
        "params": {"target_selector": "CSS selector of the drop area"},
    },
    "slider_keys": {
        "fixes": ["no_effect", "value_not_set", "unreachable"],
        "description": "A slider or timeline set only by pressing or dragging on its track: make the handle a focusable slider (aria-valuemin/max/now and aria-valuetext kept up to date) and let Arrow keys, Page Up/Down, Home and End move it, by replaying a mouse press at the matching point of the track. selector = the handle (thumb); when there is no separate handle (the press point is the value), selector = the track itself.",
        "params": {"track_selector": "optional CSS selector of the track (default: the handle's parent; the selector itself when they are the same element)", "steps": "optional number of steps from minimum to maximum when the handle has no aria-valuemin/max (default 10)", "label": "optional accessible name when the handle has none (default: the text a sighted user reads on its track)"},
    },
    "keep_open_on_focus": {
        "fixes": ["no_effect", "value_not_set"],
        "description": "Popover/menu closes as soon as focus moves into it: ignore focusout events whose new focus is still inside it. selector = the popover container.",
        "params": {},
    },
    "release_refocus": {
        "fixes": ["trap", "unreachable", "no_effect"],
        "description": "A field pulls keyboard focus back to itself when it loses focus (its blur handler calls focus() again, e.g. while its suggestion list is open), so Tab cannot leave it: ignore a focus() call that pulls focus back right after the keyboard user moved focus away (pointer users keep the page's behaviour). selector = the field that pulls focus back.",
        "params": {},
    },
    "combobox_keys": {
        "fixes": ["no_effect", "value_not_set", "unreachable", "trap"],
        "description": "Text field whose suggestions can only be clicked: make it an ARIA combobox (focus stays in the field; Down/Up arrows highlight a suggestion with aria-activedescendant, Enter picks it, Escape clears; typing and Space are never intercepted). selector = the text field.",
        "params": {"option_selector": "CSS selector of the suggestions (e.g. #results li)"},
    },
    "forward_label_click": {
        "fixes": ["no_effect", "value_not_set"],
        "description": "Checkbox/radio whose page logic listens to clicks on its LABEL (or wrapper) only, so toggling it with Space changes nothing else (e.g. a button stays disabled): after a keyboard toggle, run the label's click listeners with a synthetic click that does not toggle the control again. selector = the checkbox/radio input (or its label).",
        "params": {},
    },
    "range_drag": {
        "fixes": ["unreachable", "no_effect", "value_not_set"],
        "description": "A range chosen by dragging across a row of cells (nights, hours, seats): make each cell a focusable button named by its label or data value; Space/Enter on one cell marks the start, Space/Enter on another (or the same) cell replays the mouse press-move-release from the start to it. selector = the cells (one selector matching all of them).",
        "params": {},
    },
    "pointer_grid": {
        "fixes": ["unreachable", "no_effect", "value_not_set"],
        "description": "A picture, canvas or map where a point is chosen by clicking (seat plan, tooth chart, floor plan, side of a shape): make it focusable with a visible keyboard cursor; arrow keys move the cursor over a grid of points (Shift+arrow moves a finer step), Enter/Space clicks at the cursor; the cursor position and the text the page shows after each move or click are exposed as aria-valuetext. selector = the picture/canvas.",
        "params": {"steps": "optional number of grid points per side (default 20)", "label": "optional accessible name if the picture has none"},
    },
    "focus_indicator": {
        "fixes": ["focus_not_visible", "focus_indicator_faint", "focus_obscured"],
        "description": "Keyboard focus is not visible on the element: draw a contrasting outline on its :focus-visible state (mode ring: outside the box; inset: inside, when an ancestor clips the outside), or, when focus is hidden under a sticky header or footer (mode scroll_padding), keep the focused element clear of it with scroll padding. Only the :focus-visible look changes; nothing else about the element.",
        "params": {"mode": "ring | inset | scroll_padding", "color": "#rrggbb", "width": "1-6 (px)", "offset": "-6..6 (px)",
                   "top": "0-400 (px, scroll_padding)", "bottom": "0-400 (px, scroll_padding)"},
    },
    "draw_on_activate": {
        "fixes": ["unreachable", "no_effect", "value_not_set"],
        "description": "A drawing surface (signature pad, scribble or tick area) that accepts only pointer strokes: make it a focusable button; Enter/Space replays a pointer stroke across it, as a person drawing a mark would. selector = the drawing surface.",
        "params": {"label": "optional accessible name if the surface has none"},
    },
}

OVERLAY_JS = r"""
(() => {
  const CONFIG = __CONFIG__;
  // A repair of one page's control (a keyboard-graph finding) applies on that page only (origin and path): every other
  // page a swept task visits stays exactly as the site serves it.
  // Checked each time the overlay applies, not once at load: a site that routes in the page (history.pushState) reaches
  // the page without a new document, and leaves it the same way.
  const PAGE = __PAGE__;
  const inScope = () => !PAGE || (location.origin + location.pathname).replace(/\/+$/, '') === PAGE;

  // Selectors also match inside open shadow roots; "host >>> inner" paths (with "@k" = k-th child of a shadow
  // root) address one element through shadow boundaries.
  const deepRoots = () => { const out = [document]; const walk = (r) => { for (const e of r.querySelectorAll('*')) if (e.shadowRoot) { out.push(e.shadowRoot); walk(e.shadowRoot); } }; walk(document); return out; };
  const qPart = (root, part) => {
    const m = part.match(/^@(\d+)(?: > (.*))?$/);
    if (!m) { try { return Array.from(root.querySelectorAll(part)); } catch (e) { return []; } }
    let el = root.children ? root.children[+m[1]] : null;
    if (el && m[2]) { try { el = el.querySelector(':scope > ' + m[2]); } catch (e) { el = null; } }
    return el ? [el] : [];
  };
  const deepQ = (sel) => {
    const parts = String(sel).split(' >>> ');
    if (parts.length > 1) {
      let cur = qPart(document, parts[0]);
      // Each ">>>" crosses into a shadow root, or into the document of a same-origin iframe.
      const inner = (h) => { if (h.shadowRoot) return h.shadowRoot; if (h.tagName === 'IFRAME') { try { return h.contentDocument; } catch (e) {} } return null; };
      for (const p of parts.slice(1)) cur = cur.flatMap((h) => { const r = inner(h); return r ? qPart(r, p) : []; });
      return cur;
    }
    return deepRoots().flatMap((r) => qPart(r, sel));
  };

  // Shadow-aware helpers: containment and focus through shadow hosts; queries inside a container include the
  // container's (nested) open shadow roots.
  const upOf = (n) => (n.parentNode && n.parentNode.nodeType === 11 && n.parentNode.host) ? n.parentNode.host : n.parentNode;
  const within = (a, b) => { for (let n = b; n; n = upOf(n)) if (n === a) return true; return false; };
  const active = () => {
    let a = document.activeElement;
    for (;;) {
      if (a && a.shadowRoot && a.shadowRoot.activeElement) { a = a.shadowRoot.activeElement; continue; }
      let d = null; if (a && a.tagName === 'IFRAME') { try { d = a.contentDocument; } catch (e) {} }
      if (d && d.activeElement && d.activeElement !== d.body) { a = d.activeElement; continue; }
      return a;
    }
  };
  // The window whose events reach an element: its own frame's, for elements inside a same-origin iframe.
  const winOf = (el) => (el.ownerDocument && el.ownerDocument.defaultView) || window;
  const qIn = (root, s) => {
    const roots = [root]; const walk = (r) => { if (r.shadowRoot) { roots.push(r.shadowRoot); } for (const e of r.querySelectorAll('*')) if (e.shadowRoot) { roots.push(e.shadowRoot); walk(e.shadowRoot); } };
    walk(root); if (root.shadowRoot) walk(root.shadowRoot);
    const seen = new Set(); const out = [];
    for (const r of roots) { let found = []; try { found = Array.from(r.querySelectorAll(s)); } catch (e) {} for (const f of found) if (!seen.has(f)) { seen.add(f); out.push(f); } }
    return out;
  };
  const q = (root, s) => (root === document ? deepQ(s) : qIn(root, s));
  const replayDrag = (src, from, to, ends) => {
    let captured = null;
    const proto = Element.prototype, orig = proto.setPointerCapture;
    proto.setPointerCapture = function (id) { captured = this; try { orig.call(this, id); } catch (e) { /* synthetic pointer */ } };
    const o = (pt, extra) => Object.assign({ bubbles: true, cancelable: true, composed: true, view: window, button: 0, buttons: 1, pointerId: 1, isPrimary: true }, pt, extra || {});
    try {
      src.dispatchEvent(new PointerEvent('pointerdown', o(from))); src.dispatchEvent(new MouseEvent('mousedown', o(from)));
      for (const k of [0.5, 1]) {
        const pt = { clientX: from.clientX + (to.clientX - from.clientX) * k, clientY: from.clientY + (to.clientY - from.clientY) * k };
        const tgt = captured || document.elementFromPoint(pt.clientX, pt.clientY) || document;
        tgt.dispatchEvent(new PointerEvent('pointermove', o(pt))); tgt.dispatchEvent(new MouseEvent('mousemove', o(pt)));
      }
      const end = captured || document.elementFromPoint(to.clientX, to.clientY) || ends;
      end.dispatchEvent(new PointerEvent('pointerup', o(to, { buttons: 0 }))); end.dispatchEvent(new MouseEvent('mouseup', o(to, { buttons: 0 })));
    } finally {
      proto.setPointerCapture = orig;
    }
  };

  // A full pointer sequence, as a mouse click produces: works for SVG elements (no .click()) and for widgets that
  // listen to pointerdown/mousedown/mouseup instead of click.
  const activate = (el) => {
    const r = el.getBoundingClientRect();
    const o = { bubbles: true, cancelable: true, composed: true, view: window, clientX: r.left + r.width / 2, clientY: r.top + r.height / 2, button: 0 };
    el.dispatchEvent(new PointerEvent('pointerdown', o)); el.dispatchEvent(new MouseEvent('mousedown', o));
    el.dispatchEvent(new PointerEvent('pointerup', o)); el.dispatchEvent(new MouseEvent('mouseup', o));
    el.dispatchEvent(new MouseEvent('click', o));
  };
  // A wrapper (list item, cell) whose only content is one link or button: the page's handler is usually on that inner
  // control, which a click on the wrapper never reaches (events bubble up, not down). Activating the wrapper activates
  // the inner control instead. Anything else (a card with several controls, text beside the link) is activated itself.
  const NATIVE = 'a[href],button,input:not([type=hidden]),select,textarea';
  const ACTIONABLE = 'a,button,input:not([type=hidden]),select,[role=button],[role=menuitem],[role=link]';
  const actionable = (o) => {
    if (o.matches(NATIVE)) return o;
    const inner = qIn(o, ACTIONABLE).filter((c) => c.getClientRects().length);
    if (inner.length !== 1) return o;
    const t = (n) => (n.textContent || '').replace(/\s+/g, ' ').trim();
    return t(inner[0]) === t(o) ? inner[0] : o;
  };
  // Identity that survives a re-render (a list that rebuilds its rows makes new elements for the same rows): the
  // element's data-* attributes, else its id, else its text.
  const keyOf = (it) => {
    const d = Object.keys(it.dataset || {}).sort().map((k) => k + '=' + it.dataset[k]).join('&');
    if (d || it.id) return d || '#' + it.id;
    const t = (it.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 120);
    if (t) return t;
    // No data, id or text of its own (a circle on a dial): the wrapper's data or text, else the label given to it,
    // else its drawn position, so that two such items never share one identity.
    const w = it.parentElement;
    const wd = w ? Object.keys(w.dataset || {}).sort().map((k) => k + '=' + w.dataset[k]).join('&') : '';
    if (wd) return '^' + wd;
    if (it.getAttribute('aria-label')) return '@' + it.getAttribute('aria-label');
    return ['cx', 'cy', 'x', 'y', 'd', 'points'].map((k) => it.getAttribute(k) || '').join(',');
  };
  // A short name for an element that shows no text (a timeline cell): its title, else its first short data-* value.
  const nameFromData = (el) => {
    if ((el.textContent || '').trim() || el.getAttribute('aria-label') || el.getAttribute('aria-labelledby')) return;
    const v = el.getAttribute('title') || Object.values(el.dataset || {}).find((x) => x && x.length <= 40);
    if (v) el.setAttribute('aria-label', v);
  };
  // What the page says after an action: the text of the element whose content changed last (an output line, a
  // status, a caption), so a repaired widget can expose the effect of a key press as aria-valuetext.
  const watchText = (ignore) => {
    let last = '';
    const mo = new MutationObserver((ms) => {
      for (const m of ms) {
        const n = m.type === 'characterData' ? m.target.parentElement : m.target;
        if (!n || n.nodeType !== 1 || (ignore && within(ignore, n)) || n.closest('[data-ap-repair]')) continue;
        const t = (n.textContent || '').replace(/\s+/g, ' ').trim();
        if (t && t.length <= 160) last = t;
      }
    });
    mo.observe(document.body || document.documentElement, { childList: true, characterData: true, subtree: true });
    return () => { mo.disconnect(); return last; };
  };
  const frame = () => new Promise((res) => requestAnimationFrame(() => setTimeout(res, 0)));
  // A pointer stroke through several points, as a hand drawing or dragging produces: press at the first, move through
  // the rest, release at the last (pointer capture honoured).
  const stroke = (src, pts) => {
    let captured = null;
    const proto = Element.prototype, orig = proto.setPointerCapture;
    proto.setPointerCapture = function (id) { captured = this; try { orig.call(this, id); } catch (e) { /* synthetic pointer */ } };
    const o = (pt, extra) => Object.assign({ bubbles: true, cancelable: true, composed: true, view: window, button: 0, buttons: 1, pointerId: 1, isPrimary: true }, pt, extra || {});
    try {
      const first = pts[0], lastPt = pts[pts.length - 1];
      src.dispatchEvent(new PointerEvent('pointerdown', o(first))); src.dispatchEvent(new MouseEvent('mousedown', o(first)));
      for (const pt of pts.slice(1)) {
        const tgt = captured || document.elementFromPoint(pt.clientX, pt.clientY) || src;
        tgt.dispatchEvent(new PointerEvent('pointermove', o(pt))); tgt.dispatchEvent(new MouseEvent('mousemove', o(pt)));
      }
      const end = captured || document.elementFromPoint(lastPt.clientX, lastPt.clientY) || src;
      end.dispatchEvent(new PointerEvent('pointerup', o(lastPt, { buttons: 0 }))); end.dispatchEvent(new MouseEvent('mouseup', o(lastPt, { buttons: 0 })));
    } finally {
      proto.setPointerCapture = orig;
    }
  };
  const centre = (n) => { const r = n.getBoundingClientRect(); return { clientX: r.left + r.width / 2, clientY: r.top + r.height / 2 }; };
  const isEditable = (el) => el.isContentEditable || el.tagName === 'TEXTAREA'
    || (el.tagName === 'INPUT' && !/^(button|submit|reset|checkbox|radio|range|file|image|color|hidden)$/i.test(el.type || 'text'));
  // Keyboard or pointer: which the user used last (set by a key press, cleared by a pointer press).
  const installModality = () => {
    if (window.__apModality) return;
    window.__apModality = true;
    window.__apLastKey = 0;
    window.addEventListener('keydown', () => { document.documentElement.setAttribute('data-ap-keyboard', ''); window.__apLastKey = performance.now(); }, true);
    window.addEventListener('pointerdown', (e) => { if (e.isTrusted) { document.documentElement.removeAttribute('data-ap-keyboard'); window.__apLastKey = 0; } }, true);
  };
  const keyboardRecent = (ms) => document.documentElement.hasAttribute('data-ap-keyboard') && performance.now() - window.__apLastKey < ms;
  // An element the overlay makes a stop, with nothing visible naming it (an icon whose words are in a hidden tooltip),
  // is named by those words when short (WCAG 4.1.2), so its name does not depend on the tooltip being shown when focus
  // lands. Checked again whenever it or its content changes (a site's script may show the tooltip while the overlay
  // first runs: live bito.ai showed one logo's tooltip during load) and once the page has settled.
  const nameByWords = (el) => {
    const run = () => {
      if (el.getAttribute('aria-label') || el.getAttribute('aria-labelledby') || (el.innerText || '').trim()) return;
      if (el.querySelector('img[alt]:not([alt=""])')) return;
      const words = (el.textContent || '').replace(/\s+/g, ' ').trim();
      if (words && words.length <= 80) { el.setAttribute('aria-label', words); el.__apAddedLabel = true; }
    };
    run();
    try { new MutationObserver(run).observe(el, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ['class', 'style', 'hidden'] }); } catch (e) {}
    setTimeout(run, 1500); setTimeout(run, 4000);
  };
  const T = {
    make_button(el, p) {
      if (!el.hasAttribute('role')) el.setAttribute('role', 'button');
      el.tabIndex = 0;
      // A stop the overlay already added inside it (open_on_focus's trigger) is dropped: this element is the one stop.
      for (const d of Array.from(el.querySelectorAll('*'))) {
        if (!d.__apAddedTab) continue;
        d.removeAttribute('tabindex'); d.removeAttribute('aria-haspopup'); d.__apAddedTab = false;
        if (d.__apAddedRole) { d.removeAttribute('role'); d.__apAddedRole = false; }
        if (d.__apAddedLabel) { d.removeAttribute('aria-label'); d.__apAddedLabel = false; }
      }
      if (p.label && !el.textContent.trim() && !el.getAttribute('aria-label')) el.setAttribute('aria-label', p.label);
      nameByWords(el);
      nameFromData(el);
      el.addEventListener('keydown', (e) => { if ((e.key === 'Enter' || e.key === ' ') && e.target === el) { e.preventDefault(); activate(actionable(el)); } });
    },
    make_checkbox(el, p) {
      el.setAttribute('role', 'checkbox');
      el.tabIndex = 0;
      if (!el.hasAttribute('aria-checked')) el.setAttribute('aria-checked', 'false');
      if (p.label && !el.getAttribute('aria-label')) el.setAttribute('aria-label', p.label);
      // Keep aria-checked in sync only when the page's own click handlers did not already change it
      // (toggling unconditionally would undo the page's toggle).
      el.addEventListener('click', () => {
        const before = el.getAttribute('aria-checked');
        setTimeout(() => {
          if (el.getAttribute('aria-checked') === before) el.setAttribute('aria-checked', before === 'true' ? 'false' : 'true');
        }, 0);
      }, true);
      el.addEventListener('keydown', (e) => { if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); activate(el); } });
    },
    make_link(el, p) {
      el.tabIndex = 0;
      if (el.tagName !== 'A' && !el.hasAttribute('role')) el.setAttribute('role', 'link');
      el.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); activate(el); } });
    },
    roving_group(el, p) {
      const items = () => q(el, p.item_selector || '[role=radio]');
      if (!items().length) return false;  // items not rendered yet: retried on the next DOM change
      // State is kept by item identity (keyOf), not by element: a page that re-renders its items (a virtual list, a
      // list rebuilt on every selection) replaces the elements, and the chosen item, the Tab stop and keyboard focus
      // are carried over to the new element for the same item.
      const st = { chosen: null, focusKey: null, stop: null, busy: false };
      const isChosen = (it) => it.getAttribute('aria-checked') === 'true' || it.getAttribute('aria-selected') === 'true' || it.checked === true
        || (st.chosen !== null && keyOf(it) === st.chosen);
      const refresh = () => {
        if (st.busy) return;
        st.busy = true;
        try {
          const all = items();
          if (!all.length) return;
          all.forEach((it) => {
            if (!it.__apRove) {
              it.__apRove = true;
              if (!it.hasAttribute('role')) {
                // A radio made here states whether it is chosen (aria-checked), as WAI-ARIA requires of role=radio.
                it.setAttribute('role', 'radio'); it.__apChecks = true;
              }
              // An item with no text of its own (a circle on a dial) is named by the text drawn with it: the
              // nearest wrapper inside the group that holds this item and no other.
              if (!(it.textContent || '').trim() && !it.getAttribute('aria-label') && !it.getAttribute('aria-labelledby')) {
                for (let w = it.parentElement; w && w !== el; w = w.parentElement) {
                  if (all.filter((o) => w.contains(o)).length > 1) break;
                  const t = (w.textContent || '').trim().replace(/\s+/g, ' ');
                  if (t) { it.setAttribute('aria-label', t.slice(0, 80)); break; }
                }
              }
            }
            if (it.__apChecks) { const v = String(st.chosen !== null && keyOf(it) === st.chosen); if (it.getAttribute('aria-checked') !== v) it.setAttribute('aria-checked', v); }
          });
          // Exactly one Tab stop (re-asserted when the page resets the items' tabindex): the focused item, else the
          // chosen one, else the last stop, else the first.
          const a = active();
          const stop = all.find((it) => it === a) || all.find((it) => st.focusKey !== null && keyOf(it) === st.focusKey && within(el, a))
            || all.find(isChosen) || all.find((it) => st.stop !== null && keyOf(it) === st.stop) || all[0];
          st.stop = keyOf(stop);
          all.forEach((it) => { const t = it === stop ? 0 : -1; if (it.tabIndex !== t) it.tabIndex = t; });
          // Focus was on an item the page has just replaced: put it on the new element for the same item.
          if (st.focusKey !== null && (!a || a === document.body || !a.isConnected) && st.focusEl && !st.focusEl.isConnected) {
            const same = all.find((it) => keyOf(it) === st.focusKey);
            if (same) { st.focusEl = same; same.focus({ preventScroll: true }); }
          }
        } finally { st.busy = false; }
      };
      const pick = (n) => {
        st.chosen = keyOf(n); st.focusKey = st.chosen;
        activate(actionable(n));
        refresh();
      };
      refresh();
      if (!el.hasAttribute('role')) el.setAttribute('role', 'radiogroup');
      // Chromium makes an SVG element with focus listeners a Tab stop of its own: the group itself must not take the
      // Tab stop that belongs to its items.
      if (typeof SVGElement !== 'undefined' && el instanceof SVGElement && !el.hasAttribute('tabindex')) el.setAttribute('tabindex', '-1');
      (el.__apRefresh = el.__apRefresh || []).push(refresh);
      new MutationObserver(() => refresh()).observe(el, { childList: true, subtree: true, attributes: true, attributeFilter: ['tabindex', 'aria-checked', 'class'] });
      el.addEventListener('focusin', (e) => { const all = items(); const it = all.find((x) => x === e.target || within(x, e.target)); if (it) { st.focusKey = keyOf(it); st.focusEl = it; } });
      // Focus leaving the group forgets the item; an item that loses focus because the page removed it does not.
      el.addEventListener('focusout', (e) => {
        if (e.relatedTarget && within(el, e.relatedTarget)) return;
        const gone = e.target;
        setTimeout(() => { if (gone.isConnected) st.focusKey = null; }, 0);
      });
      el.addEventListener('keydown', async (e) => {
        let all = items();
        const i = all.indexOf(active());
        if (i < 0) return;
        if (['ArrowDown', 'ArrowRight', 'ArrowUp', 'ArrowLeft'].includes(e.key)) {
          e.preventDefault();
          const fwd = e.key === 'ArrowDown' || e.key === 'ArrowRight';
          let n = fwd ? i + 1 : i - 1;
          // A scrolling list that renders only the rows in view: at the edge, scroll one row and look again.
          const sc = el.scrollHeight > el.clientHeight + 2;
          if ((n >= all.length || n < 0) && sc && (fwd ? el.scrollTop + el.clientHeight < el.scrollHeight - 1 : el.scrollTop > 0)) {
            const cur = keyOf(all[i]); const h = all[i].getBoundingClientRect().height || 30;
            el.scrollTop += fwd ? h : -h; await frame();
            all = items(); const j = all.findIndex((x) => keyOf(x) === cur);
            n = j < 0 ? (fwd ? all.length - 1 : 0) : (fwd ? j + 1 : j - 1);
          }
          n = (n + all.length) % all.length;
          const next = all[n];
          st.focusKey = keyOf(next); st.stop = st.focusKey;
          all.forEach((o) => { o.tabIndex = o === next ? 0 : -1; });
          next.focus({ preventScroll: true });
          next.scrollIntoView({ block: 'nearest' });
          await frame();
          // The scroll may have re-rendered the list: pick the element now standing for that item.
          const now = items().find((x) => keyOf(x) === st.focusKey) || next;
          pick(now);
        } else if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); pick(all[i]); }
      }, true);
      // A roving group is ONE Tab stop: Tab and Shift+Tab leave it (WAI-ARIA APG). Page handlers that intercept Tab
      // inside the group (cycling focus through the items) would make the repaired group a trap.
      if (!el.__apRoveTab) {
        el.__apRoveTab = true;
        winOf(el).addEventListener('keydown', (e) => {
          if (e.key === 'Tab' && el.isConnected && within(el, active())) e.stopImmediatePropagation();
        }, true);
      }
    },
    reveal_hidden_input(el, p) {
      if (getComputedStyle(el).display === 'none' || getComputedStyle(el).visibility === 'hidden') {
        Object.assign(el.style, { display: 'inline-block', visibility: 'visible', position: 'absolute', opacity: '0',
          width: '1px', height: '1px', margin: '0', overflow: 'hidden' });
      }
    },
    release_focus_trap(el, p) {
      // Outside a modal dialog, the page's Tab handler is stopped so focus can leave. A modal dialog (aria-modal,
      // role=dialog, <dialog>) rightly keeps focus inside, but its own handler may cycle through a fixed list that skips
      // some of its controls (links without href made buttons): there Tab and Shift+Tab move through EVERY tabbable
      // control in the dialog, in document order, wrapping at its ends.
      const MODAL = '[aria-modal=true],[role=dialog],[role=alertdialog],dialog';
      const modal = el.matches(MODAL) || !!el.querySelector(MODAL);
      const tabbables = () => q(el, 'a[href],button,input,select,textarea,[tabindex],[contenteditable=true]').filter((n) => {
        if (n.tabIndex < 0 || n.disabled || !n.getClientRects().length || (n.type === 'hidden')) return false;
        const cs = getComputedStyle(n); if (cs.visibility === 'hidden' || n.closest('[inert],[aria-hidden=true]')) return false;
        // One Tab stop per native radio group: the checked radio, else the first.
        if (n.type === 'radio' && n.name) {
          const g = q(el, 'input[type=radio]').filter((x) => x.name === n.name && x.getClientRects().length);
          const c = g.find((x) => x.checked);
          return n === (c || g[0]);
        }
        return true;
      });
      winOf(el).addEventListener('keydown', (e) => {
        if (e.key !== 'Tab' || !within(el, active())) return;
        e.stopImmediatePropagation();
        if (!modal) return;
        const items = tabbables(); if (!items.length) return;
        e.preventDefault();
        const n = items.length, i = items.indexOf(active());
        const j = i < 0 ? (e.shiftKey ? n - 1 : 0) : (i + (e.shiftKey ? -1 : 1) + n) % n;
        items[j].focus();
      }, true);
    },
    escape_closes(el, p) {
      const close = () => q(el, p.close_selector || '[aria-label*=lose i],.close,#close')[0];
      const c = close();
      if (c) { if (c.tabIndex < 0 || !c.matches('a[href],button,input,select,textarea,[tabindex]')) c.tabIndex = 0; T.make_button(c, {}); }
      winOf(el).addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && el.isConnected && el.getClientRects().length) { const b = close(); if (b) { e.preventDefault(); activate(b); } }
      }, true);
    },
    listbox_keys(el, p) {
      // Trigger: focusable, Enter/Space/Alt+Down opens (clicks it). Open options: focusable (Tab or arrows),
      // Enter/Space picks one (clicks it), Escape returns to the trigger.
      // A text field as the trigger: typing, Space and Enter belong to the field, so it is made a combobox instead.
      if (isEditable(el)) return T.combobox_keys(el, p);
      const opts = () => q(document, p.option_selector || '[role=option]').filter((o) => o.getClientRects().length);
      if (el.tabIndex < 0 || !el.matches('a[href],button,input,select,textarea,[tabindex]')) el.tabIndex = 0;
      if (!el.hasAttribute('role')) el.setAttribute('role', 'button');
      el.setAttribute('aria-haspopup', 'listbox');
      const prep = () => opts().forEach((o) => {
        if (o.__apOpt) return;
        o.__apOpt = true;
        if (!o.matches('a[href],button,input,select,textarea,[tabindex]')) o.tabIndex = 0;
        if (!o.hasAttribute('role')) o.setAttribute('role', 'option');
        o.addEventListener('keydown', (e) => {
          const list = opts(); const i = list.indexOf(o);
          if ((e.key === 'Enter' || e.key === ' ') && (e.target === o || !e.target.matches(NATIVE))) { e.preventDefault(); activate(actionable(o)); }
          else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
            e.preventDefault(); const n = list[e.key === 'ArrowDown' ? Math.min(i + 1, list.length - 1) : Math.max(i - 1, 0)]; if (n) n.focus();
          } else if (e.key === 'Escape') { e.preventDefault(); el.focus(); }
        });
      });
      // A list that keeps focus on itself and moves an active option (aria-activedescendant) with the arrow keys, but
      // never selects it from the keyboard: Enter/Space choose (click) the active option; the page's arrows are kept.
      const activeOpt = () => {
        const id = el.getAttribute('aria-activedescendant'); const n = id ? document.getElementById(id) : null;
        return n && el.contains(n) && n !== el ? n : null;
      };
      el.addEventListener('keydown', (e) => {
        // Options that live inside the trigger (a div dropdown holding its own list): their keys are theirs.
        if (e.target !== el && e.target.__apOpt) return;
        const ad = activeOpt();
        if (ad && (e.key === 'Enter' || e.key === ' ') && e.target === el) {
          e.preventDefault(); e.stopImmediatePropagation(); activate(actionable(ad)); return;
        }
        if (ad && e.key.startsWith('Arrow')) return;
        if (e.key === 'Enter' || e.key === ' ' || (e.key === 'ArrowDown' && e.altKey) || e.key === 'ArrowDown') {
          e.preventDefault();
          if (!opts().length || e.key !== 'ArrowDown') activate(el);
          setTimeout(() => { prep(); if (e.key === 'ArrowDown') { const f = opts()[0]; if (f) f.focus(); } }, 50);
        }
      }, true);
      new MutationObserver(prep).observe(document.documentElement, { attributes: true, childList: true, subtree: true });
      prep();
    },
    keyboard_drag(el, p) {
      // Shared state across all items of this transform: which item is held.
      const st = (window.__apDrag = window.__apDrag || { held: null });
      if (!el.matches('a[href],button,input,select,textarea,[tabindex]')) el.tabIndex = 0;
      if (!el.hasAttribute('role')) el.setAttribute('role', 'button');
      el.setAttribute('aria-pressed', 'false');
      el.__apDragItem = true;
      el.addEventListener('keydown', (e) => {
        if (e.key !== ' ' && e.key !== 'Enter') return;
        e.preventDefault();
        if (st.held === el) { st.held = null; el.setAttribute('aria-pressed', 'false'); el.style.outline = ''; return; }  // put it back
        if (st.held) { st.held.setAttribute('aria-pressed', 'false'); st.held.style.outline = ''; }
        st.held = el; el.setAttribute('aria-pressed', 'true'); el.style.outline = '3px dashed currentColor';
      });
      // Every element the destination selector names is a drop target (a ranking has one slot per place).
      const prepTarget = () => {
        const all = p.target_selector ? q(document, p.target_selector) : [];
        for (const t of all) prepOne(t);
        return all.length > 0;
      };
      const prepOne = (t) => {
        if (t.__apDrop || t === el) return;
        t.__apDrop = true;
        if (!t.matches('a[href],button,input,select,textarea,[tabindex]')) t.tabIndex = 0;
        if (!t.hasAttribute('role')) t.setAttribute('role', 'button');
        nameFromData(t);  // an unnamed spot (a map square) is named from its title or data (e.g. "E4")
        // Capture phase, and the event stops here: when the drop targets are themselves items (reordering a list),
        // Space on a second item drops the held one there instead of picking the second one up.
        t.addEventListener('keydown', (e) => {
          if ((e.key !== ' ' && e.key !== 'Enter') || !st.held || st.held === t || e.target !== t) return;
          e.preventDefault(); e.stopImmediatePropagation();
          const src = st.held; st.held = null; src.setAttribute('aria-pressed', 'false'); src.style.outline = '';
          const a = src.getBoundingClientRect(), b = t.getBoundingClientRect();
          const from = { clientX: a.left + a.width / 2, clientY: a.top + a.height / 2 };
          const to = { clientX: b.left + b.width / 2, clientY: b.top + b.height / 2 };
          const o = (pt, extra) => Object.assign({ bubbles: true, cancelable: true, composed: true, view: window, button: 0, buttons: 1, pointerId: 1, isPrimary: true }, pt, extra || {});
          // Pointer-driven drag (pointer/mouse events), as a mouse user's press-move-release produces.
          replayDrag(src, from, to, t);
          // HTML5 drag and drop, for pages that use it instead.
          if (src.draggable || src.getAttribute('draggable') === 'true') {
            const dt = new DataTransfer();
            src.dispatchEvent(new DragEvent('dragstart', o(from, { dataTransfer: dt })));
            t.dispatchEvent(new DragEvent('dragenter', o(to, { dataTransfer: dt }))); t.dispatchEvent(new DragEvent('dragover', o(to, { dataTransfer: dt })));
            t.dispatchEvent(new DragEvent('drop', o(to, { dataTransfer: dt }))); src.dispatchEvent(new DragEvent('dragend', o(to, { dataTransfer: dt })));
          }
        }, true);
      };
      prepTarget();
      // Destinations that appear later (or are re-rendered) are prepared as they appear.
      new MutationObserver(() => prepTarget()).observe(document.documentElement, { childList: true, subtree: true });
    },
    editable_date(el, p) {
      el.readOnly = false; el.removeAttribute('readonly'); el.removeAttribute('aria-readonly');
    },
    open_on_focus(el, p) {
      // Hover-only menu: what hovering the container shows is shown when keyboard focus enters it.
      // Trigger: the given selector (the container itself may be named), else the container when it shows its own
      // text (a tip icon "i" whose popup is its child), else its first visible child.
      const visible = (n) => { const r = n.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(n).visibility !== 'hidden'; };
      const ownText = Array.from(el.childNodes).some((n) => n.nodeType === 3 && n.textContent.trim());
      const named = p.trigger_selector ? (el.matches(p.trigger_selector) ? el : q(el, p.trigger_selector)[0]) : null;
      const trig = named || (ownText ? el : Array.from(el.children).find(visible)) || el;
      // CSS-only menus ("X:hover .panel { visibility: visible }"): scripts cannot set :hover, so each such rule that
      // applies to this container is mirrored as "html[data-ap-keyboard] X:focus-within .panel" (same-origin style
      // sheets). The attribute is set by a key press and cleared by a pointer press, so the page stays exactly as it
      // was for mouse users: otherwise a clicked trigger would keep the panel open, and the page would shift under the
      // pointer when focus later left.
      if (!window.__apFocusWithin) window.__apFocusWithin = new Set();
      const extra = [];
      let host = el;  // the element whose :hover rules are mirrored
      const visit = (rules) => {
        for (const rule of Array.from(rules || [])) {
          if (rule.cssRules && !rule.selectorText) { visit(rule.cssRules); continue; }
          const sel = rule.selectorText;
          if (!sel || sel.indexOf(':hover') < 0) continue;
          for (const part of sel.split(',')) {
            const i = part.indexOf(':hover');
            if (i < 0) continue;
            const head = part.slice(0, i).trim();
            let applies = false;
            try { applies = !!head && host.matches(head); } catch (e) {}
            if (!applies) continue;
            const mirrored = 'html[data-ap-keyboard] ' + part.trim().replace(':hover', ':focus-within');
            if (!window.__apFocusWithin.has(mirrored)) { window.__apFocusWithin.add(mirrored); extra.push(`${mirrored} { ${rule.style.cssText} }`); }
          }
        }
      };
      const visitAll = () => { for (const sh of Array.from(document.styleSheets || [])) { try { visit(sh.cssRules); } catch (e) { /* cross-origin */ } } };
      visitAll();
      // Named the trigger rather than its container (".dd:hover .menu" with the selector on the button inside .dd):
      // the nearest ancestor that has a :hover rule is the container.
      for (let up = el.parentElement, i = 0; !extra.length && up && up !== document.body && i < 4; up = up.parentElement, i++) {
        host = up; visitAll();
      }
      if (extra.length) { const st = document.createElement('style'); st.setAttribute('data-ap-repair', 'open_on_focus'); st.textContent = extra.join('\n'); document.head.appendChild(st); }
      // A container that is itself made a keyboard control (make_button on it) is the one tab stop: its own focus shows
      // the content (focusin fires on it too), and a second, nameless stop inside it would only add a dead stop (live
      // bito.ai: each logo had two Tab stops, the second an unnamed icon).
      const ownsFocus = trig !== el && el.__apRepaired && el.__apRepaired.has('make_button');
      if (trig && !ownsFocus && !trig.matches('a[href],button,input,select,textarea,[tabindex]')) {
        trig.tabIndex = 0;
        trig.__apAddedTab = true;
        // A stop the overlay adds must have a role and a name (WCAG 4.1.2): an unnamed icon is named by what its
        // container says (a tooltip's words), when that is short.
        if (!trig.hasAttribute('role')) { trig.setAttribute('role', 'button'); trig.__apAddedRole = true; }
        if (!trig.getAttribute('title')) {
          // Named by what its container says (a tooltip's words), when nothing visible names it.
          const run = () => {
            if (!trig.__apAddedTab || trig.getAttribute('aria-label') || trig.getAttribute('aria-labelledby') || (trig.innerText || '').trim()
                || trig.querySelector('img[alt]:not([alt=""])')) return;
            const words = (el.textContent || '').replace(/\s+/g, ' ').trim();
            if (words && words.length <= 80) { trig.setAttribute('aria-label', words); trig.__apAddedLabel = true; }
          };
          run();
          try { new MutationObserver(run).observe(el, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ['class', 'style', 'hidden'] }); } catch (e) {}
          setTimeout(run, 1500); setTimeout(run, 4000);
        }
      }
      if (trig && !ownsFocus) trig.setAttribute('aria-haspopup', 'true');
      const ev = (t, bubbles) => new MouseEvent(t, { bubbles, cancelable: true, view: window, relatedTarget: null });
      const keyboardFocus = () => document.documentElement.hasAttribute('data-ap-keyboard');
      el.addEventListener('focusin', () => { if (keyboardFocus()) { el.dispatchEvent(ev('mouseenter', false)); el.dispatchEvent(ev('mouseover', true)); } });
      el.addEventListener('focusout', (e) => {
        if (!(e.relatedTarget && within(el, e.relatedTarget))) { el.dispatchEvent(ev('mouseleave', false)); el.dispatchEvent(ev('mouseout', true)); }
      });
    },
    slider_keys(el, p) {
      // The track: the given one (the element itself when the press point IS the value, as on a timeline with no
      // separate handle), else the handle's parent; a wide bar named as the handle with no track given is its own track.
      // A bar (much longer than it is thick) is its own track; a thumb named as the track is not (its parent is).
      // Decided once the element has a size: a fill that grows as the value rises must not turn into "its own track".
      let sameV = null;
      const same = () => {
        if (sameV !== null) return sameV;
        if (p.track_selector) { const t = q(document, p.track_selector)[0]; if (t && t !== el && !el.contains(t)) return (sameV = false); }
        const a = el.getBoundingClientRect();
        const v = a.width > 4 * a.height || a.height > 4 * a.width;
        if (a.width && a.height) sameV = v;
        return v;
      };
      const track = () => {
        if (same()) return el;
        const t = p.track_selector ? q(document, p.track_selector)[0] : null;
        return t && !el.contains(t) ? t : el.parentElement;
      };
      if (!el.matches('a[href],button,input,select,textarea,[tabindex]') || el.tabIndex < 0) el.tabIndex = 0;
      if (!el.hasAttribute('role')) el.setAttribute('role', 'slider');
      // A slider must have a name (WCAG 4.1.2): one with none (no aria-label, aria-labelledby or <label>) is named as a
      // sighted user reads it: the given label, else the text on its track other than the handle's own glyphs.
      if (!el.getAttribute('aria-label') && !el.getAttribute('aria-labelledby') && !(el.labels && el.labels.length)) {
        const t0 = track();
        let nm = String(p.label || '').trim();
        if (!nm && t0 && t0 !== el) {
          const own = (el.textContent || '').replace(/\s+/g, ' ').trim();
          nm = (t0.textContent || '').replace(/\s+/g, ' ').trim();
          if (own) nm = nm.split(own).join(' ').replace(/\s+/g, ' ').trim();
        }
        if (nm) el.setAttribute('aria-label', nm.slice(0, 80));
      }
      const num = (a) => { const v = parseFloat(el.getAttribute(a)); return Number.isFinite(v) ? v : null; };
      // A slider must state its value (WAI-ARIA): when the page gives none, the repair states the position as
      // 0..steps, and the text the page showed after the last move as aria-valuetext.
      const managed = !el.hasAttribute('aria-valuenow');
      const managedText = !el.hasAttribute('aria-valuetext');
      const nSteps = Math.max(1, parseInt(p.steps, 10) || 10);
      let pos = null;  // the last pressed fraction, when the handle is the track (its rect never moves)
      // A fill bar (its start stays at the track's start while its length changes) shows the value at its far end, not
      // at its centre.
      let len0 = null, fill = false;
      const where = () => {
        const t = track(); if (!t) return 0;
        if (t === el) return pos === null ? 0 : pos;
        const r = t.getBoundingClientRect(), h = el.getBoundingClientRect();
        const vertical = r.height > r.width * 1.5;
        if (len0 === null) len0 = vertical ? h.height : h.width;
        if (!fill && (vertical ? Math.abs(h.bottom - r.bottom) < 1.5 && Math.abs(h.height - len0) > 1
                               : Math.abs(h.left - r.left) < 1.5 && Math.abs(h.width - len0) > 1)) fill = true;
        const f = fill ? (vertical ? (r.bottom - h.top) / r.height : (h.right - r.left) / r.width)
          : vertical ? 1 - ((h.top + h.height / 2) - r.top) / r.height : ((h.left + h.width / 2) - r.left) / r.width;
        return Math.min(1, Math.max(0, f));
      };
      // A page that states its own range (aria-valuemin/max, e.g. 5..50) but no current value: the repair keeps that
      // range and states the value on it, as the page shows it ("$30" -> 30) when a number in range is shown, else by
      // the handle's position; it never replaces the page's range with its own 0..steps.
      const lo0 = num('aria-valuemin'), hi0 = num('aria-valuemax');
      const pageRange = managed && lo0 !== null && hi0 !== null && hi0 > lo0;
      let shownNum = null, keyedAt = -1e9;
      const inRange = (txt) => {
        for (const m of String(txt || '').replace(/,(?=\d{3}\b)/g, '').matchAll(/-?\d+(?:\.\d+)?/g)) {
          const v = parseFloat(m[0]); if (v >= lo0 && v <= hi0) return v;
        }
        return null;
      };
      const state = () => {
        if (!managed) return;
        if (pageRange) {
          const v = shownNum !== null ? shownNum : lo0 + where() * (hi0 - lo0);
          el.setAttribute('aria-valuenow', String(Math.round(v * 100) / 100));
          return;
        }
        el.setAttribute('aria-valuemin', '0'); el.setAttribute('aria-valuemax', String(nSteps));
        el.setAttribute('aria-valuenow', String(Math.round(where() * nSteps)));
      };
      state();
      // Every change the page makes counts as movement (a handle that IS the track never moves; the page shows the
      // value elsewhere), except the value attributes the repair itself writes.
      // Only REAL changes count: a page that rewrites the same text or style on every press has not moved.
      let changes = 0, queued = false;
      const txt = (nodes) => Array.from(nodes).map((x) => x.textContent || '').join('');
      new MutationObserver((ms) => {
        let real = false;
        for (const m of ms) {
          if (m.target === el && m.type === 'attributes' && /^aria-value/.test(m.attributeName || '')) continue;
          if (m.type === 'attributes' ? m.oldValue !== m.target.getAttribute(m.attributeName)
            : m.type === 'characterData' ? m.oldValue !== m.target.data
            : txt(m.removedNodes) !== txt(m.addedNodes)) { changes++; real = true; }
        }
        // The stated value follows the handle whatever moved it (a mouse drag included), so a pointer user's result
        // reads the same with the repair as without it.
        if (real && managed && !queued) {
          queued = true;
          requestAnimationFrame(() => {
            queued = false;
            // Moved by the pointer (no key just now): the shown number of a key press no longer applies.
            if (performance.now() - keyedAt > 400) shownNum = null;
            state();
          });
        }
      }).observe(document.documentElement, { attributes: true, attributeOldValue: true, childList: true, characterData: true, characterDataOldValue: true, subtree: true });
      // A pointer press on a bar that is its own track: the pressed point is the value.
      const fromPointer = (e) => {
        if (!e.isTrusted || !(e.type === 'pointerdown' || (e.buttons & 1)) || track() !== el) return;
        const r = el.getBoundingClientRect(); const vertical = r.height > r.width * 1.5;
        pos = Math.min(1, Math.max(0, vertical ? (r.bottom - e.clientY) / r.height : (e.clientX - r.left) / r.width));
      };
      el.addEventListener('pointerdown', fromPointer, true);
      el.addEventListener('pointermove', fromPointer, true);
      el.addEventListener('keydown', async (e) => {
        const KEYS = ['ArrowRight', 'ArrowUp', 'ArrowLeft', 'ArrowDown', 'PageUp', 'PageDown', 'Home', 'End'];
        if (!KEYS.includes(e.key)) return;
        const t = track(); if (!t) return;
        e.preventDefault();
        const self = t === el;
        const r = t.getBoundingClientRect(), h = el.getBoundingClientRect();
        const vertical = r.height > r.width * 1.5;
        const lo = managed ? null : num('aria-valuemin'), hi = managed ? null : num('aria-valuemax'), now = managed ? null : num('aria-valuenow');
        const n = lo !== null && hi !== null && hi > lo ? hi - lo : nSteps;
        // Current position: the page's aria-valuenow when given, else where the handle sits on the track.
        const f0 = now !== null && lo !== null && hi !== null && hi > lo ? (now - lo) / (hi - lo) : where();
        const step = 1 / n, big = Math.max(step, 0.1);
        const dir = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1, PageUp: 1, PageDown: -1 }[e.key] || 0;
        const base = (e.key === 'PageUp' || e.key === 'PageDown') ? big : step;
        // Movement is judged on the net state (where the handle is, what the track and the page show, the form's
        // values), not on how many mutations happened: a replayed drag that passes through other values and ends where
        // it started has not moved.
        const snap = () => {
          const vals = Array.from(document.querySelectorAll('input,select,textarea')).map((x) => x.type === 'checkbox' || x.type === 'radio' ? x.checked : x.value).join('\u0001');
          return [t.outerHTML, (document.body && document.body.innerText) || '', vals].join('\u0002');
        };
        const sig = () => { const b = el.getBoundingClientRect(); return [Math.round(b.left), Math.round(b.top), Math.round(b.width), Math.round(b.height), el.getAttribute('aria-valuenow'), el.getAttribute('aria-valuetext'), snap()].join('|'); };
        const s0 = sig();
        const said = watchText(el);
        const done = (ff) => {
          if (self) pos = ff;
          const txt = said();
          keyedAt = performance.now();
          if (pageRange) shownNum = inRange(txt);
          state();
          if (managedText) el.setAttribute('aria-valuetext', txt || (Math.round(where() * 100) + '%'));
        };
        const pointAt = (ff) => {
          // Just inside the track's ends, so a press at 0 or 1 still lands on it.
          const g = 0.002 + Math.min(1, Math.max(0, ff)) * 0.996;
          return vertical ? { clientX: r.left + r.width / 2, clientY: r.bottom - g * r.height } : { clientX: r.left + g * r.width, clientY: r.top + r.height / 2 };
        };
        // Where a mouse user grabs the handle: its centre, or the far end of a fill bar.
        const grabAt = () => {
          if (fill) return pointAt(where());
          const b = el.getBoundingClientRect(); return { clientX: b.left + b.width / 2, clientY: b.top + b.height / 2 };
        };
        const press = (pt) => {
          const o = (extra) => Object.assign({ bubbles: true, cancelable: true, composed: true, view: window, button: 0, buttons: 1, pointerId: 1, isPrimary: true }, pt, extra || {});
          const at = document.elementFromPoint(pt.clientX, pt.clientY);
          const tgt = at && (t.contains(at) || at.contains(t)) ? at : t;
          let captured = null;
          const proto = Element.prototype, orig = proto.setPointerCapture;
          proto.setPointerCapture = function (id) { captured = this; try { orig.call(this, id); } catch (err) { /* synthetic pointer */ } };
          try {
            tgt.dispatchEvent(new PointerEvent('pointerdown', o())); tgt.dispatchEvent(new MouseEvent('mousedown', o()));
            const mv = captured || tgt;
            mv.dispatchEvent(new PointerEvent('pointermove', o())); mv.dispatchEvent(new MouseEvent('mousemove', o()));
            mv.dispatchEvent(new PointerEvent('pointerup', o({ buttons: 0 }))); mv.dispatchEvent(new MouseEvent('mouseup', o({ buttons: 0 })));
            tgt.dispatchEvent(new MouseEvent('click', o({ buttons: 0 })));
          } finally { proto.setPointerCapture = orig; }
        };
        if (e.key === 'Home' || e.key === 'End') {
          const ff = e.key === 'Home' ? 0 : 1;
          const pt = pointAt(ff);
          press(pt); await frame();
          if (sig() === s0 && !self) { replayDrag(el, grabAt(), pt, t); await frame(); }
          done(ff);
          return;
        }
        // A slider that snaps to coarser values than one step (e.g. 5 to 50 in steps of 5, with no aria-valuenow) does
        // not move for a one-step press: widen the stride until the value changes, so every key press moves it on.
        let ff = f0;
        for (const k of [1, 2, 4, 8, 16]) {
          ff = Math.min(1, Math.max(0, f0 + dir * base * k));
          const pt = pointAt(ff);
          press(pt); await frame();
          if (sig() !== s0) break;
          // A handle that ignores presses on its track (it moves only when dragged): drag the handle itself there.
          if (!self) { replayDrag(el, grabAt(), pt, t); await frame(); }
          if (sig() !== s0 || ff === 0 || ff === 1) break;
        }
        done(ff);
      });
    },
    keep_open_on_focus(el, p) {
      el.addEventListener('focusout', (e) => { if (e.relatedTarget && within(el, e.relatedTarget)) e.stopImmediatePropagation(); }, true);
      winOf(el).addEventListener('blur', (e) => { if (within(el, e.target)) e.stopImmediatePropagation(); }, true);
    },
    release_refocus(el, p) {
      // The page's blur handler calls el.focus() again (at once or after a timeout) so focus cannot leave the field.
      // A focus() call that pulls focus back within a moment of the KEYBOARD user moving away is ignored; focus moved
      // by the user (Tab, Shift+Tab, a click) and every pointer user's session are left as the page made them.
      let leftAt = -1e9;
      el.addEventListener('focusout', (e) => { if (keyboardRecent(600)) leftAt = performance.now(); }, true);
      const own = el.focus;
      const guard = function (...args) {
        const a = active();
        if (performance.now() - leftAt < 1000 && a !== el && keyboardRecent(1200)) return undefined;
        return own.apply(this, args);
      };
      try { Object.defineProperty(el, 'focus', { value: guard, configurable: true, writable: true }); } catch (e) { el.focus = guard; }
      // select() moves focus too.
      if (typeof el.select === 'function') {
        const sel = el.select;
        el.select = function (...args) { if (performance.now() - leftAt < 1000 && active() !== el && keyboardRecent(1200)) return undefined; return sel.apply(this, args); };
      }
    },
    combobox_keys(el, p) {
      // WAI-ARIA combobox with a listbox popup (APG "list autocomplete"): DOM focus stays in the field; the arrow
      // keys move a highlighted option exposed by aria-activedescendant; Enter activates it; Escape clears it.
      // Typing, Space and Enter with nothing highlighted are left to the field and the page.
      const opts = () => q(document, p.option_selector || '[role=option]').filter((o) => o.getClientRects().length && !within(o, el));
      let seq = 0, cur = null;
      el.setAttribute('role', 'combobox');
      el.setAttribute('aria-autocomplete', el.getAttribute('aria-autocomplete') || 'list');
      if (el.tabIndex < 0) el.tabIndex = 0;
      const mark = () => {
        const list = opts();
        el.setAttribute('aria-expanded', String(list.length > 0));
        const box = list.length ? list[0].parentElement : null;
        if (box) {
          if (!box.id) box.id = 'ap-listbox-' + (++seq);
          if (!box.hasAttribute('role')) box.setAttribute('role', 'listbox');
          el.setAttribute('aria-controls', box.id);
        }
        list.forEach((o) => {
          if (!o.id) o.id = 'ap-opt-' + (++seq);
          if (!o.hasAttribute('role')) o.setAttribute('role', 'option');
          const on = o === cur;
          if (o.getAttribute('aria-selected') !== String(on)) o.setAttribute('aria-selected', String(on));
          o.style.outline = on ? '2px solid currentColor' : '';
        });
        if (cur && !list.includes(cur)) cur = null;
        if (cur) el.setAttribute('aria-activedescendant', cur.id); else el.removeAttribute('aria-activedescendant');
      };
      mark();
      new MutationObserver(() => { if (!mark.busy) { mark.busy = true; try { mark(); } finally { setTimeout(() => { mark.busy = false; }, 0); } } })
        .observe(document.documentElement, { childList: true, subtree: true, attributes: true, attributeFilter: ['hidden', 'style', 'class'] });
      el.addEventListener('input', () => { cur = null; mark(); });
      el.addEventListener('keydown', (e) => {
        const list = opts();
        // A closed popup that only a pointer press opens (a read-only "Select a time" field): ArrowDown / Alt+ArrowDown,
        // and Enter or Space on a field that cannot be typed in, open it as that press would (APG combobox).
        if (!list.length && (e.key === 'ArrowDown' || e.key === 'ArrowUp' || (el.readOnly && (e.key === 'Enter' || e.key === ' ')))) {
          e.preventDefault(); e.stopImmediatePropagation();
          activate(el);
          setTimeout(mark, 0);
          return;
        }
        if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && list.length && !e.altKey) {
          e.preventDefault(); e.stopImmediatePropagation();
          const i = cur ? list.indexOf(cur) : -1;
          cur = e.key === 'ArrowDown' ? list[Math.min(i + 1, list.length - 1)] : list[Math.max(i - 1, 0)];
          mark();
          cur.scrollIntoView({ block: 'nearest' });
        } else if (e.key === 'Enter' && cur && list.includes(cur)) {
          e.preventDefault(); e.stopImmediatePropagation();
          const o = cur; cur = null;
          activate(actionable(o));
          setTimeout(mark, 0);
        } else if (e.key === 'Escape' && cur) {
          e.preventDefault(); cur = null; mark();
        }
      }, true);
    },
    forward_label_click(el, p) {
      // The page listens to clicks on the control's label (or a wrapper), so a keyboard toggle of the control itself
      // never runs that logic. After a keyboard change, the label gets a click whose default is prevented: its
      // listeners run, and the control is not toggled a second time.
      const input = el.matches('input') ? el : (el.control || q(el, 'input[type=checkbox],input[type=radio]')[0]);
      if (!input) return false;
      if (getComputedStyle(input).display === 'none') T.reveal_hidden_input(input, {});
      // Labels and wrappers that CONTAIN the control already saw the keyboard's click bubble through them (a keyboard
      // toggle fires a click on the control): only the others (label for=..., a sibling caption) get the forwarded click.
      const targets = () => {
        const out = Array.from(input.labels || []);
        if (el !== input && !out.includes(el)) out.push(el);
        return out.filter((t) => !within(t, input));
      };
      let forwarding = false;
      winOf(input).addEventListener('click', (e) => { if (forwarding) e.preventDefault(); }, true);
      input.addEventListener('change', () => {
        // Only a keyboard change (Space, or arrows moving through radios, which changes ANOTHER input of the group):
        // a pointer change already ran the label's listeners.
        if (!keyboardRecent(800)) return;
        for (const t of targets()) {
          forwarding = true;
          try { const o = centre(t); t.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, composed: true, view: window, ...o })); }
          finally { forwarding = false; }
        }
      });
    },
    range_drag(el, p) {
      // Shared across all cells of this transform: the cell where the range starts.
      const st = (window.__apRange = window.__apRange || { start: null });
      if (!el.matches('a[href],button,input,select,textarea,[tabindex]') || el.tabIndex < 0) el.tabIndex = 0;
      if (!el.hasAttribute('role')) el.setAttribute('role', 'button');
      nameFromData(el);
      el.setAttribute('aria-pressed', 'false');
      el.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && st.start) { st.start.setAttribute('aria-pressed', 'false'); st.start.style.outline = ''; st.start = null; return; }
        if ((e.key !== ' ' && e.key !== 'Enter') || e.target !== el) return;
        e.preventDefault(); e.stopImmediatePropagation();
        if (!st.start || !st.start.isConnected) {
          st.start = el; el.setAttribute('aria-pressed', 'true'); el.style.outline = '3px dashed currentColor';
          return;
        }
        const a = st.start; st.start = null; a.setAttribute('aria-pressed', 'false'); a.style.outline = '';
        // Press on the first cell, move through the cells between (pages that read the cell under the pointer on
        // every move see each one), release on the last.
        const from = centre(a), to = centre(el), pts = [from];
        for (const k of [0.25, 0.5, 0.75, 1]) pts.push({ clientX: from.clientX + (to.clientX - from.clientX) * k, clientY: from.clientY + (to.clientY - from.clientY) * k });
        stroke(a, pts);
      }, true);
    },
    pointer_grid(el, p) {
      // A keyboard cursor over the picture: arrows move it over an N x N grid of points (Shift: a quarter step),
      // Enter/Space clicks there. The cursor is drawn by the repair; nothing of the page is moved.
      const n = Math.min(100, Math.max(2, parseInt(p.steps, 10) || 20));
      if (!el.matches('a[href],button,input,select,textarea,[tabindex]') || el.tabIndex < 0) el.tabIndex = 0;
      if (!el.hasAttribute('role')) el.setAttribute('role', 'slider');
      el.setAttribute('aria-roledescription', 'pointer grid');
      if (!el.getAttribute('aria-label') && !el.getAttribute('aria-labelledby')) el.setAttribute('aria-label', p.label || el.getAttribute('title') || 'Picture: use the arrow keys to move, Enter to choose');
      el.setAttribute('aria-keyshortcuts', 'ArrowUp ArrowDown ArrowLeft ArrowRight Enter');
      let x = 0.5, y = 0.5, last = '';
      const dot = document.createElement('div');
      dot.setAttribute('data-ap-repair', 'pointer_grid'); dot.setAttribute('aria-hidden', 'true');
      Object.assign(dot.style, { position: 'fixed', width: '14px', height: '14px', margin: '-7px 0 0 -7px', border: '2px solid #000', outline: '2px solid #fff', borderRadius: '50%', pointerEvents: 'none', zIndex: 2147483647, display: 'none' });
      const pt = () => { const r = el.getBoundingClientRect(); return { clientX: r.left + 1 + x * Math.max(0, r.width - 2), clientY: r.top + 1 + y * Math.max(0, r.height - 2) }; };
      const show = () => {
        const c = pt(); dot.style.left = c.clientX + 'px'; dot.style.top = c.clientY + 'px'; dot.style.display = 'block';
        if (!dot.isConnected) (document.body || document.documentElement).appendChild(dot);
        el.setAttribute('aria-valuemin', '0'); el.setAttribute('aria-valuemax', String(n * n - 1));
        el.setAttribute('aria-valuenow', String(Math.round(y * (n - 1)) * n + Math.round(x * (n - 1))));
        el.setAttribute('aria-valuetext', `x ${Math.round(x * 100)}%, y ${Math.round(y * 100)}%` + (last ? `: ${last}` : ''));
      };
      el.addEventListener('focus', show);
      el.addEventListener('blur', () => { dot.style.display = 'none'; });
      el.addEventListener('keydown', async (e) => {
        const d = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
        if (d) {
          e.preventDefault();
          const s = (e.shiftKey ? 0.25 : 1) / (n - 1);
          // Kept exactly on the quarter-step lattice: summed float steps drift (0.4999999 for 0.5), and a click point a
          // hair short of a pixel boundary lands one pixel off the point a mouse user presses there.
          const snap = (v) => Math.round(Math.min(1, Math.max(0, v)) * 4 * (n - 1)) / (4 * (n - 1));
          x = snap(x + d[0] * s); y = snap(y + d[1] * s);
          // Hovering there, as the pointer would: pages that name the region under the pointer say so now.
          const said = watchText(el);
          const c = pt(); const at = document.elementFromPoint(c.clientX, c.clientY);
          const tgt = at && (el.contains(at) || at === el) ? at : el;
          const o = { bubbles: true, cancelable: true, composed: true, view: window, ...c };
          tgt.dispatchEvent(new PointerEvent('pointermove', o)); tgt.dispatchEvent(new MouseEvent('mousemove', o));
          await frame(); last = said(); show();
        } else if (e.key === 'Home' || e.key === 'End') {
          e.preventDefault(); x = e.key === 'Home' ? 0 : 1; y = x; show();
        } else if ((e.key === 'Enter' || e.key === ' ') && e.target === el) {
          e.preventDefault();
          const said = watchText(el);
          const c = pt(); const at = document.elementFromPoint(c.clientX, c.clientY);
          const tgt = at && (el.contains(at) || at === el) ? at : el;
          const o = { bubbles: true, cancelable: true, composed: true, view: window, button: 0, buttons: 1, pointerId: 1, isPrimary: true, ...c };
          tgt.dispatchEvent(new PointerEvent('pointerdown', o)); tgt.dispatchEvent(new MouseEvent('mousedown', o));
          tgt.dispatchEvent(new PointerEvent('pointerup', { ...o, buttons: 0 })); tgt.dispatchEvent(new MouseEvent('mouseup', { ...o, buttons: 0 }));
          tgt.dispatchEvent(new MouseEvent('click', { ...o, buttons: 0 }));
          await frame(); last = said() || last; show();
        }
      });
    },
    draw_on_activate(el, p) {
      if (!el.matches('a[href],button,input,select,textarea,[tabindex]') || el.tabIndex < 0) el.tabIndex = 0;
      if (!el.hasAttribute('role')) el.setAttribute('role', 'button');
      if (!el.getAttribute('aria-label') && !el.getAttribute('aria-labelledby') && !(el.textContent || '').trim())
        el.setAttribute('aria-label', p.label || el.getAttribute('title') || 'Draw a mark');
      // A drawing surface must say whether something is drawn on it (WCAG 4.1.2: state): a status line next to it reads
      // "<name>: drawn" once a stroke (by any means) has left marks on it, and goes empty when it is blank again (the
      // page's own Clear button). A canvas is read by its pixels; any other surface by whether a stroke happened.
      const status = document.createElement('span');
      status.setAttribute('role', 'status');
      status.style.cssText = 'position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;';
      el.insertAdjacentElement('afterend', status);
      const isCanvas = el.tagName === 'CANVAS';
      let stroked = false;
      const blank = () => {
        if (!isCanvas) return !stroked;
        try {
          const g = el.getContext('2d'); if (!g || !el.width || !el.height) return !stroked;
          const d = g.getImageData(0, 0, el.width, el.height).data;
          for (let i = 3; i < d.length; i += 4) if (d[i] !== 0) return false;
          return true;
        } catch (err) { return !stroked; }
      };
      const name = () => el.getAttribute('aria-label') || p.label || 'Drawing area';
      const update = () => { const t = blank() ? '' : name() + ': drawn'; if (status.textContent !== t) status.textContent = t; };
      el.addEventListener('pointerup', () => { stroked = true; setTimeout(update, 0); }, true);
      el.addEventListener('mouseup', () => { stroked = true; setTimeout(update, 0); }, true);
      document.addEventListener('click', () => setTimeout(update, 0), true);
      el.addEventListener('keydown', (e) => {
        if ((e.key !== 'Enter' && e.key !== ' ') || e.target !== el) return;
        e.preventDefault();
        // A short zig-zag across the middle of the surface, in many small moves (drawing code samples every move).
        const r = el.getBoundingClientRect(), pts = [];
        for (let i = 0; i <= 24; i++) {
          const fx = 0.15 + 0.7 * (i / 24), fy = 0.5 + (i % 2 ? -0.18 : 0.18) * Math.sin(Math.PI * i / 24);
          pts.push({ clientX: r.left + fx * r.width, clientY: r.top + fy * r.height });
        }
        stroke(el, pts);
        stroked = true; update();
      });
    },
  };
  // focus_indicator: one stylesheet rule per repaired element (marked with a data attribute), in the element's own root
  // (document or shadow root). Values were validated as data in Python; they are checked again here.
  T.focus_indicator = (el, p) => {
    const mode = ['ring', 'inset', 'scroll_padding'].includes(p.mode) ? p.mode : 'ring';
    if (mode === 'scroll_padding') {
      const top = /^\d{1,3}$/.test(p.top || '') ? +p.top : 0, bottom = /^\d{1,3}$/.test(p.bottom || '') ? +p.bottom : 0;
      const h = el.ownerDocument.documentElement;
      if (top) h.style.setProperty('scroll-padding-top', top + 'px', 'important');
      if (bottom) h.style.setProperty('scroll-padding-bottom', bottom + 'px', 'important');
      return true;
    }
    const color = /^#[0-9a-fA-F]{6}$/.test(p.color || '') ? p.color : '#1a56db';
    const width = /^[1-6]$/.test(p.width || '') ? +p.width : 3;
    let offset = /^-?[0-6]$/.test(p.offset || '') ? +p.offset : 2;
    if (mode === 'inset') offset = -Math.max(width, Math.abs(offset));
    window.__apFocusFix = (window.__apFocusFix || 0) + 1;
    const key = 'f' + window.__apFocusFix;
    el.setAttribute('data-ap-focus-fix', key);
    const root = el.getRootNode && el.getRootNode() !== el.ownerDocument ? el.getRootNode() : el.ownerDocument.head || el.ownerDocument.documentElement;
    const st = el.ownerDocument.createElement('style');
    st.textContent = '[data-ap-focus-fix="' + key + '"]:focus-visible{outline:' + width + 'px solid ' + color +
      ' !important;outline-offset:' + offset + 'px !important}';
    root.appendChild(st);
    return true;
  };

  function apply() {
    if (!inScope()) return;  // another page: left exactly as the site serves it
    installModality();
    for (const r of CONFIG) {
      const fn = T[r.transform];
      if (!fn) continue;
      for (const el of q(document, r.selector)) {
        if (!el.__apRepaired) el.__apRepaired = new Set();
        if (el.__apRepaired.has(r.transform)) { for (const f of (el.__apRefresh || [])) { try { f(); } catch (e) {} } continue; }
        el.__apRepaired.add(r.transform);
        let ok;
        try { ok = fn(el, r.params || {}); } catch (e) { ok = false; /* a failed transform simply does not apply */ }
        if (ok === false) el.__apRepaired.delete(r.transform);  // not applicable yet: retried on later DOM changes
      }
    }
  }
  document.addEventListener('DOMContentLoaded', apply);
  // Same-origin iframes load after the page: apply again when each one has loaded.
  document.addEventListener('load', (e) => { if (e.target && e.target.tagName === 'IFRAME') setTimeout(apply, 0); }, true);
  new MutationObserver(apply).observe(document, { childList: true, subtree: true });
  setTimeout(apply, 300);  // shadow roots attached after load are not seen by the document observer
  setTimeout(apply, 1200);
})();
"""

_SELECTOR_BAD = re.compile(r"[{}<`\\]|javascript:|url\(", re.I)  # ">" (child combinator) is safe: "<" alone can close a script


class RepairSpecError(ValueError):
    pass


def validate_selector(sel: Any) -> str:
    if not isinstance(sel, str) or not sel.strip() or len(sel) > 200 or _SELECTOR_BAD.search(sel):
        raise RepairSpecError("selector must be a plain CSS selector of at most 200 characters")
    return sel.strip()


_FOCUS_PARAM = {"mode": re.compile(r"^(ring|inset|scroll_padding)$"), "color": re.compile(r"^#[0-9a-fA-F]{6}$"),
                "width": re.compile(r"^[1-6]$"), "offset": re.compile(r"^-?[0-6]$"), "top": re.compile(r"^\d{1,3}$"),
                "bottom": re.compile(r"^\d{1,3}$")}


def validate_spec(spec: dict[str, Any]) -> dict[str, Any]:
    """Validate one model-proposed repair. Only catalog names and data parameters survive."""
    name = spec.get("transform")
    if name not in CATALOG:
        raise RepairSpecError(f"unknown transform {name!r}")
    if name == "focus_indicator":
        params_in = spec.get("params") if isinstance(spec.get("params"), dict) else {}
        for k, v in params_in.items():
            if k not in _FOCUS_PARAM or not _FOCUS_PARAM[k].match(str(v)):
                raise RepairSpecError(f"focus_indicator parameter {k} is not valid")
    selector = validate_selector(spec.get("selector"))
    params_in = spec.get("params") if isinstance(spec.get("params"), dict) else {}
    params: dict[str, str] = {}
    for key in CATALOG[name]["params"]:
        if key not in params_in or params_in[key] in (None, ""):
            continue
        if key.endswith("selector"):
            params[key] = validate_selector(params_in[key])
        else:
            val = str(params_in[key])
            if len(val) > 80 or _SELECTOR_BAD.search(val):
                raise RepairSpecError(f"parameter {key} must be short plain text")
            params[key] = val
    return {"transform": name, "selector": selector, "params": params}


# Transforms that implement a whole keyboard pattern on their element (opening, moving, choosing): a make_button on the
# same element would run its click a second time for the same Enter (open, then close again).
_PATTERN_TRANSFORMS = {"listbox_keys", "combobox_keys"}


def resolve_conflicts(specs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Drop a make_button whose selector also gets a keyboard-pattern transform; nothing else changes."""
    patterned = {s.get("selector") for s in specs if s.get("transform") in _PATTERN_TRANSFORMS}
    return [s for s in specs if not (s.get("transform") == "make_button" and s.get("selector") in patterned)]


def name_from_sight(specs: list[dict[str, Any]], visual_labels: dict[str, str]) -> list[dict[str, Any]]:
    """A repair that must name an element with no name of its own uses the name a sighted person reads on it (the
    vision label recorded for that element), not a generic one: the repaired page then says what the control is."""
    out = []
    for s in specs:
        info = CATALOG.get(s.get("transform") or "", {})
        params = dict(s.get("params") or {})
        if "label" in info.get("params", {}) and not params.get("label") and s.get("selector") in visual_labels:
            params["label"] = visual_labels[s["selector"]][:80]
            s = {**s, "params": params}
        out.append(s)
    return out


_PAGE_OK = re.compile(r"^https?://[^\s<>`\\'\"]{1,300}$")


def page_scope(url: str) -> str:
    """The page an overlay is scoped to: origin and path, without a trailing slash (the query and fragment vary between
    loads of one page: run tokens, tracking parameters). The same form the overlay computes from `location`."""
    from urllib.parse import urlsplit

    p = urlsplit(url or "")
    host = (p.hostname or "").lower()
    port = p.port
    netloc = host + (f":{port}" if port and not ((p.scheme == "https" and port == 443) or (p.scheme == "http" and port == 80)) else "")
    return f"{p.scheme}://{netloc}{p.path}".rstrip("/")


def overlay_script(specs: list[dict[str, Any]], page: str | None = None) -> str:
    """Build the overlay from validated specs. Specs are embedded as a JSON constant only. With `page` (a page_scope
    value), the overlay applies on that page only."""
    clean = resolve_conflicts([validate_spec(s) for s in specs])
    if page is not None and not _PAGE_OK.match(page):
        raise RepairSpecError("page scope must be a plain http(s) address")
    # One pass over the template: both values are untrusted text (selectors from a site's class names, a site's page
    # path) and either may contain the other's placeholder.
    values = {"__CONFIG__": json.dumps(clean, ensure_ascii=True),
              "__PAGE__": json.dumps(page, ensure_ascii=True) if page else "null"}
    return re.sub(r"__CONFIG__|__PAGE__", lambda m: values[m.group(0)], OVERLAY_JS)


def catalog_text() -> str:
    lines = []
    for name, info in CATALOG.items():
        params = ", ".join(f"{k}: {v}" for k, v in info["params"].items()) or "none"
        lines.append(f"- {name} (fixes: {', '.join(info['fixes'])}): {info['description']} Params: {params}.")
    return "\n".join(lines)


DEEP_QUERY_JS = r"""
  // Selectors also match inside open shadow roots; "host >>> inner" paths (with "@k" = k-th child of a shadow
  // root) address one element through shadow boundaries.
  const deepRoots = () => { const out = [document]; const walk = (r) => { for (const e of r.querySelectorAll('*')) if (e.shadowRoot) { out.push(e.shadowRoot); walk(e.shadowRoot); } }; walk(document); return out; };
  const qPart = (root, part) => {
    const m = part.match(/^@(\d+)(?: > (.*))?$/);
    if (!m) { try { return Array.from(root.querySelectorAll(part)); } catch (e) { return []; } }
    let el = root.children ? root.children[+m[1]] : null;
    if (el && m[2]) { try { el = el.querySelector(':scope > ' + m[2]); } catch (e) { el = null; } }
    return el ? [el] : [];
  };
  const deepQ = (sel) => {
    const parts = String(sel).split(' >>> ');
    if (parts.length > 1) {
      let cur = qPart(document, parts[0]);
      const inner = (h) => { if (h.shadowRoot) return h.shadowRoot; if (h.tagName === 'IFRAME') { try { return h.contentDocument; } catch (e) {} } return null; };
      for (const p of parts.slice(1)) cur = cur.flatMap((h) => { const r = inner(h); return r ? qPart(r, p) : []; });
      return cur;
    }
    return deepRoots().flatMap((r) => qPart(r, sel));
  };
"""
