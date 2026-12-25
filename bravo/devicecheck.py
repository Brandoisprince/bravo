"""Device self-test — BRAVO checks the owner's own devices and says, in plain words, what works.

Runs on the owner's PC (the only machine on his Wi-Fi). LOOK-ONLY: it asks devices who they are
and what they're doing, and never changes anything — so it's safe to run on its own every few
hours. The one test that actually controls something (the Roku "wiggle": volume up, then back
down) lives in smarthome.roku_wiggle and only runs on the owner's tap.

Each check is {name, status: ok|warn|fail|info, detail, fix}.
"""
from __future__ import annotations

from . import plainerr as _plainerr
from typing import Any, Callable

from . import smarthome

EVERY_SECONDS = 6 * 3600  # automatic look-only run


def _c(name: str, status: str, detail: str, fix: str = "") -> dict:
    return {"name": name, "status": status, "detail": detail, "fix": fix}


def run(store: Any, _find_rokus: Callable[[], dict] | None = None,
        _find_ps: Callable[[], dict] | None = None, _http: Any = None) -> dict:
    """Test every device BRAVO knows about plus a fresh look around. Never raises."""
    checks: list[dict] = []
    devs = smarthome.list_devices(store)

    # 1. the Rokus the owner added: reachable? who? on? what's playing?
    for d in [d for d in devs if d.get("protocol") == "roku"]:
        name, host = d.get("name", "TV"), d.get("host", "")
        try:
            info = smarthome.roku_info(host, _http=_http)
        except Exception as e:  # noqa: BLE001
            checks.append(_c(name, "fail", f"Didn't answer at {host} ({_plainerr.why(e)}).",
                             "Make sure the TV is plugged in and on the same Wi-Fi. If it moved to a "
                             "new address, tap Find my Roku and add it again."))
            continue
        power = "on" if info.get("power") == "PowerOn" else (info.get("power") or "unknown")
        playing = ""
        if power == "on":
            try:
                playing = smarthome.roku_active_app(host, _http=_http)
            except Exception:  # noqa: BLE001
                playing = ""
        detail = f"Answering at {host} — {info.get('model') or 'Roku'}, power: {power}"
        detail += f", showing: {playing}" if playing else ""
        checks.append(_c(name, "ok", detail + "."))

    # 2. Wake-on-LAN devices can't be checked without switching them on
    for d in [d for d in devs if d.get("protocol") == "wol"]:
        checks.append(_c(d.get("name", "device"), "info",
                         "Can't be checked without switching it on.",
                         "Tap ⚡ Turn it on to test it."))

    # 3. a fresh look: any Roku that isn't added yet?
    try:
        found = (_find_rokus or (lambda: smarthome.find_rokus(wait=2.5)))()
    except Exception as e:  # noqa: BLE001
        found = {"ok": False, "message": _plainerr.why(e)}
    if found.get("ok"):
        have = {d.get("host") for d in devs}
        new = [r for r in found.get("rokus", []) if r["host"] not in have]
        for r in new:
            checks.append(_c(r["name"], "warn", f"Found at {r['host']} but not added yet.",
                             "Tap Find my Roku → ＋ Add to use it as a remote."))
        if not found.get("rokus") and not any(d.get("protocol") == "roku" for d in devs):
            checks.append(_c("Roku search", "info", "No Roku answered on the Wi-Fi.",
                             "Turn the TV on. On the TV: Settings → System → Advanced system "
                             "settings → Control by mobile apps → Network access → Default."))
    else:
        checks.append(_c("Roku search", "fail", "Couldn't search the network: "
                         + str(found.get("message", "")), "Restart BRAVO on the PC."))

    # 4. PlayStation (look-only)
    try:
        ps = (_find_ps or smarthome.find_playstations)()
    except Exception as e:  # noqa: BLE001
        ps = {"ok": False, "message": _plainerr.why(e)}
    if ps.get("ok") and ps.get("consoles"):
        for c in ps["consoles"]:
            what = {"on": "on", "resting": "in rest mode"}.get(c["state"], "unknown state")
            detail = f"{c.get('type') or 'PlayStation'} at {c['host']} is {what}"
            detail += f", playing {c['app']}" if c.get("app") else ""
            checks.append(_c(c.get("name") or "PlayStation", "ok", detail + ". (Look-only.)"))
    elif ps.get("ok"):
        checks.append(_c("PlayStation", "info", "No PlayStation answered.",
                         "It only answers when it's on or in rest mode (not fully off) and on "
                         "the same Wi-Fi."))

    fails = sum(c["status"] == "fail" for c in checks)
    oks = sum(c["status"] == "ok" for c in checks)
    summary = (f"{oks} device{'s' * (oks != 1)} working"
               + (f", {fails} not answering" if fails else "") + ".") if checks else \
        "No devices to test yet — tap Find my Roku to add your TV."
    return {"ok": True, "checks": checks, "summary": summary, "fails": fails}


def new_failures(result: dict, last_failed: set[str]) -> tuple[list[dict], set[str]]:
    """Failures that weren't failing last time (so an alert fires once, not every run)."""
    now = {c["name"] for c in result.get("checks", []) if c["status"] == "fail"}
    fresh = [c for c in result.get("checks", []) if c["status"] == "fail" and c["name"] not in last_failed]
    return fresh, now
