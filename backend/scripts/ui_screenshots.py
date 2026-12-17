"""Capture UI screenshots of a recorded exploration (no model calls).

Usage (from backend/):  PYTHONPATH=. .venv/bin/python scripts/ui_screenshots.py <report.json> <portal-id> <out-dir>

The exploration result is taken from a benchmark report (development data), stored in a temporary data dir, and the
real server (API + built UI) is started on its own ports. Only local synthetic pages are shown.
"""

from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx
from playwright.async_api import async_playwright

API_PORT, BENCH_PORT = 8841, 8842
BACKEND = Path(__file__).resolve().parents[1]


def seed(data_dir: Path, report: Path, portal: str) -> str:
    from accesspath.storage import Store

    rep = json.loads(report.read_text())
    e = next(x for x in rep["explorations"] if x["portal"] == portal)
    eid = e.get("exploration_id") or e["result"].get("id") or f"shot-{portal}"
    store = Store(data_dir / "accesspath.db")
    store.create_exploration(eid, e["result"].get("start_url") or e.get("start", ""), {})
    store.update_exploration(eid, status="finished", phase="done", result=e["result"], finished_at=time.time())
    return eid


async def shoot(base: str, eid: str, out: Path) -> list[str]:
    files = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        page = await b.new_page(viewport={"width": 1400, "height": 1000})
        await page.goto(base + f"/#/explorations/{eid}")
        await page.wait_for_selector("text=Impact on keyboard-only users", timeout=20000)
        await asyncio.sleep(0.5)
        for name in ("Overview", "Accessibility graph", "Workflows", "Repairs", "Coverage", "AI calls"):
            tab = page.get_by_role("tab", name=name, exact=False).first
            if await tab.count():
                await tab.click()
                await asyncio.sleep(0.4)
            f = out / f"exploration-{name.lower().replace(' ', '-')}.png"
            await page.screenshot(path=str(f), full_page=True)
            files.append(f.name)
        await b.close()
    return files


def main() -> None:
    report, portal, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp)
        os.environ["ACCESSPATH_DATA_DIR"] = str(data)
        eid = seed(data, report, portal)
        env = {**os.environ, "ACCESSPATH_API_PORT": str(API_PORT), "ACCESSPATH_BENCH_PORT": str(BENCH_PORT),
               "ACCESSPATH_DATA_DIR": str(data), "PYTHONPATH": str(BACKEND)}
        proc = subprocess.Popen([sys.executable, "-m", "accesspath.cli", "serve"], cwd=BACKEND, env=env,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        base = f"http://127.0.0.1:{API_PORT}"
        try:
            for _ in range(100):
                try:
                    if httpx.get(base + "/api/health", timeout=1).status_code == 200:
                        break
                except httpx.HTTPError:
                    time.sleep(0.3)
            print("\n".join(asyncio.run(shoot(base, eid, out))))
        finally:
            proc.terminate()
            proc.wait(timeout=15)


if __name__ == "__main__":
    main()
