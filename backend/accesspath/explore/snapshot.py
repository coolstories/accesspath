"""Page snapshots for exploration and the compact text observation sent to the model.

The snapshot is read-only (no DOM writes, no focus changes) and describes what a sighted user
can perceive: title, headings, interactive controls with their accessible names, links with
their destinations, open dialogs and a short excerpt of visible text. Script and style content
is never included. The compact observation is capped so that a model call stays cheap.
"""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlsplit

from pydantic import BaseModel, Field, field_validator

from accesspath.browser.scripts import wrap

SNAPSHOT_JS = wrap(
    r"""
  const out = [];
  const limit = arg || 150;
  const SKIP = ['script', 'style', 'noscript', 'template', 'option', 'defs', 'clippath', 'mask', 'lineargradient', 'radialgradient', 'title', 'desc'];
  const CONTAINER = 'a[href],button,[role=button],[role=link],[role=option],[role=menuitem],[role=tab],[role=checkbox],[role=radio],summary';
  // Phase 9c: a part of an element already listed (the svg of an icon, its g, path and rect; a span in a list item)
  // that has no evidence of its own (no listener, no semantics, a pointer cursor only inherited from its parent) is
  // that element, not another control: one widget is probed, and reported, once. Items of a delegating list keep
  // their own entries (each is a choice); so do parts with their own cursor, listener, role or tab stop.
  const listed = new Set();
  const NATIVE_PART = ['a', 'button', 'input', 'select', 'textarea', 'summary', 'option', 'label'];
  const partOfListed = (el) => {
    let a = __AP.parentOf(el);
    for (let d = 0; a && a !== document.body && d < 10 && !listed.has(a); d++) a = __AP.parentOf(a);
    if (!a || !listed.has(a)) return false;
    if (NATIVE_PART.includes(el.tagName.toLowerCase())) return false;
    if (el.hasAttribute('role') || el.hasAttribute('tabindex') || el.hasAttribute('onclick') || el.isContentEditable
        || el.hasAttribute('aria-haspopup') || el.hasAttribute('aria-expanded') || el.getAttribute('draggable') === 'true') return false;
    const ev = __AP.pointerEvidence(el);
    if (ev.activate.length || ev.hover.length || ev.keys.length || ev.drag) return false;
    const inSvg = !!el.ownerSVGElement || el.tagName.toLowerCase() === 'svg';
    if (ev.delegated && (ev.delegated_container || !inSvg)) return false;
    const p = __AP.parentOf(el);
    try { if (!p || getComputedStyle(el).cursor !== getComputedStyle(p).cursor) return false; } catch (e) { return false; }
    return true;
  };
  for (const el of (document.body ? __AP.deepAll(document.body) : [])) {
    if (out.length >= limit) break;
    const tag = el.tagName.toLowerCase();
    if (SKIP.includes(tag)) continue;
    let candidateKind = '';
    if (!__AP.isInteractive(el) && tag !== 'label') {
      // Pointer evidence without semantics: hover triggers and items under a delegated click handler.
      const ev = __AP.pointerEvidence(el);
      const t = __AP.textOf(el);
      const leaf = !el.querySelector('a[href],button,input,select,textarea,[role]');
      if (ev.hover.length && t && t.length <= 80) candidateKind = 'hover';
      else if (ev.delegated && leaf && t && t.length <= 60 && Array.from(el.childNodes).some((n) => n.nodeType === 3 && n.textContent.trim())) candidateKind = 'delegated';
      else continue;
    }
    if (el.parentElement && el.parentElement.closest(CONTAINER)) continue;
    if (listed.size && partOfListed(el)) continue;
    const visible = __AP.isVisible(el);
    if (!visible && !(['input', 'select', 'textarea'].includes(tag) && el.labels && el.labels.length)) continue;
    if (tag === 'label' && !el.querySelector('input,select,textarea') && !el.htmlFor) continue;
    const d = __AP.describe(el);
    d.candidate_kind = candidateKind || null;
    // An SVG <a> gives an SVGAnimatedString, not a string: resolve the attribute against the page instead.
    let href = null;
    if (tag === 'a' && (el.hasAttribute('href') || el.hasAttribute('xlink:href'))) {
      if (typeof el.href === 'string') href = el.href;
      else { try { href = new URL(el.getAttribute('href') || el.getAttribute('xlink:href') || '', location.href).href; } catch (e) { href = null; } }
    }
    d.href = href;
    // A list item (a hover candidate) that holds one link: where that link goes (Phase 8d).
    if (href === null && tag !== 'a') {
      const inner = el.querySelectorAll('a[href]');
      if (inner.length === 1 && typeof inner[0].href === 'string') d.inner_href = inner[0].href;
    }
    d.in_form = !!el.closest('form');
    const type = (el.getAttribute('type') || '').toLowerCase();
    d.submit = (tag === 'button' && (type === '' || type === 'submit') && !!el.closest('form')) ||
               (tag === 'input' && ['submit', 'image'].includes(type));
    d.options = tag === 'select' ? Array.from(el.options).slice(0, 12).map((o) => (o.textContent || '').trim().slice(0, 60)) : null;
    out.push(d);
    listed.add(el);
  }
  const headings = [];
  for (const h of document.querySelectorAll('h1,h2,h3,[role=heading]')) {
    if (headings.length >= 12) break;
    if (__AP.isVisible(h)) headings.push((h.tagName.toLowerCase().startsWith('h') ? h.tagName.toLowerCase() : 'h') + ' ' + __AP.textOf(h).slice(0, 80));
  }
  return {
    url: location.href, title: document.title.slice(0, 120), headings, controls: out,
    dialogs: __AP.dialogs().map((dl) => ({ fp: dl.fp, name: dl.name, role: dl.role, modal: dl.modal,
      controls: dl.controls.slice(0, 8).map((c) => (c.name || c.text || '').slice(0, 40)) })),
    forms: document.forms.length,
    text: __AP.visibleText(1500),
    signature: __AP.signature(),
  };
"""
)

