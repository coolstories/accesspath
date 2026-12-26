"""Public cloud deployment: open access with per-person and global daily limits, the owner's exemption, the moment a
limit was reached, and audits over today's budget kept and started by the scheduler after the UTC reset.

In-process only: Settings built here, an in-memory stand-in for Supabase Storage, no DNS, no Notte, no model calls (a
stand-in audit runner records what would have started)."""

from __future__ import annotations

import sqlite3
import time
from typing import Any

import httpx
import pytest

from accesspath import cloud
from accesspath.api.app import create_app
from accesspath.config import Settings, get_settings, set_settings
from accesspath.storage import Store

from tests.test_cloud import FakeStorage, _sync

OWNER = "owner-code-123456"
INVITE = "invite-code-123456"
FORM = {"content-type": "application/x-www-form-urlencoded"}
DAY0 = 1_798_200_000.0 - 1_798_200_000.0 % 86400  # a UTC midnight
T0 = DAY0 + 14 * 3600 + 32 * 60 + 5.25  # 14:32:05.25 UTC that day
IP_A, IP_B = "203.0.113.10", "198.51.100.20"


class Clock:
    def __init__(self, t: float) -> None:
        self.t = t

    def __call__(self) -> float:
        return self.t


@pytest.fixture
def cs(tmp_path):
    old = get_settings()
    s = Settings(cloud=True, owner_codes=[OWNER], session_secret="s" * 40, data_dir=tmp_path / "data",
                 llm_provider="none", cloud_audit_usd=0.50, cloud_daily_usd=25.0, cloud_daily_audits=60,
                 cloud_person_daily_usd=10.0, cloud_person_queued=5, cloud_person_hourly_audits=10)
    set_settings(s)
    yield s
    set_settings(old)


@pytest.fixture
def offline(monkeypatch):
    """No DNS, no Notte, no model: every public-looking name resolves publicly; the model client is a stand-in."""
    async def public(host):
        return True

    class _Ledger:
        spent_usd = 0.0

    class _Client:
        ledger = _Ledger()

    monkeypatch.setattr(cloud, "resolves_public", public)
    monkeypatch.setattr("accesspath.api.app.resolve_is_safe", public)
    monkeypatch.setenv("NOTTE_API_KEY", "test-not-a-key")
    monkeypatch.setattr("accesspath.llm.client.make_client", lambda **k: _Client())


class Runner:
    """Stands in for the audit pipeline: each audit it is handed ends at once, having spent `spend`."""

    def __init__(self, app: Any, clock: Clock, spend: float = 0.0, finish: bool = True) -> None:
        self.app, self.clock, self.spend, self.finish = app, clock, spend, finish
        self.started: list[str] = []
        app.state.start_exploration = self

    def __call__(self, eid: str, req: Any, client: Any, start_url: str, repo: Any = None) -> None:
        assert req.provider == "notte" and req.max_usd <= 0.5 and repo is None
        self.started.append(eid)
        store = self.app.state.store
        if self.finish:
            store.record_usage(eid, time.strftime("%Y-%m-%d", time.gmtime(self.clock())), self.spend)
            store.update_exploration(eid, status="finished", phase="done", finished_at=self.clock())
        else:
            store.update_exploration(eid, status="running")


def _app(cs, clock: Clock, store: Store | None = None, fake: FakeStorage | None = None):
    return create_app(store=store, cloud_sync=_sync(cs.data_dir, fake or FakeStorage()), clock=clock)


def _client(app, ip: str = IP_A) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="https://testserver",
                             follow_redirects=False, headers={"x-forwarded-for": f"{ip}, 10.0.0.1"})


async def _vid(c: httpx.AsyncClient, cs) -> str:
    await c.get("/api/cloud/status")
    return cloud.read_session(cs.session_secret, c.cookies.get(cloud.SESSION_COOKIE), [OWNER])["vid"]


async def _audit(c: httpx.AsyncClient, url: str = "https://example.org/") -> httpx.Response:
    return await c.post("/api/explorations", json={"start_url": url, "authorized": True, "depth": "standard"})


