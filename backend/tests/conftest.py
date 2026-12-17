"""Shared fixtures. Tests use their own data directory and ports so they never touch a dev instance."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

_TMP = Path(tempfile.mkdtemp(prefix="accesspath-test-"))
os.environ["ACCESSPATH_DATA_DIR"] = str(_TMP)
os.environ.setdefault("ACCESSPATH_BENCH_PORT", "8796")
os.environ.setdefault("ACCESSPATH_API_PORT", "8795")
os.environ["ACCESSPATH_LLM_PROVIDER"] = "none"
os.environ["ACCESSPATH_ALLOWED_HOSTS"] = "testserver"
os.environ.pop("ACCESSPATH_AUTHORIZED_ORIGINS", None)

import pytest  # noqa: E402

from accesspath.config import Settings, set_settings  # noqa: E402

set_settings(Settings())


@pytest.fixture(scope="session")
def bench_server():
    from accesspath.bench.server import BenchServer
    from accesspath.config import get_settings

    s = get_settings()
    server = BenchServer(s.bench_host, s.bench_port).start()
    yield server
    server.stop()


@pytest.fixture(scope="session")
async def browser_manager():
    from accesspath.browser.session import get_browser_manager

    manager = get_browser_manager()
    yield manager
    await manager.close()


@pytest.fixture
def tmp_artifacts(tmp_path: Path) -> Path:
    return tmp_path / "artifacts"
