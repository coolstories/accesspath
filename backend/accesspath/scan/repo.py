"""A repository to scan: cloned from a public GitHub URL or unpacked from an uploaded zip, then read, never run.

Safety:
- Nothing from the repository is executed: no install, no build, no scripts, no git hooks. A clone is shallow, over
  https only, with hooks disabled and prompts off; symlinks are removed after unpacking, so the static server and the
  source search never leave the repository's directory.
- A zip entry with an absolute path, a ".." part or a symlink type is refused; sizes and file counts are bounded.
- A static site found in the repository (an index.html, or a built dist/ build/ out/ folder) is served from 127.0.0.1
  on a free port, read-only (GET/HEAD), and scanned like any site.
"""

from __future__ import annotations

import asyncio
import functools
import io
import json
import os
import re
import shutil
import stat
import threading
import uuid
import zipfile
from collections import Counter
from dataclasses import asdict, dataclass, field
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from accesspath.config import get_settings

GITHUB_URL = re.compile(r"^https://github\.com/([A-Za-z0-9_.-]{1,100})/([A-Za-z0-9_.-]{1,100}?)(?:\.git)?/?$")
REPO_ID = re.compile(r"^[0-9a-f]{12}$")
MAX_BYTES = 250 * 1024 * 1024
MAX_FILES = 40000
MAX_UPLOAD = 100 * 1024 * 1024
CLONE_TIMEOUT_S = 180
SKIP_DIRS = {"node_modules", ".git", ".next", ".nuxt", ".svelte-kit", "vendor", "coverage", "__pycache__", ".venv",
             "venv", ".cache", ".turbo", ".parcel-cache"}
BUILT_DIRS = ("dist", "build", "out", "_site", "public", "site", "docs", "www", "html")
SOURCE_EXT = {".html", ".htm", ".jsx", ".tsx", ".js", ".ts", ".mjs", ".vue", ".svelte", ".astro", ".php", ".erb",
              ".hbs", ".handlebars", ".njk", ".liquid", ".twig", ".jinja", ".j2", ".ejs", ".pug", ".css", ".scss",
              ".sass", ".less", ".mdx", ".md", ".cshtml", ".razor", ".py", ".rb", ".java", ".kt", ".swift", ".dart"}


class RepoError(ValueError):
    pass


@dataclass
class RepoInfo:
    id: str
    name: str
    source: str  # "github:<owner>/<repo>" or "upload:<filename>"
    files: int = 0
    bytes: int = 0
    languages: dict[str, int] = field(default_factory=dict)
    static_entry: str | None = None  # path of the page to scan, relative to the repo root

    @property
    def root(self) -> Path:
        return repos_dir() / self.id / "src"

    def public(self) -> dict[str, Any]:
        return asdict(self)


def repos_dir() -> Path:
    d = Path(get_settings().data_dir) / "repos"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _new_id() -> str:
    return uuid.uuid4().hex[:12]


def _sanitize(root: Path) -> tuple[int, int, Counter[str]]:
    """Remove symlinks and anything that is not a regular file or directory; count files, bytes and extensions."""
    files = size = 0
    exts: Counter[str] = Counter()
    for dirpath, dirnames, filenames in os.walk(root, topdown=True, followlinks=False):
        for name in list(dirnames):
            p = Path(dirpath) / name
            if p.is_symlink():
                p.unlink()
                dirnames.remove(name)
            elif name == ".git":
                shutil.rmtree(p, ignore_errors=True)
                dirnames.remove(name)
        for name in filenames:
            p = Path(dirpath) / name
            st = os.lstat(p)
            if not stat.S_ISREG(st.st_mode):
                p.unlink()
                continue
            files += 1
            size += st.st_size
            exts[p.suffix.lower() or "(none)"] += 1
            if files > MAX_FILES or size > MAX_BYTES:
                raise RepoError(f"repository too large (limit {MAX_FILES} files, {MAX_BYTES // 2**20} MB)")
    return files, size, exts


def find_static_entry(root: Path) -> str | None:
    """The page to scan when no URL is given: a built folder's index.html first, then one at the root, then any HTML
    page at the root. None when the repository has no static page (an app that must be started: ask for its URL)."""
    for d in BUILT_DIRS:
        if (root / d / "index.html").is_file():
            return f"{d}/index.html"
    if (root / "index.html").is_file():
        return "index.html"
    for sub in ("src", "app", "web", "site", "frontend", "client"):
        for d in ("",) + BUILT_DIRS:
            p = root / sub / d / "index.html" if d else root / sub / "index.html"
            # A source index.html of a bundler app (a <script type="module" src="/src/...">) is not a page by itself.
            if p.is_file() and not re.search(r"<script[^>]+type=[\"']module[\"'][^>]+src=[\"']/?src/", p.read_text(errors="ignore")[:20000]):
                return str(p.relative_to(root))
    pages = sorted(x.name for x in root.glob("*.html"))
    return pages[0] if pages else None


