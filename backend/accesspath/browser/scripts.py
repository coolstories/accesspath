"""Fixed, read-only JavaScript used for observation.

Every snippet is a constant defined here; there is no code path that evaluates
model-generated or website-provided script. The library is wrapped in a function
scope so it defines no globals, and it never writes to the DOM, focus, or selection.
"""

from __future__ import annotations

LIB = r"""
const __AP = (() => {
  const MONTHS = ['january','february','march','april','may','june','july','august','september','october','november','december'];
  const clean = (s) => (s == null ? '' : String(s)).replace(/\s+/g, ' ').trim();
  const cut = (s, n) => { s = clean(s); return s.length > n ? s.slice(0, n) : s; };

  // Same-origin frames are part of the page; cross-origin frames are opaque (contentDocument is null).
  function frameDoc(el) {
    if (!el || el.tagName !== 'IFRAME') return null;
    try { return el.contentDocument || null; } catch (e) { return null; }
  }

  function deepActive() {
    let a = document.activeElement;
    for (let i = 0; a && i < 20; i++) {
      if (a.shadowRoot && a.shadowRoot.activeElement) { a = a.shadowRoot.activeElement; continue; }
      const d = frameDoc(a);
      if (d && d.activeElement && d.activeElement !== d.body) { a = d.activeElement; continue; }
      break;
    }
    if (!a || a === document.body || a === document.documentElement) return null;
    return a;
  }

  // Viewport rectangle of an element in the TOP document's coordinates (adds the offsets of same-origin frames).
  function rectOf(el) {
    const r = el.getBoundingClientRect();
    let x = r.left, y = r.top;
    let w = el.ownerDocument && el.ownerDocument.defaultView;
    for (let i = 0; w && w !== window && i < 10; i++) {
      const fe = w.frameElement;
      if (!fe) break;
      const fr = fe.getBoundingClientRect();
      x += fr.left + fe.clientLeft; y += fr.top + fe.clientTop;
      w = fe.ownerDocument.defaultView;
    }
    return { left: x, top: y, width: r.width, height: r.height, right: x + r.width, bottom: y + r.height };
  }

  // Open shadow roots are part of the page a person sees and operates. Fingerprints of elements inside them
  // are "<host fp> >>> <path inside the shadow root>"; a path segment "@k" is the k-th child of a shadow root.
  function deepAll(root) {
    const out = [];
    const walk = (r) => {
      for (const el of r.querySelectorAll('*')) {
        out.push(el);
        if (el.shadowRoot) walk(el.shadowRoot);
        const d = frameDoc(el);
        if (d && d.body) walk(d.body);
      }
    };
    walk(root || document);
    return out;
  }

  function deepQueryAll(sel) {
    return deepAll(document).filter((el) => { try { return el.matches(sel); } catch (e) { return false; } });
  }

  function localPath(el, root) {
    const parts = [];
    let node = el;
    const top = root.documentElement || document.documentElement;
    while (node && node.nodeType === 1 && node !== top) {
      if (node.id && root.querySelectorAll('#' + CSS.escape(node.id)).length === 1) {
        parts.unshift('#' + CSS.escape(node.id));
        break;
      }
      const tag = node.tagName.toLowerCase();
      const parent = node.parentElement;
      if (!parent) {
        if (root.host) parts.unshift('@' + Array.from(root.children).indexOf(node));
        else parts.unshift(tag);
        break;
      }
      const same = Array.from(parent.children).filter((c) => c.tagName === node.tagName);
      parts.unshift(same.length > 1 ? `${tag}:nth-of-type(${same.indexOf(node) + 1})` : tag);
      node = parent;
    }
    return parts.join(' > ');
  }

  function fpRaw(el) {
    if (!el || el.nodeType !== 1) return '';
    if (el === document.body) return 'BODY';
    const root = el.getRootNode ? el.getRootNode() : document;
    if (root && root !== document && root.host) return fpRaw(root.host) + ' >>> ' + localPath(el, root);
    if (root && root !== document && root.defaultView && root.defaultView.frameElement) {
      return fpRaw(root.defaultView.frameElement) + ' >>> ' + (el === root.body ? 'body' : localPath(el, root));
    }
    return localPath(el, document);
  }

  // Phase 9b (dev overlaysdontwork: the page shuffles its sections on every load): a control probed in a fresh page is
  // found again by its tag and name when its path now leads elsewhere; that page then gives it its old address both
  // ways (window.__apAlias / __apAliasRev, set by relocate()), and the element now at the old path a "~moved" one.
  const own_ = (o, k) => !!o && Object.prototype.hasOwnProperty.call(o, k);
  function fp(el) {
    const p = fpRaw(el);
    return own_(window.__apAliasRev, p) ? window.__apAliasRev[p] : p;
  }

  function byFp(f) {
    if (own_(window.__apAlias, f)) f = window.__apAlias[f];
    return byFpRaw(f);
  }

  function relocate(items) {
    const norm = (s) => (s || '').replace(/\s+/g, ' ').trim().toLowerCase().slice(0, 80);
    const lab = (el) => { try { return norm(accName(el) || textOf(el)); } catch (e) { return ''; } };
    const al = {}, rev = {}, lost = [];
    let n = 0;
    for (const [f, tag, label] of items || []) {
      const want = norm(label);
      if (!want || !tag || String(f).indexOf(' >>> ') >= 0 || own_(window.__apAlias, f)) continue;
      const cur = byFpRaw(f);
      if (cur && cur.tagName.toLowerCase() === tag && lab(cur) === want) continue;
      const hits = [];
      const all = document.getElementsByTagName(tag);
      for (let i = 0; i < all.length && i < 4000; i++) { if (lab(all[i]) === want) { hits.push(all[i]); if (hits.length > 1) break; } }
      if (hits.length !== 1) {
        // Not found again: its path leads nowhere or to another kind of element (dev overlaysdontwork: ten links named
        // "Read More..." in sections that move). Testing whatever is there now would test something else.
        if (!cur || cur.tagName.toLowerCase() !== tag) lost.push(f);
        continue;
      }
      const now = fpRaw(hits[0]);
      if (now === f) continue;
      al[f] = now; rev[now] = f;
      if (cur) { al[f + ' ~moved'] = f; rev[f] = f + ' ~moved'; }
      n++;
    }
    if (n) {
      window.__apAlias = Object.assign(window.__apAlias || {}, al);
      window.__apAliasRev = Object.assign(window.__apAliasRev || {}, rev);
    }
    return {n, lost};
  }

  function byFpRaw(f) {
    if (!f) return null;
    if (f === 'BODY') return document.body;
    const parts = String(f).split(' >>> ');
    let root = document;
    let el = null;
    for (let i = 0; i < parts.length; i++) {
      if (!root) return null;
      const part = parts[i];
      try {
        const m = part.match(/^@(\d+)(?: > (.*))?$/);
        if (m) {
          el = root.children[parseInt(m[1], 10)] || null;
          if (el && m[2]) el = el.querySelector(':scope > ' + m[2]);
        } else {
          el = root.querySelector(part);
        }
      } catch (e) { return null; }
      if (!el) return null;
      root = el.shadowRoot || frameDoc(el);
    }
    return el;
  }

  // getElementById in the element's own tree (document or shadow root).
  function byIdNear(el, id) {
    const r = el && el.getRootNode ? el.getRootNode() : document;
    return (r.getElementById ? r.getElementById(id) : null) || document.getElementById(id);
  }

  // Parent across a shadow boundary (the host), for ancestor walks.
  function parentOf(el) {
    if (el.parentElement) return el.parentElement;
    const r = el.getRootNode ? el.getRootNode() : null;
    return r && r.host ? r.host : null;
  }

  function isVisible(el) {
    if (!el || el.nodeType !== 1) return false;
    if (el.checkVisibility && !el.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true })) return false;
    const r = el.getBoundingClientRect();
    if (r.width <= 1 || r.height <= 1) return false;
    const st = getComputedStyle(el);
    if (st.clipPath && st.clipPath !== 'none' && /inset\(50%|circle\(0/.test(st.clipPath)) return false;
    if (st.clip && st.clip !== 'auto' && /rect\(0(px)?,? 0(px)?,? 0(px)?,? 0(px)?\)/.test(st.clip)) return false;
    const docW = Math.max(document.documentElement.scrollWidth, innerWidth);
    const docH = Math.max(document.documentElement.scrollHeight, innerHeight);
    const ax = r.left + scrollX, ay = r.top + scrollY;
    if (ax + r.width <= 0 || ay + r.height <= 0 || ax >= docW || ay >= docH) return false;
    return true;
  }

  // A visually hidden native control (a radio or checkbox styled through its <label>) whose focus is shown on a
  // visible label: a sighted keyboard user sees where focus is, so the stop is not invisible. The label must show an
  // outline or a box shadow that a peer label (another control of the same set, not focused) does not show, so a
  // label that always has a border or outline does not count. Returns the label's text, or '' when none shows focus.
  function focusShownBy(el) {
    if (!el || el.nodeType !== 1 || isVisible(el)) return '';
    const active = deepActive();
    if (active !== el) return '';
    const labelsOf = (c) => {
      const out = [];
      try { for (const l of (c.labels || [])) out.push(l); } catch (e) { /* not labelable */ }
      const up = c.closest && c.closest('label');
      if (up && !out.includes(up)) out.push(up);
      for (const i of (c.getAttribute('aria-labelledby') || '').split(/\s+/).filter(Boolean)) {
        const h = byIdNear(c, i); if (h && !out.includes(h)) out.push(h);
      }
      return out;
    };
    const look = (l) => { const s = getComputedStyle(l);
      return { ring: (s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) >= 1) || (!!s.boxShadow && s.boxShadow !== 'none'),
               sig: s.outlineStyle + ' ' + s.outlineWidth + ' ' + s.outlineColor + '|' + s.boxShadow }; };
    let peers = [];
    const type = (el.getAttribute('type') || '').toLowerCase();
    const root = el.form || el.closest('fieldset, [role=radiogroup], [role=group]') || el.ownerDocument;
    if (type === 'radio' && el.name) peers = [...root.querySelectorAll('input[type=radio]')].filter((o) => o !== el && o.name === el.name);
    else peers = [...(el.closest('fieldset, [role=radiogroup], [role=group]') || el.parentElement || el.ownerDocument).querySelectorAll('input, [role=radio], [role=checkbox]')].filter((o) => o !== el);
    const peerSigs = new Set();
    for (const o of peers.slice(0, 20)) for (const l of labelsOf(o)) if (isVisible(l)) peerSigs.add(look(l).sig);
    for (const l of labelsOf(el)) {
      if (!isVisible(l)) continue;
      const v = look(l);
      if (v.ring && !peerSigs.has(v.sig)) return cut(textOf(l) || 'label', 80);
    }
    return '';
  }

  function inViewport(el) {
    const r = rectOf(el);
    return r.bottom > 0 && r.right > 0 && r.top < innerHeight && r.left < innerWidth;
  }

  function textOf(el) {
    if (!el) return '';
    return clean(el.innerText !== undefined ? el.innerText : el.textContent);
  }

  function implicitRole(el) {
    const explicit = (el.getAttribute('role') || '').trim().split(/\s+/)[0];
    if (explicit) return explicit;
    const tag = el.tagName.toLowerCase();
    const type = (el.getAttribute('type') || 'text').toLowerCase();
    if (tag === 'a') return el.hasAttribute('href') ? 'link' : '';
    if (tag === 'button' || tag === 'summary') return 'button';
    if (tag === 'select') return el.multiple ? 'listbox' : 'combobox';
    if (tag === 'textarea') return 'textbox';
    if (tag === 'dialog') return 'dialog';
    if (tag === 'option') return 'option';
    if (tag === 'input') {
      if (['button', 'submit', 'reset', 'image'].includes(type)) return 'button';
      if (type === 'checkbox') return 'checkbox';
      if (type === 'radio') return 'radio';
      if (type === 'range') return 'slider';
      if (type === 'number') return 'spinbutton';
      if (type === 'hidden') return '';
      if (el.hasAttribute('list')) return 'combobox';
      return 'textbox';
    }
    if (el.isContentEditable) return 'textbox';
    if (/^h[1-6]$/.test(tag)) return 'heading';
    // A data cell of an ARIA grid (a date picker table) is a gridcell (WAI-ARIA implicit role).
    if (tag === 'td') { const t = el.closest('table'); if (t && /^(grid|treegrid)$/.test((t.getAttribute('role') || '').trim())) return 'gridcell'; }
    return '';
  }

  function labelledBy(el) {
    const ids = (el.getAttribute('aria-labelledby') || '').split(/\s+/).filter(Boolean);
    return clean(ids.map((id) => { const n = byIdNear(el, id); return n ? textOf(n) || n.textContent : ''; }).join(' '));
  }

  function accName(el) {
    const lb = labelledBy(el);
    if (lb) return lb;
    const al = el.getAttribute('aria-label');
    if (al && clean(al)) return clean(al);
    const tag = el.tagName.toLowerCase();
    if (['input', 'select', 'textarea', 'meter', 'progress'].includes(tag)) {
      const type = (el.getAttribute('type') || '').toLowerCase();
      if (tag === 'input' && ['button', 'submit', 'reset'].includes(type)) return clean(el.value || (type === 'submit' ? 'Submit' : ''));
      if (el.labels && el.labels.length) return clean(Array.from(el.labels).map((l) => textOf(l)).join(' '));
      if (el.getAttribute('title')) return clean(el.getAttribute('title'));
      if (el.getAttribute('placeholder')) return clean(el.getAttribute('placeholder'));
      return '';
    }
    if (tag === 'img') return clean(el.getAttribute('alt') || el.getAttribute('title') || '');
    const role = implicitRole(el);
    const nameFromContent = ['button', 'link', 'checkbox', 'radio', 'option', 'menuitem', 'menuitemradio',
      'menuitemcheckbox', 'tab', 'treeitem', 'gridcell', 'cell', 'switch', 'heading', 'columnheader', 'rowheader', ''];
    if (nameFromContent.includes(role)) {
      const t = textOf(el);
      if (t && t.length <= 150) return t;
    }
    if (el.getAttribute('title')) return clean(el.getAttribute('title'));
    return '';
  }

  function groupLabel(el) {
    const fs = el.closest('fieldset');
    if (fs) { const lg = fs.querySelector('legend'); if (lg) return textOf(lg); }
    const g = el.closest('[role=radiogroup],[role=group],[role=listbox],[role=menu],[role=grid],[role=tablist]');
    if (g && g !== el) return accName(g) || '';
    // Native radios sharing a name are one group to the browser (one Tab stop, arrow keys between them) even with no
    // fieldset or role=group around them (Phase 8f: live6 TNA's cookie settings). Named by their common container's
    // own name, else by the heading just before them, else by the shared name itself.
    // A radio's own <label> belongs to the same group.
    const rd = el.tagName === 'LABEL' && el.control ? el.control : el;
    if (rd.tagName === 'INPUT' && (rd.type || '').toLowerCase() === 'radio' && rd.name) {
      const scope = rd.form || rd.ownerDocument;
      const peers = Array.from(scope.querySelectorAll('input[type=radio]')).filter((r) => r.name === rd.name);
      if (peers.length > 1) {
        let c = peers[0].parentElement;
        while (c && !peers.every((p) => c.contains(p))) c = c.parentElement;
        const own = c && c !== document.body ? (accName(c) || '') : '';
        if (own) return own;
        let h = null;
        const all = Array.from(el.ownerDocument.querySelectorAll('h1,h2,h3,h4,h5,h6'));
        for (const x of all) if (x.compareDocumentPosition(peers[0]) & Node.DOCUMENT_POSITION_FOLLOWING) h = x;
        return (h && textOf(h)) || rd.name;
      }
    }
    return '';
  }

  function nearbyText(el) {
    const own = textOf(el);
    let node = el.parentElement;
    for (let depth = 0; node && depth < 3; depth++, node = node.parentElement) {
      if (node === document.body) break;
      let t = textOf(node);
      if (own) t = clean(t.replace(own, ' '));
      if (t && t.length <= 80) return t;
      if (t && t.length > 80) return '';
    }
    return '';
  }

  const NATIVE_INTERACTIVE = new Set(['a', 'button', 'input', 'select', 'textarea', 'summary', 'option']);
  const INTERACTIVE_ROLES = new Set(['button', 'link', 'checkbox', 'radio', 'switch', 'tab', 'menuitem', 'menuitemradio',
    'menuitemcheckbox', 'option', 'combobox', 'textbox', 'searchbox', 'slider', 'spinbutton', 'gridcell', 'treeitem', 'listbox']);

  // ---- pointer evidence (structure-independent interactivity signals) -------------------------
  const ACTIVATE_EVENTS = ['click', 'mousedown', 'mouseup', 'pointerdown', 'pointerup', 'touchstart', 'touchend', 'dblclick'];
  const HOVER_EVENTS = ['mouseenter', 'mouseover', 'pointerenter', 'pointerover'];
  const SVG_SHAPES = new Set(['circle', 'rect', 'ellipse', 'polygon', 'path', 'g', 'use', 'image', 'polyline', 'line']);
  function listenerTypes(el) {
    const out = new Set();
    try { if (window.__apListenerRegistry) for (const t of window.__apListenerRegistry(el)) out.add(t); } catch (e) {}
    for (const t of ACTIVATE_EVENTS.concat(HOVER_EVENTS, ['keydown', 'keyup', 'keypress', 'focus'])) {
      try { if (typeof el['on' + t] === 'function') out.add(t); } catch (e) {}
    }
    return Array.from(out);
  }
  // Elements whose :hover state shows or hides OTHER content through a style sheet ("A:hover B { visibility:
  // visible }"): CSS-only hover menus and hover-revealed buttons, which have no event listener to detect. Same-origin
  // style sheets only (cross-origin rules cannot be read). Decorative :hover rules (colour, border) do not count.
  let cssHoverCache = null;
  const REVEAL_PROPS = ['display', 'visibility', 'opacity', 'max-height', 'height', 'clip', 'clip-path', 'transform', 'left', 'top', 'pointer-events'];
  function cssHoverTriggers() {
    const sheets = Array.from(document.styleSheets || []);
    if (cssHoverCache && cssHoverCache.n === sheets.length) return cssHoverCache.set;
    const set = new Set();
    const visit = (rules) => {
      for (const rule of Array.from(rules || [])) {
        if (rule.cssRules && !rule.selectorText) { visit(rule.cssRules); continue; }
        const sel = rule.selectorText;
        if (!sel || sel.indexOf(':hover') < 0 || !rule.style) continue;
        if (!REVEAL_PROPS.some((p) => rule.style.getPropertyValue(p))) continue;
        for (const part of sel.split(',')) {
          const i = part.indexOf(':hover');
          if (i < 0) continue;
          const rest = part.slice(i + 6);
          if (!/^[^\s>+~]*[\s>+~]+\S/.test(rest)) continue;  // the rule must target something other than the trigger
          const trigger = part.slice(0, i).trim();
          if (!trigger) continue;
          try { for (const t of document.querySelectorAll(trigger)) set.add(t); } catch (e) { /* unsupported selector */ }
        }
      }
    };
    for (const sh of sheets) { try { visit(sh.cssRules); } catch (e) { /* cross-origin sheet */ } }
    cssHoverCache = { n: sheets.length, set };
    return set;
  }

  function pointerEvidence(el) {
    const own = listenerTypes(el);
    const ev = {
      activate: own.filter((t) => ACTIVATE_EVENTS.includes(t)),
      hover: own.filter((t) => HOVER_EVENTS.includes(t)).concat(cssHoverTriggers().has(el) ? ['css:hover'] : []),
      keys: own.filter((t) => t.startsWith('key')),
      delegated: false, delegated_container: false, hover_ancestor: false,
      cursor: false, svg: !!(el.ownerSVGElement && SVG_SHAPES.has(el.tagName.toLowerCase())),
    };
    let cur = '';
    try { cur = getComputedStyle(el).cursor; ev.cursor = cur === 'pointer'; } catch (e) {}
    // Drag affordance: an explicit draggable="true", a dragstart handler, or a grab/move cursor on something that
    // reacts to a press (pointer-driven drag libraries).
    ev.drag = el.getAttribute('draggable') === 'true' || own.includes('dragstart') ||
      (['grab', 'move', '-webkit-grab'].includes(cur) && own.some((t) => ['pointerdown', 'mousedown', 'touchstart'].includes(t)));
    let a = parentOf(el);
    for (let depth = 0; a && depth < 4 && a !== document.body && a !== document.documentElement; depth++, a = parentOf(a)) {
      if (NATIVE_INTERACTIVE.has(a.tagName.toLowerCase())) break;
      const types = listenerTypes(a);
      if (types.some((t) => ACTIVATE_EVENTS.includes(t)) && !ev.delegated) {
        ev.delegated = true;
        // Items of a delegating LIST/ROW (several same-kind children) are separate choices; the children of one
        // clickable card are parts of that single control.
        ev.delegated_container = isContainer(a);
      }
      if (depth < 2 && (types.some((t) => HOVER_EVENTS.includes(t)) || cssHoverTriggers().has(a))) ev.hover_ancestor = true;
    }
    return ev;
  }
  function pointerOnly(el, ev) {
    // Something a mouse user can operate that offers no keyboard semantics of its own.
    ev = ev || pointerEvidence(el);
    const tag = el.tagName.toLowerCase();
    // Not Tab-reachable despite looking semantic: <a> without href, or tabindex="-1" on a non-native element.
    const hrefless = tag === 'a' && !el.hasAttribute('href');
    const negTab = el.hasAttribute('tabindex') && parseInt(el.getAttribute('tabindex'), 10) < 0 && !NATIVE_INTERACTIVE.has(tag);
    if (hrefless || negTab) return !!(ev.activate.length > 0 || el.hasAttribute('onclick') || ev.delegated && ev.cursor);
    // (An implicit gridcell, a td with no tabindex, can still be pointer-only: only an explicit role counts here.)
    const semantic = INTERACTIVE_ROLES.has(implicitRole(el)) && !(tag === 'td' && !el.hasAttribute('role'));
    if (NATIVE_INTERACTIVE.has(tag) || semantic || el.hasAttribute('tabindex') || el.isContentEditable) return false;
    if (isContainer(el) && !el.ownerSVGElement) return false;
    // Pointer cursor plus a click handler on a close ancestor: an item of a delegated widget (still verified by probing).
    return !!(ev.activate.length > 0 || ev.hover.length > 0 || ev.svg && ev.cursor || ev.delegated_container && ev.cursor);
  }

  // The words a sighted user reads as an unlabelled form control's name (Phase 8, pauljadam form-bad): a select shows
  // its chosen option ("State *"); a checkbox or radio is followed (or preceded) by its word ("Email", "Phone"). Only
  // for a control with no accessible name; the accessible name stays empty and is reported as it is.
  function adjacentLabel(el) {
    const tag = el.tagName.toLowerCase();
    const type = (el.getAttribute('type') || '').toLowerCase();
    const isPick = tag === 'input' && (type === 'checkbox' || type === 'radio');
    if (tag !== 'select' && !isPick) return '';
    if (accName(el)) return '';
    if (tag === 'select') {
      const o = el.selectedIndex >= 0 && el.options ? el.options[el.selectedIndex] : null;
      const t = o ? clean(o.textContent) : '';
      return t && t.length <= 80 ? t : '';
    }
    const CONTROL = 'input,select,textarea,button';
    const walk = (next) => {
      let out = '';
      let n = next ? el.nextSibling : el.previousSibling;
      for (let i = 0; n && i < 6; i++, n = next ? n.nextSibling : n.previousSibling) {
        if (n.nodeType === 3) { out = next ? out + ' ' + n.textContent : n.textContent + ' ' + out; continue; }
        if (n.nodeType !== 1) continue;
        const t = n.tagName.toLowerCase();
        if (t === 'br' || t === 'hr' || n.matches(CONTROL) || (n.querySelector && n.querySelector(CONTROL))) break;
        const nt = n.innerText || n.textContent || '';
        out = next ? out + ' ' + nt : nt + ' ' + out;
      }
      const c = clean(out);
      return c && c.length <= 60 ? c : '';
    };
    return walk(true) || walk(false);
  }

  // An icon control with no words of its own: one drawing inside, named by its own <title> or aria-label (Phase 8g,
  // live7 Acquia's launcher <div> holding <svg><title>Application Launcher</title>).
  function iconLabel(el) {
    if (!el.querySelectorAll) return '';
    const svgs = el.querySelectorAll('svg');
    if (svgs.length !== 1) return '';
    const t = svgs[0].querySelector(':scope > title');
    return cut(clean(svgs[0].getAttribute('aria-label')) || (t ? clean(t.textContent) : ''), 80);
  }

  // A name a SIGHTED user would give an element that has no accessible name (never used as the
  // accessible name; reported separately so findings stay faithful to what assistive tech gets).
  function visualLabel(el) {
    if (accName(el)) return '';
    const tag = el.tagName.toLowerCase();
    if (tag === 'select') return adjacentLabel(el);  // its own text is every option, not what is shown
    const svgTitle = el.querySelector && el.querySelector(':scope > title');
    if (svgTitle && clean(svgTitle.textContent)) return cut(clean(svgTitle.textContent), 80);
    const own = textOf(el);
    const icon = own ? '' : iconLabel(el);
    if (icon) return icon;
    if (own && own.length <= 80) return own;
    const img = el.querySelector && el.querySelector('img[alt]');
    if (img && clean(img.getAttribute('alt'))) return cut(clean(img.getAttribute('alt')), 80);
    for (const at of el.attributes || []) {
      if (!at.name.startsWith('data-')) continue;
      const v = clean(at.value);
      if (v && v.length <= 40 && /[a-z]/i.test(v) && /\s/.test(v) || /^[a-z][a-z ]{2,30}$/i.test(v)) return v;
    }
    if (el.ownerSVGElement) {
      // Nearest SVG text in the same drawing whose own nearest shape is this element.
      const svg = el.ownerSVGElement;
      const c = (r) => [r.left + r.width / 2, r.top + r.height / 2];
      const shapes = Array.from(svg.querySelectorAll('circle,rect,ellipse,polygon,path,g,use,image')).filter((s) => s !== svg);
      const me = el.getBoundingClientRect();
      let best = null, bestD = Infinity;
      for (const t of svg.querySelectorAll('text')) {
        const tt = clean(t.textContent);
        if (!tt || tt.length > 40) continue;
        const [tx, ty] = c(t.getBoundingClientRect());
        let nearest = null, nd = Infinity;
        for (const s of shapes) {
          if (s.contains(t)) continue;
          const [sx, sy] = c(s.getBoundingClientRect());
          const d = Math.hypot(sx - tx, sy - ty);
          if (d < nd) { nd = d; nearest = s; }
        }
        if (nearest !== el) continue;
        const [mx, my] = c(me);
        const d = Math.hypot(mx - tx, my - ty);
        if (d < bestD && d <= Math.max(me.width, me.height) * 2.5 + 30) { best = tt; bestD = d; }
      }
      if (best) return best;
    }
    return '';
  }

  // Visible captions of the set of controls an element belongs to (e.g. "Fare zone" above custom
  // tiles, "Choose a site on the map" above a drawing). Up to 3, nearest first, joined by " | ".
  function groupContext(el) {
    const out = [];
    const push = (t) => { t = cut(t, 80); if (t && !out.includes(t) && out.length < 3) out.push(t); };
    const fs = el.closest('fieldset');
    if (fs) { const lg = fs.querySelector('legend'); if (lg) push(textOf(lg)); }
    let node = el;
    for (let depth = 0; node && node !== document.body && depth < 5 && out.length < 3; depth++, node = parentOf(node)) {
      if (node !== el) {
        const lb = node.getAttribute('aria-labelledby');
        if (lb) push(lb.split(/\s+/).map((id) => byIdNear(node, id)).filter(Boolean).map(textOf).join(' '));
        if (node.getAttribute('aria-label')) push(node.getAttribute('aria-label'));
      }
      let sib = node.previousElementSibling;
      for (let k = 0; sib && k < 6; k++, sib = sib.previousElementSibling) {
        if (!isVisible(sib)) continue;
        // Peers (other options of the same set) are not captions.
        if (sib.tagName === node.tagName && (sib.className === node.className || isInteractive(sib) || pointerEvidence(sib).activate.length)) continue;
        if (isInteractive(sib)) continue;
        const t = textOf(sib);
        if (!t || t.length > 80) break;
        if (/^(h[1-6]|legend|label|p|strong|b|span|div|dt)$/i.test(sib.tagName) && !sib.querySelector('input,select,textarea,button,a[href]')) push(t);
        break;
      }
    }
    return out.join(' | ');
  }

  // A delegation container: two or more same-tag children that each carry text (a list of items, a row of tiles), or
  // a wrapper around two or more native controls that hold (nearly) all of its text: a <nav> around a <ul> of links
  // whose click listener only reacts to clicks on those links (c4at.org nav.js). Clicking it operates one of its
  // controls, each of which the keyboard reaches on its own; it is not a control itself. A card whose own text (a
  // title outside its buttons) is not inside a control stays a candidate.
  const NATIVE_FOCUSABLE = 'a[href], button, input:not([type=hidden]), select, textarea, summary';
  function wrapsControls(el) {
    let n = 0, inside = 0;
    for (const c of Array.from(el.querySelectorAll(NATIVE_FOCUSABLE))) {
      if (c.parentElement && c.parentElement.closest(NATIVE_FOCUSABLE) && el.contains(c.parentElement.closest(NATIVE_FOCUSABLE))) continue;
      n += 1;
      inside += textOf(c).length;
    }
    const total = textOf(el).length;
    return n >= 2 && total > 0 && inside >= 0.8 * total;
  }
  function isContainer(el) {
    const counts = {};
    for (const k of Array.from(el.children)) {
      if (!textOf(k).trim()) continue;
      counts[k.tagName] = (counts[k.tagName] || 0) + 1;
      if (counts[k.tagName] >= 2) return true;
    }
    return wrapsControls(el);
  }

  function isInteractive(el) {
    const tag = el.tagName.toLowerCase();
    if (NATIVE_INTERACTIVE.has(tag) && !(tag === 'a' && !el.hasAttribute('href') && !el.hasAttribute('onclick'))) return true;
    if (INTERACTIVE_ROLES.has(implicitRole(el))) return true;
    if (el.hasAttribute('onclick') || el.hasAttribute('tabindex') || el.isContentEditable) return true;
    // An element the page itself declares a trigger (Phase 8g, live7 Acquia: <div aria-haspopup="menu"
    // aria-expanded="false"> opening a launcher, with its listener delegated to the document root, so no listener of
    // its own). Only small, leaf-like elements: aria-expanded is sometimes put on the region it opens.
    const popup = el.getAttribute('aria-haspopup');
    if (((popup && popup !== 'false') || el.hasAttribute('aria-expanded')) && textOf(el).length <= 80 && !isContainer(el)) return true;
    const own = listenerTypes(el);
    // A listener alone marks a control only on small, leaf-like elements (not on delegation containers).
    if (own.some((t) => ACTIVATE_EVENTS.includes(t)) && (el.ownerSVGElement || (textOf(el).length <= 80 && !isContainer(el)))) return true;
    const cur = getComputedStyle(el).cursor;
    return cur === 'pointer';
  }

  function inDialog(el) {
    const d = el.closest('[role=dialog],[role=alertdialog],dialog,[aria-modal=true]');
    return d ? fp(d) : null;
  }

  // ---- semantic owner: the form control a styled visual stands for -------------------------
  // A caption inside a radio card, an svg inside a label, the text of an ARIA radio: operating it with the pointer
  // operates the owner. Rules, in order: the element itself (native control or widget role: no owner); a <label>'s
  // control; the nearest ancestor with a widget role or that is a native control; the nearest ancestor <label>'s control.
  const OWNER_ROLES = new Set(['radio', 'checkbox', 'switch', 'option', 'tab', 'menuitem', 'menuitemradio',
    'menuitemcheckbox', 'button', 'link', 'gridcell', 'treeitem']);
  function isOwnControl(el) {
    const t = el.tagName.toLowerCase();
    return ['input', 'select', 'textarea', 'button'].includes(t) || (t === 'a' && el.hasAttribute('href')) ||
      OWNER_ROLES.has((el.getAttribute('role') || '').trim().split(/\s+/)[0]);
  }
  function semanticOwner(el) {
    if (isOwnControl(el)) return null;
    if (el.tagName === 'LABEL') return el.control || null;
    let node = el.parentElement;
    for (let d = 0; node && node !== document.body && d < 6; d++, node = node.parentElement) {
      if (isOwnControl(node)) return node;
      if (node.tagName === 'LABEL') return node.control || null;
    }
    return null;
  }
  // Radios that arrow keys move between: a native group (form + name) or an ARIA radiogroup.
  function radioGroupKey(el) {
    if (!el) return '';
    if (el.tagName === 'INPUT' && (el.getAttribute('type') || '').toLowerCase() === 'radio')
      return 'native:' + (el.form ? fp(el.form) : '') + ':' + (el.name || fp(el));
    if (implicitRole(el) !== 'radio') return '';
    const g = el.closest('[role=radiogroup]');
    return g ? 'aria:' + fp(g) : 'aria:' + fp(el.parentElement || el);
  }

  // ---- form state (Phase 5): what each step changed, as perceivable holders and values ----------
  // Keys: 'field:<name>' (text, select, date...), 'radio:<group>', 'check:<name>', 'range:<name>', 'hidden:<name>'.
  function formState() {
    const out = {};
    const all = document.body ? deepAll(document.body) : [];
    for (const el of all) {
      const tag = el.tagName.toLowerCase();
      const role = implicitRole(el);
      const type = (el.getAttribute('type') || '').toLowerCase();
      if (tag === 'input' && type === 'hidden') { if (el.name) out['hidden:' + el.name] = cut(el.value, 120); continue; }
      if (tag === 'input' && ['button', 'submit', 'reset', 'image', 'file'].includes(type)) continue;
      if (role === 'radio') {
        const on = tag === 'input' ? el.checked : el.getAttribute('aria-checked') === 'true';
        if (on) out['radio:' + (cut(groupLabel(el), 80) || el.getAttribute('name') || radioGroupKey(el))] = cut(accName(el) || el.value, 120);
        continue;
      }
      if (role === 'checkbox' || role === 'switch') {
        const on = tag === 'input' ? el.checked : el.getAttribute('aria-checked') === 'true';
        const key = cut(accName(el), 80) || el.getAttribute('name');
        if (key) out['check:' + key] = on ? 'true' : 'false';
        continue;
      }
      if (role === 'slider' || role === 'spinbutton') {
        const key = cut(accName(el), 80) || el.getAttribute('name');
        if (key) out['range:' + key] = cut(el.getAttribute('aria-valuetext') || el.getAttribute('aria-valuenow') || el.value || '', 60);
        continue;
      }
      if (['input', 'select', 'textarea'].includes(tag)) {
        const key = cut(accName(el), 80) || el.getAttribute('name') || el.id;
        if (!key) continue;
        out['field:' + key] = tag === 'select' ? cut(el.selectedOptions && el.selectedOptions[0] ? el.selectedOptions[0].textContent : '', 120) : cut(el.value, 120);
      }
    }
    return out;
  }
  // Keyboard-operable holders of a choice: native selects and datalist inputs, with their option texts.
  function choiceHolders() {
    const out = [];
    for (const el of (document.body ? deepAll(document.body) : [])) {
      const tag = el.tagName.toLowerCase();
      if (tag === 'select' && isVisible(el) && !el.disabled)
        out.push({ fp: fp(el), name: cut(accName(el) || el.getAttribute('name') || '', 120), kind: 'select',
          options: Array.from(el.options).filter((o) => !o.disabled).map((o) => cut(o.textContent, 120)).slice(0, 200) });
      else if (tag === 'input' && el.list && isVisible(el) && !el.disabled)
        out.push({ fp: fp(el), name: cut(accName(el) || '', 120), kind: 'datalist',
          options: Array.from(el.list.options).map((o) => cut(o.value || o.textContent, 120)).slice(0, 200) });
    }
    return out;
  }

  function describe(el) {
    if (!el) return null;
    const tag = el.tagName.toLowerCase();
    const r = rectOf(el);
    const type = (el.getAttribute('type') || '').toLowerCase();
    const role = implicitRole(el);
    let value = '';
    if (tag === 'select') value = el.selectedOptions && el.selectedOptions[0] ? clean(el.selectedOptions[0].textContent) : '';
    else if ('value' in el && typeof el.value === 'string' && tag !== 'button' && tag !== 'li' && tag !== 'option') value = el.value;
    else if (el.isContentEditable) value = textOf(el);
    let checked = null;
    if (tag === 'input' && (type === 'checkbox' || type === 'radio')) checked = !!el.checked;
    else if (el.hasAttribute('aria-checked')) checked = el.getAttribute('aria-checked') === 'true';
    else if (el.hasAttribute('aria-pressed')) checked = el.getAttribute('aria-pressed') === 'true';
    const ad = el.getAttribute('aria-activedescendant');
    const adEl = ad ? byIdNear(el, ad) : null;
    const editable = el.isContentEditable || tag === 'textarea' ||
      (tag === 'input' && !['button', 'submit', 'reset', 'checkbox', 'radio', 'range', 'file', 'image', 'color', 'hidden'].includes(type));
    const text = textOf(el);
    const sel = el.getAttribute('aria-selected');
    const tabAttr = el.getAttribute('tabindex');
    const pev = pointerEvidence(el);
    const own = semanticOwner(el);
    const ownRole = own ? implicitRole(own) : '';
    // No semantic owner, not focusable itself: the nearest focusable container (a div with tabindex=0 holding it) is
    // where a keyboard user's focus lands for it (Phase 8e: census.gov's header search box).
    let fown = null;
    if (!own && !isTabbable(el)) {
      let n = el.parentElement;
      for (let d = 0; n && n !== document.body && d < 3; d++, n = n.parentElement) {
        if (isTabbable(n)) { fown = n; break; }
      }
    }
    return {
      focus_owner_fp: fown ? fp(fown) : null,
      focus_owner_name: fown ? cut(accName(fown) || textOf(fown), 200) : '',
      owner_fp: own ? fp(own) : null,
      owner_role: ownRole,
      owner_name: own ? cut(accName(own), 200) : '',
      owner_tabindex: own && own.getAttribute('tabindex') !== null ? parseInt(own.getAttribute('tabindex'), 10) : null,
      radio_group: role === 'radio' ? radioGroupKey(el) : (ownRole === 'radio' ? radioGroupKey(own) : ''),
      fp: fp(el), tag, role, type,
      name: cut(accName(el), 200),
      label_text: cut(adjacentLabel(el) || ((['input', 'select', 'textarea', 'div', 'span'].includes(tag) || role)
                      && !(!text && iconLabel(el)) ? nearbyText(el) : ''), 120),
      text: text.length <= 150 ? text : '',
      placeholder: cut(el.getAttribute('placeholder') || '', 120),
      title: cut(el.getAttribute('title') || '', 120),
      // The format hint a person reads next to a field (aria-describedby text, aria-description, a pattern).
      description: cut(((el.getAttribute('aria-describedby') || '').split(/\s+/).filter(Boolean)
        .map((i) => { const h = byIdNear(el, i); return h ? textOf(h) : ''; }).join(' ')
        || el.getAttribute('aria-description') || (el.getAttribute('pattern') ? 'pattern ' + el.getAttribute('pattern') : '')), 120),
      group_label: cut(groupLabel(el), 120),
      value: cut(value, 300),
      checked,
      expanded: el.getAttribute('aria-expanded'),
      haspopup: el.getAttribute('aria-haspopup'),
      readonly: !!(el.readOnly || el.getAttribute('aria-readonly') === 'true'),
      disabled: !!(el.disabled || el.getAttribute('aria-disabled') === 'true'),
      editable: !!editable && !el.readOnly,
      visible: isVisible(el),
      focus_shown_by: focusShownBy(el) || null,
      in_viewport: inViewport(el),
      tabindex: tabAttr === null ? null : parseInt(tabAttr, 10),
      interactive: isInteractive(el),
      rect: { x: r.left, y: r.top, w: r.width, h: r.height },
      valuenow: el.getAttribute('aria-valuenow') ?? (type === 'range' || type === 'number' ? el.value : null),
      valuemin: el.getAttribute('aria-valuemin') ?? (type === 'range' ? el.min : null),
      valuemax: el.getAttribute('aria-valuemax') ?? (type === 'range' ? el.max : null),
      valuetext: el.getAttribute('aria-valuetext'),
      roledescription: el.getAttribute('aria-roledescription'),
      keyshortcuts: el.getAttribute('aria-keyshortcuts'),
      activedescendant: adEl ? fp(adEl) : null,
      activedescendant_text: adEl ? cut(accName(adEl) || textOf(adEl), 150) : null,
      selected: sel === null ? null : sel === 'true',
      grabbed: el.getAttribute('aria-grabbed') === 'true' ? true : null,
      in_dialog: inDialog(el),
      visual_label: visualLabel(el) || adjacentLabel(el),
      group_context: groupContext(el),
      pointer_only: pointerOnly(el, pev),
      evidence: pev,
    };
  }

  function hasOwnText(el) {
    for (const n of el.childNodes) if (n.nodeType === 3 && n.textContent.trim()) return true;
    return false;
  }

  function candidates(limit) {
    const out = [];
    const all = document.body ? deepAll(document.body) : [];
    for (const el of all) {
      if (out.length >= limit) break;
      const tag = el.tagName.toLowerCase();
      if (['script', 'style', 'noscript', 'template', 'html', 'head', 'br', 'option'].includes(tag)) continue;
      const interactive = isInteractive(el);
      const leaf = hasOwnText(el) && textOf(el).length <= 150;
      const labelish = tag === 'label';
      if (!interactive && !leaf && !labelish) continue;
      const vis = isVisible(el);
      if (!vis) {
        // Hidden form controls can still be operated through a visible <label>; report them
        // so callers can resolve to the label. Everything else invisible is skipped.
        if (!(['input', 'select', 'textarea'].includes(tag) && el.labels && el.labels.length)) continue;
      }
      out.push(describe(el));
    }
    return out;
  }

  function labelFor(fpSel) {
    const el = byFp(fpSel);
    if (!el || !el.labels) return null;
    for (const l of el.labels) if (isVisible(l)) return describe(l);
    return null;
  }

  function hashStr(s) {
    let h = 2166136261;
    for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); }
    return (h >>> 0).toString(16);
  }

  // How a control looks (its own and its three nearest ancestors' classes and key colours): a selection shown only by
  // styling (a highlighted tile) is visible to a sighted user.
  function lookOf(f) {
    let el = byFp(f);
    if (!el) return null;
    const parts = [];
    for (let i = 0; el && i < 4; i++, el = el.parentElement) {
      const cs = getComputedStyle(el);
      parts.push([typeof el.className === 'string' ? el.className : (el.getAttribute('class') || ''), cs.backgroundColor,
        cs.borderTopColor, cs.outlineStyle, cs.color, cs.fill, cs.opacity, cs.fontWeight].join('|'));
    }
    return hashStr(parts.join(';'));
  }

  function signature() {
    const body = document.body;
    let text = body ? body.innerText : '';
    // Content and look of open shadow roots (innerText does not include them).
    let look = '';
    let n = 0;
    // A repair's own instrumentation (the cursor it draws, a pointer grid's cursor position) is not an effect of the
    // page: the page did nothing until it does.
    let repairNodes = 0;
    // Phase 9 (live: bstackdemo's footer scrolled into view and Next.js loaded two script chunks into the head): elements
    // that never render are not something the page showed anyone.
    const UNSEEN = /^(SCRIPT|STYLE|LINK|META|NOSCRIPT|TEMPLATE|TITLE|BASE|HEAD)$/;
    const unseen = document.querySelectorAll('script,style,link,meta,noscript,template,title,base,head').length;
    for (const el of deepAll(document)) {
      if (++n > 3000) break;
      const r = el.getRootNode();
      if (r !== document && r.host && el.parentElement === null) text += '\n' + (r.textContent || '');
      if (el.hasAttribute('data-ap-repair')) { repairNodes++; continue; }
      if (UNSEEN.test(el.tagName)) continue;
      look += (typeof el.className === 'string' ? el.className : '') + '#' + (el.getAttribute('style') || '') + ';';
    }
    const states = [];
    for (const el of deepQueryAll('[aria-expanded],[aria-checked],[aria-selected],[aria-pressed],[aria-valuenow],[aria-activedescendant],input,select,textarea,[contenteditable=true],dialog')) {
      // A pointer grid's value is the repair's cursor position, and the attribute appears when it takes focus.
      if (el.getAttribute('aria-roledescription') === 'pointer grid') continue;
      states.push([el.getAttribute('aria-expanded'), el.getAttribute('aria-checked'), el.getAttribute('aria-selected'),
        el.getAttribute('aria-pressed'), el.getAttribute('aria-valuenow'), el.getAttribute('aria-activedescendant'),
        'value' in el ? el.value : '', 'checked' in el ? el.checked : '', el.open === true,
        isVisible(el)].join('|'));
    }
    const active = deepActive();
    return {
      url: location.href,
      focus: active ? fp(active) : 'BODY',
      text_hash: hashStr(text),
      state_hash: hashStr(states.join(';')),
      dialogs: openDialogs().length,
      nodes: document.getElementsByTagName('*').length - repairNodes - unseen,
      look_hash: hashStr(look),
    };
  }

  // Phase 9b: what each rendered element looks like (classes, inline style, state attributes, its own text), keyed by
  // its full path from the root (ids where unique, so ancestry is a prefix). lookMark() keeps the current map in the
  // page; lookDiff(fp) returns the elements that changed since ([path, now, before]; null = absent), and the full path
  // of `fp`.
  // Read-only: used to tell what a control changed from what the page changes by itself (a turning slideshow).
  function lookPaths() {
    const out = new Map();
    const UNSEEN = /^(SCRIPT|STYLE|LINK|META|NOSCRIPT|TEMPLATE|TITLE|BASE|HEAD|svg|path|g|defs)$/i;
    let n = 0;
    const walk = (el, path) => {
      if (n > 6000) return;
      const kids = Array.from(el.children);
      const count = {};
      for (const k of kids) count[k.tagName] = (count[k.tagName] || 0) + 1;
      const idx = {};
      for (const k of kids) {
        idx[k.tagName] = (idx[k.tagName] || 0) + 1;
        if (UNSEEN.test(k.tagName) || k.hasAttribute('data-ap-repair')) continue;
        n++;
        const tag = k.tagName.toLowerCase();
        const seg = k.id && document.querySelectorAll('#' + CSS.escape(k.id)).length === 1 ? '#' + CSS.escape(k.id)
          : (count[k.tagName] > 1 ? `${tag}:nth-of-type(${idx[k.tagName]})` : tag);
        const p = path ? path + ' > ' + seg : seg;
        let own = '';
        for (const c of k.childNodes) if (c.nodeType === 3) own += c.nodeValue;
        own = own.replace(/\s+/g, ' ').trim().slice(0, 60);
        const v = (typeof k.className === 'string' ? k.className : '') + '#' + (k.getAttribute('style') || '') + '#' +
          ['aria-expanded', 'aria-checked', 'aria-selected', 'aria-pressed', 'aria-hidden', 'hidden', 'open']
            .map((a) => k.getAttribute(a) || '').join(',') + '#' + own;
        out.set(p, v.slice(0, 300));
        walk(k, p);
      }
    };
    if (document.body) walk(document.body, 'body');
    return out;
  }
  function lookMark() {
    window.__apLook0 = lookPaths();
    return window.__apLook0.size;
  }
  function fullPathOf(el) {
    const parts = [];
    for (let x = el; x && x !== document.body && x.parentElement; x = x.parentElement) {
      const tag = x.tagName.toLowerCase();
      if (x.id && document.querySelectorAll('#' + CSS.escape(x.id)).length === 1) { parts.unshift('#' + CSS.escape(x.id)); continue; }
      const same = Array.from(x.parentElement.children).filter((c) => c.tagName === x.tagName);
      parts.unshift(same.length > 1 ? `${tag}:nth-of-type(${same.indexOf(x) + 1})` : tag);
    }
    return ['body'].concat(parts).join(' > ');
  }
  function lookDiff(f) {
    const was = window.__apLook0;
    if (!was) return null;
    const now = lookPaths();
    const changed = [];
    for (const [p, v] of now) if (was.get(p) !== v) changed.push([p, v, was.has(p) ? was.get(p) : null]);
    for (const [p, v] of was) if (!now.has(p)) changed.push([p, null, v]);
    const el = f ? byFp(f) : null;
    return { changed: changed.slice(0, 400), more: Math.max(0, changed.length - 400), ctl: el ? fullPathOf(el) : null };
  }

  function openDialogs() {
    const out = [];
    const seen = new Set();
    for (const el of deepQueryAll('[role=dialog],[role=alertdialog],dialog,[aria-modal=true]')) {
      if (seen.has(el) || !isVisible(el)) continue;
      seen.add(el);
      out.push(el);
    }
    // Heuristic overlays: fixed-position elements covering a large part of the viewport.
    for (const el of document.body ? document.body.children : []) {
      if (seen.has(el) || !isVisible(el)) continue;
      const st = getComputedStyle(el);
      if (st.position !== 'fixed') continue;
      const r = el.getBoundingClientRect();
      if (r.width * r.height >= innerWidth * innerHeight * 0.25) { seen.add(el); out.push(el); }
    }
    return out;
  }

  function dialogs() {
    return openDialogs().map((d) => {
      const controls = [];
      for (const el of d.querySelectorAll('*')) {
        if (controls.length >= 40) break;
        if (!isVisible(el)) continue;
        if (isInteractive(el) || (hasOwnText(el) && textOf(el).length <= 40 && getComputedStyle(el).cursor === 'pointer')) controls.push(describe(el));
      }
      const r = d.getBoundingClientRect();
      return {
        fp: fp(d), role: implicitRole(d) || 'overlay', name: cut(accName(d) || '', 120),
        modal: d.getAttribute('aria-modal') === 'true' || (d.tagName === 'DIALOG' && d.matches(':modal')),
        text: cut(textOf(d), 300), rect: { x: r.left, y: r.top, w: r.width, h: r.height }, controls,
      };
    });
  }

  function popupOptions() {
    const out = [];
    const sel = '[role=option],[role=menuitem],[role=menuitemradio],[role=menuitemcheckbox],[role=treeitem]';
    for (const el of deepQueryAll(sel)) {
      if (out.length >= 200) break;
      if (isVisible(el)) out.push(describe(el));
    }
    return out;
  }

  function state(fpSel) {
    let el = null;
    el = byFp(fpSel);
    if (!el) return { exists: false };
    const d = describe(el);
    d.exists = true;
    d.focused = deepActive() === el;
    d.contains_focus = !!(deepActive() && el.contains(deepActive()));
    return d;
  }

  function topAt(cx, cy) {
    let top = document.elementFromPoint(cx, cy);
    // Descend into open shadow roots and same-origin frames: the outer document reports the host / the frame.
    for (let i = 0; top && i < 20; i++) {
      let inner = null;
      if (top.shadowRoot) inner = top.shadowRoot.elementFromPoint(cx, cy);
      else if (frameDoc(top)) { const fr = rectOf(top); inner = frameDoc(top).elementFromPoint(cx - fr.left - top.clientLeft, cy - fr.top - top.clientTop); }
      if (!inner || inner === top) break;
      top = inner;
    }
    return top;
  }

  // A covering element that stays put while the page scrolls (a sticky or fixed header, footer or bar).
  function fixedAncestor(e) {
    for (let n = e; n && n !== document.body && n.nodeType === 1; n = parentOf(n)) {
      const p = getComputedStyle(n).position;
      if (p === 'fixed' || p === 'sticky') return true;
    }
    return false;
  }
  // The visible controls that would reveal a hidden element: the <summary> of a closed <details>, a control whose
  // aria-controls names a hidden ancestor, or an aria-expanded=false control just before a hidden ancestor.
  function revealers(fpSel) {
    const el = byFp(fpSel);
    if (!el) return [];
    const out = [], seen = new Set();
    const add = (c) => { if (c && !seen.has(c) && isVisible(c)) { seen.add(c); out.push(describe(c)); } };
    for (let n = el; n && n !== document.body && n.nodeType === 1; n = parentOf(n)) {
      if (n.tagName === 'DETAILS' && !n.open && n !== el) add(n.querySelector(':scope > summary'));
      const cs = getComputedStyle(n);
      const hid = n.hidden || cs.display === 'none' || cs.visibility === 'hidden';
      if (n.id) for (const c of deepQueryAll('[aria-controls]'))
        if ((c.getAttribute('aria-controls') || '').split(/\s+/).includes(n.id) && (hid || c.getAttribute('aria-expanded') === 'false')) add(c);
      if (hid) {
        const prev = n.previousElementSibling;
        if (prev) add(prev.matches('[aria-expanded=false]') ? prev : prev.querySelector('[aria-expanded=false]'));
      }
    }
    return out.slice(0, 3);
  }
  // Visible collapsed disclosures on the page (closed <details> summaries, aria-expanded=false controls).
  function collapsed() {
    const out = [];
    for (const c of deepQueryAll('[aria-expanded=false], details:not([open]) > summary')) {
      if (isVisible(c) && !c.closest('[aria-haspopup]:not([aria-haspopup=false])') && !(c.getAttribute('aria-haspopup') && c.getAttribute('aria-haspopup') !== 'false'))
        out.push(describe(c));
      if (out.length >= 8) break;
    }
    return out;
  }

  function hitTest(fpSel) {
    const el = byFp(fpSel);
    if (!el) return { exists: false };
    const r = rectOf(el);
    // Where a person would click: the middle of the element, or, for an element that wraps across lines (an inline
    // link), the middle of one of its line boxes (the middle of the whole box can fall between the lines).
    const own = el.getBoundingClientRect();
    const dx = r.left - own.left, dy = r.top - own.top;
    const points = [[r.left + r.width / 2, r.top + r.height / 2]];
    for (const cr of Array.from(el.getClientRects ? el.getClientRects() : []).slice(0, 6)) {
      if (cr.width >= 1 && cr.height >= 1) points.push([cr.left + dx + cr.width / 2, cr.top + dy + cr.height / 2]);
    }
    const hits = (top) => !!top && (top === el || el.contains(top) || top.contains(el) && top.tagName === 'LABEL');
    let first = null;
    for (const [cx, cy] of points) {
      const top = topAt(cx, cy);
      // in_viewport: the point a person would click is on screen (an element whose edge shows but whose middle is
      // below the fold has to be scrolled to before it can be clicked there).
      const onScreen = inViewport(el) && cx >= 0 && cy >= 0 && cx < innerWidth && cy < innerHeight;
      const res = { exists: true, ok: hits(top), x: cx, y: cy, in_viewport: onScreen, top: top ? describe(top) : null,
                    top_fixed: top ? fixedAncestor(top) : false };
      if (res.ok) return res;
      if (!first) first = res;
    }
    // Nothing of it under those points (a ring whose middle is empty, an irregular shape partly under another): a
    // person clicks where the shape itself shows. Look for such a point on a grid over its box, from the middle out.
    if (first && !first.top_fixed && r.width >= 4 && r.height >= 4) {
      const grid = [];
      for (let i = 1; i < 8; i++) for (let j = 1; j < 8; j++) grid.push([r.left + r.width * i / 8, r.top + r.height * j / 8]);
      const mx = r.left + r.width / 2, my = r.top + r.height / 2;
      grid.sort((a, b) => Math.hypot(a[0] - mx, a[1] - my) - Math.hypot(b[0] - mx, b[1] - my));
      for (const [cx, cy] of grid) {
        if (cx < 0 || cy < 0 || cx >= innerWidth || cy >= innerHeight) continue;
        const top = topAt(cx, cy);
        if (hits(top)) return { exists: true, ok: true, x: cx, y: cy, in_viewport: true, top: describe(top), top_fixed: false };
      }
    }
    return first;
  }

  function parseMonthYear(text) {
    const m = clean(text).toLowerCase().match(/(january|february|march|april|may|june|july|august|september|october|november|december)\s*,?\s*(\d{4})/);
    if (!m) return null;
    return { month: MONTHS.indexOf(m[1]) + 1, year: parseInt(m[2], 10) };
  }

  function parseDateLabel(text) {
    const t = clean(text).toLowerCase();
    let m = t.match(/(\d{4})-(\d{2})-(\d{2})/);
    if (m) return `${m[1]}-${m[2]}-${m[3]}`;
    m = t.match(/(january|february|march|april|may|june|july|august|september|october|november|december)\s+(\d{1,2}),?\s+(\d{4})/);
    if (m) return `${m[3]}-${String(MONTHS.indexOf(m[1]) + 1).padStart(2, '0')}-${String(m[2]).padStart(2, '0')}`;
    m = t.match(/(\d{1,2})\s+(january|february|march|april|may|june|july|august|september|october|november|december),?\s+(\d{4})/);
    if (m) return `${m[3]}-${String(MONTHS.indexOf(m[2]) + 1).padStart(2, '0')}-${String(m[1]).padStart(2, '0')}`;
    return null;
  }

  // Locate a visible calendar (any element containing a "Month YYYY" heading and day cells 1..28+).
  function calendar() {
    const containers = [];
    for (const el of document.querySelectorAll('[role=dialog],[role=grid],table,[class*=calendar],[class*=picker],[data-calendar]')) {
      if (isVisible(el)) containers.push(el);
    }
    for (const c of containers) {
      let root = c.closest('[role=dialog],[class*=calendar],[class*=picker],[data-calendar]') || c;
      if (!isVisible(root)) root = c;
      const my = parseMonthYear(textOf(root));
      if (!my) continue;
      const cells = [];
      for (const el of root.querySelectorAll('td,[role=gridcell],button,[data-day],div,span')) {
        if (!isVisible(el)) continue;
        const t = textOf(el);
        if (!/^\d{1,2}$/.test(t)) continue;
        if (el.querySelector('td,[role=gridcell],button,[data-day]')) continue;
        const day = parseInt(t, 10);
        if (day < 1 || day > 31) continue;
        const lbl = el.getAttribute('aria-label') || '';
        const r = el.getBoundingClientRect();
        cells.push({ fp: fp(el), day, label: lbl, date: parseDateLabel(lbl) || el.getAttribute('data-date'),
          disabled: !!(el.disabled || el.getAttribute('aria-disabled') === 'true'),
          outside: /outside|other-month|muted/.test(el.className || ''),
          rect: { x: r.left, y: r.top, w: r.width, h: r.height } });
      }
      if (cells.length < 28) continue;
      const nav = (re) => {
        let best = null, bestArea = Infinity;
        for (const el of root.querySelectorAll('button,[role=button],a,span,div')) {
          if (!isVisible(el)) continue;
          const n = (accName(el) + ' ' + (el.getAttribute('title') || '')).toLowerCase();
          if (!re.test(n) || n.length >= 40) continue;
          const r = el.getBoundingClientRect();
          if (r.width * r.height < bestArea) { best = el; bestArea = r.width * r.height; }
        }
        return best ? describe(best) : null;
      };
      return { fp: fp(root), month: my.month, year: my.year, cells,
        next: nav(/next|›|»|→|^\s*>\s*$/), prev: nav(/prev|‹|«|←|^\s*<\s*$/) };
    }
    return null;
  }

  function focusedDate() {
    const a = deepActive();
    if (!a) return null;
    const fromLabel = parseDateLabel(a.getAttribute('aria-label') || '') || a.getAttribute('data-date');
    if (fromLabel) return fromLabel;
    const t = textOf(a);
    if (/^\d{1,2}$/.test(t)) {
      const root = a.closest('[role=dialog],[role=grid],table,[class*=calendar],[class*=picker]');
      const my = root ? parseMonthYear(textOf(root.closest('[role=dialog],[class*=calendar],[class*=picker]') || root)) : null;
      if (my) return `${my.year}-${String(my.month).padStart(2, '0')}-${t.padStart(2, '0')}`;
    }
    return null;
  }

  // Sequential-focus (Tab) eligibility. el.tabIndex alone is not enough: Chromium reports 0 for
  // an <a> without href, which is not focusable.
  function isTabbable(el) {
    if (!el || el.tabIndex < 0 || el.disabled || el.closest('[inert]') || !isVisible(el)) return false;
    if (el.hasAttribute('tabindex')) return true;
    const tag = el.tagName.toLowerCase();
    if (tag === 'a' || tag === 'area') return el.hasAttribute('href');
    if (tag === 'input') return (el.getAttribute('type') || '').toLowerCase() !== 'hidden';
    if (['button', 'select', 'textarea', 'iframe'].includes(tag)) return true;
    if (tag === 'summary') return !!el.parentElement && el.parentElement.tagName === 'DETAILS' && el.parentElement.querySelector('summary') === el;
    if ((tag === 'audio' || tag === 'video') && el.hasAttribute('controls')) return true;
    return el.isContentEditable && (!el.parentElement || !el.parentElement.isContentEditable);
  }

  // What a person sees (Phase 8g): innerText includes text that is laid out but cannot be seen, in a box clipped shut
  // (an accordion panel at max-height 0 with overflow hidden: live7 TTU) or visually hidden (1px "sr-only" text).
  // Such text is taken out, one occurrence per line, so a panel that opens shows its lines as new. A visible text
  // field is something shown too (an opened search box): one line "<name> (text field)" each, after the page text.
  function unseenRoots() {
    const out = [];
    if (!document.body) return out;
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_ELEMENT, {
      acceptNode(el) {
        if (!(el.textContent || '').trim()) return NodeFilter.FILTER_REJECT;
        const st = getComputedStyle(el);
        if (st.display === 'none') return NodeFilter.FILTER_REJECT;
        const clipped = (st.overflowX !== 'visible' || st.overflowY !== 'visible');
        const r = el.getBoundingClientRect();
        const shut = clipped && (r.width < 2 || r.height < 2);
        const hidden = (st.clipPath && st.clipPath !== 'none' && /inset\(50%|inset\(100%|circle\(0/.test(st.clipPath))
          || (st.position === 'absolute' || st.position === 'fixed') && st.clip && st.clip !== 'auto'
             && /rect\(0(px)?,? 0(px)?,? 0(px)?,? 0(px)?\)/.test(st.clip);
        if (shut || hidden) { out.push(el); return NodeFilter.FILTER_REJECT; }
        return NodeFilter.FILTER_SKIP;
      },
    });
    while (walker.nextNode() && out.length < 400) { /* acceptNode collects */ }
    return out;
  }
  function seenLines() {
    const split = (t) => (t || '').split('\n').map((l) => l.replace(/\s+/g, ' ').trim()).filter(Boolean);
    const lines = split(document.body ? document.body.innerText : '');
    const drop = new Map();
    for (const el of unseenRoots()) for (const l of split(el.innerText)) drop.set(l, (drop.get(l) || 0) + 1);
    const out = [];
    for (const l of lines) { const n = drop.get(l) || 0; if (n > 0) drop.set(l, n - 1); else out.push(l); }
    const typing = /^(text|search|email|tel|url|number|password)$/;
    let fields = 0;
    for (const el of deepQueryAll('input, textarea')) {
      if (fields >= 20) break;
      if (el.tagName === 'INPUT' && !typing.test((el.getAttribute('type') || 'text').toLowerCase())) continue;
      if (!isVisible(el)) continue;
      const name = cut(accName(el) || el.getAttribute('placeholder') || '', 60);
      if (name) { out.push(name + ' (text field)'); fields++; }
    }
    return out;
  }
  function visibleText(limit) {
    return seenLines().join('\n').slice(0, limit);
  }
  // The same text, one rendered line per line (whitespace collapsed within a line), so that a change can be
  // described as the lines that appeared (an error message), not as the whole page.
  // The scrollable box that clips an element out of sight (a long list inside a dropdown), with where to put the
  // pointer and how far to scroll it so that the element shows. Null when no ancestor clips it.
  function scrollHost(f) {
    const el = byFp(f);
    if (!el) return null;
    const r = el.getBoundingClientRect();
    for (let a = el.parentElement, d = 0; a && a !== document.body && d < 12; a = a.parentElement, d++) {
      const cs = getComputedStyle(a);
      if (!/(auto|scroll)/.test(cs.overflowY + cs.overflowX) || a.scrollHeight <= a.clientHeight + 1) continue;
      const h = a.getBoundingClientRect();
      if (h.width < 1 || h.height < 1) return null;
      if (r.top >= h.top && r.bottom <= h.bottom) return null;
      return { fp: fp(a), x: h.left + h.width / 2, y: h.top + Math.min(h.height / 2, 20), dy: (r.top + r.height / 2) - (h.top + h.height / 2) };
    }
    return null;
  }
  // A digest of a canvas's pixels (drawing on a canvas changes nothing in the DOM). Null for other elements,
  // very large canvases and canvases that cannot be read (cross-origin content).
  function canvasDigest(f) {
    const el = byFp(f);
    if (!el || el.tagName !== 'CANVAS' || el.width * el.height > 4000000) return null;
    try { return hashStr(el.toDataURL()); } catch (e) { return null; }
  }
  function visibleLines(limit) {
    return seenLines().join('\n').slice(0, limit);
  }

  return { relocate, revealers, collapsed, formState, choiceHolders, deepActive, deepAll, deepQueryAll, byFp, parentOf, rectOf, frameDoc, describe, candidates, labelFor, signature, lookOf, lookMark, lookDiff, dialogs, popupOptions, state, hitTest,
    calendar, focusedDate, visibleText, visibleLines, canvasDigest, scrollHost, fp, isVisible, implicitRole, accName, textOf, isInteractive, openDialogs,
    isTabbable, listenerTypes, pointerEvidence, pointerOnly, visualLabel, groupContext,
    // Forget what a previous call cached (browser/evalcache.py keeps one library per document between calls).
    _reset: () => { cssHoverCache = null; } };
})();
"""