FOCUS_MATCH_JS = wrap("""
  const t = __AP.byFp(arg);
  const a = __AP.deepActive();
  // Focus on a wrapper counts for a target that cannot take focus itself (a label inside a focusable div), never for
  // one that can (Phase 8: a link inside a focusable menu was "reached" at the menu, and Enter went to the menu).
  return !!t && !!a && (t === a || t.contains(a) || (a.contains(t) && !__AP.isTabbable(t)));
""")

UNDER_POINTER_JS = wrap("""
  // Is the pointer, resting at arg.x/arg.y, still over the element (or something inside it)?
  const el = __AP.byFp(arg.fp);
  const at = document.elementFromPoint(arg.x, arg.y);
  return !!el && !!at && (el === at || el.contains(at));
""")

SCROLL_CENTER_JS = wrap("""
  const e = __AP.byFp(arg);
  if (e) e.scrollIntoView({block: 'center', inline: 'center'});
  return !!e;
""")

BLOCKS_PAGE_JS = wrap("""
  // Does the dialog or overlay `arg` stand between a person and the page: does a click at the middle of the window, or
  // at the middle of either half, land on it (or on a fixed backdrop covering a quarter of the window or more)? A cookie
  // strip along one edge does not; a consent modal over the page does. Read-only.
  const d = __AP.byFp(arg);
  if (!d) return false;
  const W = innerWidth, H = innerHeight;
  const big = (el) => {
    for (let e = el; e && e !== document.body; e = e.parentElement) {
      if (getComputedStyle(e).position === 'fixed') {
        const r = e.getBoundingClientRect();
        if (r.width * r.height >= W * H * 0.25) return true;
      }
    }
    return false;
  };
  for (const [x, y] of [[W / 2, H / 2], [W / 4, H / 2], [3 * W / 4, H / 2]]) {
    const at = document.elementFromPoint(x, y);
    if (at && (d === at || d.contains(at) || big(at))) return true;
  }
  return false;
""")