def _day(t: float) -> str:
    return time.strftime("%Y-%m-%d", time.gmtime(t))


def _spent(store: Store, eid: str, t: float, usd: float, vid: str | None = None, iph: str | None = None,
           owner: bool = False) -> None:
    store.record_usage(eid, _day(t), usd, vid, iph, owner)


async def _owner(c: httpx.AsyncClient) -> None:
    r = await c.post("/auth/owner", content=f"code={OWNER}", headers=FORM)
    assert r.status_code == 303


# ---------------------------------------------------------------------- access and the per-person limit


async def test_anyone_can_start_an_audit_without_a_code(cs, offline) -> None:
    clock = Clock(T0)
    app = _app(cs, clock)
    run = Runner(app, clock)
    async with _client(app) as c:
        r = await _audit(c)
        assert r.status_code == 201 and r.json()["status"] == "queued"
        assert run.started == [r.json()["exploration_id"]]
        listed = (await c.get("/api/explorations")).json()
        assert listed[0]["mine"] is True and listed[0]["can_cancel"] is True
        assert "vid" not in listed[0] and "iph" not in listed[0]
    # The person is stored as a visitor id and a keyed hash of the address, never the address.
    person = app.state.store.get_person(run.started[0])
    assert person["iph"] == cloud.ip_hash(cs.session_secret, IP_A) and IP_A not in str(person)
    raw = (cs.data_dir / "accesspath.db").read_bytes()
    assert IP_A.encode() not in raw


async def test_per_person_cap_by_cookie_and_by_network(cs, offline) -> None:
    clock = Clock(T0)
    app = _app(cs, clock)
    run = Runner(app, clock, spend=0.5)
    store = app.state.store
    async with _client(app, IP_A) as c:
        vid = await _vid(c, cs)
        _spent(store, "20261216-000001-aaaaaa", T0, 9.40, vid, cloud.ip_hash(cs.session_secret, IP_A))
        assert (await _audit(c)).json()["status"] == "queued"  # 9.40 + 0.50 fits in 10.00
        assert len(run.started) == 1
        r = await _audit(c)  # 9.90 spent + 0.50 more does not fit
        assert r.status_code == 201 and r.json()["status"] == "scheduled" and r.json()["reason"] == "person"
        assert r.json()["run_after"] == DAY0 + 86400
        assert len(run.started) == 1
        st = (await c.get("/api/cloud/status")).json()
        assert st["you"]["can_start"] is False and st["you"]["used_usd"] == pytest.approx(9.90)
        assert st["everyone"]["can_start"] is True
        # The same cookie from another network: still the same person.
    async with _client(app, IP_B) as c2:
        c2.cookies.set(cloud.SESSION_COOKIE, c.cookies.get(cloud.SESSION_COOKIE))
        assert (await _audit(c2)).json()["status"] == "scheduled"
    # Cookies cleared on the same network: still the same person (the network's spend counts).
    async with _client(app, IP_A) as fresh:
        assert (await _vid(fresh, cs)) != vid
        r = await _audit(fresh)
        assert r.json()["status"] == "scheduled" and r.json()["reason"] == "person"
        assert (await fresh.get("/api/cloud/status")).json()["you"]["used_usd"] == pytest.approx(9.90)
    # Someone else, elsewhere: unaffected.
    async with _client(app, IP_B) as other:
        assert (await _audit(other)).json()["status"] == "queued"
    assert len(run.started) == 2


async def test_two_people_on_one_network_are_not_added_together(cs, offline) -> None:
    clock = Clock(T0)
    app = _app(cs, clock)
    Runner(app, clock)
    store = app.state.store
    iph = cloud.ip_hash(cs.session_secret, IP_A)
    async with _client(app, IP_A) as a, _client(app, IP_A) as b:
        va, vb = await _vid(a, cs), await _vid(b, cs)
        _spent(store, "20261216-000001-aaaaaa", T0, 4.0, va, iph)
        _spent(store, "20261216-000002-aaaaaa", T0, 4.0, vb, iph)
        st = (await a.get("/api/cloud/status")).json()["you"]
        # The network has 8.00, each cookie 4.00: the person's figure is the larger, 8.00 (not 12.00).
        assert st["used_usd"] == pytest.approx(8.0) and st["can_start"] is True