def _finish(rid: str, name: str, source: str) -> RepoInfo:
    root = repos_dir() / rid / "src"
    files, size, exts = _sanitize(root)
    if files == 0:
        raise RepoError("the repository is empty")
    info = RepoInfo(id=rid, name=name, source=source, files=files, bytes=size,
                    languages=dict(exts.most_common(8)), static_entry=find_static_entry(root))
    (repos_dir() / rid / "meta.json").write_text(json.dumps(asdict(info)))
    return info


async def clone_github(url: str) -> RepoInfo:
    m = GITHUB_URL.match(url.strip())
    if not m:
        raise RepoError("give a public GitHub repository URL like https://github.com/owner/repo")
    owner, name = m.group(1), m.group(2)
    rid = _new_id()
    dest = repos_dir() / rid / "src"
    dest.parent.mkdir(parents=True, exist_ok=True)
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "GIT_TERMINAL_PROMPT": "0", "GIT_LFS_SKIP_SMUDGE": "1",
           "GIT_CONFIG_NOSYSTEM": "1", "HOME": str(dest.parent)}
    proc = await asyncio.create_subprocess_exec(
        "git", "-c", "core.hooksPath=/dev/null", "-c", "protocol.allow=never", "-c", "protocol.https.allow=always",
        "-c", "core.symlinks=false", "clone", "--depth", "1", "--single-branch", "--no-tags", "--quiet",
        f"https://github.com/{owner}/{name}.git", str(dest),
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE, env=env)
    try:
        _out, err = await asyncio.wait_for(proc.communicate(), CLONE_TIMEOUT_S)
    except asyncio.TimeoutError:
        proc.kill()
        shutil.rmtree(dest.parent, ignore_errors=True)
        raise RepoError(f"clone took longer than {CLONE_TIMEOUT_S} s")
    if proc.returncode != 0:
        shutil.rmtree(dest.parent, ignore_errors=True)
        msg = (err or b"").decode(errors="ignore").strip().splitlines()
        raise RepoError("could not clone the repository" + (f": {msg[-1][:160]}" if msg else "")
                        + " (only public repositories can be cloned)")
    try:
        return await asyncio.to_thread(_finish, rid, f"{owner}/{name}", f"github:{owner}/{name}")
    except RepoError:
        shutil.rmtree(dest.parent, ignore_errors=True)
        raise


def extract_zip(data: bytes, filename: str = "upload.zip") -> RepoInfo:
    if len(data) > MAX_UPLOAD:
        raise RepoError(f"upload too large (limit {MAX_UPLOAD // 2**20} MB)")
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise RepoError("the upload is not a zip archive") from exc
    infos = zf.infolist()
    if len(infos) > MAX_FILES:
        raise RepoError(f"too many files (limit {MAX_FILES})")
    total = 0
    names = []
    for i in infos:
        n = i.filename.replace("\\", "/")
        parts = [p for p in n.split("/") if p]
        if n.startswith("/") or ".." in parts or re.match(r"^[A-Za-z]:", n):
            raise RepoError(f"unsafe path in the archive: {n[:80]}")
        if stat.S_ISLNK(i.external_attr >> 16):
            continue  # symlinks are never unpacked
        total += i.file_size
        if total > MAX_BYTES:
            raise RepoError(f"archive too large when unpacked (limit {MAX_BYTES // 2**20} MB)")
        names.append((i, parts))
    # A single top-level folder (GitHub's "Download ZIP") is the repository itself.
    tops = {p[0] for _, p in names if p}
    strip = 1 if len(tops) == 1 and all(len(p) > 1 or i.is_dir() for i, p in names) else 0
    rid = _new_id()
    root = repos_dir() / rid / "src"
    root.mkdir(parents=True)
    try:
        for i, parts in names:
            rel = parts[strip:]
            if not rel or any(p in SKIP_DIRS for p in rel[:-1]):
                continue
            target = root.joinpath(*rel)
            if not str(target.resolve()).startswith(str(root.resolve()) + os.sep):
                raise RepoError("unsafe path in the archive")
            if i.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(i) as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst, 1 << 20)
        base = re.sub(r"\.zip$", "", Path(filename).name, flags=re.I)[:80] or "upload"
        return _finish(rid, base, f"upload:{Path(filename).name[:80]}")
    except Exception:
        shutil.rmtree(root.parent, ignore_errors=True)
        raise


