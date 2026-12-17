"""Differential verdicts on the development scenarios, checked against ground truth.

Only dev-split scenarios are asserted here. Held-out scenarios are evaluated by the benchmark
harness, never by a pass/fail test, so they cannot drive tuning (see DEVELOPMENT_LOG.md).
"""

from __future__ import annotations

import asyncio

import pytest

from accesspath.analysis.retest import compare
from accesspath.bench.scenarios import load_ground_truth, load_scenarios
from accesspath.models import DifferentialReport
from accesspath.orchestrator import run_differential

pytestmark = [pytest.mark.browser]

REQUIRED_FINDING_FIELDS = ("title", "severity", "confidence", "expected", "observed", "remediation")

DEV_CASES = [(sid, v) for sid, gt in sorted(load_ground_truth().items()) if gt.split == "dev" for v in gt.variants]

_cache: dict[tuple[str, str], DifferentialReport] = {}
_lock = asyncio.Lock()


async def _report(sid: str, variant: str) -> DifferentialReport:
    async with _lock:
        if (sid, variant) not in _cache:
            _cache[(sid, variant)] = await run_differential(load_scenarios()[sid].task(variant), variant=variant,
                                                            scenario_id=sid, screenshots="failures", axe=True)
        return _cache[(sid, variant)]


@pytest.mark.parametrize("sid,variant", DEV_CASES, ids=[f"{s}:{v}" for s, v in DEV_CASES])
async def test_dev_case_verdict(bench_server, browser_manager, sid: str, variant: str) -> None:
    truth = load_ground_truth()[sid].variants[variant]
    report = await _report(sid, variant)
    expected = "barrier_confirmed" if truth.keyboard_blocker else "no_barrier"
    assert report.verdict == expected, report.verdict_reason
    # The standard agent's outcome is independently verified in every dev case.
    assert report.standard.verification and report.standard.verification.verified is True
    kinds = {f.kind for f in report.findings}
    for issue in truth.issues:
        assert issue in kinds
    if not truth.keyboard_blocker:
        assert not any(f.blocking for f in report.findings), "false-positive blocking finding on a passable case"
    else:
        blocking = [f for f in report.findings if f.blocking]
        assert len(blocking) == 1
        f = blocking[0]
        for name in REQUIRED_FINDING_FIELDS:
            assert getattr(f, name), f"finding field {name} is empty"
        assert f.wcag and all(w.url.startswith("https://www.w3.org/") for w in f.wcag)
        assert f.reproduction and f.evidence and f.element
        assert f.source == "automated-observation"
        assert report.first_divergence is not None


async def test_retest_verifies_fix_and_detects_unfixed(bench_server, browser_manager) -> None:
    sid = "ctrl-span-checkbox-library"
    original = await _report(sid, "broken")
    repro = await run_differential(load_scenarios()[sid].task("broken"), variant="broken", scenario_id=sid,
                                   screenshots="none", axe=False)
    fixed = await _report(sid, "fixed")
    ok = compare(original, repro, fixed)
    assert ok["barrier_reproduced"] and ok["barrier_resolved"] and ok["verified_fix"] and not ok["regressions"]
    # "Repairing" with the unchanged broken page must not be reported as a verified fix.
    not_fixed = compare(original, repro, repro)
    assert not not_fixed["verified_fix"] and not not_fixed["barrier_resolved"]


async def test_retest_reports_regression(bench_server, browser_manager) -> None:
    """An accessible baseline 'repaired' into a broken page is a regression, not a fix."""
    good = await _report("ctrl-div-button-registration", "fixed")
    bad = await _report("ctrl-div-button-registration", "broken")
    result = compare(good, good, bad)
    assert not result["verified_fix"]
    assert result["new_barriers"] or result["regressions"]