async def test_a_running_audit_holds_its_whole_cap_so_it_is_never_cut_off(cs, offline) -> None:
    clock = Clock(T0)
    app = _app(cs, clock)
    run = Runner(app, clock, finish=False)
    store = app.state.store
    async with _client(app) as c:
        vid = await _vid(c, cs)
        _spent(store, "20261216-000001-aaaaaa", T0, 9.20, vid, cloud.ip_hash(cs.session_secret, IP_A))
        assert (await _audit(c)).json()["status"] == "queued"
        st = (await c.get("/api/cloud/status")).json()["you"]
        assert st["reserved_usd"] == pytest.approx(9.70) and st["can_start"] is False  # 9.70 + 0.50 > 10
        # Its spend so far does not count twice: 0.30 spent of its 0.50 still holds 0.50 in all.
        store.record_usage(run.started[0], _day(T0), 0.30)
        assert (await c.get("/api/cloud/status")).json()["you"]["reserved_usd"] == pytest.approx(9.70)


# ---------------------------------------------------------------------- global limit and the owner


async def test_global_cap_and_the_owner_exemption(cs, offline) -> None:
    clock = Clock(T0)
    app = _app(cs, clock)
    run = Runner(app, clock, spend=0.5)
    store = app.state.store
    for i in range(5):  # 24.70 spent today by five other people
        _spent(store, f"20261216-00000{i}-aaaaaa", T0, 24.70 / 5, f"other-visitor-{i:08d}", f"net{i}")
    async with _client(app, IP_A) as c:
        r = await _audit(c)
        assert r.json()["status"] == "scheduled" and r.json()["reason"] == "everyone"
        st = (await c.get("/api/cloud/status")).json()
        assert st["everyone"]["can_start"] is False and st["everyone"]["hit_at"] == pytest.approx(T0)
        assert st["you"]["can_start"] is True and st["you"]["hit_at"] is None  # their own limit is not reached
        assert run.started == []
    # The owner: never queued for budget reasons, and their spend counts toward no daily total.
    async with _client(app, IP_B) as o:
        await _owner(o)
        vid_o = await _vid(o, cs)
        _spent(store, "20261216-000009-cccccc", T0, 30.0, vid_o, cloud.ip_hash(cs.session_secret, IP_B), owner=True)
        for _ in range(3):
            r = await _audit(o)
            assert r.status_code == 201 and r.json()["status"] == "queued"
        assert len(run.started) == 3
        st = (await o.get("/api/cloud/status")).json()
        assert st["you"] == {"owner": True} and st["everyone"]["can_start"] is True
        assert st["everyone"]["used_usd"] == pytest.approx(24.70)  # the owner's 31.50 is not in it
        # The per-audit cap still applies to the owner.
        r = await o.post("/api/explorations", json={"start_url": "https://example.org/", "authorized": True,
                                                    "max_usd": 40})
        assert r.status_code == 201
        assert store.get_exploration(r.json()["exploration_id"])["options"]["max_usd"] == 0.5
    # The audit-count limit is global too.
    cs.cloud_daily_usd = 1000.0
    cs.cloud_daily_audits = 5
    async with _client(app, "192.0.2.77") as c:
        assert (await _audit(c)).json()["reason"] == "everyone"


async def test_owner_is_never_queued_even_over_every_limit(cs, offline) -> None:
    clock = Clock(T0)
    app = _app(cs, clock)
    run = Runner(app, clock)
    store = app.state.store
    async with _client(app) as o:
        await _owner(o)
        vid = await _vid(o, cs)
        _spent(store, "20261216-000001-aaaaaa", T0, 50.0, vid, cloud.ip_hash(cs.session_secret, IP_A))  # pre-owner spend
        _spent(store, "20261216-000002-aaaaaa", T0, 30.0, "other-visitor-0001", "x")
        for _ in range(12):  # past the per-person hourly limit too
            assert (await _audit(o)).json()["status"] == "queued"
    assert len(run.started) == 12