# Added to every browser context before any page script runs. It only RECORDS which event types are
# registered on which targets (so pointer-only controls built from plain elements can be perceived);
# it never changes, blocks or dispatches events. The registry is reachable through a non-enumerable
# window property read by LIB.listenerTypes().
LISTENER_PROBE_JS = r"""
(() => {
  if (window.__apListenerRegistry) return;
  const reg = new WeakMap();
  const add = EventTarget.prototype.addEventListener;
  const remove = EventTarget.prototype.removeEventListener;
  const bump = (t, type, d) => {
    try {
      let m = reg.get(t); if (!m) { m = new Map(); reg.set(t, m); }
      const n = (m.get(type) || 0) + d; if (n > 0) m.set(type, n); else m.delete(type);
    } catch (e) {}
  };
  EventTarget.prototype.addEventListener = function (type, fn, opts) {
    if (fn) bump(this, String(type), 1);
    return add.call(this, type, fn, opts);
  };
  EventTarget.prototype.removeEventListener = function (type, fn, opts) {
    if (fn) bump(this, String(type), -1);
    return remove.call(this, type, fn, opts);
  };
  Object.defineProperty(window, '__apListenerRegistry', {
    value: (t) => { const m = reg.get(t); return m ? Array.from(m.keys()) : []; },
    enumerable: false, configurable: false, writable: false,
  });
})();
"""


