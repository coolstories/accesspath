"""Visible keyboard focus (WCAG 2.4.7 Focus Visible, 2.4.11 Focus Not Obscured (Minimum); 2.4.13 Focus Appearance is
AAA and is only ever reported as "potentially insufficient", never as an AA failure).

Reaching a control by keyboard is not the same as a person being able to see that it has focus. This module checks the
second fact for every Tab stop the crawler's Tab sweep already reaches (Crawler._sweep): no extra page loads for
detection.

1. Style evidence (free). Before the sweep's first Tab, one read records how every focusable element looks unfocused:
   its own computed style, its ::before/::after, three ancestors, its labels, its neighbours. At each Tab stop the read
   the sweep already makes also returns how the focused element looks now. A change with at least 3:1 contrast between
   the unfocused and focused colours (an outline, a ring of box-shadow, a border, a background, the text colour, an
   underline, the browser's own focus ring) that is not clipped away is a visible indicator: no screenshot is needed.
2. Pixel evidence (suspects only). A stop with no change, only a faint change, or a change that may be clipped is a
   suspect. During the same sweep, a cropped screenshot of its region is taken while it has focus, and again at the next
   two stops (focus elsewhere; the newly focused control's box is masked out; pixels that differ between those two
   unfocused shots are unstable and masked too). Screenshots are taken with animations finished and the caret hidden.
   One component template (same tag, role, classes, unfocused and focused style) is measured once.
3. Independent repeat (confirmation). Every non-visible result is repeated from a fresh browser context: Tab (real key
   presses) until the control has focus, a screenshot, then focus is taken away and two more screenshots. Only when the
   repeat agrees is the result confirmed. A disagreement, a page that moves focus back, or unstable pixels give
   "inconclusive"; a control the budget did not reach is "not tested". A timeout or a browser error is never a result.

Focus is never moved with JavaScript as evidence of reachability: every focused screenshot follows real Tab presses.
Nothing AccessPath draws (evidence outlines) is ever in a context used here: the crawler's sweep contexts and the
confirmation contexts run no annotation script.
"""

from __future__ import annotations

import asyncio
import hashlib
import io
import time
from dataclasses import dataclass, field
from typing import Any

from accesspath.browser.scripts import wrap

# Classifications (per control).
VISIBLE, MISSING, INSUFFICIENT, OBSCURED, INCONCLUSIVE, NOT_TESTED = (
    "visible", "missing", "insufficient", "obscured", "inconclusive", "not_tested")
FAILURES = (MISSING, OBSCURED)

WCAG = {
    "2.4.7": {"sc": "2.4.7", "name": "Focus Visible", "level": "AA",
              "url": "https://www.w3.org/WAI/WCAG22/Understanding/focus-visible.html"},
    "2.4.11": {"sc": "2.4.11", "name": "Focus Not Obscured (Minimum)", "level": "AA",
               "url": "https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html"},
    "2.4.13": {"sc": "2.4.13", "name": "Focus Appearance", "level": "AAA",
               "url": "https://www.w3.org/WAI/WCAG22/Understanding/focus-appearance.html"},
}


@dataclass
class FocusLimits:
    sweep_captures: int = 24       # suspect templates measured with pixels during the crawl's sweeps (per audit)
    captures_per_state: int = 8
    confirmations: int = 10        # independent repeats (fresh contexts) per audit
    confirm_tab_limit: int = 60
    region_margin: int = 10        # px around the element (and its label) in every crop
    settle_ms: int = 600           # at most this long waiting for the focused element to stop moving
    order_shots: int = 3           # page screenshots for the focus-order view (one per swept state, the first states)
    order_max_height: int = 5000   # px of page height kept in such a screenshot


# ---------------------------------------------------------------------------------------------------------- page side

