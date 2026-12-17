"""Repair transforms (validated data only, sandboxed) and generated regression tests."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from accesspath.analysis.regression import generate_regression_test
from accesspath.bench.scenarios import load_scenarios
from accesspath.config import get_settings
from accesspath.orchestrator import run_differential
from accesspath.repair.transforms import RepairSpecError, overlay_script, validate_spec

# ------------------------------------------------------------------ spec validation (no browser)


@pytest.mark.parametrize("spec", [
    {"transform": "eval_js", "selector": "#a"},
    {"transform": "make_button", "selector": "#a{}"},
    {"transform": "make_button", "selector": "javascript:alert(1)"},
    {"transform": "make_button", "selector": "x" * 201},
    {"transform": "make_button", "selector": "#a", "params": {"label": "<img src=x onerror=alert(1)>"}},
    {"transform": "escape_closes", "selector": "#a", "params": {"close_selector": "</script><script>alert(1)"}},
])
def test_invalid_specs_rejected(spec) -> None:
    with pytest.raises(RepairSpecError):
        validate_spec(spec)


def test_unknown_params_dropped_and_values_embedded_as_json() -> None:
    spec = validate_spec({"transform": "make_button", "selector": "button[title=\"x\"]", "params": {"label": "Go", "code": "alert(1)"}})
    assert spec == {"transform": "make_button", "selector": "button[title=\"x\"]", "params": {"label": "Go"}}
    js = overlay_script([spec])
    assert 'const CONFIG = [{"transform": "make_button", "selector": "button[title=\\"x\\"]", "params": {"label": "Go"}}];' in js
    assert "alert(1)" not in js


# ------------------------------------------------------------------ browser checks


@pytest.mark.browser
async def test_selector_with_quotes_cannot_break_out_of_the_config(bench_server, browser_manager) -> None:
    from accesspath.browser.session import authorized_origins

    spec = validate_spec({"transform": "make_button", "selector": "#x\"]);window.__pwned=1;//"})
    s = get_settings()
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True,
                                                init_scripts=[overlay_script([spec])]) as (_c, page, _l):
        await page.goto(f"{s.bench_origin}/sites/portal-clinic/home")
        assert await page.evaluate("window.__pwned === undefined")


@pytest.mark.browser
async def test_overlay_repairs_div_button_in_sandbox(bench_server, browser_manager, tmp_artifacts) -> None:
    task = load_scenarios()["ctrl-div-button-registration"].task("broken")
    broken = await run_differential(task, screenshots="none", artifacts_root=tmp_artifacts)
    assert broken.verdict == "barrier_confirmed"
    overlay = overlay_script([{"transform": "make_button", "selector": "#create", "params": {}}])
    repaired = await run_differential(task, screenshots="none", artifacts_root=tmp_artifacts, init_scripts=[overlay])
    assert repaired.verdict == "no_barrier", repaired.verdict_reason
    # The overlay lives only in the sandbox contexts: the page itself is unchanged.
    again = await run_differential(task, screenshots="none", artifacts_root=tmp_artifacts)
    assert again.verdict == "barrier_confirmed"


@pytest.mark.browser
@pytest.mark.parametrize("scenario,spec", [
    ("ctrl-span-checkbox-library", {"transform": "make_checkbox", "selector": "#agree", "params": {}}),
    ("trap-rich-text-notes", {"transform": "release_focus_trap", "selector": "#notes", "params": {}}),
])
async def test_overlay_repairs_other_barrier_kinds(bench_server, browser_manager, tmp_artifacts, scenario, spec) -> None:
    task = load_scenarios()[scenario].task("broken")
    repaired = await run_differential(task, screenshots="none", artifacts_root=tmp_artifacts, init_scripts=[overlay_script([spec])])
    assert repaired.verdict == "no_barrier", repaired.verdict_reason


@pytest.mark.browser
async def test_wrong_transform_is_not_verified(bench_server, browser_manager, tmp_artifacts) -> None:
    task = load_scenarios()["ctrl-div-button-registration"].task("broken")
    overlay = overlay_script([{"transform": "editable_date", "selector": "#create", "params": {}}])
    repaired = await run_differential(task, screenshots="none", artifacts_root=tmp_artifacts, init_scripts=[overlay])
    assert repaired.verdict == "barrier_confirmed"


def _run_generated(path: Path, url: str) -> int:
    env = {**os.environ, "ACCESSPATH_TARGET_URL": url}
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "addopts=", str(path)],
                          cwd=path.parent, env=env, capture_output=True, text=True, timeout=180)
    return proc.returncode


@pytest.mark.browser
@pytest.mark.parametrize("scenario,kind", [
    ("ctrl-div-button-registration", "unreachable"),
    ("trap-rich-text-notes", "trap"),
    ("ctrl-span-checkbox-library", None),
])
async def test_generated_regression_test_fails_on_broken_and_passes_on_fixed(bench_server, browser_manager, tmp_artifacts,
                                                                             tmp_path, scenario, kind) -> None:
    sc = load_scenarios()[scenario]
    report = await run_differential(sc.task("broken"), screenshots="none", artifacts_root=tmp_artifacts)
    assert report.verdict == "barrier_confirmed"
    gen = generate_regression_test(report, sc.title)
    assert gen is not None
    if kind:
        assert gen["kind"] == kind
    path = tmp_path / gen["filename"]
    path.write_text(gen["code"])
    origin = get_settings().bench_origin
    assert _run_generated(path, origin + sc.path("broken")) == 1, "test should fail while the barrier exists"
    assert _run_generated(path, origin + sc.path("fixed")) == 0, "test should pass once the barrier is fixed"