def wrap(body: str) -> str:
    """Build an evaluate() expression that defines the library locally and runs `body`.

    `body` is a constant from this module taking a single argument named `arg`.
    """
    return f"(arg) => {{ {LIB}\n {body} }}"


# Read once the page's zero-delay timers have run: a field that takes focus back on blur (setTimeout(() => f.focus(), 0))
# has done so before a person's next key, and is seen to. (A hidden page throttles timers: read at once there.)
FOCUSED = wrap("return new Promise((ok) => { const read = () => { const a = __AP.deepActive(); "
               "ok(a ? __AP.describe(a) : null); }; "
               "if (document.visibilityState === 'visible') setTimeout(read, 0); else read(); });")

# The composite widget (ARIA tablist, radiogroup, menu, listbox, tree, grid, toolbar) that contains an element,
# and whether keyboard focus is currently inside it.
COMPOSITE_OF = wrap(
    r"""
  const el = __AP.byFp(arg);
  if (!el) return null;
  // Walk up through shadow hosts (a custom element can be the composite whose items live in its shadow root).
  const SEL = '[role=tablist],[role=radiogroup],[role=menu],[role=menubar],[role=listbox],[role=tree],[role=grid],[role=treegrid],[role=toolbar]';
  let c = null;
  for (let n = el; n; n = __AP.parentOf(n)) { if (n.nodeType === 1 && n.matches(SEL)) { c = n; break; } }
  // Native radio buttons sharing a name are one composite too: only one of them is in the Tab order (the checked
  // one, else the first going forward), and the arrow keys move between them.
  let native = null;
  if (!c && el.matches && el.matches('input[type=radio][name]')) {
    const root = el.form || el.getRootNode();
    const group = Array.from(root.querySelectorAll('input[type=radio]')).filter((r) => r.name === el.name && r.form === el.form);
    if (group.length > 1) {
      let anc = group[0].parentElement;
      while (anc && !group.every((g) => anc.contains(g))) anc = anc.parentElement;
      if (anc) { c = anc; native = group; }
    }
  }
  if (!c) return null;
  const a = __AP.deepActive();
  let inside = false;
  if (native) inside = native.includes(a);
  else for (let n = a; n; n = __AP.parentOf(n)) if (n === c) { inside = true; break; }
  if (native) return { fp: __AP.fp(c), role: 'radiogroup', focus_inside: inside, controller: null, items: native.length, native: true };
  // The element that operates this widget from outside it (a combobox input whose aria-controls / aria-owns names it).
  let controller = null;
  if (c.id) {
    const sel = '[aria-controls~="' + CSS.escape(c.id) + '"],[aria-owns~="' + CSS.escape(c.id) + '"]';
    for (const k of document.querySelectorAll(sel)) { if (k !== c && !c.contains(k) && __AP.isVisible(k)) { controller = __AP.fp(k); break; } }
  }
  return { fp: __AP.fp(c), role: c.getAttribute('role'), focus_inside: inside, controller,
           items: __AP.deepAll(c).concat(c.shadowRoot ? __AP.deepAll(c.shadowRoot) : []).filter((e) => e.hasAttribute('role')).length };
"""
)
# A point on visible, non-interactive text (a heading or paragraph) that lies outside the covering element: clicking
# there is how a mouse user dismisses a popup. Read-only: it only returns coordinates.
NEUTRAL_SPOT = wrap("""
  const cover = arg ? __AP.byFp(arg) : null;
  const INTER = 'a,button,input,select,textarea,label,summary,[role],[tabindex],[onclick],[contenteditable]';
  for (const el of document.querySelectorAll('h1,h2,h3,p')) {
    if (!__AP.isVisible(el) || el.closest(INTER) || el.querySelector(INTER) || (cover && (cover === el || cover.contains(el)))) continue;
    const r = el.getBoundingClientRect();
    const x = r.left + Math.min(10, r.width / 2), y = r.top + r.height / 2;
    if (y < 0 || y > innerHeight || x < 0 || x > innerWidth) continue;
    const t = document.elementFromPoint(x, y);
    if (t === el || (t && el.contains(t) && !t.closest(INTER))) return { x, y };
  }
  return null;
""")
# Whether the element arg[0] contains (through shadow hosts) any of the elements arg[1].
CONTAINS = wrap("""
  const outer = __AP.byFp(arg[0]);
  if (!outer) return false;
  for (const f of arg[1]) {
    const el = __AP.byFp(f);
    for (let n = el; n; n = __AP.parentOf(n)) if (n === outer) return true;
  }
  return false;
""")
# The element under a point of the window (arg: [x, y] in CSS pixels) and the point's position inside it, as fractions.
# Read-only: grounds a visually chosen position (a spot on a map, an unlabelled grid cell) on an element of the page.
ELEMENT_AT = wrap("""
  const [x, y] = arg;
  let el = document.elementFromPoint(x, y);
  if (!el) return null;
  // The smallest box that is at least 12 px each way (an icon inside a cell is too small to aim at again).
  while (el.parentElement && (el.getBoundingClientRect().width < 12 || el.getBoundingClientRect().height < 12)) el = el.parentElement;
  const r = el.getBoundingClientRect();
  if (!r.width || !r.height) return null;
  return { fp: __AP.fp(el), tag: el.tagName.toLowerCase(), text: (el.innerText || el.getAttribute('aria-label') || '').trim().slice(0, 60),
           fx: Math.max(0, Math.min(1, (x - r.left) / r.width)), fy: Math.max(0, Math.min(1, (y - r.top) / r.height)) };
""")
# A visible, non-interactive region named by its own label (aria-label, title, an svg <title>, aria-labelledby): a
# labelled map, figure or drawing area a pointer user drops onto. Read-only; returns its fingerprint or null.
LABELLED_REGION = wrap("""
  const want = String(arg || '').trim().toLowerCase();
  if (!want) return null;
  const nameOf = (el) => {
    const by = el.getAttribute('aria-labelledby');
    if (by) return by.split(/\\s+/).map((i) => (document.getElementById(i) || {}).textContent || '').join(' ');
    const t = el.querySelector(':scope > title');
    return el.getAttribute('aria-label') || el.getAttribute('title') || (t ? t.textContent : '') || '';
  };
  let best = null;
  for (const el of document.querySelectorAll('[aria-label],[title],[aria-labelledby],svg')) {
    if (!__AP.isVisible(el)) continue;
    const n = nameOf(el).trim().toLowerCase().replace(/\\s+/g, ' ');
    if (!n) continue;
    const r = el.getBoundingClientRect();
    if (r.width < 24 || r.height < 24) continue;
    if (n === want) return __AP.fp(el);
    if (!best && n.includes(want)) best = el;
  }
  return best ? __AP.fp(best) : null;
""")
CANDIDATES = wrap("return __AP.candidates(arg || 600);")
LABEL_FOR = wrap("return __AP.labelFor(arg);")
SIGNATURE = wrap("return __AP.signature();")
LOOK_MARK = wrap("return __AP.lookMark();")
LOOK_DIFF = wrap("return __AP.lookDiff(arg);")
RELOCATE = wrap("return __AP.relocate(arg);")
LOOK_OF = wrap("return __AP.lookOf(arg);")
DIALOGS = wrap("return __AP.dialogs();")
POPUP_OPTIONS = wrap("return __AP.popupOptions();")
STATE = wrap("return __AP.state(arg);")
HIT_TEST = wrap("return __AP.hitTest(arg);")
# The element a click at (x, y) lands on, when it is NOT the targeted element or inside it (a click on the edge of a
# number lands on the "+" button beside it): the control the click really operated. Read-only.
AT_POINT = wrap(
    "const t = __AP.byFp(arg.fp); let h = document.elementFromPoint(arg.x, arg.y);"
    " while (h && h.shadowRoot && h.shadowRoot.elementFromPoint) { const d = h.shadowRoot.elementFromPoint(arg.x, arg.y);"
    " if (!d || d === h) break; h = d; }"
    " if (!h || !t || h === t || t.contains(h) || h === document.body || h === document.documentElement"
    " || (h.closest && h.closest('[data-ap-repair]'))) return null;"
    " return {fp: __AP.fp(h), tag: h.tagName.toLowerCase(), text: __AP.textOf(h).slice(0, 60),"
    " tabindex: h.getAttribute('tabindex'), tabbable: __AP.isTabbable(h)};")
