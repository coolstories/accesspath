"""The accessibility graph: browser states, interactions between them, and which interactions a
keyboard-only user can perform.

* A state is a page (by URL) or a page plus one in-page interaction that changed what is shown
  (a disclosure, menu or dialog): reproducible by replaying its recipe from a fresh context.
* An edge is an interaction observed to lead from one state to another with the pointer
  (`pointer_ok`), annotated with whether the control was reached by Tab (`keyboard_reachable`)
  and whether Enter/Space produced the same transition (`keyboard_ok`), and what that keyboard verdict rests on
  (`kb_evidence`: a key press observed, a native link in the Tab order not pressed, or an inference).
* A state's keyboard reach (`kb_reach`) says how it is reached by keyboard: only through observed key presses, or only
  when links in the Tab order (or inferences) are counted. Whether what is ON a reachable state works for keyboard users
  is a separate question, answered after the verdicts (`coverage.function_status`).
* Workflows discovered on a state are attached later, with their differential verdicts.
"""

from __future__ import annotations

from collections import deque
from typing import Any, Literal

from pydantic import BaseModel, Field

# What an edge's keyboard verdict (keyboard_ok) rests on:
# * "activated": the crawler pressed keys (Tab to the control, then Enter/Space, the arrow keys, focus, ...) and observed
#   the outcome: for keyboard_ok=True the keys made the transition; for keyboard_ok=False they were pressed and did not.
# * "tab_order": keyboard_ok=True for a native link (no script on it) that the Tab sweep reached; Enter was not pressed
#   (the browser follows such a link with Enter: kfg.PROVEN, CrawlLimits.prove_links).
# * "inferred": any other verdict not observed with keys: such a link put in the Tab order by the page's static rules
#   (STATIC_TAB_JS, the sweep stopped at its limit before reaching it), or a source state the keyboard context could
#   not reproduce.
# * None: no keyboard verdict (keyboard_ok is None).
KbEvidence = Literal["activated", "tab_order", "inferred"]
KbReach = Literal["activated", "tab_order", "inferred", "unreachable", "unknown"]
# A state's function for keyboard users, after the verdicts (coverage.function_status): "usable" (keyboard-reachable,
# and no confirmed barrier on it or on anything opened on it; not a claim that everything on it was tested),
# "has_barriers" (keyboard-reachable, with a confirmed barrier on it), "unreachable", "unknown" (reach not established).
FunctionStatus = Literal["usable", "has_barriers", "unreachable", "unknown"]
# Evidence order: a state reached by stronger evidence is reported at that level.
KB_EVIDENCE_ORDER: tuple[str, ...] = ("activated", "tab_order", "inferred")


def edge_kb_evidence(e: Any) -> str | None:
    """The evidence behind an edge's keyboard verdict (an Edge or its dict). A verdict with no recorded evidence (a
    graph saved before the field existed) is "inferred": not shown to rest on an observed key press."""
    ok = e.get("keyboard_ok") if isinstance(e, dict) else e.keyboard_ok
    if ok is None:
        return None
    ev = e.get("kb_evidence") if isinstance(e, dict) else e.kb_evidence
    return ev if ev in KB_EVIDENCE_ORDER else "inferred"


class GraphControl(BaseModel):
    fp: str
    role: str
    label: str
    href: str | None = None
    inner_href: str | None = None  # a non-link control's one inner link (Phase 8d)
    keyboard_reachable: bool | None = None


