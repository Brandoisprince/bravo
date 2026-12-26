"""OMNILINK — Home Assistant bridge (one connection, thousands of device brands).

Talks to the owner's own Home Assistant through its official REST API with a long-lived access token
the owner creates in Home Assistant (Profile → Security → Long-lived access tokens).

Rules enforced in code (OMNILINK sections 7–8, build-plan "first implementation read-only"):
  * Home-network URL only (same guard as smarthome.is_home_address).
  * The token lives only in BRAVO's encrypted vault — never in a config file. No vault, no saving.
  * Every entity starts READ-ONLY. The owner grants "control" per entity; it can be revoked.
  * CRITICAL entities (locks, garage doors/covers) need an explicit confirm on EVERY command.
  * Results are VERIFIED by reading the state back; BRAVO never claims success it didn't see.
  * A rate limit stops a runaway loop from hammering real equipment.

Not verified against a live Home Assistant from the build box; the HTTP layer is injected in tests.
"""
from __future__ import annotations

from . import plainerr as _plainerr
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import deque
from typing import Any, Callable

from .smarthome import is_home_address

TOKEN_NAME = "BRAVO_HA_TOKEN"
URL_SETTING = "ha_url"
PERM_SETTING = "ha_perms"

# What BRAVO may ask each kind of entity to do (Home Assistant service names).
SERVICES: dict[str, list[str]] = {
    "light": ["turn_on", "turn_off", "toggle"],
    "switch": ["turn_on", "turn_off", "toggle"],
    "fan": ["turn_on", "turn_off", "toggle"],
    "input_boolean": ["turn_on", "turn_off", "toggle"],
    "media_player": ["turn_on", "turn_off", "media_play_pause", "volume_up", "volume_down"],
    "lock": ["lock", "unlock"],
    "cover": ["open_cover", "close_cover", "stop_cover"],
    "scene": ["turn_on"],
    "script": ["turn_on"],
}
CRITICAL = {"lock", "cover"}  # physically consequential: confirm every single time

# expected state after a service, for verification (None = can't be verified by state)
_EXPECT: dict[str, tuple[str, ...]] = {
    "turn_on": ("on",), "turn_off": ("off",), "lock": ("locked",),
    "unlock": ("unlocked",), "open_cover": ("open",), "close_cover": ("closed",),
}
# still moving — NOT done yet (a door can jam halfway; "locking" is not "locked")
_MOVING = {"lock": "locking", "unlock": "unlocking", "open_cover": "opening", "close_cover": "closing"}
SLOW_TRIES = 30  # locks/doors: keep checking ~20 s before giving up
ENTITY_RE = re.compile(r"^[a-z_]{1,40}\.[a-z0-9_]{1,120}$")

Http = Callable[[str, str, str, "dict | None"], "tuple[int, Any]"]


class RateLimit:
    def __init__(self, n: int = 10, per: float = 10.0, clock: Callable[[], float] = time.monotonic):
        self.n, self.per, self.clock, self.hits = n, per, clock, deque()

    def allow(self) -> bool:
        now = self.clock()
        while self.hits and now - self.hits[0] > self.per:
            self.hits.popleft()
        if len(self.hits) >= self.n:
            return False
        self.hits.append(now)
        return True


LIMIT = RateLimit()


def check_url(url: str) -> str:
    """Normalize the owner's Home Assistant address; refuse anything off the home network."""
    u = (url or "").strip().rstrip("/")
    if "://" not in u:
        u = "http://" + u
    p = urllib.parse.urlparse(u)
    # a pasted browser address ("…:8123/lovelace/0", "…/dashboard-home?edit=1") is fine: keep just the address
    if p.scheme not in ("http", "https") or not p.hostname or p.username or p.password:
        raise ValueError("Use the address you open Home Assistant at, like "
                         "http://homeassistant.local:8123")
    if not is_home_address(p.hostname):
        hint = (" That's a Home Assistant Cloud (Nabu Casa) link — use the HOME address instead, "
                "like http://homeassistant.local:8123.") if p.hostname.endswith(".nabu.casa") else \
            " Use the address it has on your Wi-Fi, like http://homeassistant.local:8123 or http://192.168.x.x:8123."
        raise ValueError("BRAVO only connects to a Home Assistant on your own home network." + hint)
    port = f":{p.port}" if p.port else (":8123" if p.scheme == "http" else "")
    return f"{p.scheme}://{p.hostname}{port}"