FOCUS_FP_JS = wrap("const a = __AP.deepActive(); return a ? __AP.fp(a) : 'BODY';")

CENTER_JS = wrap("""
  const el = __AP.byFp(arg);
  if (!el) return null;
  // Scroll only when the element is out of view: scrolling under a resting pointer ends a hover (and hides what
  // the hover revealed).
  const r0 = __AP.rectOf(el);
  if (r0.top < 0 || r0.left < 0 || r0.bottom > innerHeight || r0.right > innerWidth) el.scrollIntoView({ block: 'center', inline: 'center' });
  const r = __AP.rectOf(el);
  if (r.width < 1 || r.height < 1) return null;
  const hit = __AP.hitTest(arg);
  if (hit && hit.ok) return { x: hit.x, y: hit.y };
  return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
""")


class SnapControl(BaseModel):
    fp: str
    tag: str
    role: str = ""
    type: str = ""
    name: str = ""
    text: str = ""
    label_text: str = ""
    placeholder: str = ""
    group_label: str = ""
    value: str = ""
    checked: bool | None = None
    expanded: str | None = None
    haspopup: str | None = None
    disabled: bool = False
    visible: bool = True
    in_dialog: str | None = None
    href: str | None = None
    inner_href: str | None = None
    in_form: bool = False
    submit: bool = False
    options: list[str] | None = None
    visual_label: str = ""
    group_context: str = ""
    pointer_only: bool = False
    evidence: dict[str, Any] | None = None
    # Set by the crawler's effect probe: what activating/hovering it did in a read-only context.
    verified_effect: str | None = None
    candidate_kind: str | None = None

    @field_validator("href", "inner_href", "expanded", "haspopup", "in_dialog", "verified_effect", "candidate_kind", mode="before")
    @classmethod
    def _text_or_none(cls, v: Any) -> str | None:
        # Page scripts can replace DOM properties with objects; a value that is not text is no value.
        return v if v is None or isinstance(v, str) else None

    def label(self) -> str:
        return (self.name or self.label_text or self.text or self.visual_label or self.placeholder or "").strip()

    def kind(self) -> str:
        return self.role or self.tag


class PageSnapshot(BaseModel):
    url: str
    title: str = ""
    headings: list[str] = Field(default_factory=list)
    controls: list[SnapControl] = Field(default_factory=list)
    dialogs: list[dict[str, Any]] = Field(default_factory=list)
    forms: int = 0
    text: str = ""
    signature: dict[str, Any] = Field(default_factory=dict)


async def take_snapshot(page: Any, limit: int = 400) -> PageSnapshot:
    # Phase 7: 150 in page order cut a busy real page's form off (Deque Mars: its controls come after ~130 header,
    # navigation and advert links). compact_observation chooses what the model sees when it is too long.
    data = await page.evaluate(SNAPSHOT_JS, limit)
    return PageSnapshot.model_validate(data)


_UNSAFE = re.compile(r"[<>`]")


def _clean(text: str, n: int) -> str:
    return _UNSAFE.sub("", " ".join((text or "").split()))[:n]


def _control_line(i: int, c: Any) -> str:
    label = _clean(c.label(), 60) or "(no name)"
    bits = [f"[{i}] {c.kind()} \"{label}\""]
    if c.href:
        bits.append(f"-> {urlsplit(c.href).path}")
    if c.group_label and c.role in {"radio", "option", "checkbox", "menuitemradio", "gridcell"}:
        bits.append(f"in group \"{_clean(c.group_label, 40)}\"")
    if c.type and c.tag == "input" and c.type not in {"text"}:
        bits.append(f"type={c.type}")
    if c.options:
        label = "suggestions" if c.tag == "input" else "options"
        bits.append(f"{label}=" + "/".join(_clean(o, 30) for o in c.options[:10]))
    if c.pointer_only or c.candidate_kind:
        ev = c.evidence or {}
        how = "drag" if ev.get("drag") else "hover" if (c.candidate_kind == "hover" or ev.get("hover")) and not ev.get("activate") else "click"
        note = f"pointer-only {how} target"
        if c.verified_effect:
            note += f", verified: {c.verified_effect}"
        bits.append(f"({note})")
    elif (c.evidence or {}).get("drag"):
        bits.append("(draggable)")
    if c.group_context and (c.pointer_only or c.candidate_kind or c.role in {"radio", "option", "checkbox"}):
        bits.append(f"in set \"{_clean(c.group_context, 70)}\"")
    if c.checked is not None:
        bits.append(f"checked={str(c.checked).lower()}")
    if c.expanded is not None:
        bits.append(f"expanded={c.expanded}")
    if c.submit:
        bits.append("submits-form")
    if not c.visible:
        bits.append("(hidden input)")
    return " ".join(bits)