CALENDAR = wrap("return __AP.calendar();")
FOCUSED_DATE = wrap("return __AP.focusedDate();")
VISIBLE_TEXT = wrap("return __AP.visibleText(arg || 4000);")
VISIBLE_LINES = wrap("return __AP.visibleLines(arg || 4000);")
# Phase 8h (live8 ONS): the control that opens the menu holding a control out of the Tab order: the nearest tabbable
# element before it in the smallest container that has one (a submenu's links with tabindex=-1, which the page moves
# focus into with the arrow keys from its trigger link). Null when the target is tabbable itself or nothing precedes it.
OPENER_OF = wrap("""
  const el = __AP.byFp(arg);
  if (!el || __AP.isTabbable(el)) return null;
  let a = el.parentElement;
  for (let i = 0; a && a !== document.body && i < 6; i++, a = a.parentElement) {
    const before = Array.from(a.querySelectorAll('a[href],button,input,select,textarea,[tabindex]'))
      .filter((t) => t !== el && !t.contains(el) && !el.contains(t) && __AP.isTabbable(t)
        && (t.compareDocumentPosition(el) & Node.DOCUMENT_POSITION_FOLLOWING));
    if (before.length) { const o = before[before.length - 1]; return { fp: __AP.fp(o), name: __AP.accName(o) || '' }; }
  }
  return null;
""")
CANVAS_DIGEST = wrap("return __AP.canvasDigest(arg);")
SCROLL_HOST = wrap("return __AP.scrollHost(arg);")
FORM_STATE = wrap("return __AP.formState();")
REVEALERS = wrap("return __AP.revealers(arg);")
COLLAPSED = wrap("return __AP.collapsed();")
CHOICE_HOLDERS = wrap("return __AP.choiceHolders();")

