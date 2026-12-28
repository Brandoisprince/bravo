"""Can the phone reach BRAVO? Fixes and read-only checks for "the page is white / won't load".

* front_door(): a tiny helper on port 80 so typing just the PC's address (http://192.168.x.y,
  no ":8765") still lands on BRAVO. It only ever answers with a redirect to BRAVO's real port (same host, same path) —
  it serves nothing else. If port 80 is taken or not allowed, it quietly does nothing.
* windows_checks(): read-only look at the two Windows settings that silently block a phone:
  the Wi-Fi marked "Public", and a firewall rule blocking Python. Never changes anything.
* PHONE_TIPS: the plain-English checklist shown on the PC and in diagnostics.
"""
from __future__ import annotations

import os
import re
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable

PHONE_TIPS = (
    "Old BRAVO icon shows a blank WHITE page? Delete it, open the link in Safari, then Share → "
    "Add to Home Screen again. New icons open in Safari, which says what's wrong instead of going white.",
    "Your phone must be on your HOME Wi-Fi (Settings → Wi-Fi). On 5G/LTE the 192.168… address "
    "can't work. For away-from-home use, set up the Secure link (Tailscale) in the PC tab.",
    "Type the whole link including :8765 — e.g. http://192.168.0.219:8765 — or scan the QR code "
    "on the PC.",
    "The PC must be on and BRAVO running (the BRAVO icon / black window on the PC).",
    "If it still won't load: on the PC, Settings → Network & internet → Wi-Fi → your network → "
    "set it to Private.",
)


def _redirect_handler(port: int):
    class Door(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            host = (self.headers.get("Host") or "").split(":")[0]
            if not re.fullmatch(r"[A-Za-z0-9.\-]{1,253}", host or ""):
                self.send_response(400)
                self.end_headers()
                return
            # keep the path AND query: the phone app's saved address carries its key as /?k=…
            # (the #key=… fragment survives a redirect on its own). Same host only.
            path = self.path if self.path.startswith("/") and not self.path.startswith("//") else "/"
            path = re.sub(r"[\r\n\x00-\x1f]", "", path)[:2048]
            self.send_response(302)
            self.send_header("Location", f"http://{host}:{port}{path}")
            self.send_header("Content-Length", "0")
            self.end_headers()

        do_HEAD = do_GET

        def log_message(self, *a):  # quiet
            pass
    return Door


def front_door(port: int = 8765, listen: str = "0.0.0.0", door_port: int = 80) -> ThreadingHTTPServer | None:
    """Start the redirect helper in the background. Never raises; None if port 80 isn't free."""
    try:
        srv = ThreadingHTTPServer((listen, door_port), _redirect_handler(port))
    except OSError:
        return None
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def _ps(cmd: str, _run: Callable | None = None) -> str:
    run = _run or subprocess.run
    try:
        r = run(["powershell", "-NoProfile", "-NonInteractive", "-Command", cmd],
                capture_output=True, text=True, errors="replace", timeout=15)
        return r.stdout or ""
    except Exception:  # noqa: BLE001
        return ""


def public_networks(text: str) -> list[str]:
    """Names of connected networks Windows treats as Public (from Get-NetConnectionProfile)."""
    out, name = [], ""
    for line in text.splitlines():
        k, _, v = line.partition(":")
        k, v = k.strip(), v.strip()
        if k == "Name":
            name = v
        elif k == "NetworkCategory" and v.lower() == "public":
            out.append(name or "your network")
    return out


def blocked_python(text: str) -> bool:
    """True if an enabled inbound firewall rule BLOCKS python/pythonw (from Get-NetFirewallRule)."""
    for block in re.split(r"\n\s*\n", text):
        b = block.lower()
        if ("python" in b and re.search(r"action\s*:\s*block", b) and re.search(r"direction\s*:\s*inbound", b)
                and not re.search(r"enabled\s*:\s*false", b)):
            return True
    return False


_LID = {1: "sleep", 2: "hibernate", 3: "shut down"}


def lid_actions(text: str) -> tuple[int | None, int | None]:
    """(plugged-in, on-battery) lid action from `powercfg /query … LIDACTION`: 0 nothing, 1 sleep,
    2 hibernate, 3 shut down. Only the two 'Current … Index: 0x…' values are hex, any PC language."""
    vals = [int(h, 16) for h in re.findall(r"0x([0-9a-fA-F]{8})\b", text)]
    return (vals[0], vals[1]) if len(vals) >= 2 else (None, None)


def windows_checks(_run: Callable | None = None, _os: str | None = None) -> list[dict]:
    """Read-only. [{problem, fix}] — empty when nothing is wrong or not on Windows."""
    if (_os or os.name) != "nt":
        return []
    found = []
    for n in public_networks(_ps("Get-NetConnectionProfile | Format-List Name,NetworkCategory", _run)):
        found.append({"problem": f"Windows treats the network “{n}” as Public, which blocks your phone.",
                      "fix": "PC: Settings → Network & internet → Wi-Fi → your network → Private."})
    rules = _ps("Get-NetFirewallRule -Direction Inbound -Action Block -Enabled True | "
                "Where-Object { $_.DisplayName -match 'python' } | Format-List DisplayName,Direction,Action,Enabled",
                _run)
    if blocked_python(rules):
        found.append({"problem": "A Windows Firewall rule blocks Python (BRAVO) from your phone — "
                                 "probably “Cancel” was pressed on the network question once.",
                      "fix": "PC: Start → “Allow an app through Windows Firewall” → tick Python, Private."})
    ac, dc = lid_actions(_ps("powercfg /query SCHEME_CURRENT SUB_BUTTONS LIDACTION", _run))
    if ac in _LID:
        found.append({"problem": f"Closing the laptop lid makes the PC {_LID[ac]} — then your phone gets a "
                                 "white page / “can't connect” until you open it again.",
                      "fix": "PC: Start → type “lid” → Change what closing the lid does → "
                             "When plugged in: Do nothing → Save. Keep the laptop plugged in."})
    elif dc in _LID:
        found.append({"problem": f"On battery, closing the lid makes the PC {_LID[dc]} (plugged in is fine).",
                      "fix": "Keep the laptop plugged in when you want BRAVO from your phone."})
    return found
