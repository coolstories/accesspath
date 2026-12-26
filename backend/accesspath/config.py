"""Runtime configuration. Values come from environment variables only; secrets are never logged."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
BACKEND_DIR = PACKAGE_DIR.parent
ROOT_DIR = BACKEND_DIR.parent
BENCHMARK_DIR = Path(os.environ.get("ACCESSPATH_BENCHMARK_DIR", ROOT_DIR / "benchmark"))
FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"  # the lab (benchmark, runs, explorations): served at /lab/
WEB_DIST = ROOT_DIR / "web" / "dist"  # the scan app: served at /
AXE_PATH = PACKAGE_DIR / "vendor" / "axe.min.js"


def load_dotenv(path: Path = ROOT_DIR / ".env") -> None:
    """Load KEY=VALUE lines from the repo's .env into os.environ without overriding existing values.

    Values are never printed or logged. Only simple KEY=VALUE lines are supported (no expansion).
    """
    if os.environ.get("ACCESSPATH_NO_DOTENV") == "1" or not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip().removeprefix("export ").strip(), value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


load_dotenv()

DEFAULT_OPENROUTER_MODEL = "deepseek/deepseek-v4.1-flash-1017"
DEFAULT_VISION_MODEL = ""  # resolved at runtime from the provider's model list when empty (see llm/vision.py)
DEFAULT_CRAWL_DENY = (r"(?i)(^|[/_\-.?=&])(log-?out|sign-?out|logoff|delete|remove|destroy|unsubscribe|deactivate|"
                      r"terminate|purge|wipe|revoke|cancel-?(account|order|subscription|membership))([/_\-.?=&]|$)")


def _default_provider() -> str:
    explicit = os.environ.get("ACCESSPATH_LLM_PROVIDER")
    if explicit:
        return explicit
    return "openrouter" if os.environ.get("OPENROUTER_API_KEY") else "none"


def _env_float(name: str) -> float | None:
    raw = os.environ.get(name, "").strip()
    return float(raw) if raw else None


def _env_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_list(name: str) -> list[str]:
    raw = os.environ.get(name, "")
    return [item.strip().rstrip("/") for item in raw.split(",") if item.strip()]


def _cloud() -> bool:
    return _env_bool("ACCESSPATH_CLOUD", False)


def _api_host() -> str:
    # A cloud host (Render) routes traffic to the container's interface: listen on every interface there.
    return os.environ.get("ACCESSPATH_API_HOST") or ("0.0.0.0" if _cloud() else "127.0.0.1")


def _api_port() -> int:
    # Render assigns the port in PORT; it is read only in cloud mode so a stray PORT never moves the local server.
    raw = os.environ.get("ACCESSPATH_API_PORT") or (os.environ.get("PORT") if _cloud() else None) or "8765"
    return int(raw)


@dataclass
class Settings:
    api_host: str = field(default_factory=_api_host)
    api_port: int = field(default_factory=_api_port)
    bench_host: str = field(default_factory=lambda: os.environ.get("ACCESSPATH_BENCH_HOST", "127.0.0.1"))
    bench_port: int = field(default_factory=lambda: int(os.environ.get("ACCESSPATH_BENCH_PORT", "8766")))
    data_dir: Path = field(
        default_factory=lambda: Path(os.environ.get("ACCESSPATH_DATA_DIR", ROOT_DIR / "data"))
    )
    headless: bool = field(default_factory=lambda: _env_bool("ACCESSPATH_HEADLESS", True))
    # A site that refuses the scan's browser may be handed to a person in a visible window (local only). Off: the
    # scan stays headless and the site is reported as refusing.
    handoff: bool = field(default_factory=lambda: _env_bool("ACCESSPATH_HANDOFF", True))
    # Extra origins (scheme://host:port) that the operator explicitly authorises for testing.
    authorized_origins: list[str] = field(default_factory=lambda: _env_list("ACCESSPATH_AUTHORIZED_ORIGINS"))
    # Live-site mode (real websites the operator does not run): the page may load its third-party resources, but no
    # state-changing request or WebSocket ever leaves the browser. A submission the person triggers is intercepted and
    # recorded as the task's outcome instead of being sent; navigation stays on the target site; robots.txt is honoured.
    live: bool = field(default_factory=lambda: _env_bool("ACCESSPATH_LIVE", False))
    # Where browsers run: "local" (Playwright Chromium on this machine, the default), "notte" (Notte-hosted Chromium over
    # CDP, browser/notte.py: proxies, CAPTCHA solving, ad blocking, recording and logging off) or "cdp" (a browser with
    # remote debugging on this machine, ACCESSPATH_CDP_URL: tests the remote path without renting one).
    browser_provider: str = field(default_factory=lambda: os.environ.get("ACCESSPATH_BROWSER_PROVIDER", "local").strip().lower())
    # LLM: the API key itself is never stored here; providers read it from the environment at call time.
    llm_provider: str = field(default_factory=_default_provider)
    llm_model: str = field(default_factory=lambda: os.environ.get("ACCESSPATH_LLM_MODEL", ""))
    llm_base_url: str = field(default_factory=lambda: os.environ.get("ACCESSPATH_LLM_BASE_URL", ""))
    # Optional local spending cap in USD for this process (the account limit is enforced by the provider).
    llm_max_usd: float | None = field(default_factory=lambda: _env_float("ACCESSPATH_LLM_MAX_USD"))
    llm_cache: bool = field(default_factory=lambda: _env_bool("ACCESSPATH_LLM_CACHE", True))
    # Vision-capable model used only to name verified interactive elements that have no derivable text.
    # Empty string disables visual naming.
    vision_model: str = field(default_factory=lambda: os.environ.get("ACCESSPATH_VISION_MODEL", DEFAULT_VISION_MODEL))
    # URLs (path + query) matching this pattern are never requested with ANY method by exploration contexts,
    # and never navigated to by agents: GET is not assumed to be safe (logout links, unsubscribe tokens, ...).
    crawl_deny: str = field(default_factory=lambda: os.environ.get("ACCESSPATH_CRAWL_DENY", DEFAULT_CRAWL_DENY))
    # Spending limit applied to an exploration when the request does not give one (USD).
    default_exploration_usd: float = field(
        default_factory=lambda: _env_float("ACCESSPATH_DEFAULT_EXPLORATION_USD") or 0.25)
    # Local API authentication (a random token stored in the data dir). Disable only for isolated test runs.
    api_auth: bool = field(default_factory=lambda: _env_bool("ACCESSPATH_API_AUTH", True))
    # Public cloud deployment (Render free, deploy/README): open access with per-person and global daily limits, Notte
    # browsers only, public start URLs only, results kept in a private Supabase Storage bucket (cloudsync.py). Off: the
    # local app as is.
    cloud: bool = field(default_factory=_cloud)
    # Owner codes (server environment only): a session that entered one is exempt from the daily limits (cloud.py).
    # Invite codes (ACCESSPATH_INVITE_CODES) are no longer read: they were handed to testers.
    owner_codes: list[str] = field(default_factory=lambda: [c for c in _env_list("ACCESSPATH_OWNER_CODES")
                                                            if len("".join(c.split())) >= 8])
    session_secret: str = field(default_factory=lambda: os.environ.get("ACCESSPATH_SESSION_SECRET", ""))
    session_days: float = field(default_factory=lambda: _env_float("ACCESSPATH_SESSION_DAYS") or 7.0)
    boot_origin: str = field(default_factory=lambda: os.environ.get("ACCESSPATH_BOOT_ORIGIN", "").strip().rstrip("/"))
    cloud_audit_usd: float = field(default_factory=lambda: _env_float("ACCESSPATH_CLOUD_AUDIT_USD") or 0.50)
    # Shared by everyone but the owner, per UTC day.
    cloud_daily_usd: float = field(default_factory=lambda: _env_float("ACCESSPATH_CLOUD_DAILY_USD") or 25.00)
    cloud_daily_audits: int = field(default_factory=lambda: int(_env_float("ACCESSPATH_CLOUD_DAILY_AUDITS") or 60))
    # Per person (visitor cookie and network, cloud.py) per UTC day; audits over it wait for the next day.
    cloud_person_daily_usd: float = field(default_factory=lambda: _env_float("ACCESSPATH_CLOUD_PERSON_DAILY_USD") or 10.00)
    cloud_person_queued: int = field(default_factory=lambda: int(_env_float("ACCESSPATH_CLOUD_PERSON_QUEUED") or 5))
    cloud_person_hourly_audits: int = field(
        default_factory=lambda: int(_env_float("ACCESSPATH_CLOUD_PERSON_HOURLY_AUDITS") or 10))
    cloud_audit_minutes: float = field(default_factory=lambda: _env_float("ACCESSPATH_CLOUD_AUDIT_MINUTES") or 20.0)
    cloud_storage_mb: float = field(default_factory=lambda: _env_float("ACCESSPATH_CLOUD_STORAGE_MB") or 800.0)

    @property
    def bench_origin(self) -> str:
        return f"http://{self.bench_host}:{self.bench_port}"

    @property
    def db_path(self) -> Path:
        return self.data_dir / "accesspath.db"

    @property
    def artifacts_dir(self) -> Path:
        return self.data_dir / "artifacts"


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def set_settings(settings: Settings) -> None:
    global _settings
    _settings = settings
