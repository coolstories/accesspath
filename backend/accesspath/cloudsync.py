"""Cloud deployment: keep audit results in a private Supabase Storage bucket (Render's free disk is wiped on every
restart and spin-down).

Layout in the bucket (private; only this server holds the key, from SUPABASE_SERVICE_KEY or SUPABASE_SECRET_KEY, never logged or sent out):
  db/accesspath.db.gz           consistent SQLite snapshot (sqlite3 backup API), gzip
  x-<eid>/S0.jpg ...            an audit's screenshots, uploaded as they are (already JPEG q55-70)
  x-<eid>/events.json.gz        its event log, gzip
  <run_id>/standard-001.png ... a task run's screenshots, re-encoded with a 256-colour palette when that is clearly
                                smaller and the picture stays faithful (mean pixel error checked), else as they are

Behaviour:
* restore() runs once at start-up, before the database is opened. "Nothing stored yet" starts a fresh database. A
  failed download (network, provider error) never leads to an empty database overwriting the stored one: database
  uploads stay blocked and new audits are refused until a later restore attempt succeeds.
* request(eid) asks for a sync of that audit's files plus a database snapshot; requests are coalesced and spaced at
  least DEBOUNCE_S apart (urgent=True for an audit's end). Only files whose size or mtime changed since their last
  upload are sent (manifest kept in the database itself, so it survives restarts with it).
* fetch(rel) reads through: a file missing locally (after a restart) is downloaded into the local cache.
* A failed upload is logged and retried at the next sync; it never fails an audit.
* Storage is capped (settings.cloud_storage_mb, under the free plan's 1 GB): at the cap new audits are refused;
  nothing is ever deleted automatically.
"""

from __future__ import annotations

import asyncio
import gzip
import io
import json
import logging
import os
import re
import sqlite3
import tempfile
import time
from pathlib import Path
from typing import Any
from urllib.parse import quote

import httpx

log = logging.getLogger("accesspath.cloudsync")

DB_KEY = "db/accesspath.db.gz"
DEBOUNCE_S = 15.0
FILES_BUDGET_S = 60.0   # per sync cycle: files left over go in the next cycle, so a slow upload never holds up the database
HTTP_TIMEOUT = httpx.Timeout(30.0, connect=10.0)
RETRY_DELAYS = (1.0, 2.0, 4.0, 8.0)
MANIFEST_KEY = "cloudsync:manifest"
HARD_CAP_FACTOR = 1.15  # an audit already admitted may finish its uploads a little past the cap, never further
_REL = re.compile(r"^(x-)?[0-9]{8}-[0-9]{6}-[0-9a-f]{6}(-r)?/[A-Za-z0-9][A-Za-z0-9_.-]{0,80}$")
# A palette re-encoding is kept only when it saves at least this share and stays this close to the original.
PNG_MIN_SAVING = 0.30
PNG_MAX_MEAN_ERROR = 4.0  # mean absolute difference per channel, 0-255


class StorageUnavailable(RuntimeError):
    pass


def png_compact(data: bytes) -> bytes:
    """A 256-colour palette PNG of the same screenshot when that is clearly smaller and faithful; else the original.
    Same size in pixels, still a PNG (served under the same name)."""
    try:
        from PIL import Image, ImageChops, ImageStat
    except ImportError:
        return data
    try:
        with Image.open(io.BytesIO(data)) as im:
            rgb = im.convert("RGB")
            pal = rgb.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
            buf = io.BytesIO()
            pal.save(buf, format="PNG", optimize=True)
            out = buf.getvalue()
            if len(out) > (1 - PNG_MIN_SAVING) * len(data):
                return data
            diff = ImageChops.difference(rgb, pal.convert("RGB"))
            if max(ImageStat.Stat(diff).mean) > PNG_MAX_MEAN_ERROR:
                return data
            return out
    except Exception:
        return data


