"""My devices — control YOUR OWN TV and smart gear (Project UBIQUITY, Level 2: Control).

The rules this module enforces in code, not just in words:
  * The owner ADDS each device. BRAVO never scans the network and grabs control of what it finds —
    discovering a device is not permission to control it (that's devices.py, read-only).
  * Only HOME-NETWORK addresses are allowed (private / link-local / loopback IPs, or a local name
    like `tv.local`). A public internet address is refused, so BRAVO can't be aimed at someone
    else's device out on the internet.
  * Each device is spoken to only through its OWN documented remote interface:
        - Roku / Roku TV : Roku's External Control Protocol (ECP) — HTTP on port 8060.
        - Wake-on-LAN    : the standard "magic packet" to switch a device on.
  * Every command is an owner tap (the phone route is authenticated + audited). Nothing runs on
    its own.

Not verified on real hardware from the build environment: protocol logic is covered by tests with
injected network calls; the live commands run only on the owner's PC against the owner's devices.
"""
from __future__ import annotations

import ipaddress
import json
import re
import socket
import urllib.request
import xml.etree.ElementTree as ET
from typing import Any, Callable

ROKU_PORT = 8060

# Friendly action -> Roku ECP key (documented: https://developer.roku.com, External Control Protocol)
ROKU_KEYS: dict[str, str] = {
    "power_on": "PowerOn", "power_off": "PowerOff", "power": "Power",
    "home": "Home", "back": "Back", "select": "Select",
    "up": "Up", "down": "Down", "left": "Left", "right": "Right",
    "play": "Play", "volume_up": "VolumeUp", "volume_down": "VolumeDown", "mute": "VolumeMute",
}

PROTOCOLS: dict[str, dict] = {
    "roku": {"label": "Roku / Roku TV", "actions": list(ROKU_KEYS)},
    "wol": {"label": "Wake-on-LAN (switch on)", "actions": ["wake"]},
}

_MAC_RE = re.compile(r"^[0-9a-fA-F]{2}([:-]?)[0-9a-fA-F]{2}(\1[0-9a-fA-F]{2}){4}$")
_SETTING = "smart_devices"

Http = Callable[[str, str, float], "tuple[int, str]"]


# ---------- the "home network only" guard ----------
def is_home_address(host: str) -> bool:
    """True only for addresses on a home network — never a public internet address."""
    host = (host or "").strip().lower()
    if not host:
        return False
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        # a name: allow local-only names, refuse anything that looks like a public domain
        if host == "localhost" or host.endswith((".local", ".lan", ".home", ".internal")):
            return True
        return "." not in host and bool(re.fullmatch(r"[a-z0-9-]{1,63}", host))
    return ip.is_private or ip.is_link_local or ip.is_loopback


def normalize_mac(mac: str) -> str:
    """'aa-bb-cc-dd-ee-ff' / 'aabbccddeeff' -> 'aa:bb:cc:dd:ee:ff'. Raises ValueError if bad."""
    mac = (mac or "").strip()
    if not _MAC_RE.match(mac):
        raise ValueError("That doesn't look like a hardware (MAC) address.")
    hexs = re.sub(r"[^0-9a-fA-F]", "", mac).lower()
    return ":".join(hexs[i:i + 2] for i in range(0, 12, 2))


# ---------- Wake-on-LAN ----------
def wol_packet(mac: str) -> bytes:
    """The standard WOL magic packet: 6 x 0xFF then the MAC repeated 16 times (102 bytes)."""
    raw = bytes.fromhex(normalize_mac(mac).replace(":", ""))
    return b"\xff" * 6 + raw * 16


def send_wol(mac: str, _sock: Callable[[], Any] | None = None) -> None:
    pkt = wol_packet(mac)
    s = (_sock or (lambda: socket.socket(socket.AF_INET, socket.SOCK_DGRAM)))()
    try:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        s.sendto(pkt, ("255.255.255.255", 9))
    finally:
        s.close()