class StateNode(BaseModel):
    id: str
    url: str
    path: str
    title: str = ""
    depth: int = 0
    parent: str | None = None
    reveal_fp: str | None = None  # last in-page control used (from the page state) to reach this state
    reveal_label: str | None = None
    reveal_how: Literal["click", "hover"] | None = None
    reveal_depth: int = 0  # number of in-page interactions from the page state (nested dialogs/menus)
    fingerprint: str = ""
    # Candidate controls on this state: how many, how many have pointer evidence only, how many were probed,
    # how many showed a verified effect when probed.
    candidates: dict[str, int] = Field(default_factory=dict)
    observation: str = ""
    controls: list[GraphControl] = Field(default_factory=list)
    headings: list[str] = Field(default_factory=list)
    forms: int = 0
    dialogs: int = 0
    tab_stops: int = 0
    tab_outcome: str = ""
    # Elements whose native title says what the page shows nowhere else (fp, label, title, main): hover-only words
    # (Phase 8f).
    title_tips: list[dict[str, Any]] = Field(default_factory=list)
    keyboard_reached: bool | None = None  # reachable from the start via keyboard-operable edges
    # How the keyboard reaches it (set by finalize, from the crawl as observed): "activated" (through edges a key press
    # was observed to operate; the start page, loaded by its address, counts here), "tab_order" (only when native
    # links reached by Tab but never pressed are counted too), "inferred" (only when edges judged by a rule, not an
    # observation, are counted), "unreachable" (a keyboard check failed on every way in), "unknown" (reached only
    # through edges whose keyboard check was not made, or not reached at all).
    kb_reach: KbReach | None = None
    # Whether what is on the state works for keyboard users, known only after the verdicts: set by
    # coverage.function_status (annotate=True), None until then. See FunctionStatus.
    function_status: FunctionStatus | None = None
    pointer_reached: bool = True


class Edge(BaseModel):
    id: str
    source: str
    target: str | None = None
    target_url: str | None = None
    kind: Literal["navigate", "reveal", "effect"]
    how: Literal["click", "hover"] = "click"
    control_fp: str
    label: str
    role: str
    pointer_ok: bool = True
    keyboard_reachable: bool | None = None
    keyboard_ok: bool | None = None
    kb_evidence: KbEvidence | None = None  # what keyboard_ok rests on (see KbEvidence above)
    note: str = ""
    # What the pointer action made visible (Phase 8): a text line that appeared, or one now shown more often
    # (effect_more). Kept only when the keyboard check failed and the line did not appear without the action.
    effect_text: str | None = None
    effect_more: bool = False
    effect_base: int = 0  # how often the line was shown before the action (for effect_more)
    # A line the action took away (a lightbox closed, a section collapsed), when it showed nothing new (Phase 8e).
    effect_gone: str | None = None
    # Used again, the control took back what it showed (effect_text no longer shown): a toggle (Phase 8e).
    toggles_back: bool = False
    # The element a pointer effect un-hid to show its words (Phase 9): the same hidden element shown by a key is the
    # same outcome even worded for the keyboard ("keyboard focus tooltip" for "mouse click tooltip").
    effect_box: str | None = None
    # "pointer": the keyboard cannot open the state this control is in, so the state was set up with the pointer
    # and the control itself then tested with the keyboard alone (its own barrier, or only a dependent).
    kb_setup: str | None = None
    # Check boxes / radio buttons the pointer action checked or cleared: {fp: checked after}. The keyboard must do the same.
    effect_checked: dict[str, bool] | None = None
    effect_lines: list[str] = Field(default_factory=list)  # every new line a hover reveal showed (Phase 8e)
    # An outcome outside the document (Phase 8d): the click opened a window or showed a dialog ("window:<path>",
    # "window", "dialog"; see CompletionCondition.event).
    effect_event: str | None = None
    # The links a reveal showed, [address, text] (Phase 9): its navigation goals, for the whole-site route search.
    revealed_links: list[list[str]] = Field(default_factory=list)
    # The controls a reveal made visible (Phase 9b): judged even when the reveal opened no new state.
    shown_fps: list[str] = Field(default_factory=list)


class GraphWorkflow(BaseModel):
    id: str
    name: str
    state: str
    verdict: str | None = None
    run_id: str | None = None


