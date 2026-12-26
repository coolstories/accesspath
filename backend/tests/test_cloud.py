"""Public cloud deployment (ACCESSPATH_CLOUD=1): open visitor sessions and the owner code, limits, the public-URL
policy, results kept in object storage across restarts (an in-memory stand-in for Supabase Storage), and PNG
compaction. The per-person limits and the next-day queue are in test_cloud_limits.py."""

from __future__ import annotations

import asyncio
import gzip
import http.server
import io
import json
import threading
import time

import httpx
import pytest

from accesspath import cloud, cloudsync
from accesspath.api.app import create_app
from accesspath.cloudsync import CloudSync, png_compact
from accesspath.config import Settings, get_settings, set_settings

CODE = "owner-code-123456"
EID = "20261216-120000-abcdef"
RUN = "20261216-120001-fedcba"


class FakeStorage:
    """The Supabase Storage endpoints CloudSync uses, in memory."""

    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}
        self.buckets: dict[str, bool] = {}
        self.fail = False
        self.posts: list[str] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if self.fail:
            return httpx.Response(503, json={"error": "unavailable"})
        if not request.headers.get("apikey"):
            return httpx.Response(401, json={"error": "no key"})
        path = request.url.path
        if path.startswith("/storage/v1/bucket"):
            name = path.rsplit("/", 1)[-1]
            if request.method == "GET":
                return httpx.Response(200, json={"public": False}) if name in self.buckets else \
                    httpx.Response(400, json={"statusCode": "404", "error": "Bucket not found"})
            body = json.loads(request.content)
            self.buckets[body["id"]] = bool(body["public"])
            return httpx.Response(200, json={"name": body["id"]})
        key = path.split("/storage/v1/object/", 1)[1].split("/", 1)[1]
        if request.method == "POST":
            self.objects[key] = request.content
            self.posts.append(key)
            return httpx.Response(200, json={"Key": key})
        if key in self.objects:
            return httpx.Response(200, content=self.objects[key])
        return httpx.Response(400, json={"statusCode": "404", "error": "not_found", "message": "Object not found"})


def _sync(tmp, fake: FakeStorage) -> CloudSync:
    t = httpx.MockTransport(fake)
    return CloudSync(tmp, url="https://fake.supabase.co", key="fake-test-key", bucket="test-bucket",
                     transport=t, async_transport=t)


@pytest.fixture
def cloud_settings(tmp_path):
    old = get_settings()
    s = Settings(cloud=True, owner_codes=[CODE], session_secret="x" * 40, data_dir=tmp_path / "data",
                 boot_origin="https://boot.example", llm_provider="none")
    set_settings(s)
    yield s
    set_settings(old)


async def _client(app):
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="https://testserver",
                             follow_redirects=False)


async def _login(c) -> None:
    """Open access: any first request hands the browser a visitor session (no code)."""
    r = await c.get("/api/cloud/status")
    assert r.status_code == 200 and c.cookies.get(cloud.SESSION_COOKIE)


# ---------------------------------------------------------------------- sessions and routes (no app)