def load(rid: str) -> RepoInfo:
    if not REPO_ID.match(rid or ""):
        raise RepoError("unknown repository")
    p = repos_dir() / rid / "meta.json"
    if not p.is_file():
        raise RepoError("unknown repository")
    return RepoInfo(**json.loads(p.read_text()))


# ---------------------------------------------------------------------------------------------------- static serving

class _Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args: Any) -> None:  # quiet
        pass

    def do_POST(self) -> None:  # read-only server
        self.send_error(405)

    do_PUT = do_DELETE = do_PATCH = do_POST

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


_servers: dict[str, tuple[ThreadingHTTPServer, str]] = {}
_lock = threading.Lock()


def serve(info: RepoInfo) -> str:
    """The origin serving the repository's files (started once per repository)."""
    with _lock:
        if info.id in _servers:
            return _servers[info.id][1]
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Handler, directory=str(info.root)))
        httpd.daemon_threads = True
        threading.Thread(target=httpd.serve_forever, name=f"repo-{info.id}", daemon=True).start()
        origin = f"http://127.0.0.1:{httpd.server_address[1]}"
        _servers[info.id] = (httpd, origin)
        return origin


# ---------------------------------------------------------------------------------------------------- source search

_GENERIC = {"active", "selected", "open", "show", "hidden", "item", "btn", "button", "link", "icon", "container",
            "wrapper", "row", "col", "flex", "block", "inline", "card", "nav", "menu", "text", "title", "content"}


def locate(info: RepoInfo, hints: dict[str, Any], limit: int = 3) -> list[dict[str, Any]]:
    """Where an element most likely comes from in the source: files scored by the element's id, classes and text,
    any language. Each hit: file, line (1-based), score, excerpt (a few lines around it)."""
    root = info.root
    elid = (hints.get("id") or "").strip()
    classes = [c for c in (hints.get("classes") or []) if len(c) > 2 and c.lower() not in _GENERIC][:6]
    text = re.sub(r"\s+", " ", (hints.get("text") or "")).strip()[:60]
    tag = (hints.get("tag") or "").lower()
    if not (elid or classes or len(text) >= 3):
        return []
    hits: list[dict[str, Any]] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            p = Path(dirpath) / fn
            if p.suffix.lower() not in SOURCE_EXT or p.stat().st_size > 1_500_000:
                continue
            try:
                lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()
            except OSError:
                continue
            rel = str(p.relative_to(root))
            built = rel.split("/", 1)[0] in BUILT_DIRS and info.static_entry is not None and \
                not info.static_entry.startswith(rel.split("/", 1)[0])
            for i, ln in enumerate(lines):
                s = 0
                if elid and re.search(r"""id\s*=\s*[{"'`]*\s*["'`]?""" + re.escape(elid) + r"""\b""", ln):
                    s += 6
                for c in classes:
                    if re.search(r"(?<![\w-])" + re.escape(c) + r"(?![\w-])", ln):
                        s += 2
                if text and len(text) >= 3 and text.lower() in ln.lower():
                    s += 3
                if s and tag and re.search(r"<" + re.escape(tag) + r"\b", ln):
                    s += 1
                if s >= 3:
                    if p.suffix.lower() in {".css", ".scss", ".sass", ".less"}:
                        s -= 2  # the markup is where the element is made; a stylesheet only styles it
                    if built:
                        s -= 1
                    lo, hi = max(0, i - 4), min(len(lines), i + 6)
                    hits.append({"file": rel, "line": i + 1, "score": s, "excerpt": "\n".join(lines[lo:hi])[:1500],
                                 "excerpt_start": lo + 1})
    hits.sort(key=lambda h: (-h["score"], h["file"], h["line"]))
    out: list[dict[str, Any]] = []
    for h in hits:
        if any(o["file"] == h["file"] and abs(o["line"] - h["line"]) < 8 for o in out):
            continue
        out.append(h)
        if len(out) >= limit:
            break
    return out


def read_file(info: RepoInfo, rel: str) -> str:
    p = (info.root / rel).resolve()
    if not str(p).startswith(str(info.root.resolve()) + os.sep) or not p.is_file():
        raise RepoError("file outside the repository")
    return p.read_text(encoding="utf-8", errors="ignore")


__all__ = ["RepoInfo", "RepoError", "clone_github", "extract_zip", "load", "serve", "locate", "read_file",
           "find_static_entry"]