class AccessibilityGraph(BaseModel):
    start_url: str
    states: list[StateNode] = Field(default_factory=list)
    edges: list[Edge] = Field(default_factory=list)
    workflows: list[GraphWorkflow] = Field(default_factory=list)
    limits: dict[str, Any] = Field(default_factory=dict)
    truncated: bool = False
    stats: dict[str, Any] = Field(default_factory=dict)
    # Branches the crawler saw but did not explore, with the reason (budget, commit guard, deny list, ...).
    unexplored: list[dict[str, Any]] = Field(default_factory=list)

    def state(self, sid: str) -> StateNode | None:
        return next((s for s in self.states if s.id == sid), None)

    def out_edges(self, sid: str) -> list[Edge]:
        return [e for e in self.edges if e.source == sid and e.target]

    def reachable(self, keyboard: bool, start: str = "S0", untested_ok: bool = False,
                  evidence: tuple[str, ...] | None = None) -> dict[str, list[Edge]]:
        """BFS from `start`; returns state id -> path of edges. keyboard=True follows only keyboard_ok edges
        (and, with untested_ok, edges whose keyboard check was not made); with `evidence`, only keyboard_ok edges whose
        kb_evidence is one of those (see edge_kb_evidence)."""
        paths: dict[str, list[Edge]] = {start: []}
        queue = deque([start])
        while queue:
            sid = queue.popleft()
            for e in self.out_edges(sid):
                if keyboard and not (e.keyboard_ok is True or (untested_ok and e.keyboard_ok is None)):
                    continue
                if keyboard and evidence is not None and e.keyboard_ok is True and edge_kb_evidence(e) not in evidence:
                    continue
                if not keyboard and not e.pointer_ok:
                    continue
                if e.target not in paths:
                    paths[e.target] = paths[sid] + [e]
                    queue.append(e.target)
        return paths

    def finalize(self) -> None:
        if not self.states:
            return
        kb = self.reachable(keyboard=True)
        ptr = self.reachable(keyboard=False)
        # A state is keyboard-unreachable only when a keyboard check failed on every way in; one reached only
        # through an untested edge is unknown, not unreachable.
        kb_maybe = self.reachable(keyboard=True, untested_ok=True)
        # Activated vs Tab order vs inferred (separately from the existing statistics, whose meaning is unchanged).
        by_act = self.reachable(keyboard=True, evidence=("activated",))
        by_tab = self.reachable(keyboard=True, evidence=("activated", "tab_order"))
        for s in self.states:
            s.keyboard_reached = s.id in kb
            s.pointer_reached = s.id in ptr
            s.kb_reach = ("activated" if s.id in by_act else "tab_order" if s.id in by_tab else "inferred" if s.id in kb
                          else "unreachable" if s.id in ptr and s.id not in kb_maybe else "unknown")
        tested = [e for e in self.edges if e.keyboard_ok is not None]
        self.stats = {
            "states": len(self.states),
            "pages": len([s for s in self.states if s.reveal_fp is None]),
            "edges": len(self.edges),
            "pointer_reachable_states": len(ptr),
            "keyboard_reachable_states": len(kb),
            "keyboard_unreachable_states": [s.id for s in self.states if s.id in ptr and s.id not in kb_maybe],
            "edges_keyboard_ok": len([e for e in tested if e.keyboard_ok]),
            "edges_keyboard_failed": len([e for e in tested if not e.keyboard_ok]),
            "tab_stops_total": sum(s.tab_stops for s in self.states),
            "pointer_only_controls": sum(s.candidates.get("pointer_only", 0) for s in self.states),
            "pointer_only_keyboard_failed": len([e for e in tested if not e.keyboard_ok and e.kind == "effect"]),
            "hover_edges": len([e for e in self.edges if e.how == "hover"]),
        }
        pages = [s for s in self.states if s.reveal_fp is None]
        self.stats.update({
            # Pages (states with no in-page step, as "pages") the keyboard reaches through observed key presses only.
            "pages_reached_by_activation": len([s for s in pages if s.kb_reach == "activated"]),
            # Pages the keyboard reaches only when native links in the Tab order that were never pressed (tab_order),
            # or edges judged by a rule (inferred), are counted.
            "pages_reached_by_tab_order_only": len([s for s in pages if s.kb_reach in ("tab_order", "inferred")]),
            # The same two for every state (pages plus menus, dialogs and panels opened on them).
            "states_reached_by_activation": len([s for s in self.states if s.kb_reach == "activated"]),
            "states_reached_by_tab_order_only": len([s for s in self.states if s.kb_reach in ("tab_order", "inferred")]),
            "kb_reach_counts": {k: len([s for s in self.states if s.kb_reach == k])
                                for k in ("activated", "tab_order", "inferred", "unreachable", "unknown")},
            "edges_by_kb_evidence": {k: len([e for e in self.edges if edge_kb_evidence(e) == k]) for k in KB_EVIDENCE_ORDER},
        })
        cand = sum(s.candidates.get("total", 0) for s in self.states)
        probed = sum(s.candidates.get("probed", 0) for s in self.states)
        self.stats["coverage"] = {
            "candidates": cand,
            "probed": probed,
            "probed_ratio": round(probed / cand, 3) if cand else None,
            "unexplored_branches": len(self.unexplored),
            "truncated": self.truncated,
        }