def test_session_signature_expiry_and_revocation() -> None:
    vid = cloud.new_visitor_id()
    tok = cloud.make_session("secret" * 6, vid, days=1)
    assert cloud.read_session("secret" * 6, tok, [CODE]) == {"vid": vid, "owner": False, "owner_code": ""}
    assert cloud.read_session("other" * 6, tok, [CODE]) is None            # wrong key
    assert cloud.read_session("secret" * 6, tok, [CODE], now=time.time() + 2 * 86400) is None  # expired
    p, s = tok.split(".")
    assert cloud.read_session("secret" * 6, p[:-2] + "AA." + s, [CODE]) is None  # tampered
    own = cloud.make_session("secret" * 6, vid, days=1, owner_code=CODE)
    assert cloud.read_session("secret" * 6, own, [CODE])["owner"] is True
    gone = cloud.read_session("secret" * 6, own, ["another-code-1"])     # its code was removed: no longer the owner
    assert gone is not None and gone["vid"] == vid and gone["owner"] is False
    # An old invite-session cookie (no visitor id) is not a session: the visitor gets a new one.
    old = cloud._sign("secret" * 6, {"c": cloud.code_id(CODE), "exp": int(time.time()) + 3600})
    assert cloud.read_session("secret" * 6, old, [CODE]) is None
    assert cloud.ip_hash("secret" * 6, "203.0.113.7") == cloud.ip_hash("secret" * 6, "203.0.113.7")
    assert "203.0.113.7" not in cloud.ip_hash("secret" * 6, "203.0.113.7")
    assert cloud.ip_hash("secret" * 6, "203.0.113.7") != cloud.ip_hash("other" * 6, "203.0.113.7")
    assert cloud.code_matches(" " + CODE + " ", [CODE, "zzzzzzzzzz"]) == CODE
    assert cloud.code_matches("nope", [CODE]) is None
    # A code typed from a note: capitals and spaces do not matter; anything else does.
    for typed in ("Trail Mix 4821!", "trailmix4821!", "TRAILMIX 4821!", " TrailMix4821! "):
        assert cloud.code_matches(typed, ["TrailMix4821!"]) == "TrailMix4821!", typed
    for typed in ("TrailMix4821", "Trail Mix 4822!", "", "   "):
        assert cloud.code_matches(typed, ["TrailMix4821!"]) is None, typed


def test_owner_codes_come_only_from_their_own_setting(monkeypatch) -> None:
    monkeypatch.setenv("ACCESSPATH_INVITE_CODES", "tester-code-1234")
    monkeypatch.setenv("ACCESSPATH_OWNER_CODES", "short, The Owner Code 99 ")
    s = Settings()
    assert s.owner_codes == ["The Owner Code 99"]  # under 8 characters is ignored; invite codes are not owner codes
    assert not hasattr(s, "invite_codes")
    monkeypatch.delenv("ACCESSPATH_OWNER_CODES")
    for k in ("ACCESSPATH_CLOUD_DAILY_USD", "ACCESSPATH_CLOUD_DAILY_AUDITS", "ACCESSPATH_CLOUD_PERSON_DAILY_USD"):
        monkeypatch.delenv(k, raising=False)
    d = Settings()
    assert d.owner_codes == [] and d.cloud_daily_usd == 25.0 and d.cloud_daily_audits == 60
    assert d.cloud_person_daily_usd == 10.0 and d.cloud_audit_usd == 0.5


@pytest.mark.parametrize("url", [
    "http://127.0.0.1/", "http://localhost:8765/", "http://10.0.0.5/", "http://169.254.169.254/latest/meta-data",
    "http://[::1]/", "http://metadata.google.internal/", "https://printer.local/", "http://intranet/",
    "https://example.org:8443/", "https://user:pw@example.org/", "file:///etc/passwd", "ftp://example.org/",
    "http://0x7f000001/", "https://accesspath-app.onrender.com/",
])
async def test_public_url_policy_refuses_internal_and_odd_targets(url) -> None:
    assert await cloud.check_public_url(url, {"accesspath-app.onrender.com"}) is not None


def test_public_url_policy_allows_ordinary_sites_before_dns() -> None:
    assert cloud.url_refusal("https://c4at.org/") is None
    assert cloud.url_refusal("http://www.example.org/path?q=1") is None


async def test_names_resolving_to_private_addresses_are_refused(monkeypatch) -> None:
    async def fake_getaddrinfo(host, *a, **k):
        return [(2, 1, 6, "", ("10.1.2.3", 0))] if host == "evil.example" else [(2, 1, 6, "", ("93.184.216.34", 0))]

    loop = asyncio.get_running_loop()
    monkeypatch.setattr(loop, "getaddrinfo", fake_getaddrinfo)
    assert await cloud.check_public_url("https://evil.example/") is not None
    assert await cloud.check_public_url("https://fine.example/") is None


