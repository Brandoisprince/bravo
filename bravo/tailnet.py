"""Away from home, privately: BRAVO over Tailscale.

Tailscale is an encrypted private network between your own devices (each device signs in with
your account; you can remove any device in one click). BRAVO uses it two ways:

- **Private address**: every PC gets a 100.x.y.z address that works from anywhere, only for
  your devices. Fleet codes and the shared brain prefer it, so PC-to-PC traffic is encrypted
  even on a Wi-Fi other people use.
- **Secure link (HTTPS)**: `tailscale serve` gives BRAVO a real https:// address, again only
  inside your private network. That unlocks the phone's mic and, later, notifications.

Never `tailscale funnel`: that would put BRAVO on the public internet. This module has no way
to call it.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from typing import Any, Callable

from .config import NO_WINDOW

Runner = Callable[..., Any]
DOWNLOAD_PC = "https://tailscale.com/download/windows"
DOWNLOAD_IPHONE = "https://apps.apple.com/app/tailscale/id1470499037"


def exe() -> str:
    found = shutil.which("tailscale")
    if found:
        return found
    win = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Tailscale", "tailscale.exe")
    return win if os.name == "nt" and os.path.exists(win) else ""


def _run(args: list[str], run: Runner = subprocess.run, timeout: float = 20) -> tuple[int, str]:
    if "funnel" in args:  # public internet: never
        raise ValueError("BRAVO never uses tailscale funnel")
    path = exe()
    if not path:
        return 127, "Tailscale isn't installed"
    try:
        r = run([path, *args], capture_output=True, text=True, encoding="utf-8", errors="replace",  # build 331
                timeout=timeout, **NO_WINDOW)
        return r.returncode, ((r.stdout or "") + (r.stderr or "")).strip()
    except Exception as e:  # noqa: BLE001
        return 1, f"{type(e).__name__}: {e}"


def status(run: Runner = subprocess.run, timeout: float = 20) -> dict[str, Any]:
    st: dict[str, Any] = {"installed": bool(exe()), "running": False, "ip": "", "dns": "", "serving": False}
    if not st["installed"]:
        return st
    code, out = _run(["status", "--json"], run, timeout=timeout)
    try:
        d = json.loads(out)
    except json.JSONDecodeError:
        return st
    me = d.get("Self") or {}
    st["running"] = d.get("BackendState") == "Running"
    st["ip"] = next((ip for ip in me.get("TailscaleIPs") or [] if ip.count(".") == 3), "")
    st["dns"] = (me.get("DNSName") or "").rstrip(".")
    code, out = _run(["serve", "status", "--json"], run, timeout=timeout)
    try:
        sv = json.loads(out or "{}")
        st["serving"] = bool(sv.get("Web") or sv.get("TCP"))
    except json.JSONDecodeError:
        pass
    return st


def secure_link_on(port: int, run: Runner = subprocess.run) -> str:
    """HTTPS address for BRAVO, reachable only by the owner's own Tailscale devices."""
    code, out = _run(["serve", "--bg", f"http://127.0.0.1:{port}"], run, timeout=40)
    if code == 0:
        return "✓ Secure link on (only your own Tailscale devices can open it)."
    if "login.tailscale.com" in out or "not enabled" in out.lower():
        return ("One-time step: Tailscale needs HTTPS switched on for your account. Open this link, tap Enable, "
                "then tap the button again:\n" + out)
    return "Couldn't turn on the secure link: " + out[-400:]


def secure_link_off(run: Runner = subprocess.run) -> str:
    code, out = _run(["serve", "reset"], run)
    return "Secure link off." if code == 0 else "Couldn't turn it off: " + out[-300:]


def urls(port: int, key: str, st: dict[str, Any] | None = None) -> dict[str, str]:
    st = st if st is not None else status()
    out: dict[str, str] = {}
    if st.get("running") and st.get("ip"):
        out["private"] = f"http://{st['ip']}:{port}/?k={key}"
    if st.get("serving") and st.get("dns"):
        out["secure"] = f"https://{st['dns']}/?k={key}"
    return out