_FOCUS_LIB = r"""
  const KEY = '__apFocusBase';
  const PROPS = ['outline-style', 'outline-width', 'outline-color', 'outline-offset', 'box-shadow',
    'border-top-color', 'border-right-color', 'border-bottom-color', 'border-left-color',
    'border-top-width', 'border-right-width', 'border-bottom-width', 'border-left-width',
    'border-top-style', 'border-bottom-style', 'background-color', 'background-image', 'color',
    'text-decoration-line', 'text-decoration-color', 'text-decoration-thickness', 'opacity', 'transform', 'filter',
    'fill', 'stroke', 'content', 'display', 'visibility'];
  const read = (n, pseudo) => {
    if (!n || n.nodeType !== 1) return null;
    let s; try { s = getComputedStyle(n, pseudo || null); } catch (e) { return null; }
    const o = {}; for (const p of PROPS) o[p] = s.getPropertyValue(p); return o;
  };
  const labelsOf = (el) => {
    const out = [];
    try { for (const l of (el.labels || [])) out.push(l); } catch (e) { /* not labelable */ }
    const up = el.closest && el.closest('label'); if (up && !out.includes(up)) out.push(up);
    for (const i of (el.getAttribute('aria-labelledby') || '').split(/\s+/).filter(Boolean)) {
      const h = el.ownerDocument.getElementById(i); if (h && !out.includes(h)) out.push(h);
    }
    return out.slice(0, 3);
  };
  // The nodes whose look can show this element's focus: itself, its pseudo-elements, three ancestors, its labels, its
  // two neighbours and the option it names as active (aria-activedescendant).
  const group = (el) => {
    const g = [['self', el, null], ['::before', el, '::before'], ['::after', el, '::after']];
    let p = __AP.parentOf(el);
    for (let i = 0; p && p.nodeType === 1 && i < 3 && p !== document.body && p !== document.documentElement; i++) {
      g.push(['ancestor ' + (i + 1), p, null]); p = __AP.parentOf(p);
    }
    labelsOf(el).forEach((l, i) => { if (l !== el) g.push(['label ' + (i + 1), l, null]); });
    if (el.previousElementSibling) g.push(['previous sibling', el.previousElementSibling, null]);
    if (el.nextElementSibling) g.push(['next sibling', el.nextElementSibling, null]);
    const ad = el.getAttribute('aria-activedescendant');
    if (ad) { const a = el.ownerDocument.getElementById(ad); if (a) g.push(['active option', a, null]); }
    return g;
  };
  const look = (el) => group(el).map(([k, n, ps]) => [k, read(n, ps)]);
  const hash = (s) => { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return (h >>> 0).toString(36); };

  // Colour and contrast (WCAG relative luminance). Colours with alpha are blended over the background behind them.
  const rgba = (c) => {
    const m = /rgba?\(([^)]+)\)/.exec(c || ''); if (!m) return null;
    const p = m[1].split(/[\s,\/]+/).filter(Boolean).map(Number);
    return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1];
  };
  const blend = (c, bg) => { const a = c[3]; return [0, 1, 2].map((i) => c[i] * a + bg[i] * (1 - a)).concat(1); };
  const lum = (c) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
  const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  // The colour behind a node: the first ancestor (or itself) with a non-transparent background colour. null when an
  // ancestor paints a background image first (the colour behind is then unknown).
  const bgOf = (n, self) => {
    let cur = self ? n : __AP.parentOf(n);
    for (let i = 0; cur && cur.nodeType === 1 && i < 40; i++, cur = __AP.parentOf(cur)) {
      const s = getComputedStyle(cur);
      if (s.backgroundImage && s.backgroundImage !== 'none') return null;
      const c = rgba(s.backgroundColor);
      if (c && c[3] > 0.05) return c[3] >= 1 ? c : blend(c, [255, 255, 255, 1]);
    }
    return [255, 255, 255, 1];
  };
  const px = (v) => parseFloat(v) || 0;
  const shadowColors = (v) => (v && v !== 'none') ? (v.match(/rgba?\([^)]+\)/g) || []).map(rgba).filter(Boolean) : [];

  // How strongly one changed node shows focus: 'strong' (a change of at least 3:1 between the unfocused and focused
  // colours), 'weak' (a change too faint for that, or one whose look cannot be measured from styles), or null.
  function judge(key, n, a, b) {
    if (!a || !b) return null;
    const changed = PROPS.filter((p) => a[p] !== b[p]);
    if (!changed.length) return null;
    const out = { node: key, props: changed, strength: 'weak', why: '' };
    const outside = bgOf(n, false), inside = bgOf(n, true);
    const best = (r, why) => { if (r >= 3 && out.strength !== 'strong') { out.strength = 'strong'; out.why = why; }
      else if (!out.why) out.why = why; out.ratio = Math.max(out.ratio || 0, r); };
    if (changed.some((p) => p.startsWith('outline')) && b['outline-style'] !== 'none' && b['outline-style'] !== 'hidden' && px(b['outline-width']) >= 1) {
      if (b['outline-style'] === 'auto') best(99, "the browser's own focus ring");
      else { const c = rgba(b['outline-color']); const back = px(b['outline-offset']) < 0 ? inside : outside;
        if (c && back && c[3] > 0) best(ratio(blend(c, back), back), 'outline'); }
    }
    if (changed.includes('box-shadow')) {
      for (const c of shadowColors(b['box-shadow'])) { const back = /inset/.test(b['box-shadow']) ? inside : outside;
        if (back && c[3] > 0) best(ratio(blend(c, back), back), 'box shadow'); }
    }
    for (const side of ['top', 'right', 'bottom', 'left']) {
      const w = 'border-' + side + '-width', col = 'border-' + side + '-color';
      if (!changed.includes(w) && !changed.includes(col)) continue;
      if (px(b[w]) < 1) continue;
      const nc = rgba(b[col]); const oc = px(a[w]) >= 1 ? rgba(a[col]) : null;
      const back = outside; if (!nc || !back) continue;
      best(ratio(blend(nc, back), oc ? blend(oc, back) : back), 'border');
    }
    if (changed.includes('background-color')) {
      const base = outside || [255, 255, 255, 1];
      const o = rgba(a['background-color']), c = rgba(b['background-color']);
      if (o && c) best(ratio(blend(o, base), blend(c, base)), 'background colour');
    }
    if (changed.includes('color')) { const o = rgba(a.color), c = rgba(b.color); if (o && c && inside) best(ratio(blend(o, inside), blend(c, inside)), 'text colour'); }
    if (changed.includes('text-decoration-line') && /underline|overline/.test(b['text-decoration-line']) && !/underline|overline/.test(a['text-decoration-line'])) {
      const c = rgba(b['text-decoration-color'] || b.color); if (c && inside) best(ratio(blend(c, inside), inside), 'underline');
    }
    if (!out.why) out.why = changed.slice(0, 3).join(', ');
    return out;
  }

  // An outline or outer shadow can be cut away by an ancestor that clips its overflow: is the ring band (the area just
  // outside the element) still at least a quarter visible?
  function ringClipped(el, b) {
    if (!b) return false;
    const off = px(b['outline-offset']), w = px(b['outline-width']);
    const reach = Math.max(b['outline-style'] !== 'none' ? off + w : 0, (b['box-shadow'] && b['box-shadow'] !== 'none' && !/inset/.test(b['box-shadow'])) ? 3 : 0);
    if (reach <= 0) return false;
    const r = el.getBoundingClientRect();
    let L = r.left - reach, T = r.top - reach, R = r.right + reach, B = r.bottom + reach;
    let cl = -1e9, ct = -1e9, cr = 1e9, cb = 1e9;
    for (let p = __AP.parentOf(el), i = 0; p && p.nodeType === 1 && i < 8; p = __AP.parentOf(p), i++) {
      const s = getComputedStyle(p);
      if (s.overflowX !== 'visible' || s.overflowY !== 'visible' || (s.clipPath && s.clipPath !== 'none')) {
        const q = p.getBoundingClientRect(); cl = Math.max(cl, q.left); ct = Math.max(ct, q.top); cr = Math.min(cr, q.right); cb = Math.min(cb, q.bottom);
      }
    }
    const area = (l, t, rr, bb) => Math.max(0, Math.min(rr, cr) - Math.max(l, cl)) * Math.max(0, Math.min(bb, cb) - Math.max(t, ct));
    const band = (R - L) * (B - T) - r.width * r.height;
    if (band <= 0) return false;
    const seen = area(L, T, R, B) - area(r.left, r.top, r.right, r.bottom);
    return seen < 0.25 * band;
  }

  // The topmost element at a viewport point, through open shadow roots and same-origin frames.
  function deepHit(x, y) {
    let doc = document, hit = doc.elementFromPoint(x, y), ox = 0, oy = 0;
    for (let i = 0; hit && i < 10; i++) {
      if (hit.shadowRoot) { const h = hit.shadowRoot.elementFromPoint(x - ox, y - oy); if (h && h !== hit) { hit = h; continue; } }
      if (hit.tagName === 'IFRAME') { let d = null; try { d = hit.contentDocument; } catch (e) { d = null; }
        if (d) { const fr = hit.getBoundingClientRect(); ox += fr.left + hit.clientLeft; oy += fr.top + hit.clientTop;
          const h = d.elementFromPoint(x - ox, y - oy); if (h) { hit = h; continue; } } }
      break;
    }
    return hit;
  }
  const inside = (n, el) => { for (let c = n, i = 0; c && i < 60; c = __AP.parentOf(c), i++) if (c === el) return true; return false; };

  // Is the focused element entirely hidden by other content (WCAG 2.4.11)? Nine points over its box in the viewport;
  // covered = the topmost element there is neither the element, inside it, nor one of its ancestors.
  function coverage(el) {
    const r = __AP.rectOf(el);
    if (r.width < 1 || r.height < 1) return { onscreen: false, covered: 0, points: 0, by: '' };
    const L = Math.max(0, r.left), T = Math.max(0, r.top), R = Math.min(innerWidth, r.right), B = Math.min(innerHeight, r.bottom);
    if (R - L < 1 || B - T < 1) return { onscreen: false, covered: 0, points: 0, by: '' };
    let covered = 0, points = 0, by = '', box = null;
    for (const fx of [0.15, 0.5, 0.85]) for (const fy of [0.2, 0.5, 0.8]) {
      const x = L + (R - L) * fx, y = T + (B - T) * fy; points++;
      const h = deepHit(x, y);
      if (!h || inside(h, el) || inside(el, h)) continue;
      if (el.labels && [...el.labels].some((l) => inside(h, l) || h === l)) continue;  // its own label
      covered++;
      if (!by) {
        by = (h.tagName.toLowerCase() + (h.id ? '#' + h.id : '') + (h.classList && h.classList.length ? '.' + [...h.classList].slice(0, 2).join('.') : ''));
        // The box of the covering layer: its nearest fixed or sticky ancestor (a header, a banner), else itself.
        let c = h; for (let k = 0; c && c.nodeType === 1 && k < 12; c = __AP.parentOf(c), k++) {
          const ps = getComputedStyle(c).position; if (ps === 'fixed' || ps === 'sticky') break; }
        const q = (c && c.nodeType === 1 ? c : h).getBoundingClientRect();
        box = { top: Math.round(q.top), bottom: Math.round(q.bottom), height: Math.round(q.height) };
      }
    }
    return { onscreen: true, covered, points, by, box, vh: innerHeight };
  }

  // The crop for screenshots: the element and its labels (and a small ancestor that may carry the indicator), with a
  // margin, in viewport coordinates; plus its offset from the element so it can be found again after a scroll.
  function region(el, margin) {
    const boxes = [__AP.rectOf(el)];
    for (const l of labelsOf(el)) { const q = __AP.rectOf(l); if (q.width > 0 && q.height > 0) boxes.push(q); }
    const r0 = boxes[0]; const a0 = Math.max(1, r0.width * r0.height);
    let p = __AP.parentOf(el);
    for (let i = 0; p && p.nodeType === 1 && i < 2; i++, p = __AP.parentOf(p)) {
      const q = __AP.rectOf(p); if (q.width * q.height <= 6 * a0 && q.width > 0) boxes.push(q);
    }
    const vis = boxes.filter((q) => q.width > 0 && q.height > 0);
    if (!vis.length) return null;
    let L = Math.min(...vis.map((q) => q.left)) - margin, T = Math.min(...vis.map((q) => q.top)) - margin;
    let R = Math.max(...vis.map((q) => q.right)) + margin, B = Math.max(...vis.map((q) => q.bottom)) + margin;
    L = Math.max(0, Math.floor(L)); T = Math.max(0, Math.floor(T)); R = Math.min(innerWidth, Math.ceil(R)); B = Math.min(innerHeight, Math.ceil(B));
    if (R - L < 2 || B - T < 2) return null;
    const ref = r0.width > 0 ? r0 : vis[0];
    return { x: L, y: T, width: R - L, height: B - T, dx: L - ref.left, dy: T - ref.top };
  }

  function stopRecord(el, margin) {
    const fp = __AP.fp(el);
    const base = (window[KEY] || {})[fp] || null;
    const now = look(el);
    const changes = [];
    let strongest = null;
    if (base) {
      const nodes = group(el);
      const baseBy = Object.fromEntries(base);
      for (let i = 0; i < nodes.length; i++) {
        const [k, n] = nodes[i]; const j = judge(k, n, baseBy[k], now[i][1]);
        if (j) { changes.push(j); if (!strongest || (j.strength === 'strong' && strongest.strength !== 'strong')) strongest = j; }
      }
    }
    const selfNow = now[0][1];
    const clipped = ringClipped(el, selfNow);
    const r = __AP.rectOf(el);
    // A visually hidden native control (opacity 0, or a box of a few pixels) whose look is drawn by its label: its own
    // ring cannot be seen, so the decision is left to the pixels, measured at the size of what people see (the label).
    let op = 1; for (let c = el, k = 0; c && c.nodeType === 1 && k < 20; c = __AP.parentOf(c), k++) op *= parseFloat(getComputedStyle(c).opacity || '1');
    const hidden = op < 0.05 || r.width * r.height < 9;
    let measure = null;
    if (hidden && el.labels && el.labels.length) {
      const q = el.labels[0].getBoundingClientRect();
      if (q.width * q.height >= 9) measure = { width: Math.round(q.width), height: Math.round(q.height) };
    }
    const cls = (el.getAttribute('class') || '').split(/\s+/).filter(Boolean).sort().join('.');
    return {
      fp, tag: el.tagName.toLowerCase(), role: el.getAttribute('role') || __AP.implicitRole(el) || '',
      name: (__AP.accName(el) || __AP.textOf(el) || '').slice(0, 80),
      rect: { x: Math.round(r.left), y: Math.round(r.top), width: Math.round(r.width), height: Math.round(r.height) },
      tabindex: el.hasAttribute('tabindex') ? el.tabIndex : null,
      visible: __AP.isVisible(el),
      has_base: !!base, changes, strength: strongest ? strongest.strength : (base ? 'none' : 'unknown'),
      hidden, measure, clipped, coverage: hidden ? { onscreen: true, covered: 0, points: 0, by: '' } : coverage(el),
      region: region(el, margin),
      bg_outside: (bgOf(el, false) || []).slice(0, 3), bg_inside: (bgOf(el, true) || []).slice(0, 3),
      // A component template: tag, role, classes and the element's own look (itself and its pseudo-elements), unfocused
      // and focused. Neighbours and ancestors are left out: copies of one component differ there by position only.
      // A visually hidden control is seen through its label and neighbours: their look is part of its template.
      template: hash([el.tagName, el.getAttribute('role') || '', cls, JSON.stringify(base ? (hidden ? base : base.slice(0, 3)) : null),
                      JSON.stringify(hidden ? now : now.slice(0, 3))].join('|')),
      scroll: [scrollX, scrollY], frame: el.ownerDocument !== document, shadow: !!(el.getRootNode && el.getRootNode().host),
      fixed: (() => { for (let c = el, k = 0; c && c.nodeType === 1 && k < 30; c = __AP.parentOf(c), k++) {
        const p = getComputedStyle(c).position; if (p === 'fixed' || p === 'sticky') return true; } return false; })(),
    };
  }
"""