# ---------------------------------------------------------------------- the moment a limit was reached


async def test_hit_time_is_recorded_once_and_returned(cs, offline) -> None:
    clock = Clock(T0)
    app = _app(cs, clock)
    Runner(app, clock)
    store = app.state.store
    async with _client(app) as c:
        vid = await _vid(c, cs)
        iph = cloud.ip_hash(cs.session_secret, IP_A)
        _spent(store, "20261216-000001-aaaaaa", T0, 9.50, vid, iph)
        st = (await c.get("/api/cloud/status")).json()
        assert st["you"]["hit_at"] is None and st["you"]["can_start"] is True
        assert st["reset_at"] == DAY0 + 86400 and st["now"] == pytest.approx(T0)
        # The audit that takes the total to 10.00 is admitted; the moment it was is when the limit was reached.
        Runner(app, clock, finish=False)
        assert (await _audit(c)).json()["status"] == "queued"
        clock.t = T0 + 600
        r = await _audit(c)
        assert r.json()["status"] == "scheduled"
        st = (await c.get("/api/cloud/status")).json()
        assert st["you"]["hit_at"] == pytest.approx(T0)  # not the later refusal
        assert store.kv_get(f"caphit:person:{_day(T0)}:v:{vid}") == f"{T0:.3f}"
        assert store.kv_get(f"caphit:person:{_day(T0)}:i:{iph}") == f"{T0:.3f}"
    # The same network with a new cookie sees the same moment.
    async with _client(app) as fresh:
        assert (await fresh.get("/api/cloud/status")).json()["you"]["hit_at"] == pytest.approx(T0)
    # The next day: no limit reached yet.
    clock.t = DAY0 + 86400 + 60
    async with _client(app) as c2:
        c2.cookies.set(cloud.SESSION_COOKIE, c.cookies.get(cloud.SESSION_COOKIE))
        st = (await c2.get("/api/cloud/status")).json()
        assert st["you"]["hit_at"] is None and st["day"] == _day(clock.t)


async def test_first_refusal_records_the_hit_time(cs, offline) -> None:
    clock = Clock(T0)
    app = _app(cs, clock)
    Runner(app, clock)
    store = app.state.store
    async with _client(app) as c:
        vid = await _vid(c, cs)
        # Spend recorded by progress (not by an admission) passed the limit: the first refusal is the moment.
        _spent(store, "20261216-000001-aaaaaa", T0 - 3000, 9.80, vid, cloud.ip_hash(cs.session_secret, IP_A))
        clock.t = T0 + 42.5
        assert (await _audit(c)).json()["status"] == "scheduled"
        clock.t = T0 + 900
        assert (await c.get("/api/cloud/status")).json()["you"]["hit_at"] == pytest.approx(T0 + 42.5)


# ---------------------------------------------------------------------- the queue for the next day


async def test_over_budget_audits_wait_and_start_after_the_reset(cs, offline) -> None:
    clock = Clock(T0)
    app = _app(cs, clock)
    run = Runner(app, clock)
    store = app.state.store
    async with _client(app) as c:
        vid = await _vid(c, cs)
        _spent(store, "20261216-000001-aaaaaa", T0, 10.0, vid, cloud.ip_hash(cs.session_secret, IP_A))
        ids = []
        for url in ("https://first.example/", "https://second.example/"):
            r = await _audit(c, url)
            assert r.json()["status"] == "scheduled" and r.json()["run_after"] == DAY0 + 86400
            ids.append(r.json()["exploration_id"])
            clock.t += 1
        listed = {e["id"]: e for e in (await c.get("/api/explorations")).json()}
        assert listed[ids[0]]["status"] == "scheduled" and listed[ids[0]]["run_after"] == DAY0 + 86400
        assert (await c.get(f"/api/explorations/{ids[0]}")).json()["run_after"] == DAY0 + 86400
        # Before the reset nothing starts.
        clock.t = DAY0 + 86400 - 1
        assert await app.state.scheduler_tick() == []
        # After it, oldest first, under the new day's budget.
        clock.t = DAY0 + 86400 + 30
        assert await app.state.scheduler_tick() == ids
        assert run.started == ids
        assert store.get_exploration(ids[0])["status"] == "finished"
        assert store.person_spend(_day(clock.t), vid, "")["vid"] == 0.0  # counted on the new day
        with sqlite3.connect(cs.data_dir / "accesspath.db") as db:
            assert db.execute("SELECT day, vid FROM usage WHERE eid = ?", (ids[0],)).fetchone() == (_day(clock.t), vid)
        assert await app.state.scheduler_tick() == []  # each starts once


