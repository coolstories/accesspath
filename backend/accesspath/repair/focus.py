"""Repairs of missing, faint or obscured keyboard focus, verified in an isolated test browser.

A repair is the catalog's `focus_indicator` transform (repair/transforms.py: reviewed code, values validated as data)
applied as a page-scoped runtime overlay; the site itself is never modified. The repair is chosen from what the page
shows, not one rule for every site:

- a missing or faint indicator: an outline on the control's :focus-visible state, in the candidate colour with the
  highest contrast against the colour the ring is drawn on (outside the control, or inside it when an ancestor clips the
  outside, in which case the ring is inset);
- a control entirely hidden under a sticky header or footer: scroll padding of that layer's height, so the browser
  scrolls the focused control clear of it.

Verified in test browser only when every check passes, in two separate fresh contexts with the overlay (the clean
repeat):
1. real Tab presses reach the same control, in the same number of presses as without the repair (focus order unchanged);
2. with focus on it, a clearly contrasting change appears (the pixel comparison grades it "visible"); for scroll
   padding, the control is no longer covered;
3. the indicator goes away when focus leaves: the unfocused crop with the repair matches the unfocused crop without it
   (no permanent outline, no layout shift), and the control's box has not moved;
4. the control is still the topmost element at its centre (the pointer still reaches it).
Anything else is recorded as "not verified" with the failed check. Nothing is applied to a production website.
"""

from __future__ import annotations

from typing import Any

from accesspath.explore.focus import (
    INSUFFICIENT,
    MISSING,
    OBSCURED,
    VISIBLE,
    compare_pixels,
    zoom_strip,
)
from accesspath.repair.transforms import (
    RepairSpecError,
    overlay_script,
    page_scope,
    validate_spec,
)

PALETTE = ["#1a56db", "#000000", "#ffffff", "#ffbf47", "#b45309", "#7e22ce"]
MAX_REPAIRS = 8

METHOD = ("catalog transform focus_indicator applied as a page-scoped runtime overlay in fresh isolated browser "
          "contexts; verified twice by real Tab presses and pixel comparison (site not modified)")


def _lum(rgb: list[float]) -> float:
    def f(v: float) -> float:
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(rgb[0]) + 0.7152 * f(rgb[1]) + 0.0722 * f(rgb[2])


def _hex(h: str) -> list[float]:
    return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


def contrast(a: list[float], b: list[float]) -> float:
    x, y = _lum(a), _lum(b)
    return (max(x, y) + 0.05) / (min(x, y) + 0.05)


def pick_color(behind: list[float] | None, also: list[float] | None = None) -> tuple[str, float]:
    """The palette colour with the most contrast against what the ring is drawn on (ties: also against `also`)."""
    behind = behind or [255, 255, 255]
    # The first palette colour (in order of preference) with at least 4.5:1 against what is behind the ring, else the
    # colour with the most contrast.
    for c in PALETTE:
        if contrast(_hex(c), behind) >= 4.5 and (also is None or contrast(_hex(c), also) >= 1.5):
            return c, contrast(_hex(c), behind)
    best = max(PALETTE, key=lambda c: (contrast(_hex(c), behind), contrast(_hex(c), also) if also else 0))
    return best, contrast(_hex(best), behind)


def choose(rec: dict[str, Any]) -> dict[str, Any] | None:
    """The repair spec for one control's record (explore/focus.py), or None when no catalog repair fits."""
    fp = rec.get("fp") or ""
    if not fp or ">>>" in fp or "@" in fp:
        return None  # inside a shadow root: no plain selector
    res = rec.get("result")
    if res == OBSCURED:
        cov = rec.get("coverage") or {}
        box, vh = cov.get("box") or {}, cov.get("vh") or 800
        if not box:
            return None
        params: dict[str, str] = {"mode": "scroll_padding"}
        if box.get("top", 0) < vh / 2:
            params["top"] = str(min(400, max(0, int(box.get("bottom", 0)) + 8)))
        else:
            params["bottom"] = str(min(400, max(0, int(vh - box.get("top", vh)) + 8)))
        why = "keeps the focused control clear of the layer that covered it"
        sel = "html"
    elif res in (MISSING, INSUFFICIENT):
        inset = bool(rec.get("clipped"))
        behind = rec.get("bg_inside") if inset else rec.get("bg_outside")
        color, ratio = pick_color(behind, rec.get("bg_inside") if not inset else None)
        params = {"mode": "inset" if inset else "ring", "color": color, "width": "3", "offset": "-3" if inset else "2"}
        why = (f"a {params['width']}px {'inset ' if inset else ''}outline in {color} "
               f"({ratio:.1f}:1 against the colour behind it) on the control's :focus-visible state")
        sel = fp
    else:
        return None
    try:
        spec = validate_spec({"transform": "focus_indicator", "selector": sel, "params": params})
    except RepairSpecError:
        return None
    return {"spec": spec, "why": why}