def test_denied_routes() -> None:
    for m, p in [("GET", "/lab"), ("GET", "/lab/runs"), ("GET", "/api/benchmark/ground-truth"),
                 ("GET", "/api/benchmark/results"), ("POST", "/api/runs"), ("POST", f"/api/runs/{RUN}/retest"),
                 ("POST", "/api/repos/upload"), ("POST", "/api/repos/github"), ("POST", "/api/plan"),
                 ("POST", f"/api/explorations/{EID}/handoff/done"), ("GET", "/api/scenarios")]:
        assert cloud.route_denied(m, p), (m, p)
    for m, p in [("GET", "/api/runs"), ("GET", f"/api/runs/{RUN}"), ("POST", "/api/explorations"),
                 ("GET", f"/api/explorations/{EID}/shots/S0.jpg"), ("POST", f"/api/explorations/{EID}/cancel")]:
        assert not cloud.route_denied(m, p), (m, p)


# ---------------------------------------------------------------------- the app in cloud mode


async def test_open_access_needs_no_code(cloud_settings) -> None:
    app = create_app(cloud_sync=_sync(cloud_settings.data_dir, FakeStorage()))
    async with await _client(app) as c:
        # No code, no sign-in: the first request works and hands out a signed visitor session.
        r = await c.get("/api/explorations")
        assert r.status_code == 200 and r.json() == []
        set_cookie = r.headers.get("set-cookie", "")
        assert set_cookie.startswith(cloud.SESSION_COOKIE + "=")
        low = set_cookie.lower()
        assert "httponly" in low and "secure" in low and "samesite=lax" in low
        vid = cloud.read_session(cloud_settings.session_secret, c.cookies.get(cloud.SESSION_COOKIE), [CODE])["vid"]
        assert (await c.get("/api/config")).json()["cloud"] is True
        assert "set-cookie" not in (await c.get("/api/config")).headers  # the session is kept, not replaced
        # The same visitor on later requests (the cookie is the visitor id).
        st = (await c.get("/api/cloud/status")).json()
        assert st["you"]["owner"] is False and st["you"]["limit_usd"] == 10.0 and st["everyone"]["limit_usd"] == 25.0
        assert cloud.read_session(cloud_settings.session_secret, c.cookies.get(cloud.SESSION_COOKIE), [CODE])["vid"] == vid
        # Old sign-in links open the app.
        lg = await c.get("/login")
        assert lg.status_code == 303 and lg.headers["location"] == "/"
        h = await c.get("/api/health")
        assert h.status_code == 200 and h.json()["ok"] and h.headers["access-control-allow-origin"] == "https://boot.example"
        # The benchmark labels and the lab stay closed.
        assert (await c.get("/api/benchmark/ground-truth")).status_code == 404
        assert (await c.get("/lab")).status_code == 404
        assert (await c.post("/api/runs", json={"scenario_id": "x"})).status_code == 404
    async with await _client(app) as c2:  # a health check alone gets no cookie (the boot page polls it)
        h = await c2.get("/api/health")
        assert "set-cookie" not in h.headers
        # A forged session is replaced by a new visitor session, not trusted.
        c2.cookies.set(cloud.SESSION_COOKIE, "eyJ2IjoiYWFhYWFhYWFhYWFhYWFhYWFhYSIsIm8iOiIiLCJleHAiOjk5OTk5OTk5OTl9.bad")
        r = await c2.get("/api/explorations")
        assert r.status_code == 200 and r.headers.get("set-cookie", "").startswith(cloud.SESSION_COOKIE + "=")