class CloudSync:
    def __init__(self, data_dir: Path, *, url: str | None = None, key: str | None = None, bucket: str | None = None,
                 storage_mb: float = 800.0, transport: httpx.BaseTransport | None = None,
                 async_transport: httpx.AsyncBaseTransport | None = None) -> None:
        self.data_dir = Path(data_dir)
        self.db_path = self.data_dir / "accesspath.db"
        self.artifacts = self.data_dir / "artifacts"
        self.url = (url if url is not None else os.environ.get("SUPABASE_URL", "")).strip().rstrip("/")
        self.__key = (key if key is not None else
                      os.environ.get("SUPABASE_SERVICE_KEY") or os.environ.get("SUPABASE_SECRET_KEY") or "").strip()
        self.bucket = (bucket if bucket is not None else os.environ.get("SUPABASE_BUCKET", "accesspath")).strip()
        self.cap_bytes = int(storage_mb * 2**20)
        self._transport, self._atransport = transport, async_transport
        self.restored = False          # the stored database (or "nothing stored yet") was read successfully
        self.restore_error = ""
        self.restored_at: float | None = None
        self.last_sync: dict[str, Any] = {}
        self._pending: set[str] = set()
        self._db_due = False
        self._urgent = False
        self._wake: asyncio.Event | None = None
        self._lock: asyncio.Lock | None = None
        self._last_run = 0.0
        self._task: asyncio.Task[Any] | None = None
        self.store: Any = None  # set by the app once the database is open
        self.on_restored: Any = None  # called after a restore that succeeded only after start-up

    def __repr__(self) -> str:
        return f"CloudSync(bucket={self.bucket!r}, configured={self.configured})"

    @property
    def configured(self) -> bool:
        return bool(self.url.startswith("https://") and self.__key and re.fullmatch(r"[a-z0-9][a-z0-9_-]{2,62}", self.bucket))

    def _headers(self, content_type: str | None = None) -> dict[str, str]:
        h = {"apikey": self.__key}
        if self.__key.startswith("eyJ"):  # a legacy JWT service_role key also goes in Authorization
            h["Authorization"] = f"Bearer {self.__key}"
        if content_type:
            h["Content-Type"] = content_type
        return h

    def _object_url(self, key: str) -> str:
        return f"{self.url}/storage/v1/object/{self.bucket}/{quote(key, safe='/')}"

    # ------------------------------------------------------------------ start-up (synchronous)

    def restore(self, attempts: int = 3) -> bool:
        """Download the stored database into place. True when the server can write snapshots safely."""
        if not self.configured:
            self.restore_error = "storage is not configured (SUPABASE_URL, SUPABASE_SERVICE_KEY)"
            return False
        self.data_dir.mkdir(parents=True, exist_ok=True)
        for i in range(attempts):
            try:
                with httpx.Client(timeout=60.0, transport=self._transport) as client:
                    self._ensure_bucket(client)
                    r = client.get(self._object_url(DB_KEY), headers=self._headers())
                if r.status_code in (400, 404) and _not_found(r):
                    self._mark_restored("nothing stored yet: a new database")
                    return True
                if r.status_code != 200:
                    raise StorageUnavailable(f"database download failed: HTTP {r.status_code}")
                self._install_db(gzip.decompress(r.content))
                self._mark_restored(f"database restored ({len(r.content)} bytes compressed)")
                return True
            except Exception as exc:  # network, provider or a corrupt snapshot: never start from an empty database
                self.restore_error = f"{exc.__class__.__name__}: {str(exc)[:200]}"
                log.warning("cloudsync restore attempt %d failed: %s", i + 1, self.restore_error)
                if i + 1 < attempts:
                    time.sleep(RETRY_DELAYS[min(i, len(RETRY_DELAYS) - 1)])
        return False

    def _mark_restored(self, note: str) -> None:
        self.restored, self.restore_error, self.restored_at = True, "", time.time()
        log.info("cloudsync: %s", note)

    def _ensure_bucket(self, client: httpx.Client) -> None:
        r = client.get(f"{self.url}/storage/v1/bucket/{self.bucket}", headers=self._headers())
        if r.status_code == 200:
            if r.json().get("public"):
                raise StorageUnavailable(f"bucket {self.bucket!r} is public: make it private first")
            return
        c = client.post(f"{self.url}/storage/v1/bucket", headers=self._headers("application/json"),
                        json={"id": self.bucket, "name": self.bucket, "public": False, "file_size_limit": 10 * 2**20})
        if c.status_code >= 400 and "already exists" not in c.text.lower():
            raise StorageUnavailable(f"bucket check failed: HTTP {r.status_code}, create: HTTP {c.status_code}")

    def _install_db(self, raw: bytes) -> None:
        fd, tmp = tempfile.mkstemp(dir=self.data_dir, suffix=".restore")
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(raw)
            conn = sqlite3.connect(tmp)
            try:
                ok = conn.execute("PRAGMA integrity_check").fetchone()[0]
            finally:
                conn.close()
            if ok != "ok":
                raise StorageUnavailable("the stored database snapshot failed its integrity check")
            os.replace(tmp, self.db_path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)

    # ------------------------------------------------------------------ background syncing

    def start(self) -> None:
        if self._task is None and self.configured:
            self._wake, self._lock = asyncio.Event(), asyncio.Lock()
            self._task = asyncio.create_task(self._loop())
            if not self.restored:
                self._wake.set()  # keep trying to read the stored database

    async def stop(self) -> None:
        """Final flush (best effort) at shutdown."""
        if self._task is None:
            return
        self._task.cancel()
        try:
            await self._task
        except (asyncio.CancelledError, Exception):
            pass
        self._task = None
        try:
            await asyncio.wait_for(self.sync_now(), 25)  # the database goes first
        except Exception:
            pass

    def request(self, eid: str | None = None, urgent: bool = False) -> None:
        if eid:
            self._pending.add(eid)
        self._db_due = True
        self._urgent = self._urgent or urgent
        if self._wake is not None:
            self._wake.set()

    async def _loop(self) -> None:
        assert self._wake is not None
        while True:
            await self._wake.wait()
            if not self._urgent:
                await asyncio.sleep(max(0.0, DEBOUNCE_S - (time.monotonic() - self._last_run)))
            self._wake.clear()
            try:
                await self.sync_now()
            except Exception as exc:  # logged; the next request retries
                log.warning("cloudsync: sync failed: %s", str(exc)[:200])
            if not self.restored:
                if await asyncio.to_thread(self.restore, 1):
                    log.info("cloudsync: storage reachable again; database restored")
                    if self.on_restored is not None:
                        self.on_restored()
                else:
                    await asyncio.sleep(30)
                    self._wake.set()

    async def sync_now(self) -> dict[str, Any]:
        """One cycle: the database snapshot first (the results themselves), then changed files within a time budget.
        Whatever is left (or failed) is retried in the next cycle, which is scheduled here."""
        lock = self._lock or asyncio.Lock()
        async with lock:
            self._urgent = False
            t0 = self._last_run = time.monotonic()
            pending, self._pending = set(self._pending), set()
            db_due, self._db_due = self._db_due, False
            result: dict[str, Any] = {"at": time.time(), "files": 0, "bytes": 0, "errors": 0}
            async with httpx.AsyncClient(timeout=HTTP_TIMEOUT, transport=self._atransport) as client:
                if db_due:
                    if not self.restored:
                        result["db"] = "blocked: the stored database has not been read yet"
                        self._db_due = True
                    else:
                        try:
                            result["db"] = await asyncio.wait_for(self._upload_db(client), FILES_BUDGET_S)
                        except Exception as exc:
                            result["errors"] += 1
                            self._db_due = True
                            result["db"] = f"failed: {exc.__class__.__name__} {str(exc)[:200]}"
                            log.warning("cloudsync: database snapshot not uploaded: %s", result["db"])
                deadline = time.monotonic() + FILES_BUDGET_S
                for eid in sorted(pending):
                    try:
                        n, b, done = await self._sync_audit(client, eid, deadline)
                        result["files"] += n
                        result["bytes"] += b
                        if not done:
                            self._pending.add(eid)
                    except Exception as exc:
                        result["errors"] += 1
                        self._pending.add(eid)  # retried next time
                        log.warning("cloudsync: audit %s files not uploaded: %s %s", eid, exc.__class__.__name__,
                                    str(exc)[:200])
            if result["files"]:
                self._db_due = True  # the upload manifest changed: snapshot it again next cycle
            result["seconds"] = round(time.monotonic() - t0, 1)
            self.last_sync = result
            log.info("cloudsync: %s", json.dumps(result))
            if (self._pending or self._db_due) and self._wake is not None:
                self._wake.set()  # another (debounced) cycle
            return result

    async def _put(self, client: httpx.AsyncClient, key: str, body: bytes, content_type: str) -> None:
        last = ""
        for i, delay in enumerate(RETRY_DELAYS):
            try:
                r = await client.post(self._object_url(key), content=body,
                                      headers={**self._headers(content_type), "x-upsert": "true",
                                               "cache-control": "max-age=60"})
                if r.status_code < 300:
                    return
                last = f"HTTP {r.status_code}"
                if r.status_code not in (408, 429, 500, 502, 503, 504):
                    break
            except httpx.HTTPError as exc:
                last = exc.__class__.__name__
            if i + 1 < len(RETRY_DELAYS):
                await asyncio.sleep(delay)
        raise StorageUnavailable(f"upload of {key} failed ({last})")

    async def _upload_db(self, client: httpx.AsyncClient) -> str:
        raw = await asyncio.to_thread(self._snapshot)
        body = gzip.compress(raw, 6)
        await self._put(client, DB_KEY, body, "application/gzip")
        self._set_manifest_entry("__db__", [len(raw), 0, len(body)])
        return f"uploaded {len(body)} bytes"

    def _snapshot(self) -> bytes:
        """A consistent copy of the live database (sqlite3 online backup API)."""
        fd, tmp = tempfile.mkstemp(dir=self.data_dir, suffix=".snap")
        os.close(fd)
        try:
            src = sqlite3.connect(self.db_path, timeout=10)
            dst = sqlite3.connect(tmp)
            try:
                src.backup(dst)
            finally:
                dst.close()
                src.close()
            return Path(tmp).read_bytes()
        finally:
            os.unlink(tmp)

    # ------------------------------------------------------------------ manifest and quota

    def _manifest(self) -> dict[str, list[int]]:
        if self.store is None:
            return {}
        try:
            return json.loads(self.store.kv_get(MANIFEST_KEY) or "{}")
        except ValueError:
            return {}

    def _set_manifest_entry(self, rel: str, entry: list[int]) -> None:
        if self.store is None:
            return
        m = self._manifest()
        m[rel] = entry
        self.store.kv_set(MANIFEST_KEY, json.dumps(m, separators=(",", ":")))

    def stored_bytes(self) -> int:
        return sum(int(v[2]) for v in self._manifest().values() if len(v) >= 3)

    def over_quota(self) -> bool:
        return self.stored_bytes() >= self.cap_bytes

    def status(self) -> dict[str, Any]:
        return {"configured": self.configured, "restored": self.restored, "restored_at": self.restored_at,
                "error": self.restore_error or None, "stored_mb": round(self.stored_bytes() / 2**20, 1),
                "cap_mb": round(self.cap_bytes / 2**20), "last_sync": self.last_sync or None}

    async def _sync_audit(self, client: httpx.AsyncClient, eid: str, deadline: float | None = None) -> tuple[int, int, bool]:
        dirs = [f"x-{eid}"] + (self.store.child_run_ids(eid) if self.store is not None else [])
        manifest = self._manifest()
        files = sent = 0
        for d in dirs:
            folder = self.artifacts / d
            if not folder.is_dir():
                continue
            for p in sorted(folder.iterdir()):
                rel = f"{d}/{p.name}"
                if not p.is_file() or not _REL.match(rel):
                    continue
                st = p.stat()
                old = manifest.get(rel)
                if old and old[0] == st.st_size and old[1] == st.st_mtime_ns:
                    continue  # unchanged since its last upload
                if self.stored_bytes() >= self.cap_bytes * HARD_CAP_FACTOR:
                    raise StorageUnavailable("storage cap reached: upload stopped")
                left = (deadline - time.monotonic()) if deadline is not None else 300.0
                if left <= 0:
                    return files, sent, False
                key, body, ctype = await asyncio.to_thread(_encode, p)
                await asyncio.wait_for(self._put(client, key, body, ctype), max(5.0, left))
                self._set_manifest_entry(rel, [st.st_size, st.st_mtime_ns, len(body)])
                manifest[rel] = [st.st_size, st.st_mtime_ns, len(body)]
                files += 1
                sent += len(body)
        return files, sent, True

    # ------------------------------------------------------------------ read-through

    async def fetch(self, rel: str) -> Path | None:
        """The local copy of an artifact, downloaded from the bucket when it is not on this disk (None: not stored)."""
        if not _REL.match(rel) or not self.configured:
            return None
        local = self.artifacts / rel
        if local.is_file():
            return local
        key = rel + ".gz" if rel.endswith(".json") else rel
        try:
            async with httpx.AsyncClient(timeout=HTTP_TIMEOUT, transport=self._atransport) as client:
                r = await client.get(self._object_url(key), headers=self._headers())
        except httpx.HTTPError:
            return None
        if r.status_code != 200:
            return None
        data = gzip.decompress(r.content) if key.endswith(".gz") else r.content
        local.parent.mkdir(parents=True, exist_ok=True)
        tmp = local.with_suffix(local.suffix + ".part")
        tmp.write_bytes(data)
        os.replace(tmp, local)
        st = local.stat()
        if self.store is not None:
            old = self._manifest().get(rel)
            self._set_manifest_entry(rel, [st.st_size, st.st_mtime_ns, old[2] if old and len(old) >= 3 else len(r.content)])
        return local


def _encode(p: Path) -> tuple[str, bytes, str]:
    rel = f"{p.parent.name}/{p.name}"
    data = p.read_bytes()
    if p.suffix == ".json":
        return rel + ".gz", gzip.compress(data, 6), "application/gzip"
    if p.suffix == ".png":
        return rel, png_compact(data), "image/png"
    if p.suffix in (".jpg", ".jpeg"):
        return rel, data, "image/jpeg"
    return rel, data, "application/octet-stream"


def _not_found(r: httpx.Response) -> bool:
    if r.status_code == 404:
        return True
    try:  # Supabase answers a missing object with HTTP 400 and {"statusCode": "404", "error": "not_found"}
        body = r.json()
    except ValueError:
        return False
    return str(body.get("statusCode")) == "404" or "not_found" in str(body.get("error", "")).lower() \
        or "not found" in str(body.get("message", "")).lower()


__all__ = ["CloudSync", "StorageUnavailable", "png_compact", "DB_KEY"]
