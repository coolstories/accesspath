"""Ground-truth labels must never reach agents, the planner or the analyzer."""

from __future__ import annotations

from pathlib import Path

import pytest

import accesspath
from accesspath.bench.scenarios import load_ground_truth, load_scenarios
from accesspath.models import TaskDefinition

PKG = Path(accesspath.__file__).parent
# Modules on the agent / decision path. They may not mention ground truth at all.
DECISION_PATH = ["agents", "browser", "planner", "analysis", "verify", "llm", "targeting.py", "orchestrator.py",
                 "explore", "repair"]


@pytest.mark.parametrize("rel", DECISION_PATH)
def test_decision_path_never_reads_ground_truth(rel: str) -> None:
    target = PKG / rel
    files = [target] if target.is_file() else sorted(target.rglob("*.py"))
    for f in files:
        text = f.read_text()
        for forbidden in ("ground_truth", "load_ground_truth", "keyboard_blocker", "heldout", "explore_truth", "workflow_pages"):
            assert forbidden not in text, f"{f.relative_to(PKG)} references {forbidden}"


def test_task_definition_has_no_label_fields() -> None:
    fields = set(TaskDefinition.model_fields)
    assert not fields & {"category", "keyboard_blocker", "culprit", "issue", "split", "wcag"}


def test_every_scenario_has_ground_truth_and_vice_versa() -> None:
    scenarios, truth = load_scenarios(), load_ground_truth()
    assert set(scenarios) == set(truth)
    for sid, sc in scenarios.items():
        assert set(sc.variants) == set(truth[sid].variants), sid


def test_scenario_yaml_contains_no_labels() -> None:
    from accesspath.bench.scenarios import scenarios_dir

    for path in scenarios_dir().glob("*.yaml"):
        text = path.read_text()
        for forbidden in ("keyboard_blocker", "culprit", "ground_truth", "barrier"):
            assert forbidden not in text, f"{path.name} contains {forbidden}"


def test_scenario_pages_contain_no_labels() -> None:
    from accesspath.config import BENCHMARK_DIR

    for page in (BENCHMARK_DIR / "sites").glob("*/*.html"):
        text = page.read_text().lower()
        for forbidden in ("keyboard_blocker", "ground truth", "broken variant", "inaccessible"):
            assert forbidden not in text, f"{page} contains {forbidden!r}"
