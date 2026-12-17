"""Evaluator-only instrumentation.

Nothing in this module is reachable from an agent. It inspects the page the agent is using
(read-only) to corroborate or reject a suspected barrier:
* element evidence (outerHTML, tabIndex, inert/aria-hidden ancestry),
* event listeners attached to an element and its ancestors (Chrome DevTools Protocol
  DOMDebugger.getEventListeners), which shows e.g. click handlers without key handlers,
* the inventory of tabbable elements,
* axe-core results at a workflow state.
"""

from __future__ import annotations

from typing import Any

from accesspath.browser import scripts
from accesspath.config import AXE_PATH

_AXE_SOURCE: str | None = None

KEY_EVENTS = {"keydown", "keyup", "keypress"}
POINTER_EVENTS = {"click", "mousedown", "mouseup", "pointerdown", "pointerup", "dblclick", "touchstart"}


def axe_source() -> str:
    global _AXE_SOURCE
    if _AXE_SOURCE is None:
        _AXE_SOURCE = AXE_PATH.read_text(encoding="utf-8")
    return _AXE_SOURCE


class Evaluator:
    def __init__(self, page: Any, context: Any) -> None:
        self._page = page
        self._context = context
        self._cdp: Any = None

    async def element_evidence(self, fp: str) -> dict[str, Any]:
        try:
            return await self._page.evaluate(scripts.ELEMENT_EVIDENCE, fp) or {"exists": False}
        except Exception as exc:
            return {"exists": False, "error": str(exc)[:200]}

    async def tabbable_inventory(self) -> list[dict[str, Any]]:
        try:
            return await self._page.evaluate(scripts.TABBABLE_INVENTORY) or []
        except Exception:
            return []

    async def positive_tabindex(self) -> list[dict[str, Any]]:
        try:
            return await self._page.evaluate(scripts.POSITIVE_TABINDEX) or []
        except Exception:
            return []

    async def element_state(self, fp: str) -> dict[str, Any]:
        try:
            return await self._page.evaluate(scripts.STATE, fp) or {"exists": False}
        except Exception:
            return {"exists": False}

    async def listeners(self, fp: str, ancestors: int = 4) -> dict[str, Any]:
        """Event listener types on the element and its nearest ancestors (and document/window)."""
        try:
            if self._cdp is None:
                self._cdp = await self._context.new_cdp_session(self._page)
            doc = await self._cdp.send("Runtime.evaluate", {"expression": "document", "objectGroup": "ap-eval"})
            result: dict[str, Any] = {"element": [], "ancestors": [], "document": []}
            expr = (
                "(() => { const el = document.querySelector(%s); if (!el) return null; const out=[el]; let n=el.parentElement;"
                " for (let i=0;i<%d && n;i++){ out.push(n); n=n.parentElement; } return out; })()"
            ) % (_js_str(fp), ancestors)
            arr = await self._cdp.send("Runtime.evaluate", {"expression": expr, "objectGroup": "ap-eval"})
            obj = arr.get("result", {})
            if obj.get("subtype") == "null" or "objectId" not in obj:
                return {"exists": False}
            props = await self._cdp.send("Runtime.getProperties", {"objectId": obj["objectId"], "ownProperties": True})
            nodes = [p for p in props.get("result", []) if p.get("name", "").isdigit()]
            nodes.sort(key=lambda p: int(p["name"]))
            for i, p in enumerate(nodes):
                oid = p.get("value", {}).get("objectId")
                if not oid:
                    continue
                ls = await self._cdp.send("DOMDebugger.getEventListeners", {"objectId": oid})
                types = sorted({entry["type"] for entry in ls.get("listeners", [])})
                if i == 0:
                    result["element"] = types
                else:
                    result["ancestors"].extend(t for t in types if t not in result["ancestors"])
            doc_id = doc.get("result", {}).get("objectId")
            if doc_id:
                ls = await self._cdp.send("DOMDebugger.getEventListeners", {"objectId": doc_id})
                result["document"] = sorted({entry["type"] for entry in ls.get("listeners", [])})
            await self._cdp.send("Runtime.releaseObjectGroup", {"objectGroup": "ap-eval"})
            el = set(result["element"])
            anc = set(result["ancestors"])
            result["exists"] = True
            # Pointer-only: the element has pointer handlers and neither it nor its nearest ancestors
            # (where delegated key handling usually lives) listen for keyboard events.
            # A natively key-activated element (a link with href, a button, a summary...) fires "click" for Enter or
            # Space itself: a click handler there is not pointer-only (Phase 8e: live5 rnib, an <a href="#"> menu
            # trigger whose click handler opens its menu on Enter too). Only press-specific handlers count there.
            native_expr = ("(() => { const el = document.querySelector(%s); if (!el) return false; const t = el.tagName.toLowerCase();"
                           " if (el.disabled) return false;"
                           " if (t === 'a' || t === 'area') return el.hasAttribute('href');"
                           " if (t === 'button' || t === 'summary' || t === 'select' || t === 'textarea') return true;"
                           " if (t === 'input') return el.type !== 'hidden'; return false; })()") % _js_str(fp)
            nat = await self._cdp.send("Runtime.evaluate", {"expression": native_expr, "returnByValue": True})
            native = bool(nat.get("result", {}).get("value"))
            result["native_activation"] = native
            pointer = (el & POINTER_EVENTS) - ({"click"} if native else set())
            result["pointer_only"] = bool(pointer) and not ((el | anc) & KEY_EVENTS)
            return result
        except Exception as exc:
            return {"exists": False, "error": str(exc)[:200]}

    async def run_axe(self) -> dict[str, Any]:
        """Run axe-core on the current state. Injects axe into the page's JS realm (evaluator use only)."""
        try:
            has = await self._page.evaluate("() => typeof window.axe !== 'undefined'")
            if not has:
                await self._page.evaluate(axe_source())
            res = await self._page.evaluate(
                """async () => {
                  const r = await axe.run(document, { resultTypes: ['violations'] });
                  return r.violations.map(v => ({ id: v.id, impact: v.impact, help: v.help, helpUrl: v.helpUrl,
                    tags: v.tags, nodes: v.nodes.slice(0, 20).map(n => ({ target: n.target, html: n.html.slice(0, 300) })) }));
                }"""
            )
            return {"url": self._page.url, "violations": res}
        except Exception as exc:
            return {"url": self._page.url, "violations": [], "error": str(exc)[:200]}

    async def axe_node_matches(self, selectors: list[str], culprit_fp: str) -> bool:
        """True if any axe target selector resolves to the culprit, its ancestor or its descendant."""
        try:
            return bool(
                await self._page.evaluate(
                    """([sels, fp]) => { const c = document.querySelector(fp); if (!c) return false;
                       for (const s of sels) { let n = null; try { n = document.querySelector(s); } catch (e) {}
                         if (n && (n === c || n.contains(c) || c.contains(n))) return true; } return false; }""",
                    [selectors, culprit_fp],
                )
            )
        except Exception:
            return False


def _js_str(value: str) -> str:
    import json

    return json.dumps(value)
