"""Visible-focus check (explore/focus.py) and its repair (repair/focus.py) on small synthetic pages.

Each page holds controls whose focus look is known by construction: an outline removed with nothing in its place
(missing), a strong ring (visible), a near-invisible colour shift (faint), a control under a fixed banner (obscured),
and a visually hidden checkbox whose label shows focus (visible through its label)."""

from __future__ import annotations

import functools
import http.server
import socketserver
import threading
from pathlib import Path

import pytest

from accesspath.explore import focus as F
from accesspath.repair.transforms import RepairSpecError, validate_spec

pytestmark = pytest.mark.browser

PAGES = {
    "mixed.html": """<!doctype html><html lang="en"><head><title>t</title><style>
body{font:16px sans-serif;margin:40px;background:#fff}
a,button{display:inline-block;margin:8px;padding:8px 14px}
.bare:focus{outline:none}
.ring:focus{outline:3px solid #1a1a1a;outline-offset:2px}
.faint{background:#e8e8e8;border:0}.faint:focus{outline:none;background:#e5e5e5}
</style></head><body><main>
<a class="bare" href="#a">Plain link</a>
<button class="ring">Strong ring</button>
<button class="faint">Faint change</button>
<a class="bare" href="#b">Another plain link</a>
</main></body></html>""",
    "banner.html": """<!doctype html><html lang="en"><head><title>t</title><style>
body{font:16px sans-serif;margin:0;height:2000px}
.top{display:block;margin:20px}
.fab{position:fixed;right:24px;bottom:24px;padding:10px}
.fab:focus{outline:3px solid #000}
.cookie{position:fixed;left:0;right:0;bottom:0;height:120px;background:#222;color:#fff;padding:16px}
</style></head><body><main><a class="top" href="#x">Top link</a>
<button class="fab">Chat with us</button>
</main><div class="cookie" aria-hidden="true">We use cookies.</div></body></html>""",
    "hidden.html": """<!doctype html><html lang="en"><head><title>t</title><style>
body{font:16px sans-serif;margin:40px}
.chk input{position:absolute;opacity:0;width:1px;height:1px;margin:0}
.chk label{display:inline-block;padding:6px 10px;border:2px solid #ccc}
.chk input:focus-visible + label{outline:3px solid #b45309;outline-offset:2px}
.plain input{position:absolute;opacity:0;width:1px;height:1px;margin:0}
</style></head><body><main>
<div class="chk"><input type="checkbox" id="c1"><label for="c1">Email me</label></div>
<div class="plain"><input type="checkbox" id="c2"><label for="c2">Text me</label></div>
<button>Save</button>
</main></body></html>""",
}


@pytest.fixture(scope="module")
def site(tmp_path_factory: pytest.TempPathFactory):
    root: Path = tmp_path_factory.mktemp("focus-site")
    for name, html in PAGES.items():
        (root / name).write_text(html)

    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a: object) -> None:
            pass

    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(root)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


async def _check(url: str, tmp_path: Path) -> dict:
    from accesspath.browser.session import get_browser_manager

    try:
        return await F.check_page(url, shots_dir=tmp_path)
    finally:
        await get_browser_manager().close()


def _by_name(out: dict) -> dict[str, dict]:
    return {c["name"]: c for c in out["controls"]}


async def test_missing_visible_and_faint(site: str, tmp_path: Path) -> None:
    out = await _check(f"{site}/mixed.html", tmp_path)
    c = _by_name(out)
    assert c["Plain link"]["result"] == F.MISSING and c["Plain link"]["confirmed"]
    assert c["Strong ring"]["result"] == F.VISIBLE
    assert c["Faint change"]["result"] == F.INSUFFICIENT
    # Same component and styles: measured once, the result is shared.
    assert c["Another plain link"]["result"] == F.MISSING
    assert "same component" in (c["Another plain link"].get("evidence") or [])
    # A confirmed missing indicator is a finding with raw evidence crops on disk and a verified repair.
    f = next(x for x in out["findings"] if x["element"]["name"] == "Plain link")
    assert f["status"] == "confirmed" and f["wcag"][0]["sc"] == "2.4.7"
    assert (tmp_path / f["shots"]["zoom"]).is_file()
    assert f["repair"]["status"] == "verified", f["repair"]
    assert all(ch["ok"] for ch in f["repair"]["checks"])
    # A faint change is a review item for the AAA criterion, never a confirmed AA failure.
    faint = next(x for x in out["findings"] if x["element"]["name"] == "Faint change")
    assert faint["status"] == "review" and faint["wcag"][0]["sc"] == "2.4.13"


async def test_obscured_by_fixed_banner(site: str, tmp_path: Path) -> None:
    out = await _check(f"{site}/banner.html", tmp_path)
    c = _by_name(out)
    assert c["Top link"]["result"] == F.VISIBLE  # the browser's own ring
    assert c["Chat with us"]["result"] == F.OBSCURED


async def test_hidden_control_judged_by_its_label(site: str, tmp_path: Path) -> None:
    out = await _check(f"{site}/hidden.html", tmp_path)
    c = _by_name(out)
    assert c["Email me"]["result"] == F.VISIBLE
    # Its own (invisible) browser ring is no evidence, and its label is not "covering" it.
    assert c["Text me"]["result"] == F.MISSING


def test_pixel_grading() -> None:
    import io

    from PIL import Image, ImageDraw

    def png(draw) -> bytes:
        im = Image.new("RGB", (120, 60), (255, 255, 255))
        d = ImageDraw.Draw(im)
        d.rectangle((20, 15, 100, 45), fill=(40, 90, 160))
        if draw:
            draw(d)
        b = io.BytesIO()
        im.save(b, "PNG")
        return b.getvalue()

    el = {"width": 80, "height": 30}
    plain = png(None)
    assert F.compare_pixels(plain, plain, plain, el)["class"] == F.MISSING
    ring = png(lambda d: d.rectangle((16, 11, 104, 49), outline=(0, 0, 0), width=3))
    assert F.compare_pixels(ring, plain, plain, el)["class"] == F.VISIBLE
    faint = png(lambda d: d.rectangle((16, 11, 104, 49), outline=(250, 250, 250), width=3))
    assert F.compare_pixels(faint, plain, plain, el)["class"] == F.INSUFFICIENT
    # Pixels that change on their own (between the two unfocused shots) are left out; too many: inconclusive.
    noisy = png(lambda d: d.rectangle((0, 0, 119, 59), fill=(0, 0, 0)))
    assert F.compare_pixels(ring, plain, noisy, el)["class"] == F.INCONCLUSIVE


@pytest.mark.parametrize("params", [
    {"mode": "ring", "color": "red"},
    {"mode": "ring", "color": "#1a56db;background:url(x)"},
    {"mode": "ring", "width": "60"},
    {"mode": "everything"},
    {"mode": "scroll_padding", "top": "-5"},
    {"mode": "ring", "extra": "1"},
])
def test_focus_repair_parameters_are_validated(params: dict) -> None:
    with pytest.raises(RepairSpecError):
        validate_spec({"transform": "focus_indicator", "selector": "a.x", "params": params})


def test_focus_repair_valid_spec() -> None:
    spec = validate_spec({"transform": "focus_indicator", "selector": "a.x",
                          "params": {"mode": "ring", "color": "#1a56db", "width": "3", "offset": "2"}})
    assert spec["transform"] == "focus_indicator"