def _default_http(method: str, url: str, token: str, body: dict | None) -> tuple[int, Any]:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=8) as r:  # noqa: S310 (home-network URL only)
            raw = r.read(5_000_000)
            return r.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as e:
        return e.code, None


def _never_sent(e: Exception) -> bool:
    """True only when the request certainly never reached Home Assistant (refused / no route / bad name)."""
    import socket as _socket
    import urllib.error as _ue
    inner = getattr(e, "reason", e) if isinstance(e, _ue.URLError) else e
    return isinstance(inner, (ConnectionRefusedError, _socket.gaierror)) or \
        (isinstance(inner, OSError) and getattr(inner, "errno", None) in (101, 113, 111, 61, 65, 10061, 10065))


class HA:
    def __init__(self, url: str, token: str, _http: Http | None = None,
                 _sleep: Callable[[float], None] = time.sleep):
        self.url, self.token = check_url(url), token
        self.http, self.sleep = _http or _default_http, _sleep

    def _call(self, method: str, path: str, body: dict | None = None) -> tuple[int, Any]:
        return self.http(method, self.url + path, self.token, body)

    def ping(self) -> dict:
        status, body = self._call("GET", "/api/")
        if status == 401:
            return {"ok": False, "message": "Home Assistant said the token is wrong or expired."}
        if status != 200:
            return {"ok": False, "message": f"Home Assistant didn't connect: {_plainerr.http_words(status)}."}
        return {"ok": True, "message": (body or {}).get("message", "Connected.")}

    def states(self) -> list[dict]:
        status, body = self._call("GET", "/api/states")
        if status != 200 or not isinstance(body, list):
            raise RuntimeError(f"Home Assistant answered {status}")
        return body

    def state(self, entity_id: str) -> str:
        status, body = self._call("GET", f"/api/states/{urllib.parse.quote(entity_id)}")
        return (body or {}).get("state", "") if status == 200 else ""

    def run(self, entity_id: str, service: str, tries: int = 4) -> dict:
        """Call one service, then read the entity back to VERIFY it changed."""
        if not ENTITY_RE.match(entity_id or ""):
            return {"ok": False, "verified": False, "message": "That isn't a Home Assistant device id."}
        domain = entity_id.split(".", 1)[0]
        if service in _MOVING:
            tries = max(tries, SLOW_TRIES)
        before = self.state(entity_id)  # unreachable here → raises: nothing sent, nothing claimed
        try:
            status, _ = self._call("POST", f"/api/services/{domain}/{service}", {"entity_id": entity_id})
        except Exception as e:  # noqa: BLE001
            if _never_sent(e):
                return {"ok": False, "verified": False,
                        "message": f"Couldn't reach Home Assistant ({_plainerr.why(e)}) — nothing was sent."}
            # timed out / dropped AFTER sending: Home Assistant may well have done it (a garage door is
            # slow). Saying "couldn't reach" would invite a second tap — which reverses a garage door.
            status = 200
            unsure = True
        else:
            unsure = False
        if unsure:
            self.sleep(2.0)
            try:
                now = self.state(entity_id)
            except Exception:  # noqa: BLE001
                now = ""
            return {"ok": False, "verified": False, "state": now, "sent": True,
                    "message": "⚠ Home Assistant was slow to answer, so the command MAY have gone through"
                               + (f" — it now reads '{now}'." if now else ".")
                               + " Look at the device before tapping again."}
        if status not in (200, 201):
            return {"ok": False, "verified": False, "message": f"Home Assistant didn't do it: {_plainerr.http_words(status)}. Nothing changed."}
        if service == "toggle" and before in ("", "unknown", "unavailable"):
            # nothing to compare against: any state afterwards would look like "it changed"
            return {"ok": True, "verified": False, "state": before,
                    "message": "Sent. BRAVO couldn't read it beforehand, so it can't tell if it flipped — look at it."}
        if service == "toggle":
            good: Callable[[str], bool] = lambda s: bool(s) and s != before  # noqa: E731
        elif domain == "media_player" and service == "turn_on":
            good = lambda s: s not in ("", "off", "unavailable")  # noqa: E731
        elif service in _EXPECT:
            good = lambda s: s in _EXPECT[service]  # noqa: E731
        else:
            return {"ok": True, "verified": False, "state": before,
                    "message": "Sent. (This kind of command can't be double-checked.)"}
        now = before
        for i in range(tries):
            if i:
                self.sleep(0.7)
            try:
                now = self.state(entity_id)
            except Exception:  # noqa: BLE001 — the command WAS sent; never say "couldn't reach"
                return {"ok": False, "verified": False, "state": "", "sent": True,
                        "message": "Sent — but Home Assistant stopped answering before BRAVO could check. "
                                   "It may have worked: look at the device (or Home Assistant) to be sure."}
            if good(now):
                return {"ok": True, "verified": True, "state": now, "message": f"✓ Done — it's now {now}."}
            if now == "jammed":  # a lock reporting a jam won't fix itself in 20 s
                return {"ok": False, "verified": False, "state": now,
                        "message": "⚠ The lock says it's JAMMED. It is not locked/unlocked as asked — go check it."}
        if _MOVING.get(service) and now == _MOVING[service]:
            return {"ok": False, "verified": False, "state": now,
                    "message": f"Sent — it's still {now}. Not finished yet; check it again in a moment."}
        return {"ok": False, "verified": False, "state": now,
                "message": f"Sent, but it still reads '{now or 'unknown'}'. It may be offline."}


