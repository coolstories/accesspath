"""End-to-end: the real server (API + built UI + benchmark sites) driven with the keyboard only.

Also runs axe-core against AccessPath's own UI: an accessibility tool should pass its own checks.
Skipped if the frontend has not been built (cd frontend && npm run build).
"""

from __future__ import annotations

import asyncio
import os
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest
from playwright.async_api import Page, async_playwright

from accesspath.config import AXE_PATH, BACKEND_DIR, FRONTEND_DIST

# These check the original lab UI, served at /lab/ (the scan app in web/ is at /).
pytestmark = [pytest.mark.e2e, pytest.mark.browser]

API_PORT, BENCH_PORT = 8785, 8786
BASE = f"http://127.0.0.1:{API_PORT}"


FIXTURE = BACKEND_DIR.parent / "frontend" / "src" / "__tests__" / "fixtures" / "exploration-library.json"
# A recorded Phase 4 exploration (development run 5, synthetic cowork portal) with a journey map.
JOURNEY_FIXTURE = BACKEND_DIR.parent / "frontend" / "src" / "__tests__" / "fixtures" / "exploration-journey.json"


def _seed_exploration(data_dir: Path) -> None:
    """Store a real (recorded) exploration result so the exploration views can be checked without a model."""
    import json

    from accesspath.storage import Store

    store = Store(data_dir / "accesspath.db")
    for fx in (FIXTURE, JOURNEY_FIXTURE):
        rec = json.loads(fx.read_text())
        store.create_exploration(rec["id"], rec["start_url"], {})
        store.update_exploration(rec["id"], status="finished", phase="done", result=rec["result"], finished_at=rec["finished_at"])


@pytest.fixture(scope="module")
def server(tmp_path_factory):
    if not (FRONTEND_DIST / "index.html").is_file():
        pytest.skip("frontend not built")
    data_dir = tmp_path_factory.mktemp("e2e")
    _seed_exploration(data_dir)
    env = {**os.environ, "ACCESSPATH_API_PORT": str(API_PORT), "ACCESSPATH_BENCH_PORT": str(BENCH_PORT),
           "ACCESSPATH_DATA_DIR": str(data_dir), "PYTHONPATH": str(BACKEND_DIR)}
    proc = subprocess.Popen([sys.executable, "-m", "accesspath.cli", "serve"], cwd=BACKEND_DIR, env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    deadline = time.time() + 30
    while time.time() < deadline:
        try:
            if httpx.get(f"{BASE}/api/health", timeout=1).status_code == 200:
                break
        except httpx.HTTPError:
            time.sleep(0.3)
    else:
        proc.kill()
        raise RuntimeError("server did not start: " + (proc.stdout.read().decode() if proc.stdout else ""))
    yield BASE
    proc.terminate()
    proc.wait(timeout=15)


async def _axe(page: Page) -> list[tuple[str, str]]:
    await page.evaluate(Path(AXE_PATH).read_text())
    result = await page.evaluate(
        "axe.run(document, {runOnly: {type: 'tag', values: ['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa','best-practice']}})"
    )
    return [(v["id"], v["impact"], [n["target"] for n in v["nodes"][:3]]) for v in result["violations"]]


async def _tab_to(page: Page, predicate: str, limit: int = 60) -> None:
    for _ in range(limit):
        await page.keyboard.press("Tab")
        if await page.evaluate(f"(() => {{ const el = document.activeElement; return !!el && ({predicate}); }})()"):
            return
    raise AssertionError(f"could not reach element matching {predicate} with Tab")


async def test_keyboard_only_ui_flow_and_axe(server) -> None:
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1400, "height": 1000})
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        await page.goto(server + "/lab/#/test")
        await page.wait_for_selector("text=Run differential test")
        assert await _axe(page) == []

        # Skip link is the first Tab stop and moves focus to main.
        await page.keyboard.press("Tab")
        assert await page.evaluate("document.activeElement.textContent") == "Skip to content"
        await page.keyboard.press("Enter")
        assert await page.evaluate("document.activeElement.id") == "main"

        # Pick the span-checkbox scenario: filter by typing, then radio + arrow keys.
        await _tab_to(page, "el.id === 'scenario-filter'")
        await page.keyboard.type("span-checkbox")
        await _tab_to(page, "el.type === 'radio' && el.name === 'scenario'")
        assert await page.evaluate("document.activeElement.value") == "ctrl-span-checkbox-library"
        await _tab_to(page, "el.type === 'radio' && el.name === 'variant'")
        assert await page.evaluate("document.activeElement.value") == "broken"
        await _tab_to(page, "el.textContent === 'Run differential test'")
        await page.keyboard.press("Enter")
        await page.wait_for_url("**/#/runs/*")

        await page.wait_for_selector(".verdict-box", timeout=120_000)
        assert "Barrier confirmed" in await page.inner_text(".verdict-box")
        # Focus moved to main on navigation.
        assert await page.evaluate("document.activeElement.id") == "main"
        assert await _axe(page) == []

        # Operate the result tabs with arrow keys, then retest via keyboard.
        await _tab_to(page, "el.getAttribute('role') === 'tab'")
        await page.keyboard.press("End")
        assert await page.evaluate("document.activeElement.textContent") == "Retest"
        await _tab_to(page, "el.textContent.startsWith('Retest against')")
        await page.keyboard.press("Enter")
        await page.wait_for_selector("#cmp-title", timeout=180_000)
        assert "Repair verified" in await page.inner_text(".comparison")
        assert await _axe(page) == []

        for route in ("#/runs", "#/benchmark"):
            await page.goto(server + "/lab/" + route)
            await page.wait_for_selector("h1")
            await asyncio.sleep(0.3)
            assert await _axe(page) == [], route
        assert errors == []
        await browser.close()