# Before the sweep: the unfocused look of every element that can take focus (cap: 800 elements).
FOCUS_BASE_JS = wrap(_FOCUS_LIB + r"""
  const base = {};
  let n = 0;
  for (const el of __AP.deepAll(document)) {
    if (n >= 800) break;
    if (!(el.tabIndex >= 0) || el.disabled) continue;
    if (el === document.body || el === document.documentElement) continue;
    try { base[__AP.fp(el)] = look(el); n++; } catch (e) { /* skip */ }
  }
  Object.defineProperty(window, KEY, { value: base, configurable: true, enumerable: false, writable: true });
  return n;
""")

# After each Tab press of the sweep: the focused element's fingerprint (what the sweep needs) and its focus record; for
# the suspects still waiting for their unfocused screenshots (arg.pending), where their crop is now.
FOCUS_STOP_JS = wrap(_FOCUS_LIB + r"""
  const a = __AP.deepActive();
  const out = { fp: a ? __AP.fp(a) : 'BODY', rec: null, pending: [], mask: null };
  if (a) {
    try { out.rec = stopRecord(a, arg.margin); } catch (e) { out.rec = null; }
    const r = __AP.rectOf(a);
    out.mask = { x: r.left - 8, y: r.top - 8, width: r.width + 16, height: r.height + 16 };
  }
  for (const p of (arg.pending || [])) {
    const el = __AP.byFp(p.fp);
    if (!el) { out.pending.push(null); continue; }
    const r = __AP.rectOf(el); const ref = r.width > 0 ? r : null;
    if (!ref) { out.pending.push(null); continue; }
    const x = Math.round(ref.left + p.dx), y = Math.round(ref.top + p.dy);
    const ok = x >= 0 && y >= 0 && x + p.width <= innerWidth && y + p.height <= innerHeight;
    out.pending.push(ok ? { x, y, width: p.width, height: p.height } : null);
  }
  return out;
""")

# The focused element stops moving (a smooth scroll, a transition of its box): wait until its box is the same on two
# frames in a row, at most arg ms.
SETTLE_JS = wrap(r"""
  return new Promise((ok) => {
    const a = __AP.deepActive(); if (!a) return ok(false);
    let last = '', same = 0; const t0 = performance.now();
    const tick = () => {
      const r = a.getBoundingClientRect(); const k = [r.left, r.top, r.width, r.height, scrollX, scrollY].map(Math.round).join(',');
      same = k === last ? same + 1 : 0; last = k;
      if (same >= 4 || performance.now() - t0 > arg) return ok(same >= 4);
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  });
""")

# Confirmation context: take focus away from the element (only to photograph the unfocused state; never evidence of
# reachability). Returns whether focus really left (a page that pulls focus back makes the comparison meaningless).
BLUR_JS = wrap(r"""
  return new Promise((ok) => {
    const a = __AP.deepActive(); if (!a) return ok(true);
    try { a.blur(); } catch (e) { /* ignore */ }
    // Focus inside a same-origin iframe: the frame element itself keeps focus in the outer page; take it away too.
    for (let d = document.activeElement, k = 0; d && d.tagName === 'IFRAME' && k < 4; d = document.activeElement, k++) {
      try { d.blur(); } catch (e) { break; }
    }
    setTimeout(() => { const n = __AP.deepActive(); ok(!n || (n !== a && n.tagName === 'BODY')); }, 60);
  });
""")

FOCUSED_FP_JS = wrap("const a = __AP.deepActive(); return a ? __AP.fp(a) : 'BODY';")


# --------------------------------------------------------------------------------------------------------- pixel side

def _luminance(rgb: tuple[int, int, int]) -> float:
    def f(v: float) -> float:
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(rgb[0]) + 0.7152 * f(rgb[1]) + 0.0722 * f(rgb[2])


def _ratio(a: float, b: float) -> float:
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


