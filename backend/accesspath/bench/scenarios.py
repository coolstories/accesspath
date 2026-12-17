"""Benchmark scenario loading.

Task files (benchmark/scenarios/*.yaml) contain only what an agent may know. Ground truth
lives in benchmark/ground_truth.yaml and is loaded by a separate function used solely by the
evaluation harness and the UI's results view; it is never passed to agents or the analyzer.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

from accesspath.config import BENCHMARK_DIR, get_settings
from accesspath.models import CompletionCondition, TaskDefinition, TaskStep


class Scenario(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    title: str
    workflow: str
    objective: str
    variants: list[str] = Field(min_length=1)
    steps: list[TaskStep]
    completion: CompletionCondition
    inputs: dict[str, str] = Field(default_factory=dict)
    max_duration_s: float = 90.0

    def path(self, variant: str) -> str:
        return f"/sites/{self.id}/{variant}"

    def task(self, variant: str, origin: str | None = None) -> TaskDefinition:
        if variant not in self.variants:
            raise KeyError(f"scenario {self.id} has no variant {variant!r}")
        base = origin or get_settings().bench_origin
        return TaskDefinition(
            id=self.id,
            title=self.title,
            workflow=self.workflow,
            objective=self.objective,
            start_url=f"{base}{self.path(variant)}",
            steps=self.steps,
            inputs=self.inputs,
            allowed_origins=[base],
            allowed_path_prefix=f"/sites/{self.id}/",
            completion=self.completion,
            max_duration_s=self.max_duration_s,
        )


class VariantTruth(BaseModel):
    model_config = ConfigDict(extra="forbid")
    keyboard_blocker: bool
    standard_completes: bool = True
    culprit: str | None = None  # CSS selector of the element responsible for the issue / key widget
    issues: list[str] = Field(default_factory=list)  # non-blocking issue kinds expected


class GroundTruth(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    category: Literal["keyboard_trap", "inaccessible_control", "modal_dialog", "focus_management", "form_datepicker", "accessible_control"]
    split: Literal["dev", "heldout"]
    issue: str
    wcag: list[str] = Field(default_factory=list)
    variants: dict[str, VariantTruth]


def scenarios_dir() -> Path:
    return BENCHMARK_DIR / "scenarios"


@lru_cache(maxsize=1)
def load_scenarios() -> dict[str, Scenario]:
    out: dict[str, Scenario] = {}
    for path in sorted(scenarios_dir().glob("*.yaml")):
        data: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8"))
        sc = Scenario.model_validate(data)
        if sc.id != path.stem:
            raise ValueError(f"{path.name}: id {sc.id!r} does not match file name")
        out[sc.id] = sc
    return out


@lru_cache(maxsize=1)
def load_ground_truth() -> dict[str, GroundTruth]:
    """Evaluator/harness only. Never pass the result to an agent."""
    path = BENCHMARK_DIR / "ground_truth.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    out = {}
    for sid, entry in data.items():
        gt = GroundTruth.model_validate({"id": sid, **entry})
        out[sid] = gt
    return out


def clear_caches() -> None:
    load_scenarios.cache_clear()
    load_ground_truth.cache_clear()
