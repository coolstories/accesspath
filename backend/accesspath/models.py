"""Typed schemas shared across AccessPath components.

Three families live here:
* Task definitions (what the user wants to accomplish). Agents only ever see these.
* Actions (the only way an agent can affect a browser). Validated before execution.
* Traces, findings and reports (what was observed and concluded).
"""

from __future__ import annotations

import re
import time
from enum import Enum
from typing import Annotated, Any, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, field_validator

# --------------------------------------------------------------------------------------
# Task definitions
# --------------------------------------------------------------------------------------

StepKind = Literal["fill", "select", "choose", "check", "set_date", "set_range", "activate", "drag", "hover", "point", "press"]


class TaskStep(BaseModel):
    """One semantic milestone. Targets are described by the text a sighted user sees."""

    model_config = ConfigDict(extra="forbid")

    action: StepKind
    target: str = Field(min_length=1, max_length=200)
    value: str | None = Field(default=None, max_length=500)
    milestone: str | None = Field(default=None, max_length=200)
    # Perceivable text around the target (its set, legend or caption) that tells same-named controls apart.
    context: str | None = Field(default=None, max_length=120)
    # What the step achieved when a mouse user performed it: a perceivable control and the value it ended with.
    # Lets the keyboard agent reach the same result through an equivalent control.
    effect: dict[str, str] | None = None
    # Phase 5: every perceivable value the mouse user's step changed ({"kind": field|radio|check|range, "label", "value"}),
    # set by the orchestrator only for the equivalence re-run after a confirmed barrier.
    effect_set: list[dict[str, str]] | None = None
    # Phase 5 grounded identifier: the element (fp) the operator or discovery acted on. Both agents use it ONLY to break
    # ties among elements whose visible text matches the target equally well; text and context stay primary, and the
    # keyboard agent must still reach it with keys. A stale anchor (not among the matches) is ignored.
    anchor: str | None = Field(default=None, max_length=400)
    # The same, for a drag step's destination (`value`), e.g. a drop area with no text of its own.
    value_anchor: str | None = Field(default=None, max_length=400)

    def label(self) -> str:
        if self.milestone:
            return self.milestone
        where = f" in '{self.context}'" if self.context else ""
        if self.value is not None:
            return f"{self.action} '{self.target}'{where} = '{self.value}'"
        return f"{self.action} '{self.target}'{where}"


class CompletionCondition(BaseModel):
    """Independent, deterministic success criteria. All provided conditions must hold."""

    model_config = ConfigDict(extra="forbid")

    server_state: dict[str, str] | None = None
    # A same-origin state-changing request answered with 2xx was observed (e.g. a form submission).
    submission: bool | None = None
    text_present: str | None = Field(default=None, max_length=300)
    # Text shown when the task began that must be gone at the end (a filter that narrows a list hides the rest).
    text_absent: str | None = Field(default=None, max_length=300)
    # A state outcome with nothing to submit or type (Phase 7): the text occurs MORE times on the final page than on the
    # page when the task began (a row, item or traveller added). Counted on the visible text, so hidden templates do
    # not count.
    text_more: str | None = Field(default=None, max_length=300)
    url_pattern: str | None = Field(default=None, max_length=300)
    # With text_present (Phase 8c): the result line was a tooltip's (an element with role=tooltip, or one a control
    # names with aria-describedby/aria-labelledby). That element shown, with any text, is the outcome: pages word a
    # tooltip differently for focus and for the mouse.
    shown_in: str | None = Field(default=None, max_length=400)
    # An outcome outside the page's own document (Phase 8d): "window:<path>" = the page opened a window at that path;
    # "dialog" = it showed an alert/confirm/prompt (its wording is not compared: pages word it per input method).
    event: str | None = Field(default=None, max_length=300)
    # With text_present (Phase 8f): the text is an element's native `title`, which the browser shows as a tooltip while
    # the pointer rests on that element, and never for keyboard focus. The element (its fingerprint): when the run ends
    # with the pointer on it and its title still the text, the text counts as shown; otherwise only the page's own
    # rendering of it does (a scripted tooltip that copies the title for focus too).
    native_title: str | None = Field(default=None, max_length=400)

    @field_validator("url_pattern")
    @classmethod
    def _valid_regex(cls, value: str | None) -> str | None:
        if value is not None:
            re.compile(value)
        return value

    def is_empty(self) -> bool:
        return not (self.server_state or self.submission or self.text_present or self.text_absent or self.text_more
                    or self.url_pattern or self.event)