def compare_pixels(focused: bytes, unfocused: bytes, unfocused2: bytes | None, element: dict[str, Any],
                   masks: list[tuple[int, int, int, int]] | None = None) -> dict[str, Any]:
    """Compare a crop with focus against the same crop without focus.

    `masks`: rectangles (crop coordinates) left out, the box of whatever had focus in the unfocused shots. Pixels that
    differ between the two unfocused shots are unstable (an animation, a clock) and are left out too.
    Returns counts and a class: visible / insufficient / missing / inconclusive.
    - changed: differs by more than 24 in some channel; strong: changed with a contrast of at least 3:1 between the
      focused and unfocused pixel (the AAA 2.4.13 test, used here only to grade the change).
    - P is the area of a 2 CSS px perimeter of the element; meets_2_4_13 = strong pixels ≥ P.
    """
    from PIL import Image, ImageChops

    a = Image.open(io.BytesIO(focused)).convert("RGB")
    b = Image.open(io.BytesIO(unfocused)).convert("RGB")
    if a.size != b.size:
        return {"class": INCONCLUSIVE, "reason": "the two crops differ in size"}
    w, h = a.size
    c = Image.open(io.BytesIO(unfocused2)).convert("RGB") if unfocused2 else None
    if c is not None and c.size != a.size:
        c = None
    pa, pb = a.load(), b.load()
    pc = c.load() if c is not None else None
    masked = [[False] * w for _ in range(h)] if masks else None
    if masks:
        for (mx, my, mw, mh) in masks:
            for y in range(max(0, my), min(h, my + mh)):
                row = masked[y]
                for x in range(max(0, mx), min(w, mx + mw)):
                    row[x] = True
    # A cheap whole-image check first: identical crops need no per-pixel pass.
    if ImageChops.difference(a, b).getbbox() is None:
        unstable = 0
        if c is not None and ImageChops.difference(b, c).getbbox() is not None:
            unstable = sum(1 for y in range(h) for x in range(w)
                           if max(abs(pb[x, y][i] - pc[x, y][i]) for i in range(3)) > 16)
        return _grade(0, 0, unstable, w * h, element, w, h, clear=0, faint=0)
    changed = clear = strong = faint = unstable = 0
    lum_cache: dict[tuple[int, int, int], float] = {}

    def L(p: tuple[int, int, int]) -> float:
        v = lum_cache.get(p)
        if v is None:
            v = lum_cache[p] = _luminance(p)
        return v

    for y in range(h):
        mrow = masked[y] if masked else None
        for x in range(w):
            if mrow is not None and mrow[x]:
                continue
            q, u = pa[x, y], pb[x, y]
            if pc is not None:
                v = pc[x, y]
                if max(abs(u[0] - v[0]), abs(u[1] - v[1]), abs(u[2] - v[2])) > 16:
                    unstable += 1
                    continue
            d = max(abs(q[0] - u[0]), abs(q[1] - u[1]), abs(q[2] - u[2]))
            if d >= 3:
                faint += 1
            if d > 24:
                changed += 1
                r = _ratio(L(q), L(u))
                if r >= 2.0:
                    clear += 1
                    if r >= 3.0:
                        strong += 1
    return _grade(changed, strong, unstable, w * h, element, w, h, clear=clear, faint=faint)


def _grade(changed: int, strong: int, unstable: int, total: int, element: dict[str, Any], w: int, h: int,
           clear: int | None = None, faint: int | None = None) -> dict[str, Any]:
    """Classes (2.4.7 sets no contrast ratio; 3:1 is the AAA 2.4.13 test and is only reported):
    visible: at least `need` pixels change with a contrast of 2:1 or more (a ring-sized change people can see);
    insufficient: a measurable change (3+ levels) over `need` pixels, or a few clearly changed pixels, but not that;
    missing: no measurable change."""
    clear = strong if clear is None else clear
    faint = changed if faint is None else faint
    ew = max(1, int(element.get("width") or 0)) if element else 1
    eh = max(1, int(element.get("height") or 0)) if element else 1
    perimeter = 4 * (ew + eh)  # area of a 2 CSS px thick perimeter
    need = max(12, int(0.15 * perimeter))
    out = {"changed_px": changed, "clear_px": clear, "strong_px": strong, "faint_px": faint, "unstable_px": unstable, "region_px": total,
           "perimeter_px": perimeter, "meets_2_4_13": strong >= perimeter, "crop": [w, h]}
    if total and unstable > 0.25 * total:
        out.update({"class": INCONCLUSIVE, "reason": "the page kept changing around the control"})
    elif clear >= need:
        out.update({"class": VISIBLE, "reason": "a clearly contrasting change appears around the control when it has focus"
                    + ("" if strong >= need else " (its contrast is below 3:1: worth a look for 2.4.13 Focus Appearance, AAA)")})
    elif changed >= need or faint >= need or changed >= 8:
        out.update({"class": INSUFFICIENT, "reason": "something changes when the control has focus, but the change is faint or very small"})
    else:
        out.update({"class": MISSING, "reason": "nothing on screen changes when the control receives keyboard focus"})
    return out