async def test_scheduler_respects_one_running_and_one_waiting_and_the_new_days_budget(cs, offline) -> None:
    clock = Clock(T0)
    app = _app(cs, clock)
    run = Runner(app, clock, finish=False)
    store = app.state.store
    cs.cloud_daily_usd = 1.0  # two audits' worth for everyone
    store.record_usage("20261216-999999-aaaaaa", _day(T0), 1.0)  # today's shared budget is used up
    ids = []
    for ip in ("192.0.2.1", "192.0.2.2", "192.0.2.3", "192.0.2.4"):
        async with _client(app, ip) as c:
            r = await _audit(c)
            assert r.json()["status"] == "scheduled"
            ids.append(r.json()["exploration_id"])
            clock.t += 1
    clock.t = DAY0 + 86400 + 5
    assert await app.state.scheduler_tick() == ids[:2]  # one running + one waiting
    assert await app.state.scheduler_tick() == []
    for eid in ids[:2]:  # both finish having spent their whole cap: the day's 1.00 is used
        store.record_usage(eid, _day(clock.t), 0.5)
        store.update_exploration(eid, status="finished")
    assert await app.state.scheduler_tick() == []
    # The rest wait for the following midnight.
    assert all(store.get_person(e)["run_after"] == DAY0 + 2 * 86400 for e in ids[2:])
    assert run.started == ids[:2]


async def test_queued_audits_survive_a_store_reopen_and_a_restart(cs, offline, tmp_path) -> None:
    clock = Clock(T0)
    fake = FakeStorage()
    sync1 = _sync(cs.data_dir, fake)
    app1 = create_app(cloud_sync=sync1, clock=clock)
    Runner(app1, clock)
    async with _client(app1) as c:
        vid = await _vid(c, cs)
        _spent(app1.state.store, "20261216-000001-aaaaaa", T0, 10.0, vid, cloud.ip_hash(cs.session_secret, IP_A))
        eid = (await _audit(c)).json()["exploration_id"]
    # The same database file opened again (a new process on the same disk).
    reopened = Store(cs.data_dir / "accesspath.db")
    assert reopened.get_exploration(eid)["status"] == "scheduled"
    assert reopened.get_person(eid)["run_after"] == DAY0 + 86400
    # A restart on an empty disk (what Render does): the snapshot carries it, and it is not marked interrupted.
    sync1.request()
    assert (await sync1.sync_now())["db"].startswith("uploaded")
    cs.data_dir = tmp_path / "fresh"
    clock.t = DAY0 + 86400 + 120
    app2 = create_app(cloud_sync=_sync(cs.data_dir, fake), clock=clock)
    run2 = Runner(app2, clock)
    assert app2.state.store.get_exploration(eid)["status"] == "scheduled"
    assert await app2.state.scheduler_tick() == [eid]
    assert run2.started == [eid]


async def test_per_person_queue_limit_and_rate_limit(cs, offline) -> None:
    clock = Clock(T0)
    app = _app(cs, clock)
    Runner(app, clock)
    store = app.state.store
    async with _client(app) as c:
        vid = await _vid(c, cs)
        _spent(store, "20261216-000001-aaaaaa", T0, 10.0, vid, cloud.ip_hash(cs.session_secret, IP_A))
        for _ in range(5):
            assert (await _audit(c)).json()["status"] == "scheduled"
        r = await _audit(c)
        assert r.status_code == 429 and "5 audits waiting" in r.json()["detail"]
    # Clearing cookies does not reset the queue limit (the network counts).
    async with _client(app) as fresh:
        assert (await _audit(fresh)).status_code == 429
    # The hourly limit on asking for audits (started or queued alike).
    async with _client(app, IP_B) as b:
        Runner(app, clock)
        for _ in range(10):
            assert (await _audit(b)).status_code == 201
            clock.t += 60
        r = await _audit(b)
        assert r.status_code == 429 and "last hour" in r.json()["detail"]
        clock.t += 3600  # an hour later it opens again
        assert (await _audit(b)).status_code == 201