async def test_owner_code_marks_the_session_and_wrong_codes_are_rate_limited(cloud_settings) -> None:
    app = create_app(cloud_sync=_sync(cloud_settings.data_dir, FakeStorage()))
    form = {"content-type": "application/x-www-form-urlencoded"}
    async with await _client(app) as c:
        await _login(c)
        vid = cloud.read_session(cloud_settings.session_secret, c.cookies.get(cloud.SESSION_COOKIE), [CODE])["vid"]
        page = await c.get("/owner")
        assert page.status_code == 200 and 'for="code"' in page.text and 'action="/auth/owner"' in page.text
        r = await c.post("/auth/owner", content="code=owner+code+123456", headers=form)
        assert r.status_code == 401  # "owner code 123456" is not "owner-code-123456"
        r = await c.post("/auth/owner", content=f"code={CODE.upper()}", headers=form)  # capitals do not matter
        assert r.status_code == 303 and r.headers["location"] == "/"
        sess = cloud.read_session(cloud_settings.session_secret, c.cookies.get(cloud.SESSION_COOKIE), [CODE])
        assert sess["owner"] is True and sess["vid"] == vid  # the same visitor, now the owner
        st = (await c.get("/api/cloud/status")).json()
        assert st["you"] == {"owner": True}
        assert "signed in as the owner" in (await c.get("/owner")).text
        out = await c.post("/auth/logout")
        assert out.status_code == 303
        assert (await c.get("/api/cloud/status")).json()["you"]["owner"] is False
    async with await _client(app) as c:
        for _ in range(5):
            r = await c.post("/auth/owner", content="code=wrong-guess", headers=form)
            assert r.status_code == 401 and 'role="alert"' in r.text
        r = await c.post("/auth/owner", content=f"code={CODE}", headers=form)
        assert r.status_code == 429  # even the right code waits out the window
        assert (await c.get("/api/cloud/status")).json()["you"]["owner"] is False
    # Invite codes are not owner codes, and with no owner code set nothing is accepted.
    cloud_settings.owner_codes = []
    async with await _client(app) as c:
        r = await c.post("/auth/owner", content="code=invite-code-123456", headers={**form, "x-forwarded-for": "198.51.100.9"})
        assert r.status_code == 401


async def test_audit_admission_refuses_internal_urls_and_enforces_daily_limits(cloud_settings, monkeypatch) -> None:
    app = create_app(cloud_sync=_sync(cloud_settings.data_dir, FakeStorage()))
    async with await _client(app) as c:
        await _login(c)
        for url in ["http://127.0.0.1:8765/", "http://169.254.169.254/latest/meta-data", "localhost:3000"]:
            r = await c.post("/api/explorations", json={"start_url": url, "authorized": True})
            assert r.status_code == 400, url

        async def public(host):
            return True

        monkeypatch.setattr(cloud, "resolves_public", public)
        monkeypatch.setattr("accesspath.api.app.resolve_is_safe", public)
        monkeypatch.setenv("NOTTE_API_KEY", "test-not-a-key")

        class _Ledger:
            spent_usd = 0.0

        class _Client:
            ledger = _Ledger()

        monkeypatch.setattr("accesspath.llm.client.make_client", lambda **k: _Client())
        app.state.start_exploration = lambda *a, **k: None
        day = time.strftime("%Y-%m-%d", time.gmtime())
        store = app.state.store
        for i in range(cloud_settings.cloud_daily_audits):
            store.record_usage(f"20261216-0000{i:02d}-aaaaaa", day, 0.01)
        # Over today's audit count: kept for the next day, not refused.
        r = await c.post("/api/explorations", json={"start_url": "https://example.org/", "authorized": True})
        assert r.status_code == 201 and r.json()["status"] == "scheduled" and r.json()["reason"] == "everyone"

        # The money cap: what was spent today plus the cap of every admitted audit stays under the daily cap.
        cloud_settings.cloud_daily_audits = 1000
        store.record_usage("20261216-999999-bbbbbb", day, cloud_settings.cloud_daily_usd - 0.1)
        r = await c.post("/api/explorations", json={"start_url": "https://example.org/", "authorized": True})
        assert r.status_code == 201 and r.json()["status"] == "scheduled"
        assert store.active_explorations() == 0  # nothing started