def zoom_strip(unfocused: bytes, focused: bytes, scale: int = 3) -> bytes:
    """A magnified side-by-side (unfocused | focused) of the raw crops, for people to compare. Raw pixels only."""
    from PIL import Image

    a = Image.open(io.BytesIO(unfocused)).convert("RGB")
    b = Image.open(io.BytesIO(focused)).convert("RGB")
    w, h = a.size
    s = max(1, min(scale, 1400 // max(1, 2 * w + 8)))
    out = Image.new("RGB", (2 * w * s + 8, h * s), (128, 128, 128))
    out.paste(a.resize((w * s, h * s), Image.NEAREST), (0, 0))
    out.paste(b.resize((w * s, h * s), Image.NEAREST), (w * s + 8, 0))
    buf = io.BytesIO()
    out.save(buf, "PNG", optimize=True)
    return buf.getvalue()


# ------------------------------------------------------------------------------------------------- crawl integration

def _clip(r: dict[str, Any]) -> dict[str, float]:
    return {"x": float(r["x"]), "y": float(r["y"]), "width": float(r["width"]), "height": float(r["height"])}


async def shot(page: Any, region: dict[str, Any]) -> bytes | None:
    try:
        return await page.screenshot(clip=_clip(region), animations="disabled", caret="hide", type="png")
    except Exception:
        return None


@dataclass
class _Pending:
    rec: dict[str, Any]
    region: dict[str, Any]
    focused: bytes
    shots: list[bytes] = field(default_factory=list)
    masks: list[tuple[int, int, int, int]] = field(default_factory=list)


class FocusSweep:
    """Attached to one Tab sweep (one page state). The crawler calls begin() before the first Tab, after_tab() after
    each Tab (it returns the fingerprint the sweep needs) and end() when the sweep stops."""

    def __init__(self, audit: FocusAudit, state_id: str, url: str) -> None:
        self.audit, self.state_id, self.url = audit, state_id, url
        self.records: list[dict[str, Any]] = []
        self._pending: list[_Pending] = []
        self._captures = 0
        self.enabled = True
        self.page_shot: bytes | None = None   # the page before the first Tab (focus-order view), JPEG
        self.page_meta: dict[str, Any] = {}

    async def begin(self, page: Any) -> None:
        t = time.monotonic()
        try:
            await page.evaluate(FOCUS_BASE_JS)
        except Exception:
            pass
        if self.audit.order_shots < self.audit.limits.order_shots:
            await self._page_shot(page)
        self.audit.sweep_s += time.monotonic() - t

    async def _page_shot(self, page: Any) -> None:
        """The whole page (up to order_max_height px) before the first Tab, for drawing the Tab order on."""
        try:
            meta = await page.evaluate("({w: Math.max(document.documentElement.scrollWidth, innerWidth),"
                                       " h: Math.max(document.documentElement.scrollHeight, innerHeight),"
                                       " vw: innerWidth, vh: innerHeight, sx: scrollX, sy: scrollY})")
            w = int(min(meta["w"], 4000))
            h = int(min(meta["h"], self.audit.limits.order_max_height))
            img = await page.screenshot(type="jpeg", quality=70, full_page=True,
                                        clip={"x": 0, "y": 0, "width": w, "height": h}, timeout=8000)
            # A full-page screenshot can move the page: put it back where the sweep starts.
            await page.evaluate("([x, y]) => window.scrollTo(x, y)", [meta["sx"], meta["sy"]])
        except Exception:
            return
        self.page_shot = img
        self.page_meta = {"width": w, "height": h, "vw": int(meta["vw"]), "vh": int(meta["vh"])}
        self.audit.order_shots += 1

    async def after_tab(self, page: Any) -> str:
        # The whole per-stop read is timed (an upper bound on what the focus check adds: without it the sweep still
        # reads the focused element once per stop).
        t = time.monotonic()
        try:
            return await self._after_tab(page)
        finally:
            self.audit.sweep_s += time.monotonic() - t

    async def _after_tab(self, page: Any) -> str:
        arg = {"margin": self.audit.limits.region_margin,
               "pending": [{"fp": p.rec["fp"], "dx": p.region["dx"], "dy": p.region["dy"],
                            "width": p.region["width"], "height": p.region["height"]} for p in self._pending]}
        try:
            out = await page.evaluate(FOCUS_STOP_JS, arg)
        except Exception:
            return "BODY"
        # Unfocused shots of the suspects waiting for them (focus is now on another control or on nothing).
        keep: list[_Pending] = []
        for p, where in zip(self._pending, out.get("pending") or []):
            if where is not None:
                img = await shot(page, where)
                if img is not None:
                    p.shots.append(img)
                    m = out.get("mask")
                    if m:
                        p.masks.append((int(m["x"] - where["x"]), int(m["y"] - where["y"]), int(m["width"]), int(m["height"])))
            if len(p.shots) >= 2 or where is None:
                self._finish(p)
            else:
                keep.append(p)
        self._pending = keep
        rec = out.get("rec")
        fp = out.get("fp") or "BODY"
        if rec and fp != "BODY" and not any(r["fp"] == fp for r in self.records) and (
                not rec.get("region") or not (rec.get("coverage") or {}).get("onscreen")):
            # Still scrolling into view (smooth scrolling, a script): wait for its box to settle, then read it again.
            try:
                await page.evaluate(SETTLE_JS, self.audit.limits.settle_ms)
                again = await page.evaluate(FOCUS_STOP_JS, {"margin": self.audit.limits.region_margin, "pending": []})
                if again.get("fp") == fp and again.get("rec"):
                    rec = again["rec"]
            except Exception:
                pass
        if rec and fp != "BODY" and not any(r["fp"] == fp for r in self.records):
            rec["state"], rec["url"], rec["tab_index"] = self.state_id, self.url, len(self.records) + 1
            self._classify_css(rec)
            self.records.append(rec)
            if rec["status"] == "suspect":
                await self._capture(page, rec)
        return fp

    def _classify_css(self, rec: dict[str, Any]) -> None:
        cov = rec.get("coverage") or {}
        rec["evidence"] = []
        if cov.get("onscreen") and cov.get("points") and cov.get("covered") == cov.get("points"):
            rec["status"], rec["result"] = "candidate", OBSCURED
            rec["reason"] = f"when it has focus the control is entirely covered by other content ({cov.get('by') or 'an element'})"
            return
        strong = [c for c in rec.get("changes") or [] if c.get("strength") == "strong"
                  and not (rec.get("hidden") and str(c.get("node", "")) in ("self", "::before", "::after"))]
        if strong and not rec.get("clipped"):
            best = strong[0]
            rec["status"], rec["result"] = "done", VISIBLE
            rec["reason"] = f"{best['why']} on {best['node']} changes with focus" if best else "its style changes with focus"
            rec["evidence"].append("style")
            return
        rec["status"], rec["result"] = "suspect", None
        rec["reason"] = ("the control itself is visually hidden; what people see is its label" if rec.get("hidden") else
                         "its focus ring may be clipped" if rec.get("clipped") else
                         "its style changes only faintly with focus" if rec.get("strength") == "weak" else
                         "its style does not change with focus" if rec.get("strength") == "none" else
                         "its look before focus is unknown")

    async def _capture(self, page: Any, rec: dict[str, Any]) -> None:
        tpl = rec["template"]
        if tpl in self.audit.measured:  # same component, same styles: measured once
            rec["status"], rec["via_template"] = "inherit", self.audit.measured[tpl]
            return
        if not rec.get("region"):
            rec["status"], rec["result"] = "done", NOT_TESTED
            rec["reason"] = "not measured: the control had no visible area on screen when it had focus"
            return
        if (self._captures >= self.audit.limits.captures_per_state
                or self.audit.sweep_captures >= self.audit.limits.sweep_captures):
            rec["status"], rec["result"] = "done", NOT_TESTED
            rec["reason"] = "not measured: the audit's screenshot budget for focus checks was used"
            return
        try:
            await page.evaluate(SETTLE_JS, self.audit.limits.settle_ms)
        except Exception:
            pass
        img = await shot(page, rec["region"])
        if img is None:
            rec["status"], rec["result"] = "done", INCONCLUSIVE
            rec["reason"] = "no screenshot could be taken"
            return
        self._captures += 1
        self.audit.sweep_captures += 1
        self.audit.measured[tpl] = rec["fp"]
        self._pending.append(_Pending(rec=rec, region=rec["region"], focused=img))

    def _finish(self, p: _Pending) -> None:
        rec = p.rec
        if not p.shots:
            rec["status"], rec["result"] = "done", INCONCLUSIVE
            rec["reason"] = "focus moved on and the control could not be photographed again"
            return
        el = rec.get("measure") or {"width": rec["rect"]["width"], "height": rec["rect"]["height"]}
        cmp = compare_pixels(p.focused, p.shots[0], p.shots[1] if len(p.shots) > 1 else None, el, p.masks)
        rec["pixels"] = cmp
        rec["status"], rec["result"] = "done", cmp["class"]
        rec["reason"] = cmp.get("reason", "")
        rec["evidence"].append("pixels")

    async def end(self, page: Any) -> None:
        for p in self._pending:  # the sweep stopped before two more stops: compare with what there is
            self._finish(p)
        self._pending = []
        self.audit.add(self)


class FocusAudit:
    """Per audit: the focus records of every sweep, the shared screenshot budget, and the independent repeats."""

    def __init__(self, limits: FocusLimits | None = None) -> None:
        self.limits = limits or FocusLimits()
        self.measured: dict[str, str] = {}   # template -> fp of the control measured for it
        self.sweep_captures = 0
        self.order_shots = 0
        self.sweeps: list[FocusSweep] = []
        self.t0 = time.monotonic()
        self.sweep_s = 0.0
        self.repair_s = 0.0
        self.confirm_s = 0.0

    def sweep(self, state_id: str, url: str) -> FocusSweep:
        return FocusSweep(self, state_id, url)

    def add(self, s: FocusSweep) -> None:
        self.sweeps.append(s)

    def controls(self) -> list[dict[str, Any]]:
        """One record per control (first state where it was reached), template members resolved."""
        seen: dict[str, dict[str, Any]] = {}
        for s in self.sweeps:
            for r in s.records:
                seen.setdefault(r["fp"], r)
        by_fp = dict(seen)
        for r in seen.values():
            if r.get("status") == "inherit":  # resolved again on every call: the source can change (a repeat)
                src = by_fp.get(r.get("via_template") or "")
                if src is not None and src.get("result") not in (None, NOT_TESTED):
                    r["result"] = src["result"]
                    r["reason"] = f"same component and styles as “{src.get('name') or src['fp']}”, which was measured"
                    r["evidence"] = ["same component"]
                else:
                    r["result"] = NOT_TESTED
                    r["reason"] = "not measured"
            if r.get("status") == "candidate":
                r["status"] = "done"
        return list(seen.values())

    # ------------------------------------------------------------------ independent repeat

    async def confirm(self, crawler: Any) -> None:
        """Repeat every non-visible result once from a fresh context (capped), and set `confirmed`."""
        t0 = time.monotonic()
        # A sweep measurement that could not be completed (the page moved focus or scrolled before the unfocused
        # shots): measured once in a fresh context instead, which then counts as the first check.
        retry = [r for r in self.controls() if r.get("result") == INCONCLUSIVE and not r.get("via_template")
                 and "repeat" not in r][: self.limits.confirmations]
        await asyncio.gather(*(self._retry_one(crawler, r) for r in retry), return_exceptions=True)
        todo = [r for r in self.controls() if r.get("result") in (MISSING, INSUFFICIENT, OBSCURED)
                and not r.get("via_template")]
        todo = todo[: self.limits.confirmations]
        await asyncio.gather(*(self._confirm_one(crawler, r) for r in todo), return_exceptions=True)
        for r in self.controls():
            if r.get("result") in (MISSING, INSUFFICIENT, OBSCURED) and "repeats" not in r and not r.get("via_template"):
                r["repeats"] = 0
                r["confirm_note"] = "not repeated: the audit's budget for independent repeats was used"
        self.confirm_s = time.monotonic() - t0

    async def _retry_one(self, crawler: Any, r: dict[str, Any]) -> None:
        recipe = crawler.recipes.get(r["state"])
        if recipe is None:
            return
        res = await self.measure_fresh(crawler, recipe, r["fp"], r["rect"], keep_shots=False)
        if res.get("class") in (VISIBLE, MISSING, INSUFFICIENT, OBSCURED):
            r["result"], r["reason"] = res["class"], res.get("reason") or r.get("reason", "")
            r["pixels"] = {k: res.get(k) for k in ("changed_px", "clear_px", "strong_px", "faint_px", "unstable_px",
                                                   "region_px", "perimeter_px", "meets_2_4_13", "crop", "class")}
            r.setdefault("evidence", []).append("fresh measurement")

    async def _confirm_one(self, crawler: Any, r: dict[str, Any]) -> None:
        recipe = crawler.recipes.get(r["state"])
        if recipe is None:
            r["repeats"], r["confirm_note"] = 0, "the page state could not be opened again"
            return
        res = await self.measure_fresh(crawler, recipe, r["fp"], r["rect"])
        r["repeat"] = res
        first = r["result"]
        if res.get("class") == first:
            r["repeats"], r["confirmed"] = 1, True
            if res.get("shots"):
                r["shots"] = res.pop("shots")
                r["shots_raw"] = r["shots"]
        else:
            r["repeats"], r["confirmed"] = 1, False
            r["result"] = INCONCLUSIVE
            r["reason"] = (f"the first check found “{first}”, an independent repeat found “{res.get('class')}”"
                           + (f" ({res.get('reason')})" if res.get("reason") else ""))
            r.pop("shots", None)

    async def measure_fresh(self, crawler: Any, recipe: Any, fp: str, rect: dict[str, Any] | None,
                            init_scripts: list[str] | None = None, keep_shots: bool = True) -> dict[str, Any]:
        """Fresh context at the state: real Tab presses until `fp` has focus, a screenshot, focus taken away, two more.
        Also used to verify a focus repair (init_scripts: the repair overlay)."""
        from accesspath.browser.executor import LoopDetected
        from accesspath.models import PressKey

        out: dict[str, Any] = {}
        try:
            async with crawler.open_for_focus(recipe, init_scripts) as (page, ex, ok):
                if not ok:
                    return {"class": INCONCLUSIVE, "reason": "the page state could not be reproduced"}
                try:
                    await page.evaluate(FOCUS_BASE_JS)
                except Exception:
                    pass
                presses = 0
                found = False
                for _ in range(self.limits.confirm_tab_limit):
                    try:
                        await ex.execute(PressKey(key="Tab"))
                    except LoopDetected:
                        break
                    presses += 1
                    cur = await page.evaluate(FOCUSED_FP_JS)
                    if cur == fp:
                        found = True
                        break
                if not found:
                    return {"class": INCONCLUSIVE, "reason": "Tab did not reach the control again", "presses": presses}
                try:
                    await page.evaluate(SETTLE_JS, self.limits.settle_ms * 3)  # the repeat can afford to wait longer
                except Exception:
                    pass
                st = await page.evaluate(FOCUS_STOP_JS, {"margin": self.limits.region_margin, "pending": []})
                rec = st.get("rec") or {}
                reg = rec.get("region")
                cov = rec.get("coverage") or {}
                out["presses"] = presses
                out["changes"] = rec.get("changes") or []
                out["strength"] = rec.get("strength")
                out["rect"] = rec.get("rect")
                if cov.get("onscreen") and cov.get("points") and cov.get("covered") == cov.get("points"):
                    out.update({"class": OBSCURED, "reason": f"entirely covered by {cov.get('by') or 'other content'}"})
                    img = await shot(page, {"x": 0, "y": 0, "width": min(1280, page.viewport_size["width"]),
                                            "height": min(800, page.viewport_size["height"])}) if page.viewport_size else None
                    if img and keep_shots:
                        out["shots"] = {"focused": img}
                    return out
                if not reg:
                    return {**out, "class": INCONCLUSIVE, "reason": "the control has no visible area on screen"}
                scroll0 = await page.evaluate("[scrollX, scrollY]")
                f_img = await shot(page, reg)
                left = await page.evaluate(BLUR_JS)
                if not left:
                    return {**out, "class": INCONCLUSIVE, "reason": "the page moved focus back when it was taken away"}
                u1 = await shot(page, reg)
                await asyncio.sleep(0.25)
                u2 = await shot(page, reg)
                if await page.evaluate("[scrollX, scrollY]") != scroll0:
                    return {**out, "class": INCONCLUSIVE, "reason": "the page scrolled between the screenshots"}
                if not (f_img and u1):
                    return {**out, "class": INCONCLUSIVE, "reason": "no screenshot could be taken"}
                el = rec.get("measure") or {"width": (rec.get("rect") or {}).get("width", 0), "height": (rec.get("rect") or {}).get("height", 0)}
                cmp = compare_pixels(f_img, u1, u2, el, None)
                out.update(cmp)
                out["region"] = reg
                # A style change of at least 3:1 that the pixels also show is visible however small the crop change.
                if keep_shots:
                    out["shots"] = {"focused": f_img, "unfocused": u1}
                return out
        except asyncio.CancelledError:
            raise
        except Exception as e:
            return {"class": INCONCLUSIVE, "reason": f"the browser failed during the check ({type(e).__name__})"}


# ------------------------------------------------------------------------------------------------- results and findings

def _selector_ok(fp: str) -> bool:
    return bool(fp) and ">>>" not in fp and "@" not in fp


def save_shots(shots_dir: Any, rec: dict[str, Any]) -> dict[str, str]:
    """Write the evidence crops (raw) and the magnified comparison; returns the file names."""
    shots = rec.get("shots") or {}
    if shots_dir is None or not shots:
        return {}
    key = hashlib.sha1((rec.get("state", "") + rec["fp"]).encode()).hexdigest()[:10]
    names: dict[str, str] = {}
    try:
        shots_dir.mkdir(parents=True, exist_ok=True)
        for k in ("focused", "unfocused"):
            if shots.get(k):
                n = f"focus-{key}-{k}.png"
                (shots_dir / n).write_bytes(shots[k])
                names[k] = n
        if shots.get("focused") and shots.get("unfocused"):
            n = f"focus-{key}-zoom.png"
            (shots_dir / n).write_bytes(zoom_strip(shots["unfocused"], shots["focused"]))
            names["zoom"] = n
    except Exception:
        return names
    return names


def _steps(rec: dict[str, Any], state_steps: list[str]) -> list[str]:
    n = rec.get("repeat", {}).get("presses") or rec.get("tab_index") or 0
    who = rec.get("name") or rec.get("role") or rec.get("tag")
    out = [f"Open {rec.get('url')}"] + state_steps
    k = rec.get("tab_index") or 0
    suf = "th" if 10 <= k % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(k % 10, "th")
    extra = (f" (it is the {k}{suf} control in the Tab order; some controls, such as a date field, take one press for each"
             f" of their parts)") if k and n > k else ""
    out.append(f"Press Tab {n} time{'s' if n != 1 else ''} (no mouse): keyboard focus moves to “{who}”{extra}")
    if rec.get("result") == OBSCURED:
        out.append("Look for the control: it is entirely covered, so you cannot see where focus is")
    else:
        out.append("Look at the control: nothing on screen shows that it has focus")
    return out


def finding_for(rec: dict[str, Any], names: dict[str, str], state_steps: list[str]) -> dict[str, Any]:
    res = rec["result"]
    who = rec.get("name") or rec.get("role") or rec.get("tag")
    role = rec.get("role") or rec.get("tag")
    confirmed = bool(rec.get("confirmed")) and res in FAILURES
    if res == MISSING:
        title = f"“{who}” receives keyboard focus without a visible indicator"
        expl = (f"A keyboard user can reach this {role}, but nothing on screen shows that it is selected. This makes it "
                "hard to know where the next keyboard action will happen.")
        wcag = [WCAG["2.4.7"]]
        kind = "focus_not_visible"
    elif res == OBSCURED:
        title = f"“{who}” is hidden by other content when it receives keyboard focus"
        expl = ("The control receives keyboard focus but is entirely covered by other content on the page, so a keyboard "
                "user cannot see where they are.")
        wcag = [WCAG["2.4.11"]]
        kind = "focus_obscured"
    else:  # insufficient
        title = f"The focus indicator on “{who}” may be hard to see"
        expl = ("Something changes when this control receives keyboard focus, but the change is faint or very small. "
                "This is a review item: it may not meet the AAA Focus Appearance criterion; it is not an AA failure.")
        wcag = [WCAG["2.4.13"]]
        kind = "focus_indicator_faint"
    css = [f"{c['node']}: {', '.join(c['props'][:5])} ({c['strength']}" + (f", contrast {c['ratio']:.1f}:1" if c.get("ratio") and c['ratio'] < 90 else "") + ")"
           for c in (rec.get("repeat", {}).get("changes") or rec.get("changes") or [])]
    if not css and rec.get("has_base"):
        css = ["No computed style of the control, its pseudo-elements, its three ancestors, its labels or its neighbours "
               "changes when it receives focus."]
    return {
        "id": "FV-" + hashlib.sha1((rec.get("state", "") + rec["fp"]).encode()).hexdigest()[:8],
        "kind": kind, "result": res, "confirmed": confirmed,
        "status": "confirmed" if confirmed else "review",
        "title": title, "explanation": expl, "wcag": wcag,
        "element": {"name": rec.get("name"), "role": rec.get("role"), "tag": rec.get("tag"), "fp": rec["fp"],
                    "rect": rec.get("rect"), "selector": rec["fp"] if _selector_ok(rec["fp"]) else None},
        "state": rec.get("state"), "url": rec.get("url"),
        "reproduction": _steps(rec, state_steps),
        "css_evidence": css,
        "pixels": rec.get("repeat") if rec.get("repeat", {}).get("changed_px") is not None else rec.get("pixels"),
        "reproductions": 1 + int(rec.get("repeats") or 0) if res in FAILURES or res == INSUFFICIENT else 1,
        "reason": rec.get("reason", ""), "confirm_note": rec.get("confirm_note", ""),
        "shots": names, "members": rec.get("members", []),
        "repair": None,
    }


def summarise(controls: list[dict[str, Any]], discovered: int, elapsed_s: float, confirm_s: float) -> dict[str, Any]:
    counts = {k: 0 for k in (VISIBLE, MISSING, INSUFFICIENT, OBSCURED, INCONCLUSIVE, NOT_TESTED)}
    for r in controls:
        counts[r.get("result") or NOT_TESTED] = counts.get(r.get("result") or NOT_TESTED, 0) + 1
    return {
        "counts": counts,
        "reached": len(controls),
        "discovered": discovered,
        "evaluated": len(controls) - counts[NOT_TESTED],
        "confirmed_failures": sum(1 for r in controls if r.get("result") in FAILURES and r.get("confirmed")),
        "seconds": round(elapsed_s, 2), "confirm_seconds": round(confirm_s, 2),
    }


def timing(audit: FocusAudit) -> dict[str, float]:
    """Seconds spent on the focus check, by part. `sweep` is an upper bound (it includes the focused-element read the
    sweep does anyway); the parts run while nothing else in the audit waits on them except `confirm` and `repair`."""
    t = {"sweep": round(audit.sweep_s, 2), "confirm": round(audit.confirm_s, 2), "repair": round(audit.repair_s, 2)}
    t["total"] = round(sum(t.values()), 2)
    return t


def public_control(r: dict[str, Any]) -> dict[str, Any]:
    """What is stored for each control (no screenshots bytes)."""
    keep = ("fp", "tag", "role", "name", "rect", "state", "url", "tab_index", "result", "reason", "evidence",
            "strength", "clipped", "confirmed", "repeats", "confirm_note", "via_template", "tabindex", "visible", "hidden",
            "fixed", "frame")
    out = {k: r.get(k) for k in keep if r.get(k) is not None}
    if r.get("changes"):
        out["changes"] = [{k: c.get(k) for k in ("node", "props", "strength", "why", "ratio")} for c in r["changes"][:6]]
    if r.get("pixels"):
        out["pixels"] = {k: v for k, v in r["pixels"].items() if k != "reason"}
    if r.get("coverage"):
        out["coverage"] = r["coverage"]
    return out


# --------------------------------------------------------------------------------------------------- focus order

ORDER_BACK_FRACTION = 0.5   # focus moving up the page by more than this many viewport heights: a review item
ORDER_JUMP_FRACTION = 1.5   # one Tab press moving down the page by more than this many viewport heights: a review item
ORDER_MAX_STOPS = 300


def order_flags(stops: list[dict[str, Any]], vh: int) -> list[dict[str, Any]]:
    """Possible focus-order problems in one Tab sweep (stops in Tab order, page coordinates). Every flag is a review
    item for a person (WCAG 2.4.3 Focus Order asks whether the order keeps the meaning, which only a person can judge):
    focus moving back up the page, one press jumping far down it, focus landing on something that cannot be seen.
    Fixed and sticky elements (a header, a cookie bar) are left out of the position checks: they move with the page."""
    out: list[dict[str, Any]] = []
    vh = max(int(vh or 800), 200)
    prev: dict[str, Any] | None = None
    for st in stops:
        name = st.get("name") or st.get("role") or st.get("tag") or "a control"
        if st.get("offscreen"):
            out.append({"kind": "offscreen", "n": st["n"], "prev": prev["n"] if prev else None,
                        "text": f"Tab press {st['n']} lands on “{name}”, which is not visible on screen: a keyboard user "
                                f"cannot see where focus went"})
        elif prev is not None and not st.get("fixed") and not prev.get("fixed"):
            dy = st["y"] - prev["y"]
            pname = prev.get("name") or prev.get("role") or prev.get("tag") or "a control"
            if dy < -ORDER_BACK_FRACTION * vh:
                out.append({"kind": "backwards", "n": st["n"], "prev": prev["n"],
                            "text": f"Focus moves back up the page from “{pname}” to “{name}” ({-dy} px): check that "
                                    f"this order makes sense"})
            elif dy > ORDER_JUMP_FRACTION * vh:
                out.append({"kind": "jump", "n": st["n"], "prev": prev["n"],
                            "text": f"One Tab press moves from “{pname}” to “{name}”, {dy} px further down the page: "
                                    f"check that nothing in between was skipped"})
        if not st.get("offscreen") and not st.get("fixed"):
            prev = st
    return out


def focus_order(audit: FocusAudit, shots_dir: Any = None) -> dict[str, Any]:
    """The real Tab order of each swept state: numbered stops in page coordinates, a screenshot of the page to draw
    them on (the first states only), and the review flags. Nothing here is a confirmed failure."""
    pages: list[dict[str, Any]] = []
    flags: list[dict[str, Any]] = []
    seen_states: set[str] = set()
    for s in audit.sweeps:
        if s.state_id in seen_states or not s.records:
            continue
        seen_states.add(s.state_id)
        stops = []
        for r in s.records[:ORDER_MAX_STOPS]:
            rect, sc = r.get("rect") or {}, r.get("scroll") or [0, 0]
            x, y = int(rect.get("x", 0) + sc[0]), int(rect.get("y", 0) + sc[1])
            w, h = int(rect.get("width", 0)), int(rect.get("height", 0))
            # Not visible at all: no box, a box outside the page, or hidden by CSS. A visually hidden native control
            # drawn by its label (a custom radio) is not counted: people see its label.
            offscreen = not r.get("hidden") and (w < 1 or h < 1 or x + w <= 0 or y + h <= 0 or r.get("visible") is False)
            stops.append({"n": r.get("tab_index"), "fp": r["fp"], "name": r.get("name") or "", "role": r.get("role") or "",
                          "tag": r.get("tag") or "", "x": x, "y": y, "w": w, "h": h, "fixed": bool(r.get("fixed")),
                          "offscreen": bool(offscreen)})
        vh = s.page_meta.get("vh") or 800
        page_flags = order_flags(stops, vh)
        for f in page_flags:
            f["id"] = "FO-" + hashlib.sha1(f"{s.state_id}:{f['kind']}:{f['n']}".encode()).hexdigest()[:8]
            f["state"], f["url"] = s.state_id, s.url
        flags += page_flags
        shot = None
        if s.page_shot and shots_dir is not None:
            try:
                shots_dir.mkdir(parents=True, exist_ok=True)
                shot = f"order-{hashlib.sha1(s.state_id.encode()).hexdigest()[:10]}.jpg"
                (shots_dir / shot).write_bytes(s.page_shot)
            except Exception:
                shot = None
        pages.append({"state": s.state_id, "url": s.url, "shot": shot, **s.page_meta, "stops": stops,
                      "flags": [f["id"] for f in page_flags]})
    return {"version": 1, "pages": pages, "flags": flags,
            "method": ("the stops of the crawl's real Tab sweep, in order, at their positions on the page; possible "
                       "problems (focus moving back up the page, one press jumping far down it, focus on something not "
                       "visible) are listed for a person to check, never counted as failures")}


# --------------------------------------------------------------------------------------------- audit-level assembly

def state_steps(crawler: Any, state_id: str) -> list[str]:
    """How a person gets from the page to the state, in words (the state's recipe, replayed with the pointer)."""
    recipe = crawler.recipes.get(state_id) if crawler is not None else None
    out = []
    for how, _fp, _role in (getattr(recipe, "steps", None) or []):
        out.append("Hover the control that opens this view" if how == "hover" else "Click the control that opens this view")
    if out and crawler is not None:
        st = crawler.graph.state(state_id)
        if st is not None and st.reveal_label:
            out[-1] = f"{'Hover' if out[-1].startswith('Hover') else 'Click'} “{st.reveal_label}”"
    return out


async def finish(crawler: Any, audit: FocusAudit, discovered: int | None = None, repair: bool = True) -> dict[str, Any]:
    """After the crawl: independent repeats, evidence files, repairs (verified in a test browser), findings and the
    summary (stored as result['focus'])."""
    await audit.confirm(crawler)
    controls = audit.controls()
    # Template members of a failing control are listed with it (one finding per component, not per copy).
    by_src: dict[str, list[str]] = {}
    for r in controls:
        if r.get("evidence") == ["same component"] and r.get("via_template"):
            by_src.setdefault(r["via_template"], []).append(r.get("name") or r["fp"])
    findings = []
    for r in controls:
        if r.get("result") in (MISSING, OBSCURED, INSUFFICIENT) and r.get("evidence") != ["same component"]:
            r["members"] = by_src.get(r["fp"], [])
            names = save_shots(getattr(crawler, "shots_dir", None), r)
            findings.append(finding_for(r, names, state_steps(crawler, r.get("state") or "")))
            findings[-1]["_rec"] = r
    if repair:
        t_rep = time.monotonic()
        await _repairs(crawler, audit, findings)
        audit.repair_s = time.monotonic() - t_rep
    for f in findings:
        f.pop("_rec", None)
    if discovered is None:
        discovered = sum(len(s.controls) for s in crawler.graph.states) if crawler is not None else len(controls)
    summary = summarise(controls, discovered, time.monotonic() - audit.t0, audit.confirm_s)
    summary["focus_seconds"] = timing(audit)
    order = {"confirmed": 0, "review": 1}
    findings.sort(key=lambda f: (order.get(f["status"], 2), f["result"] != MISSING))
    try:
        order = focus_order(audit, getattr(crawler, "shots_dir", None))
    except Exception as exc:  # the order view is extra: never lose the focus results over it
        order = {"version": 1, "pages": [], "flags": [], "error": f"focus order not recorded ({type(exc).__name__})"}
    return {"version": 1, "summary": summary, "controls": [public_control(r) for r in controls], "findings": findings,
            "order": order,
            "method": ("style comparison at every Tab stop of the crawl's Tab sweep; cropped screenshots for controls "
                       "whose style shows no clear change; every failure repeated in a fresh browser context")}


async def check_page(url: str, shots_dir: Any = None, limits: FocusLimits | None = None) -> dict[str, Any]:
    """Focus visibility of one page on its own (benchmarks, the CLI): the crawler's start state only, no probes."""
    from urllib.parse import urlsplit

    from accesspath.explore.crawler import Crawler, CrawlLimits

    p = urlsplit(url)
    origin = f"{p.scheme}://{p.netloc}"
    lim = CrawlLimits(max_states=1, max_depth=0, max_actions_per_state=0, hover=False, in_form_reveals=False,
                      radio_reveals=False, time_budget_s=90.0, repertoire=False, scroll_through=False)
    crawler = Crawler(url, {origin}, None, lim)
    crawler.focus = FocusAudit(limits)
    if shots_dir is not None:
        crawler.shots_dir = shots_dir
    await crawler.run()
    return await finish(crawler, crawler.focus)


async def _repairs(crawler: Any, audit: FocusAudit, findings: list[dict[str, Any]]) -> None:
    """A repair for each confirmed finding (catalog transform), verified in fresh test-browser contexts (capped)."""
    from accesspath.repair import focus as frep

    todo = [f for f in findings if f.get("confirmed")][: frep.MAX_REPAIRS]

    async def one(f: dict[str, Any]) -> None:
        rec = f["_rec"]
        ch = frep.choose(rec)
        if ch is None:
            f["repair"] = {"status": "none", "reason": "no catalog repair fits this control (for example, it is inside a shadow root)"}
            return
        try:
            res = await frep.verify(audit, crawler, rec, ch["spec"])
        except Exception as e:
            f["repair"] = {"status": "untested", "reason": f"the test browser failed ({type(e).__name__})", "spec": ch["spec"]}
            return
        names = frep.save(getattr(crawler, "shots_dir", None), f["id"].lower(), rec, res)
        before, after = frep.css_text(ch["spec"], _readable_selector(rec))
        f["repair"] = {
            "status": "verified" if res["verified"] else "failed",
            "label": "Verified in test browser" if res["verified"] else "Not verified",
            "spec": ch["spec"], "why": ch["why"], "checks": res["checks"], "runs": res.get("runs"),
            "code": {"language": "css", "before": before, "after": after},
            "shots": {**names, **{k: v for k, v in (f.get("shots") or {}).items() if k in ("focused", "unfocused")}},
            "method": frep.METHOD,
            "note": "Tested in AccessPath's isolated test browser only. The website itself was not changed.",
        }

    await asyncio.gather(*(one(f) for f in todo), return_exceptions=True)
    for f in findings:
        if f.get("repair") is None and f.get("status") == "review":
            f["repair"] = {"status": "none", "reason": "repairs are written for confirmed findings only"}


def _readable_selector(rec: dict[str, Any]) -> str:
    """A short selector for the CSS shown to people: tag plus classes (the stored selector is the full path)."""
    tag = rec.get("tag") or ""
    fp = rec.get("fp") or ""
    last = fp.rsplit(" > ", 1)[-1]
    import re as _re

    cls = _re.findall(r"\.([A-Za-z0-9_-]+)", last)
    return (tag + "".join("." + c for c in cls[:2])) if cls else (last or tag)