def _fit_controls(items: list[tuple[int, Any]], budget: int) -> tuple[list[tuple[int, Any]], int]:
    """When the controls do not fit, keep form fields, custom (pointer-only) widgets and buttons before plain links
    that lead elsewhere; the kept ones stay in page order. Returns (kept, number of links left out)."""
    est = sum(len(_control_line(i, c)) + 1 for i, c in items)
    if est <= budget:
        return items, 0

    def rank(c: Any) -> int:
        if c.pointer_only or c.candidate_kind or c.submit or c.tag in {"input", "select", "textarea"} \
                or c.role in {"textbox", "searchbox", "combobox", "checkbox", "radio", "switch", "slider", "spinbutton",
                              "listbox", "option", "tab"}:
            return 0
        return 2 if c.href else 1

    kept: list[tuple[int, Any]] = []
    used = 0
    for i, c in sorted(items, key=lambda ic: (rank(ic[1]), ic[0])):
        cost = len(_control_line(i, c)) + 1
        if used + cost > budget:
            continue
        kept.append((i, c))
        used += cost
    return sorted(kept, key=lambda ic: ic[0]), len(items) - len(kept)


def compact_observation(snap: PageSnapshot, state_id: str, max_chars: int = 9000, *, control_start: int = 1,
                        controls_only: bool = False, extra_lines: list[str] | None = None) -> str:
    """Numbered, compact, model-facing text. Control numbers are local to this observation."""
    path = urlsplit(snap.url).path or "/"
    lines: list[str] = []
    if not controls_only:
        lines.append(f"STATE {state_id}: \"{_clean(snap.title, 80)}\" {path}")
        if snap.headings:
            lines.append("HEADINGS: " + " | ".join(_clean(h, 60) for h in snap.headings[:8]))
        for d in snap.dialogs[:3]:
            lines.append(f"OPEN DIALOG \"{_clean(d.get('name', ''), 60)}\" controls: {', '.join(_clean(c, 30) for c in d.get('controls', []))}")
        lines.append(f"FORMS: {snap.forms}")
        lines.append("CONTROLS:")
    shown = list(enumerate(snap.controls, control_start))
    if not controls_only:
        # Room is kept for the controls revealed by in-page triggers (a panel a tab or radio shows), up to 4,500
        # characters: cutting them off would hide whole tasks.
        reserve = min(4500, sum(len(x) + 1 for x in (extra_lines or [])))
        shown, left_out = _fit_controls(shown, max_chars - 1400 - reserve - sum(len(x) + 1 for x in lines))
        if left_out:
            (extra_lines := list(extra_lines or [])).insert(0, f"({left_out} controls not listed: mostly links to other pages)")
    for i, c in shown:
        lines.append(_control_line(i, c))
    if controls_only:
        return "\n".join(lines)
    lines.extend(extra_lines or [])
    text = _clean(snap.text, 1200)
    if text:
        lines.append("TEXT: " + text)
    out = "\n".join(lines)
    if len(out) > max_chars:
        out = out[: max_chars - 20].rsplit("\n", 1)[0] + "\n[truncated]"
    return out