# ---------- permissions (owner grants control per entity; default read-only) ----------
def perms(store: Any) -> dict[str, str]:
    try:
        d = json.loads(store.get_setting(PERM_SETTING, "{}") or "{}")
        return {k: v for k, v in d.items() if v in ("read", "control")} if isinstance(d, dict) else {}
    except (ValueError, TypeError):
        return {}


def set_perm(store: Any, entity_id: str, level: str) -> None:
    if level not in ("read", "control"):
        raise ValueError("level must be read or control")
    p = perms(store)
    if level == "read":
        p.pop(entity_id, None)
    else:
        p[entity_id] = "control"
    store.set_setting(PERM_SETTING, json.dumps(p))


def inventory(states: list[dict], granted: dict[str, str]) -> dict:
    """Group HA entities for the phone: controllable ones listed, the rest counted."""
    devices, other = [], 0
    for s in states:
        eid = str(s.get("entity_id", ""))
        domain = eid.split(".", 1)[0]
        if domain not in SERVICES:
            other += 1
            continue
        devices.append({
            "entity_id": eid, "domain": domain,
            "name": (s.get("attributes") or {}).get("friendly_name") or eid,
            "state": s.get("state", ""), "services": SERVICES[domain],
            "critical": domain in CRITICAL,
            "permission": granted.get(eid, "read"),
        })
    devices.sort(key=lambda d: (d["permission"] != "control", d["domain"], d["name"].lower()))
    return {"devices": devices, "other_count": other}


def authorize(store: Any, entity_id: str, service: str, confirm: bool) -> str:
    """'' if allowed, else the plain reason it isn't. Checked before EVERY command."""
    if not ENTITY_RE.match(entity_id or ""):
        return "That isn't a Home Assistant device id."
    domain = entity_id.split(".", 1)[0]
    if service not in SERVICES.get(domain, []):
        return "That device can't do that."
    if perms(store).get(entity_id) != "control":
        return "BRAVO only has view access to this one. Switch on 'BRAVO may control' first."
    if domain in CRITICAL and not confirm:
        return "confirm"  # the phone asks "are you sure?" and resends with confirm
    if not LIMIT.allow():
        return "Too many commands in a row — wait a few seconds."
    return ""


def client(store: Any, _http: Http | None = None) -> HA | None:
    """The owner's connected Home Assistant, or None if not set up (token comes from the vault)."""
    url, token = store.get_setting(URL_SETTING, ""), os.environ.get(TOKEN_NAME, "")
    if not (url and token):
        return None
    try:
        return HA(url, token, _http=_http)
    except ValueError:
        return None