# ---------- Roku ECP ----------
def _default_http(method: str, url: str, timeout: float) -> tuple[int, str]:
    req = urllib.request.Request(url, data=b"" if method == "POST" else None, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 (home-network URL only)
        return r.status, r.read().decode("utf-8", "replace")


def roku_url(host: str, action: str) -> str:
    if action not in ROKU_KEYS:
        raise ValueError(f"Unknown TV button: {action}")
    return f"http://{host}:{ROKU_PORT}/keypress/{ROKU_KEYS[action]}"


def roku_info(host: str, _http: Http | None = None) -> dict:
    """Ask the TV who it is (name, model, power state) — confirms it's reachable and really a Roku."""
    status, body = (_http or _default_http)("GET", f"http://{host}:{ROKU_PORT}/query/device-info", 5)
    if status != 200:
        raise RuntimeError(f"TV answered {status}")
    root = ET.fromstring(body)

    def g(tag: str) -> str:
        el = root.find(tag)
        return (el.text or "").strip() if el is not None else ""

    return {"name": g("friendly-device-name") or g("user-device-name") or g("model-name"),
            "model": g("model-name"), "power": g("power-mode")}


# ---------- the registry (the owner's own devices) ----------
def list_devices(store: Any) -> list[dict]:
    try:
        data = json.loads(store.get_setting(_SETTING, "[]") or "[]")
        return data if isinstance(data, list) else []
    except (ValueError, TypeError):
        return []


def _save(store: Any, devs: list[dict]) -> None:
    store.set_setting(_SETTING, json.dumps(devs))


def add_device(store: Any, name: str, protocol: str, host: str = "", mac: str = "") -> dict:
    name = (name or "").strip()[:60]
    if not name:
        raise ValueError("Give the device a name, like 'Living room TV'.")
    if protocol not in PROTOCOLS:
        raise ValueError("Pick a supported device type.")
    dev: dict = {"name": name, "protocol": protocol}
    if protocol == "roku":
        if not is_home_address(host):
            raise ValueError("Use the TV's home-network address (like 192.168.1.20) — "
                             "BRAVO only controls devices on your own network.")
        dev["host"] = host.strip()
    if protocol == "wol":
        dev["mac"] = normalize_mac(mac)
    devs = list_devices(store)
    dev["id"] = max((d.get("id", 0) for d in devs), default=0) + 1
    devs.append(dev)
    _save(store, devs)
    return dev


def remove_device(store: Any, did: int) -> None:
    _save(store, [d for d in list_devices(store) if d.get("id") != did])


def get_device(store: Any, did: int) -> dict | None:
    return next((d for d in list_devices(store) if d.get("id") == did), None)


# ---------- one command, dispatched by protocol ----------
def control(dev: dict, action: str, _http: Http | None = None,
            _sock: Callable[[], Any] | None = None) -> dict:
    """Send one documented command to one of the owner's devices. Never raises."""
    proto = dev.get("protocol")
    name = dev.get("name", "device")
    try:
        if proto == "roku":
            host = dev.get("host", "")
            if not is_home_address(host):  # re-check at send time, not just when added
                return {"ok": False, "message": "That address isn't on your home network."}
            status, _ = (_http or _default_http)("POST", roku_url(host, action), 5)
            ok = 200 <= status < 300
            return {"ok": ok, "message": (f"✓ Sent '{action.replace('_', ' ')}' to {name}." if ok
                                          else f"{name} answered {status}.")}
        if proto == "wol":
            if action != "wake":
                return {"ok": False, "message": "Wake-on-LAN can only switch a device on."}
            send_wol(dev["mac"], _sock=_sock)
            return {"ok": True, "message": f"✓ Sent the wake-up signal to {name}. "
                                           "It can take ~30 seconds to come on."}
        return {"ok": False, "message": "Unknown device type."}
    except ValueError as e:
        return {"ok": False, "message": str(e)}
    except Exception as e:  # noqa: BLE001 — a dead TV must not crash the phone app
        return {"ok": False, "message": f"Couldn't reach {name} ({type(e).__name__}). "
                                        "Is it on and on the same Wi-Fi?"}