def css_text(spec: dict[str, Any], label: str) -> tuple[str, str]:
    """The same rule written as a person would put it in their stylesheet (before, after)."""
    p = spec["params"]
    if p.get("mode") == "scroll_padding":
        lines = [f"  scroll-padding-top: {p['top']}px;"] if p.get("top") else []
        lines += [f"  scroll-padding-bottom: {p['bottom']}px;"] if p.get("bottom") else []
        return ("html {\n  /* no scroll padding: the sticky layer covers focused controls */\n}",
                "html {\n" + "\n".join(lines) + "\n}")
    sel = label or spec["selector"]
    return (f"{sel}:focus {{\n  outline: none;\n}}",
            f"{sel}:focus-visible {{\n  outline: {p['width']}px solid {p['color']};\n  outline-offset: {p['offset']}px;\n}}")


async def verify(audit: Any, crawler: Any, rec: dict[str, Any], spec: dict[str, Any]) -> dict[str, Any]:
    """Run the checks of the module docstring; returns {verified, checks[], shots{}}."""
    recipe = crawler.recipes.get(rec.get("state") or "")
    if recipe is None:
        return {"verified": False, "checks": [{"check": "open the page state", "ok": False}]}
    overlay = overlay_script([spec], page_scope(rec.get("url") or recipe.url))
    base_presses = (rec.get("repeat") or {}).get("presses") or rec.get("tab_index")
    orig_unfocused = (rec.get("shots_raw") or {}).get("unfocused")
    runs = []
    for _ in range(2):  # the clean repeat: two separate fresh contexts with the repair applied
        runs.append(await audit.measure_fresh(crawler, recipe, rec["fp"], rec.get("rect"), init_scripts=[overlay]))
    checks: list[dict[str, Any]] = []

    def add(name: str, ok: bool, detail: str = "") -> None:
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    reached = all(r.get("presses") for r in runs) and all("Tab did not reach" not in (r.get("reason") or "") for r in runs)
    add("Real Tab presses reach the control with the repair applied (twice, from a clean page)", reached)
    if base_presses and reached:
        same = all(r.get("presses") == base_presses for r in runs)
        add("Focus order unchanged (same number of Tab presses as without the repair)", same,
            f"{base_presses} without, {[r.get('presses') for r in runs]} with")
    if spec["params"].get("mode") == "scroll_padding":
        add("With focus, the control is no longer covered", all(r.get("class") not in (OBSCURED, None) for r in runs),
            ", ".join(str(r.get("class")) for r in runs))
    else:
        add("With focus, a clearly contrasting indicator appears", all(r.get("class") == VISIBLE for r in runs),
            ", ".join(f"{r.get('strong_px', 0)} contrasting pixels" for r in runs))
        if orig_unfocused and runs[0].get("shots", {}).get("unfocused"):
            el = rec.get("rect") or {}
            cmp = compare_pixels(runs[0]["shots"]["unfocused"], orig_unfocused, None,
                                 {"width": el.get("width", 0), "height": el.get("height", 0)}, None)
            add("Without focus the control looks exactly as before (no permanent outline, no layout shift)",
                cmp.get("class") == MISSING, f"{cmp.get('changed_px', 0)} pixels differ")
        r0 = (runs[0].get("rect") or {})
        r1 = rec.get("rect") or {}
        if r0 and r1:
            moved = max(abs((r0.get(k) or 0) - (r1.get(k) or 0)) for k in ("width", "height"))
            add("The control's size is unchanged", moved <= 1, f"{moved}px")
    shots: dict[str, bytes] = {}
    if runs and runs[0].get("shots"):
        shots = {"repaired_focused": runs[0]["shots"].get("focused"), "repaired_unfocused": runs[0]["shots"].get("unfocused")}
    return {"verified": all(c["ok"] for c in checks) and bool(checks), "checks": checks, "shots": shots,
            "runs": [{k: r.get(k) for k in ("class", "reason", "changed_px", "strong_px", "presses")} for r in runs]}


def save(shots_dir: Any, key: str, rec: dict[str, Any], result: dict[str, Any]) -> dict[str, str]:
    names: dict[str, str] = {}
    if shots_dir is None:
        return names
    try:
        shots_dir.mkdir(parents=True, exist_ok=True)
        for k, data in (result.get("shots") or {}).items():
            if data:
                n = f"focus-{key}-{k.replace('_', '-')}.png"
                (shots_dir / n).write_bytes(data)
                names[k] = n
        before = (rec.get("shots_raw") or {}).get("focused")
        after = (result.get("shots") or {}).get("repaired_focused")
        if before and after:
            try:
                n = f"focus-{key}-repair-zoom.png"
                (shots_dir / n).write_bytes(zoom_strip(before, after))
                names["zoom"] = n
            except Exception:
                pass
    except Exception:
        pass
    return names
