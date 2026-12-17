"""One-tap health check: every part BRAVO depends on, in plain words, with the fix.

Each check is (name, ok, detail, fix). ok is True / False, or None for "not needed".
Shown on the phone's Brain tab and included in the status report for Claude.
"""
from __future__ import annotations

import os
import urllib.request
from typing import Any

from . import BUILD
from .config import has_credentials


def _check(name: str, ok: bool | None, detail: str, fix: str = "") -> dict[str, Any]:
    return {"name": name, "ok": ok, "detail": detail, "fix": "" if ok else fix}


def internet() -> bool:
    """Online if GitHub answers at all: an HTTP error (rate limit, 403...) still means online."""
    import urllib.error
    try:
        req = urllib.request.Request("https://api.github.com/zen", headers={"User-Agent": f"BRAVO/{BUILD}"})
        with urllib.request.urlopen(req, timeout=6):  # noqa: S310
            return True
    except urllib.error.HTTPError:
        return True
    except Exception:  # noqa: BLE001
        return False


def run(claude_status: str = "unknown", update_info: dict | None = None) -> list[dict[str, Any]]:
    from . import local
    out: list[dict[str, Any]] = []
    net = internet()
    out.append(_check("Internet", net, "PC is online" if net else "PC can't reach the internet",
                      "Check the Dell's Wi-Fi. Updates, Claude and the brain download need it "
                      "(the free brain works offline once downloaded)."))
    if update_info is not None:
        avail = update_info.get("available")
        out.append(_check("Up to date", not avail,
                          f"build {BUILD}" + (f", build {avail['build']} is ready" if avail else " (newest)"),
                          "Tap Update now in the blue bar at the top."))
    name, mem = local.gpu()
    out.append(_check("Graphics card", bool(name) or None,
                      f"{name} ({mem // 1024} GB)" if name else "no NVIDIA card found (brain will run slower on the processor)",
                      ""))
    free = local.free_gb()
    need = local.SIZE_GB.get(local.local_model(), 10) + 2
    ready = local.local_ready()
    cloud = local.is_cloud(local.local_model())
    out.append(_check("Disk space", True if (ready or cloud) else (free >= need if free else None),
                      f"{free} GB free" + ("" if ready else f" (brain needs ~{need} GB)"),
                      "Empty the Recycle Bin and delete big old downloads."))
    up = ready or local.ollama_up()
    out.append(_check("Ollama engine", up, "running" if up else
                      ("installed but not running" if local.ollama_exe() else "not installed"),
                      "Brain tab → Set up free local brain (or restart the PC if it's installed)."))
    out.append(_check("Free brain model", ready, f"{local.local_model()} " + (("connected" if ready else "not connected (sign in to Ollama on the PC)")
                                                          if cloud else ("downloaded" if ready else "not downloaded")),
                      "Brain tab → Set up free local brain."))
    labels = {"working": "key works", "rejected": "key rejected", "nocredit": "no credit",
              "unknown": "key saved, not tested yet"}
    if not has_credentials():
        out.append(_check("Claude", None, "no key (optional: the free brain works without it)"))
    else:
        out.append(_check("Claude", {"working": True, "rejected": False, "nocredit": False}.get(claude_status),
                          labels.get(claude_status, claude_status),
                          "Paste a new key in the Brain tab, add credit, or just use the free brain."))
    able = ready or (has_credentials() and claude_status not in ("rejected", "nocredit"))
    out.append(_check("BRAVO can think", able, "yes" if able else "no brain available yet",
                      "Set up the free local brain in the Brain tab."))
    if os.name == "nt":
        out.append(_check("Starts with Windows", _autostart(), "yes" if _autostart() else "no",
                          "Run the newest installer and answer Y to 'Start BRAVO automatically'."))
        out.append(_check("Stays reachable", None,
                          "BRAVO keeps this PC awake while it runs. If it's a laptop, set Windows so closing "
                          "the lid does nothing (or leave the lid open) and keep it plugged in, so your phone "
                          "can always reach it.", ""))
    return out


def _autostart() -> bool:
    appdata = os.environ.get("APPDATA", "")
    from pathlib import Path
    return (Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / "BRAVO.lnk").exists()


def text(checks: list[dict[str, Any]]) -> str:
    mark = {True: "✓", False: "✗", None: "–"}
    return "\n".join(f"{mark[c['ok']]} {c['name']}: {c['detail']}" + (f"\n    fix: {c['fix']}" if c["fix"] else "")
                     for c in checks)