async def test_results_survive_a_restart_with_an_empty_disk(cloud_settings, tmp_path) -> None:
    fake = FakeStorage()
    sync1 = _sync(cloud_settings.data_dir, fake)
    app1 = create_app(cloud_sync=sync1)
    store = app1.state.store
    store.create_exploration(EID, "https://example.org/", {"depth": "standard"})
    store.update_exploration(EID, status="running", phase="workflows", result={"summary": {"confirmed": 1}})
    store.create_run(RUN, kind="workflow", task={"id": "t", "title": "Find X"}, execution_mode="ai", scenario_id=None,
                     variant=None, parent_id=EID)
    shots = cloud_settings.data_dir / "artifacts" / f"x-{EID}"
    shots.mkdir(parents=True)
    (shots / "S0.jpg").write_bytes(b"\xff\xd8" + b"jpeg" * 500)
    (shots / "events.json").write_text(json.dumps([{"kind": "phase", "data": {"phase": "crawl"}}] * 50))
    run_dir = cloud_settings.data_dir / "artifacts" / RUN
    run_dir.mkdir(parents=True)
    (run_dir / "keyboard-001.png").write_bytes(_png(_palette_screenshot()))
    sync1.request(EID)
    r = await sync1.sync_now()
    assert r["errors"] == 0 and r["files"] == 3 and r["db"].startswith("uploaded")
    assert "x-" + EID + "/events.json.gz" in fake.objects and gzip.decompress(fake.objects[f"x-{EID}/events.json.gz"])
    # Nothing changed: nothing is sent again.
    fake.posts.clear()
    sync1.request(EID)
    await sync1.sync_now()
    assert [p for p in fake.posts if not p.startswith("db/")] == []

    # A new instance with an empty disk (what Render does on every restart and spin-down).
    cloud_settings.data_dir = tmp_path / "fresh"
    sync2 = _sync(cloud_settings.data_dir, fake)
    app2 = create_app(cloud_sync=sync2)
    async with await _client(app2) as c:
        await _login(c)
        listed = (await c.get("/api/explorations")).json()
        assert [e["id"] for e in listed] == [EID]
        exp = (await c.get(f"/api/explorations/{EID}")).json()
        assert exp["status"] == "error" and exp["error"].startswith("Interrupted")  # not left "running"
        assert exp["result"]["summary"] == {"confirmed": 1}
        assert [r["id"] for r in exp["runs"]] == [RUN]
        shot = await c.get(f"/api/explorations/{EID}/shots/S0.jpg")
        assert shot.status_code == 200 and shot.content == b"\xff\xd8" + b"jpeg" * 500
        assert (await c.get(f"/api/explorations/{EID}/replay")).json()[0]["kind"] == "phase"
        png = await c.get(f"/api/artifacts/{RUN}/keyboard-001.png")
        assert png.status_code == 200 and png.content[:8] == b"\x89PNG\r\n\x1a\n"
        assert (await c.get(f"/api/explorations/{EID}/shots/S9.jpg")).status_code == 404


async def test_unreachable_storage_never_overwrites_stored_results(cloud_settings, monkeypatch) -> None:
    monkeypatch.setattr(cloudsync, "RETRY_DELAYS", (0.0, 0.0, 0.0, 0.0))
    fake = FakeStorage()
    fake.objects["db/accesspath.db.gz"] = b"precious"
    fake.fail = True
    sync = _sync(cloud_settings.data_dir, fake)
    app = create_app(cloud_sync=sync)
    assert not sync.restored and sync.restore_error
    async with await _client(app) as c:
        await _login(c)
        r = await c.post("/api/explorations", json={"start_url": "https://example.org/", "authorized": True})
        assert r.status_code == 503
    fake.fail = False
    sync.request()
    res = await sync.sync_now()
    assert res["db"].startswith("blocked")
    assert fake.objects["db/accesspath.db.gz"] == b"precious"