PlannerMode = Literal["deterministic", "ai", "mock"]


class TaskDefinition(BaseModel):
    """Structured task. Deliberately contains no ground-truth accessibility labels."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{1,80}$")
    title: str = Field(max_length=200)
    workflow: str = Field(default="custom", max_length=100)
    objective: str = Field(max_length=1000)
    start_url: str = Field(max_length=2000)
    steps: list[TaskStep] = Field(min_length=1, max_length=40)
    inputs: dict[str, str] = Field(default_factory=dict)
    allowed_origins: list[str] = Field(default_factory=list)
    allowed_path_prefix: str | None = None
    completion: CompletionCondition | None = None
    max_duration_s: float = Field(default=90.0, gt=0, le=600)
    planner: PlannerMode = "deterministic"
    # Names a sighted user would read off the screen for controls that expose no text (element fingerprint ->
    # label), produced by visual analysis during exploration. Applied to what BOTH agents perceive.
    visual_labels: dict[str, str] = Field(default_factory=dict, max_length=60)


# --------------------------------------------------------------------------------------
# Actions
# --------------------------------------------------------------------------------------


class PressKey(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["press"] = "press"
    key: str = Field(min_length=1, max_length=40)


class TypeText(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["type"] = "type"
    text: str = Field(min_length=1, max_length=500)


class MouseClick(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["click"] = "click"
    x: float = Field(ge=0, le=10000)
    y: float = Field(ge=0, le=10000)
    button: Literal["left", "right"] = "left"   # right: open the page's context menu
    click_count: int = Field(default=1, ge=1, le=2)  # 2: double-click


class MouseMove(BaseModel):
    """Move the pointer (hover) without pressing a button."""

    model_config = ConfigDict(extra="forbid")
    kind: Literal["move"] = "move"
    x: float = Field(ge=0, le=10000)
    y: float = Field(ge=0, le=10000)
    # Intermediate pointer events on the way. 1 = straight onto the target (no events over what lies in between), as
    # a person does when moving from a menu trigger into the menu it opened.
    steps: int = Field(default=4, ge=1, le=20)


class MouseDrag(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["drag"] = "drag"
    x1: float = Field(ge=0, le=10000)
    y1: float = Field(ge=0, le=10000)
    x2: float = Field(ge=0, le=10000)
    y2: float = Field(ge=0, le=10000)
    steps: int = Field(default=12, ge=1, le=60)
    hold_ms: int = Field(default=0, ge=0, le=1500)  # press and hold before moving (long-press drag libraries)


class Scroll(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["scroll"] = "scroll"
    dy: float = Field(ge=-5000, le=5000)


class Wait(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["wait"] = "wait"
    ms: int = Field(ge=0, le=5000)


Action = Annotated[Union[PressKey, TypeText, MouseClick, MouseMove, MouseDrag, Scroll, Wait], Field(discriminator="kind")]


class ActionRecord(BaseModel):
    seq: int
    t: float  # seconds since run start
    action: dict[str, Any]
    allowed: bool
    denied_reason: str | None = None
    duration_ms: float = 0.0
    step_index: int | None = None
    focus_after: str | None = None
    focus_label: str | None = None
    url_after: str | None = None


# --------------------------------------------------------------------------------------
# Observations
# --------------------------------------------------------------------------------------


class Rect(BaseModel):
    x: float
    y: float
    w: float
    h: float


class ElementDescriptor(BaseModel):
    """What can be perceived about an element (agent-visible)."""

    model_config = ConfigDict(extra="ignore")

    fp: str
    tag: str
    role: str = ""
    type: str = ""
    name: str = ""
    label_text: str = ""
    text: str = ""
    placeholder: str = ""
    title: str = ""
    description: str = ""  # a format hint the page gives for the field (aria-describedby, aria-description, pattern)
    group_label: str = ""
    value: str = ""
    checked: bool | None = None
    expanded: str | None = None
    haspopup: str | None = None
    readonly: bool = False
    disabled: bool = False
    editable: bool = False
    visible: bool = True
    # Focused but not visible itself, with focus shown on a visible label (outline or shadow its peers lack): the text
    # of that label. A hidden radio styled through its label is then not an invisible focus stop.
    focus_shown_by: str | None = None
    in_viewport: bool = True
    tabindex: int | None = None
    interactive: bool = False
    rect: Rect | None = None
    valuenow: str | None = None
    valuemin: str | None = None
    valuemax: str | None = None
    valuetext: str | None = None
    keyshortcuts: str | None = None
    activedescendant: str | None = None
    activedescendant_text: str | None = None
    selected: bool | None = None
    in_dialog: str | None = None
    # Perception beyond semantics: a name a sighted user would use when there is no accessible name,
    # the visible captions of the control's set, and pointer-interaction evidence (listeners, cursor).
    visual_label: str = ""
    group_context: str = ""
    pointer_only: bool = False
    evidence: dict[str, Any] | None = None
    # Semantic owner (Phase 5): the form control this element stands for when it is a caption, card or icon inside
    # a label or a widget (operating it with the pointer operates the owner). Empty when the element is its own control.
    owner_fp: str | None = None
    owner_role: str = ""
    owner_name: str = ""
    owner_tabindex: int | None = None
    # Not focusable, no semantic owner: the nearest focusable container holding it (Phase 8e).
    focus_owner_fp: str | None = None
    focus_owner_name: str = ""
    radio_group: str = ""  # the arrow-key group of a radio (or of this element's radio owner)

    def short(self) -> str:
        label = self.name or self.label_text or self.text or self.visual_label or self.placeholder or ""
        label = label[:60]
        role = self.role or self.tag
        return f"{role} '{label}'" if label else role


# --------------------------------------------------------------------------------------
# Traces and results
# --------------------------------------------------------------------------------------


class AgentMode(str, Enum):
    STANDARD = "standard"
    KEYBOARD = "keyboard"


class RunStatus(str, Enum):
    COMPLETED = "completed"  # verifier confirmed the completion conditions
    BLOCKED = "blocked"  # a required step failed with a recorded reason
    AGENT_FAILURE = "agent_failure"  # agent could not proceed, no barrier evidence
    AMBIGUOUS = "ambiguous"  # steps finished, verifier could not confirm success
    UNVERIFIED = "unverified"  # steps finished, no completion condition available
    APP_FAILURE = "app_failure"  # the application under test failed (HTTP error, crash)
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"


FailureKind = Literal[
    "unreachable",  # target visible but never received keyboard focus
    "trap",  # focus could not leave a region
    "no_effect",  # activation produced no observable change
    "value_not_set",  # value-setting interaction did not take effect
    "obstructed",  # an overlay prevented interaction and could not be dismissed
    "not_found",  # target not perceivable on the page at all
    "policy_denied",
    "timeout",
    "error",
]


class SweepRecord(BaseModel):
    direction: Literal["forward", "backward"]
    outcome: Literal["found", "cycle", "stuck", "limit"]
    stops: list[str] = Field(default_factory=list)  # fingerprints in visiting order ("BODY" for document)
    stop_labels: list[str] = Field(default_factory=list)
    includes_body: bool = False
    cycle: list[str] = Field(default_factory=list)
    presses: int = 0


class Frame(BaseModel):
    t: float
    step_index: int | None
    file: str
    caption: str
    focus_rect: Rect | None = None
    focus_label: str | None = None
    url: str = ""


class StepResult(BaseModel):
    index: int
    step: TaskStep
    status: Literal["ok", "failed", "skipped"]
    failure_kind: FailureKind | None = None
    message: str = ""
    started_t: float = 0.0
    ended_t: float = 0.0
    actions: int = 0
    key_presses: int = 0
    attempts: int = 1
    target: ElementDescriptor | None = None
    sweeps: list[SweepRecord] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    evidence: dict[str, Any] = Field(default_factory=dict)
    milestone_verified: bool | None = None  # independent evaluator check


class Verification(BaseModel):
    verified: bool | None  # None => no completion condition available
    checks: list[dict[str, Any]] = Field(default_factory=list)
    message: str = ""


class FocusEvent(BaseModel):
    """Non-blocking focus observations made during execution."""

    t: float
    step_index: int | None
    kind: Literal["dialog_opened_focus_outside", "focus_lost", "invisible_focus_stop"]
    detail: str
    element: ElementDescriptor | None = None


class RunTrace(BaseModel):
    run_id: str
    mode: AgentMode
    task_id: str
    start_url: str
    started_at: float = Field(default_factory=time.time)
    duration_s: float = 0.0
    status: RunStatus = RunStatus.AGENT_FAILURE
    status_reason: str = ""
    steps: list[StepResult] = Field(default_factory=list)
    actions: list[ActionRecord] = Field(default_factory=list)
    denials: list[ActionRecord] = Field(default_factory=list)
    frames: list[Frame] = Field(default_factory=list)
    focus_events: list[FocusEvent] = Field(default_factory=list)
    blocked_requests: list[str] = Field(default_factory=list)
    console_errors: list[str] = Field(default_factory=list)
    page_errors: list[str] = Field(default_factory=list)
    http_errors: list[str] = Field(default_factory=list)
    verification: Verification | None = None
    axe_states: list[dict[str, Any]] = Field(default_factory=list)
    final_url: str = ""
    submissions: list[dict[str, Any]] = Field(default_factory=list)
    # Controls visible when the run ended (input for AI failure investigation; agent-perceivable only).
    final_controls: list[dict[str, Any]] = Field(default_factory=list)
    # A run with no completion condition (an outcome-learning run): the page's text lines before and after.
    observed: dict[str, Any] | None = None
    # How much the run's time limits were scaled for a remote browser's round trips (1.0: a local browser).
    time_scale: float = 1.0

    @property
    def key_presses(self) -> int:
        return sum(1 for a in self.actions if a.allowed and a.action.get("kind") == "press")


class WcagRef(BaseModel):
    sc: str
    name: str
    level: str
    url: str


class Finding(BaseModel):
    id: str
    kind: str
    title: str
    severity: Literal["critical", "serious", "moderate", "minor"]
    confidence: Literal["high", "medium", "low"]
    blocking: bool
    task_id: str
    step_index: int | None = None
    milestone: str | None = None
    element: dict[str, Any] | None = None
    expected: str
    observed: str
    reproduction: list[str] = Field(default_factory=list)
    evidence: list[dict[str, Any]] = Field(default_factory=list)
    wcag: list[WcagRef] = Field(default_factory=list)
    remediation: str = ""
    remediation_source: Literal["rule-based", "ai-generated"] = "rule-based"
    source: Literal["automated-observation", "ai-interpretation"] = "automated-observation"
    related_axe: list[dict[str, Any]] = Field(default_factory=list)


Verdict = Literal[
    "no_barrier",  # both agents completed the task (verified)
    "barrier_confirmed",  # standard completed; keyboard blocked with corroborating evidence
    "inconclusive",  # keyboard failed without enough evidence, or other uncertainty
    "app_failure",
    "timeout",
    "unverified",  # no independent completion check available
    "cancelled",
]


class MilestoneRow(BaseModel):
    index: int
    label: str
    standard: str  # ok / failed / skipped
    keyboard: str
    standard_verified: bool | None = None
    keyboard_verified: bool | None = None


class DifferentialReport(BaseModel):
    run_id: str
    task: TaskDefinition
    variant: str | None = None
    scenario_id: str | None = None
    verdict: Verdict
    verdict_reason: str
    execution_mode: str  # deterministic / ai / mock (labelled in UI)
    standard: RunTrace
    keyboard: RunTrace
    milestones: list[MilestoneRow]
    first_divergence: dict[str, Any] | None = None
    findings: list[Finding] = Field(default_factory=list)
    axe_summary: dict[str, Any] = Field(default_factory=dict)
    metrics: dict[str, Any] = Field(default_factory=dict)
    # Phase 5 functional equivalence: set when a keyboard re-run reached the mouse user's exact outcome through other
    # controls after the first keyboard run failed; holds the original failure and the controls used.
    equivalent: dict[str, Any] | None = None
    created_at: float = Field(default_factory=time.time)
