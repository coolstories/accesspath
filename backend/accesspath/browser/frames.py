"""Interruptions shown in a frame (Phase 8g).

A consent or promotion layer is often a page of its own in an iframe from another origin, fixed over the page (live7:
the Guardian's consent message). The observer treats a cross-origin frame as opaque, so such a layer is no dialog to
it, and every click meant for the page lands on the frame. This module finds such layers and lists the controls inside
them, for the agents and the crawler to dismiss the way a person does: with the pointer, or with Tab and Enter.

Read-only: the scripts here only read the page and the frame. Every input still goes through the caller's gateway or
executor. Frame content is untrusted: only the names of its controls are compared with the dismissal vocabulary.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from accesspath.browser.scripts import wrap

# Iframes that stand between a person and the page: hit at the middle of the window or of either half, and fixed (the
# frame or an ancestor) over a quarter of the window or more. A video or a demo embedded in the content is not fixed.
FRAME_LAYERS_JS = wrap("""
  const W = innerWidth, H = innerHeight, out = [];
  const fixedBig = (el) => {
    for (let e = el; e && e !== document.documentElement; e = e.parentElement) {
      if (getComputedStyle(e).position === 'fixed') {
        const r = e.getBoundingClientRect();
        if (r.width * r.height >= W * H * 0.25) return true;
      }
    }
    return false;
  };
  const seen = new Set();
  for (const [x, y] of [[W / 2, H / 2], [W / 4, H / 2], [3 * W / 4, H / 2]]) {
    const at = document.elementFromPoint(x, y);
    if (!at || at.tagName !== 'IFRAME' || seen.has(at) || !fixedBig(at)) continue;
    seen.add(at);
    const r = at.getBoundingClientRect();
    out.push({ fp: __AP.fp(at), title: (at.getAttribute('title') || at.getAttribute('name') || '').trim().slice(0, 80),
               x: r.left + at.clientLeft, y: r.top + at.clientTop, w: r.width, h: r.height });
  }
  return out;
""")

ELEMENT_JS = wrap("return __AP.byFp(arg);")

# Inside the frame (no library: the frame may be any page): its visible controls with a name, where they are.
FRAME_CONTROLS_JS = """() => {
  const out = [];
  const sel = 'button, a[href], [role=button], [role=link], input[type=button], input[type=submit]';
  for (const el of document.querySelectorAll(sel)) {
    if (out.length >= 30) break;
    const r = el.getBoundingClientRect();
    const st = getComputedStyle(el);
    if (r.width < 2 || r.height < 2 || st.visibility === 'hidden' || st.display === 'none') continue;
    const name = (el.getAttribute('aria-label') || el.innerText || el.value || el.getAttribute('title') || '')
      .replace(/\\s+/g, ' ').trim().slice(0, 80);
    if (name) out.push({ name, x: r.left, y: r.top, w: r.width, h: r.height });
  }
  return out;
}"""

FOCUSED_JS = """() => {
  if (!document.hasFocus()) return null;
  const a = document.activeElement;
  if (!a || a === document.body) return null;
  return (a.getAttribute('aria-label') || a.innerText || a.value || a.getAttribute('title') || '')
    .replace(/\\s+/g, ' ').trim().slice(0, 80);
}"""


@dataclass
class FrameLayer:
    fp: str
    title: str
    x: float
    y: float
    w: float
    h: float
    frame: Any = None
    controls: list[dict[str, Any]] = field(default_factory=list)

    def point(self, control: dict[str, Any]) -> tuple[float, float]:
        """Where the control is in the window (its centre)."""
        return self.x + control["x"] + control["w"] / 2, self.y + control["y"] + control["h"] / 2


async def frame_layers(page: Any) -> list[FrameLayer]:
    """The frame layers over the page now, each with its frame and its named controls. Empty on any error."""
    try:
        found = await page.evaluate(FRAME_LAYERS_JS, None) or []
    except Exception:
        return []
    out: list[FrameLayer] = []
    for f in found[:2]:
        layer = FrameLayer(fp=f["fp"], title=f.get("title") or "", x=f["x"], y=f["y"], w=f["w"], h=f["h"])
        try:
            handle = await page.evaluate_handle(ELEMENT_JS, layer.fp)
            el = handle.as_element()
            layer.frame = await el.content_frame() if el is not None else None
            if layer.frame is not None:
                layer.controls = await layer.frame.evaluate(FRAME_CONTROLS_JS) or []
        except Exception:
            layer.frame = None
        if layer.frame is not None:
            out.append(layer)
    return out


async def blocks(page: Any, fp: str) -> bool:
    """Is the frame layer `fp` still over the page?"""
    try:
        return any(f["fp"] == fp for f in (await page.evaluate(FRAME_LAYERS_JS, None) or []))
    except Exception:
        return False


async def focused_name(layer: FrameLayer) -> str | None:
    """The name of the control focused inside the layer's frame, when focus is in it."""
    try:
        return await layer.frame.evaluate(FOCUSED_JS)
    except Exception:
        return None