async def test_storage_cap_refuses_new_audits(cloud_settings) -> None:
    sync = _sync(cloud_settings.data_dir, FakeStorage())
    sync.cap_bytes = 1000
    app = create_app(cloud_sync=sync)
    app.state.store.kv_set(cloudsync.MANIFEST_KEY, json.dumps({f"x-{EID}/S0.jpg": [1, 1, 5000]}))
    async with await _client(app) as c:
        await _login(c)
        r = await c.post("/api/explorations", json={"start_url": "https://example.org/", "authorized": True})
        assert r.status_code == 507


async def test_public_bucket_is_refused(tmp_path) -> None:
    fake = FakeStorage()
    fake.buckets["test-bucket"] = True

    def handler(request):
        if request.url.path.endswith("/bucket/test-bucket"):
            return httpx.Response(200, json={"public": True})
        return fake(request)

    t = httpx.MockTransport(handler)
    s = CloudSync(tmp_path, url="https://fake.supabase.co", key="k", bucket="test-bucket", transport=t, async_transport=t)
    monkey = cloudsync.RETRY_DELAYS
    cloudsync.RETRY_DELAYS = (0.0,) * 4
    try:
        assert not s.restore() and "public" in s.restore_error
    finally:
        cloudsync.RETRY_DELAYS = monkey


def test_the_key_never_appears_in_status_or_repr(tmp_path) -> None:
    s = CloudSync(tmp_path, url="https://fake.supabase.co", key="fake-key-SHOULD_NOT_LEAK", bucket="b-1")
    assert "SHOULD_NOT_LEAK" not in repr(s) + json.dumps(s.status())


# ---------------------------------------------------------------------- PNG compaction


def _palette_screenshot():
    from PIL import Image, ImageDraw

    im = Image.new("RGB", (1280, 800), (255, 255, 255))
    d = ImageDraw.Draw(im)
    colours = [(i * 5 % 256, i * 11 % 256, i * 17 % 256) for i in range(60)]
    for i in range(400):
        x, y = (i * 97) % 1200, (i * 53) % 760
        d.rectangle([x, y, x + 60, y + 30], fill=colours[i % 60])
        d.text((x + 4, y + 8), f"Item {i}", fill=(0, 0, 0))
    d.rectangle([100, 100, 400, 140], outline=(245, 166, 35), width=3)  # a focus ring
    return im


def _png(im) -> bytes:
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def test_png_compaction_is_smaller_and_faithful() -> None:
    pytest.importorskip("PIL")
    from PIL import Image, ImageChops

    raw = _png(_palette_screenshot())
    out = png_compact(raw)
    assert len(out) < 0.7 * len(raw)
    from PIL import ImageStat

    a, b = Image.open(io.BytesIO(raw)).convert("RGB"), Image.open(io.BytesIO(out)).convert("RGB")
    assert a.size == b.size
    assert max(ImageStat.Stat(ImageChops.difference(a, b)).mean) <= cloudsync.PNG_MAX_MEAN_ERROR
    assert a.getpixel((100, 100)) == b.getpixel((100, 100)) == (245, 166, 35)  # the focus ring's colour is kept


def test_png_compaction_keeps_the_original_when_it_would_lose_detail() -> None:
    pytest.importorskip("PIL")
    from PIL import Image

    import os

    im = Image.frombytes("RGB", (400, 300), os.urandom(400 * 300 * 3))  # ~all colours: no faithful palette
    raw = _png(im)
    assert png_compact(raw) == raw
    assert png_compact(b"not a png") == b"not a png"


# ---------------------------------------------------------------------- robots.txt redirects


