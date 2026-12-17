"""Target URL validation: only the local benchmark origin and operator-authorised origins."""

from __future__ import annotations

import pytest

from accesspath.browser.session import UnsafeURL, validate_target_url
from accesspath.config import Settings, get_settings, set_settings


def test_bench_origin_allowed() -> None:
    origin = get_settings().bench_origin
    assert validate_target_url(f"{origin}/sites/x/broken").startswith(origin)


@pytest.mark.parametrize(
    "url",
    [
        "https://www.example.com/checkout",
        "file:///etc/passwd",
        "javascript:alert(1)",
        "data:text/html,<script>1</script>",
        "http://169.254.169.254/latest/meta-data/",
        "http://user:pass@127.0.0.1:8796/sites/x",
        "ftp://127.0.0.1/",
        "http://127.0.0.1:22/",
        "",
        "not a url",
    ],
)
def test_unsafe_or_unauthorised_urls_rejected(url: str) -> None:
    with pytest.raises(UnsafeURL):
        validate_target_url(url)


def test_operator_authorised_origin(monkeypatch: pytest.MonkeyPatch) -> None:
    original = get_settings()
    monkeypatch.setenv("ACCESSPATH_AUTHORIZED_ORIGINS", "http://localhost:3000")
    set_settings(Settings())
    try:
        assert validate_target_url("http://localhost:3000/app")
        with pytest.raises(UnsafeURL):
            validate_target_url("http://localhost:3001/app")
    finally:
        set_settings(original)


def test_metadata_address_rejected_even_if_authorised(monkeypatch: pytest.MonkeyPatch) -> None:
    original = get_settings()
    monkeypatch.setenv("ACCESSPATH_AUTHORIZED_ORIGINS", "http://169.254.169.254")
    set_settings(Settings())
    try:
        with pytest.raises(UnsafeURL):
            validate_target_url("http://169.254.169.254/latest/meta-data/")
    finally:
        set_settings(original)
