"""Self-update: BRAVO checks an update feed, downloads the newer installer,
verifies it, and runs it in the background.

The feed is a small JSON file published next to the installers:

    {"build": 9, "installer": "BRAVO-install-9.py", "sha256": "<hex>", "notes": "..."}

`installer` may be relative to the feed URL. The download must match `sha256`
exactly or nothing runs. The installer is started with the *base* Python (not
BRAVO's own environment, which it is about to replace), in unattended `--yes`
mode; it stops this BRAVO, updates, and starts BRAVO again.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path
from urllib.parse import urljoin

from . import BUILD
from .config import Settings

# Baked into each build once a public update feed exists; .env can override.
# GitHub's API serves the newest file instantly; raw.githubusercontent.com can lag ~5 minutes
# (and ignores ?query cache-busting), so it is only the backup.
DEFAULT_FEED = "https://api.github.com/repos/Brandoisprince/bravo/contents/updates/latest.json"
BACKUP_FEED = "https://raw.githubusercontent.com/Brandoisprince/bravo/main/updates/latest.json"

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def feed_url() -> str:
    return os.environ.get("BRAVO_UPDATE_URL", DEFAULT_FEED).strip()


def _get(url: str, timeout: int = 20) -> bytes:
    headers = {"User-Agent": f"BRAVO/{BUILD}"}
    if "api.github.com" in url:
        headers["Accept"] = "application/vnd.github.raw"  # the file itself, not JSON metadata
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 - https feed set by owner
        return r.read(50 * 1024 * 1024)


def check(url: str | None = None) -> dict | None:
    """Return the feed entry if it offers a newer build, else None. Raises on network errors."""
    url = url if url is not None else feed_url()
    if not url:
        return None
    try:
        info = json.loads(_get(url, timeout=10))
    except Exception:
        if url != DEFAULT_FEED:
            raise
        url = BACKUP_FEED  # API unreachable or rate-limited: use the (maybe slightly stale) mirror
        info = json.loads(_get(url, timeout=10))
    build = int(info["build"])
    if build <= BUILD:
        return None
    return {"build": build, "url": urljoin(url, str(info["installer"])),
            "sha256": str(info["sha256"]).lower(), "notes": str(info.get("notes", ""))[:2000]}


def download(info: dict, settings: Settings) -> Path:
    data = _get(info["url"], timeout=120)
    digest = hashlib.sha256(data).hexdigest()
    if digest != info["sha256"]:
        raise ValueError(f"update rejected: checksum mismatch (got {digest[:12]}…)")
    d = settings.home / "updates"
    d.mkdir(parents=True, exist_ok=True)
    path = d / f"BRAVO-install-{info['build']}.py"
    path.write_bytes(data)
    prune(d, keep=path)
    return path


def prune(folder: Path, keep: Path, log_max: int = 1_000_000) -> None:
    """Hourly builds must not fill the PC: keep only the newest installer, and a short update log."""
    for old in folder.glob("BRAVO-install-*.py"):
        if old.resolve() != keep.resolve():
            try:
                old.unlink()
            except OSError:
                pass
    log = folder.parent / "update.log"
    try:
        if log.stat().st_size > log_max:
            tail = log.read_bytes()[-log_max // 2:]
            log.write_bytes(b"(older lines trimmed)\n" + tail[tail.find(b"\n") + 1:])
    except OSError:
        pass


def base_python() -> list[str]:
    """A Python outside BRAVO's .venv (the installer replaces .venv)."""
    exe = Path(getattr(sys, "_base_executable", "") or sys.executable)
    venv = (PROJECT_ROOT / ".venv").resolve()
    if exe.exists() and venv not in exe.resolve().parents:
        if os.name == "nt" and exe.name.lower() == "pythonw.exe":
            exe = exe.with_name("python.exe")
        return [str(exe)]
    return ["py"] if os.name == "nt" else ["python3"]


def launch_installer(path: Path, settings: Settings, popen=subprocess.Popen) -> None:
    cmd = base_python() + [str(path), str(PROJECT_ROOT), "--yes"]
    log = open(settings.home / "update.log", "a", encoding="utf-8")  # noqa: SIM115 - child owns it
    kwargs: dict = {"cwd": str(settings.home), "stdout": log, "stderr": subprocess.STDOUT,
                    "stdin": subprocess.DEVNULL}
    if os.name == "nt":
        kwargs["creationflags"] = 0x00000008 | 0x00000200 | 0x08000000  # detached, new group, no window
    else:
        kwargs["start_new_session"] = True
    popen(cmd, **kwargs)