async def test_only_the_person_who_asked_or_the_owner_can_cancel(cs, offline) -> None:
    clock = Clock(T0)
    app = _app(cs, clock)
    Runner(app, clock)
    store = app.state.store
    async with _client(app, IP_A) as a, _client(app, IP_B) as b, _client(app, "192.0.2.50") as o:
        vid = await _vid(a, cs)
        _spent(store, "20261216-000001-aaaaaa", T0, 10.0, vid, cloud.ip_hash(cs.session_secret, IP_A))
        e1 = (await _audit(a)).json()["exploration_id"]
        e2 = (await _audit(a)).json()["exploration_id"]
        # Everyone can see it (the list is shared), but someone else cannot remove it.
        seen = {e["id"]: e for e in (await b.get("/api/explorations")).json()}
        assert seen[e1]["mine"] is False and seen[e1]["can_cancel"] is False
        r = await b.post(f"/api/explorations/{e1}/cancel")
        assert r.status_code == 403 and store.get_exploration(e1)["status"] == "scheduled"
        # Its owner can.
        assert (await a.post(f"/api/explorations/{e1}/cancel")).status_code == 200
        assert store.get_exploration(e1)["status"] == "cancelled"
        # So can the site's owner.
        await _owner(o)
        assert {e["id"]: e for e in (await o.get("/api/explorations")).json()}[e2]["can_cancel"] is True
        assert (await o.post(f"/api/explorations/{e2}/cancel")).status_code == 200
        assert store.get_exploration(e2)["status"] == "cancelled"
    # A cancelled audit is never started by the scheduler.
    clock.t = DAY0 + 86400 + 5
    assert await app.state.scheduler_tick() == []


async def test_a_queued_audit_whose_site_is_no_longer_public_is_not_started(cs, offline, monkeypatch) -> None:
    clock = Clock(T0)
    app = _app(cs, clock)
    run = Runner(app, clock)
    async with _client(app) as c:
        vid = await _vid(c, cs)
        _spent(app.state.store, "20261216-000001-aaaaaa", T0, 10.0, vid, cloud.ip_hash(cs.session_secret, IP_A))
        eid = (await _audit(c, "https://moved.example/")).json()["exploration_id"]

    async def private(host):
        return False

    monkeypatch.setattr(cloud, "resolves_public", private)  # the name now points at a private address
    clock.t = DAY0 + 86400 + 5
    assert await app.state.scheduler_tick() == []
    exp = app.state.store.get_exploration(eid)
    assert exp["status"] == "error" and "public internet address" in exp["error"] and run.started == []


# ---------------------------------------------------------------------- the usage table migration


def test_usage_table_gains_person_columns_and_old_rows_count_only_globally(tmp_path) -> None:
    path = tmp_path / "old.db"
    with sqlite3.connect(path) as db:  # the table as deployed before persons were kept
        db.executescript("CREATE TABLE usage (eid TEXT PRIMARY KEY, day TEXT NOT NULL, llm_usd REAL NOT NULL DEFAULT 0);"
                         "INSERT INTO usage VALUES ('20261216-000001-aaaaaa', '2026-12-16', 3.25);")
    store = Store(path)
    Store(path)  # a second open adds nothing twice
    with sqlite3.connect(path) as db:
        cols = [r[1] for r in db.execute("PRAGMA table_info(usage)")]
    assert cols == ["eid", "day", "llm_usd", "vid", "iph", "owner"]
    assert store.usage_on("2026-12-16") == {"audits": 1, "llm_usd": 3.25}
    assert store.person_spend("2026-12-16", "any-visitor", "any-net") == {"vid": 0.0, "iph": 0.0}
    store.record_usage("20261216-000002-aaaaaa", "2026-12-16", 1.0, "v" * 22, "n1")
    store.record_usage("20261216-000002-aaaaaa", "2026-12-16", 1.5)  # progress keeps the person
    assert store.person_spend("2026-12-16", "v" * 22, "n1") == {"vid": 1.5, "iph": 1.5}