# ---------------------------------------------------------------------------------------
# Evaluator-only snippets (never exposed to agents).
# ---------------------------------------------------------------------------------------

TABBABLE_INVENTORY = wrap(
    r"""
  const out = [];
  for (const el of __AP.deepAll(document)) {
    if (__AP.isTabbable(el)) out.push(__AP.describe(el));
  }
  return out;
"""
)

ELEMENT_EVIDENCE = wrap(
    r"""
  let el = null;
  el = __AP.byFp(arg);
  if (!el) return { exists: false };
  const d = __AP.describe(el);
  const html = el.outerHTML;
  d.exists = true;
  d.outer_html = html.length > 600 ? html.slice(0, 600) + '…' : html;
  d.tab_index_prop = el.tabIndex;
  d.inert = !!el.closest('[inert]');
  d.aria_hidden_ancestor = !!el.closest('[aria-hidden=true]');
  d.focusable_by_tab = __AP.isTabbable(el);
  const label = el.labels && el.labels[0];
  d.label_fp = label ? __AP.fp(label) : null;
  d.positive_tabindex = Array.from(document.querySelectorAll('[tabindex]')).filter((n) => parseInt(n.getAttribute('tabindex'), 10) > 0).length;
  return d;
"""
)

POSITIVE_TABINDEX = wrap(
    r"""
  return Array.from(document.querySelectorAll('[tabindex]'))
    .filter((n) => parseInt(n.getAttribute('tabindex'), 10) > 0)
    .map((n) => __AP.describe(n));
"""
)