TITLE_TIPS_JS = wrap("""
  // Elements whose native `title` says something not otherwise shown (Phase 8f): the browser shows a title as a
  // tooltip on mouse hover only, so its words reach a pointer user and never a keyboard user. A title that repeats
  // the element's own visible words, or words shown elsewhere on the page, hides nothing. Frames are excluded (their
  // title names the frame for assistive technology; no tooltip is the point). Read-only.
  const norm = (t) => (t || '').toLowerCase().replace(/\\s+/g, ' ').trim();
  const page = norm(document.body ? document.body.innerText : '');
  const out = [];
  const hasMain = !!document.querySelector('main,[role=main]');
  for (const el of document.querySelectorAll('[title]')) {
    if (out.length >= 12) break;
    // Fields: a field's title is its accessible name or description, a naming matter (its label or placeholder shows
    // its purpose); not words a person goes looking for.
    // An abbreviation's expansion (<abbr title>) is about understanding a word (WCAG 3.1.4), not words to go and see.
    if (/^(IFRAME|FRAME|OBJECT|EMBED|HTML|BODY|HEAD|LINK|STYLE|META|INPUT|TEXTAREA|SELECT|ABBR|ACRONYM)$/.test(el.tagName)) continue;
    // Where the page marks its main content, only titles there: the site's shared header and footer repeat the same
    // titles on every page (link notices, logos), boilerplate rather than what this page offers.
    if (hasMain && !el.closest('main,[role=main]')) continue;
    const t = (el.getAttribute('title') || '').replace(/\\s+/g, ' ').trim();
    if (t.length < 4 || !/[a-z]/i.test(t)) continue;
    if (!__AP.isVisible(el)) continue;
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) continue;
    // What the element itself shows: its text, and the alt text of its images (a logo link). A title that adds fewer
    // than two words of its own to that (a capitalised "Monroe Library Chat" on a "LIBRARY CHAT" button) restates it.
    const imgs = Array.from(el.querySelectorAll('img[alt]')).map((i) => i.getAttribute('alt'));
    if (el.tagName === 'IMG') imgs.push(el.getAttribute('alt') || '');
    const own = norm([el.innerText || el.textContent || '', ...imgs, el.getAttribute('aria-label') || ''].join(' '));
    // An element with no words of its own (an icon) whose title is its only name: the title names it, a naming matter.
    // The words that count are extra words on something a person can already read (a link's destination).
    if (!own) continue;
    const words = (x) => x.split(/[^a-z0-9]+/).filter((w) => w.length >= 3);
    const shown = new Set(words(own));
    const adds = new Set(words(norm(t)).filter((w) => !shown.has(w) && !/^(the|and|for|with|this|that|from|you|your)$/.test(w)));
    if (adds.size < 2) continue;
    if (page.includes(norm(t))) continue;
    const name = (__AP.describe(el).name || own || '').replace(/\\s+/g, ' ').trim();
    out.push({fp: __AP.fp(el), label: name.slice(0, 80), title: t.slice(0, 200),
              main: !!el.closest('main,[role=main],article'),
              href: (el.closest('a[href]') || {}).href || '',
              kind: el.tagName.toLowerCase() + '.' + Array.from(el.classList).sort().join('.').slice(0, 120)});
  }
  return out;
""")

TAB_POSITION_JS = wrap("""
  // Where the control sits in the page's Tab order, as a person sees where it is on the page: [index, total] among the
  // tabbable elements in sequence order (positive tabindex first, then document order); index -1 when the control
  // holds none. Used only to choose Tab or Shift+Tab; the control is then reached with the keys. Read-only.
  const el = __AP.byFp(arg);
  const all = __AP.deepAll(document).filter((e) => __AP.isTabbable(e));
  const pos = all.filter((e) => e.tabIndex > 0).sort((a, b) => a.tabIndex - b.tabIndex);
  const seq = pos.concat(all.filter((e) => !(e.tabIndex > 0)));
  const i = el ? seq.findIndex((e) => e === el || el.contains(e)) : -1;
  return [i, seq.length];
""")