class _Hits(http.server.BaseHTTPRequestHandler):
    hits: list[str] = []
    target = ""

    def do_GET(self):  # noqa: N802
        type(self).hits.append(self.path)
        if self.path == "/robots.txt" and type(self).target:
            self.send_response(302)
            self.send_header("Location", type(self).target)
            self.end_headers()
            return
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"User-agent: *\nDisallow: /secret\n")

    def log_message(self, *a):
        pass


def _serve(handler):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


async def test_robots_redirect_to_an_internal_address_is_not_followed_in_the_cloud(cloud_settings) -> None:
    from accesspath.browser.session import RobotsCache

    class Inner(_Hits):
        hits: list[str] = []

    class Outer(_Hits):
        hits: list[str] = []

    inner, outer = _serve(Inner), _serve(Outer)
    try:
        Outer.target = f"http://127.0.0.1:{inner.server_address[1]}/robots.txt"
        allowed = await RobotsCache().allowed(f"http://127.0.0.1:{outer.server_address[1]}/page")
        assert Outer.hits == ["/robots.txt"] and Inner.hits == []  # the internal target was never requested
        assert allowed  # an unreadable robots.txt is no restriction (unchanged behaviour)
    finally:
        inner.shutdown()
        outer.shutdown()


async def test_robots_redirects_still_work_locally(tmp_path) -> None:
    from accesspath.browser.session import RobotsCache

    class Inner(_Hits):
        hits: list[str] = []

    class Outer(_Hits):
        hits: list[str] = []

    inner, outer = _serve(Inner), _serve(Outer)
    try:
        Outer.target = f"http://127.0.0.1:{inner.server_address[1]}/robots.txt"
        cache = RobotsCache()
        assert not await cache.allowed(f"http://127.0.0.1:{outer.server_address[1]}/secret")
        assert Inner.hits == ["/robots.txt"]
    finally:
        inner.shutdown()
        outer.shutdown()


async def test_a_hanging_upload_never_holds_up_the_database_snapshot(tmp_path, monkeypatch) -> None:
    from accesspath.storage import Store

    monkeypatch.setattr(cloudsync, "FILES_BUDGET_S", 0.5)
    fake = FakeStorage()

    async def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "POST" and request.url.path.endswith(".jpg"):
            await asyncio.sleep(30)  # a stalled connection
        return fake(request)

    t = httpx.MockTransport(handler)
    s = CloudSync(tmp_path, url="https://fake.supabase.co", key="fake-test-key", bucket="test-bucket",
                  transport=httpx.MockTransport(fake), async_transport=t)
    assert s.restore()
    s.store = Store(tmp_path / "accesspath.db")
    s.store.create_exploration(EID, "https://example.org/", {})
    shots = tmp_path / "artifacts" / f"x-{EID}"
    shots.mkdir(parents=True)
    (shots / "S0.jpg").write_bytes(b"\xff\xd8x")
    s.request(EID, urgent=True)
    t0 = time.monotonic()
    r = await s.sync_now()
    assert time.monotonic() - t0 < 10
    assert r["db"].startswith("uploaded") and "db/accesspath.db.gz" in fake.objects
    assert EID in s._pending  # the stalled file is retried in a later cycle


async def test_cloud_config_says_cloud_and_audits_always_use_notte(cloud_settings, monkeypatch) -> None:
    """The public server has no local browser: the UI is told it is the cloud, and a request for the local engine
    runs on Notte instead (here refused because no Notte key is set, which shows the engine was switched)."""
    app = create_app(cloud_sync=_sync(cloud_settings.data_dir, FakeStorage()))
    async with await _client(app) as c:
        await _login(c)
        assert (await c.get("/api/config")).json()["cloud"] is True

        async def public(host):
            return True

        monkeypatch.setattr(cloud, "resolves_public", public)
        monkeypatch.delenv("NOTTE_API_KEY", raising=False)
        r = await c.post("/api/explorations", json={"start_url": "https://example.org/", "authorized": True, "provider": "local"})
        assert r.status_code == 400 and "NOTTE_API_KEY" in r.json()["detail"]
