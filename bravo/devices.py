"""What's on my Wi-Fi? — Level 1 (Observation) device discovery.

PASSIVE and read-only: it reads the computer's existing neighbor/ARP cache (the list of devices the
PC has already talked to on the local network). It sends no packets, scans nothing, and touches no
other device. Discovering a device is NOT permission to control it — this module only *lists* what's
there. Control/actuation of smart devices is deliberately not built here.

Not verified on real hardware from the build environment (parsing is covered by tests with captured
command output; the live `ip neigh` / `arp -a` call runs on the owner's own PC).
"""
from __future__ import annotations

from . import plainerr as _plainerr
import os
import re
import subprocess
from typing import Any, Callable

from .config import NO_WINDOW

Runner = Callable[..., Any]

_MAC_RE = re.compile(r"([0-9a-fA-F]{2}([:-])[0-9a-fA-F]{2}(?:\2[0-9a-fA-F]{2}){4})")
_IP_RE = re.compile(r"\b(\d{1,3}(?:\.\d{1,3}){3})\b")

# High-confidence OUI prefixes only (never guess a maker we're unsure of — honesty over coverage).
_OUI: dict[str, str] = {
    "b8:27:eb": "Raspberry Pi", "dc:a6:32": "Raspberry Pi", "e4:5f:01": "Raspberry Pi",
    "24:0a:c4": "Espressif (smart-home chip)", "3c:71:bf": "Espressif (smart-home chip)",
    "a4:83:e7": "Apple", "f0:18:98": "Apple", "ac:bc:32": "Apple",
}


def _norm_mac(mac: str) -> str:
    return mac.lower().replace("-", ":")


def mac_vendor(mac: str) -> str:
    """Best-effort maker from the hardware ID prefix; '' when not recognized (never guessed)."""
    return _OUI.get(_norm_mac(mac)[:8], "")


def parse_neighbors(text: str) -> list[dict]:
    """Pull {ip, mac, vendor} rows out of `ip neigh` / `arp -a` output (any of the 3 OS formats)."""
    out: list[dict] = []
    seen: set[str] = set()
    for line in text.splitlines():
        mm = _MAC_RE.search(line)
        im = _IP_RE.search(line)
        if not mm or not im:
            continue  # interface headers, incomplete entries, etc.
        mac = _norm_mac(mm.group(1))
        if mac in ("00:00:00:00:00:00", "ff:ff:ff:ff:ff:ff") or mac in seen:
            continue
        seen.add(mac)
        out.append({"ip": im.group(1), "mac": mac, "vendor": mac_vendor(mac)})
    return out


def _ip_key(ip: str) -> tuple:
    try:
        return tuple(int(x) for x in ip.split("."))
    except ValueError:
        return (0,)


def discover(_run: Runner | None = None) -> dict:
    """List devices in the PC's local neighbor cache. Passive, read-only. Never controls anything."""
    run = _run or subprocess.run  # resolved at call time so the live call is always current
    cmd = ["arp", "-a"] if os.name == "nt" else ["ip", "neigh"]
    try:
        r = run(cmd, capture_output=True, text=True, errors="replace", timeout=10, **NO_WINDOW)
        text = (getattr(r, "stdout", "") or "") + (getattr(r, "stderr", "") or "")
    except Exception as e:  # noqa: BLE001
        why = ("this PC's network-list tool isn't available" if isinstance(e, FileNotFoundError)
               else _plainerr.why(e))
        return {"ok": False, "message": f"Couldn't read the device list — {why}."}
    devices = sorted(parse_neighbors(text), key=lambda d: _ip_key(d["ip"]))
    return {"ok": True, "count": len(devices), "devices": devices,
            "note": "Read-only list of devices seen on your network. BRAVO doesn't control them."}