async def test_exploration_views_keyboard_and_axe(server) -> None:
    import json

    eid = json.loads(FIXTURE.read_text())["id"]
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1400, "height": 1000})
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        await page.goto(server + "/lab/")
        await page.wait_for_selector("text=Exploration needs an LLM provider")  # tests run without a model
        await page.wait_for_selector("text=Explorations")
        assert await _axe(page) == []

        await page.goto(server + f"/lab/#/explorations/{eid}")
        await page.wait_for_selector("text=Impact on keyboard-only users")
        assert await _axe(page) == []
        # Tabs with the keyboard, then the graph: one tab stop, arrow keys move between states.
        await _tab_to(page, "el.getAttribute('role') === 'tab'")
        await page.keyboard.press("ArrowRight")
        assert await page.evaluate("document.activeElement.textContent") == "Accessibility graph"
        await _tab_to(page, "el.closest && !!el.closest('svg.graph')")
        first = await page.evaluate("document.activeElement.getAttribute('aria-label')")
        await page.keyboard.press("ArrowRight")
        second = await page.evaluate("document.activeElement.getAttribute('aria-label')")
        assert first != second and await page.evaluate("document.activeElement.getAttribute('aria-pressed')") == "true"
        assert second.split(":")[0] in await page.inner_text("#state-details-h")
        assert await _axe(page) == []
        for name in ("Workflows", "Repairs", "Coverage", "AI calls"):
            await page.get_by_role("tab", name=name, exact=False).first.click()
            await asyncio.sleep(0.2)
            assert await _axe(page) == [], name
        assert errors == []
        await browser.close()


async def test_journey_map_keyboard_and_axe(server) -> None:
    import json

    eid = json.loads(JOURNEY_FIXTURE.read_text())["id"]
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1400, "height": 1000})
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        await page.goto(server + f"/lab/#/explorations/{eid}")
        await page.wait_for_selector("svg.journey")  # the journey map is the default tab
        assert await _axe(page) == []
        # One tab stop into the map; Down goes to a child of the home page, Up returns to it.
        await _tab_to(page, "el.closest && !!el.closest('svg.journey')")
        home = await page.evaluate("document.activeElement.getAttribute('aria-label')")
        assert home.startswith("Page Home page: Works with the keyboard")
        await page.keyboard.press("ArrowDown")
        child = await page.evaluate("document.activeElement.getAttribute('aria-label')")
        assert child != home and await page.evaluate("document.activeElement.getAttribute('aria-pressed')") == "true"
        assert child.split(":")[0].split(" ", 1)[1] in await page.inner_text("#journey-details-h")
        await page.keyboard.press("ArrowUp")
        assert await page.evaluate("document.activeElement.getAttribute('aria-label')") == home
        # A blocked page shows its confirmed status and verified fix, in text.
        await page.locator("svg.journey g.j-blocked.j-page").first.click()
        details = await page.inner_text("section.state-details")
        assert "Blocked for keyboard users (confirmed)" in details and "Verified fix" in details
        assert await _axe(page) == []
        assert errors == []
        await browser.close()