# ---------------------------------------------------------------------- the client address (Cloudflare's header first)


def test_client_address_precedence_and_garbage(monkeypatch, caplog) -> None:
    monkeypatch.setattr(cloud, "_warned_no_edge_ip", False)
    all_set = {"true-client-ip": "203.0.113.1", "cf-connecting-ip": "203.0.113.2",
               "x-forwarded-for": "203.0.113.3, 10.0.0.1"}
    assert cloud.client_address(all_set, "10.0.0.9") == "203.0.113.1"
    assert cloud.client_address({**all_set, "true-client-ip": ""}, "10.0.0.9") == "203.0.113.2"
    # A value that is not an IP address is skipped, to the next source.
    assert cloud.client_address({**all_set, "true-client-ip": "evil<script>"}, None) == "203.0.113.2"
    assert cloud.client_address({"true-client-ip": "1.2.3.4, 5.6.7.8", "cf-connecting-ip": "not-an-ip",
                                 "x-forwarded-for": "garbage, 203.0.113.3"}, "10.0.0.9") == "10.0.0.9"
    assert cloud.client_address({"cf-connecting-ip": " 2001:DB8::1 "}, None) == "2001:db8::1"  # normalised
    assert cloud.client_address({}, "10.0.0.9") == "10.0.0.9"
    assert cloud.client_address({}, None) == "unknown"
    # Neither Cloudflare header: the first X-Forwarded-For entry, with one warning that names no address.
    with caplog.at_level("WARNING", logger="accesspath"):
        assert cloud.client_address({"x-forwarded-for": "203.0.113.3, 10.0.0.1"}, "10.0.0.9") == "203.0.113.3"
        assert cloud.client_address({"x-forwarded-for": "203.0.113.4"}, "10.0.0.9") == "203.0.113.4"
    warns = [r.getMessage() for r in caplog.records if "X-Forwarded-For" in r.getMessage()]
    assert len(warns) == 1 and "203.0.113" not in warns[0] and "10.0.0" not in warns[0]
    # With a Cloudflare header present no warning is logged.
    monkeypatch.setattr(cloud, "_warned_no_edge_ip", False)
    caplog.clear()
    cloud.client_address(all_set, None)
    assert not caplog.records


async def test_a_spoofed_forwarded_for_does_not_make_a_new_person(cs, offline) -> None:
    clock = Clock(T0)
    app = _app(cs, clock)
    Runner(app, clock)
    store = app.state.store
    real = "198.51.100.77"
    iph = cloud.ip_hash(cs.session_secret, real)
    _spent(store, "20261216-000001-aaaaaa", T0, 10.0, "earlier-visitor-0001", iph)  # this network's spend today
    for i in range(3):  # a new cookie and a new made-up X-Forwarded-For each time, behind the same edge address
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="https://testserver",
                                     headers={"true-client-ip": real,
                                              "x-forwarded-for": f"192.0.2.{i + 1}, 10.0.0.1"}) as c:
            r = await _audit(c)
            assert r.json()["status"] == "scheduled" and r.json()["reason"] == "person"
            assert store.get_person(r.json()["exploration_id"])["iph"] == iph


async def test_owner_code_rate_limit_ignores_a_spoofed_forwarded_for(cs) -> None:
    app = create_app(cloud_sync=_sync(cs.data_dir, FakeStorage()))
    for i in range(6):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="https://testserver",
                                     headers={"cf-connecting-ip": "198.51.100.88",
                                              "x-forwarded-for": f"192.0.2.{i + 1}"}) as c:
            r = await c.post("/auth/owner", content="code=wrong-guess", headers=FORM)
            assert r.status_code == (401 if i < 5 else 429)
