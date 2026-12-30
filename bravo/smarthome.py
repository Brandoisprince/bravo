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
    its own. (The automatic device self-test in devicecheck.py is look-only.)
  * PlayStation is LOOK-ONLY: Sony publishes no control API; BRAVO only asks the console the
    discovery question Sony's Remote Play app uses (is it on, what's running) and never controls it.

Not verified on real hardware from the build environment: protocol logic is covered by tests with
injected network calls; the live commands run only on the owner's PC against the owner's devices.
"""
from __future__ import annotations

import ipaddress
import json
import re
import socket
import time
import urllib.request
import xml.etree.ElementTree as ET

from . import plainerr as _plainerr
from typing import Any, Callable


def _pause(seconds: float) -> None:
    """The wait between a press and reading the TV back (real TVs need it; the test suite swaps it out)."""
    time.sleep(seconds)


ROKU_PORT = 8060

# Friendly action -> Roku ECP key (documented: https://developer.roku.com, External Control Protocol)
ROKU_KEYS: dict[str, str] = {
    "power_on": "PowerOn", "power_off": "PowerOff", "power": "Power",
    "home": "Home", "back": "Back", "select": "Select",
    "up": "Up", "down": "Down", "left": "Left", "right": "Right",
    "play": "Play", "volume_up": "VolumeUp", "volume_down": "VolumeDown", "mute": "VolumeMute",
    "channel_up": "ChannelUp", "channel_down": "ChannelDown",  # Roku TVs, antenna (Live TV) input
    "rewind": "Rev", "fast_forward": "Fwd",  # documented ECP keys; each press steps the speed / skips
    "replay": "InstantReplay",  # build 387: documented ECP key — the remote's ↺ button, jumps back a few seconds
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


ROKU_LOCKED = ("your TV is blocking remote control. On the TV: Settings → System → Advanced system settings → "
               "Control by mobile apps → Network access → set it to Default, then try again.")


def roku_problem(err: Any) -> str:
    """Plain words for a Roku failure; a 403 is the TV's own 'Control by mobile apps' switch being off."""
    if "403" in str(err):
        return ROKU_LOCKED[0].upper() + ROKU_LOCKED[1:]
    return ""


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
            "model": g("model-name"), "power": g("power-mode"), "serial": g("serial-number")}


def check_power(host: str, want_on: bool, _http: Http | None = None,
                _sleep: Callable[[float], None] | None = None, tries: int = 6) -> str:
    """After a power press, read the TV back: 'yes' it changed, 'no' it didn't, '' can't tell.
    Roku TVs report power-mode PowerOn / DisplayOff / Ready…; sticks and boxes don't really switch."""
    import time as _t
    sleep = _sleep or _pause
    seen = ""
    for i in range(tries):
        if i:
            sleep(0.8)
        try:
            seen = roku_info(host, _http=_http).get("power", "")
        except Exception:  # noqa: BLE001 — a TV going to standby may stop answering for a moment
            continue
        if not seen:
            return ""
        if (seen == "PowerOn") == want_on:
            return "yes"
    return "no" if seen else ""


# ---------- the registry (the owner's own devices) ----------
def list_devices(store: Any) -> list[dict]:
    try:
        data = json.loads(store.get_setting(_SETTING, "[]") or "[]")
        return data if isinstance(data, list) else []
    except (ValueError, TypeError):
        return []


def _save(store: Any, devs: list[dict]) -> None:
    store.set_setting(_SETTING, json.dumps(devs))


def add_device(store: Any, name: str, protocol: str, host: str = "", mac: str = "",
               serial: str = "") -> dict:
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
        if serial:
            dev["serial"] = re.sub(r"[^A-Za-z0-9]", "", serial)[:40]
    if protocol == "wol":
        dev["mac"] = normalize_mac(mac)
    devs = list_devices(store)
    dev["id"] = max((d.get("id", 0) for d in devs), default=0) + 1
    devs.append(dev)
    _save(store, devs)
    return dev


def _update_device(store: Any, dev: dict) -> None:
    _save(store, [dev if d.get("id") == dev.get("id") else d for d in list_devices(store)])


def relocate(store: Any, dev: dict, _find: Callable[..., dict] | None = None) -> dict | None:
    """The TV moved to a new address (the router hands out new numbers). Find the SAME TV again
    — by serial number, or if it's the only Roku you have and the only one on the Wi-Fi — save
    its new address and return the updated device. None if it can't be identified for sure."""
    if dev.get("protocol") != "roku":
        return None
    found = (_find or find_rokus)(wait=2.0).get("rokus") or []
    match = None
    if dev.get("serial"):
        match = next((r for r in found if r.get("serial") == dev["serial"]), None)
    elif len(found) == 1 and sum(d.get("protocol") == "roku" for d in list_devices(store)) == 1:
        match = found[0]
    if not match or not is_home_address(match.get("host", "")):
        return None
    new = dict(dev, host=match["host"])
    if match.get("serial"):
        new["serial"] = match["serial"]
    if new != dev:
        _update_device(store, new)
    return new


# A TV that's unplugged mid-use: the first tap searches the Wi-Fi for it (~2 s); taps in the next minute
# skip that search so mashing volume doesn't stack up waits (build 253).
SEARCH_COOLDOWN = 60
_SEARCHED_LATELY: dict = {}


def ensure_reachable(store: Any, dev: dict, _http: Http | None = None,
                     _find: Callable[..., dict] | None = None) -> tuple[dict, str]:
    """(device, note). Read-only check that the TV answers at its saved address; if not, try to
    find it at a new one (relocate). Never raises; never sends a command."""
    if dev.get("protocol") != "roku":
        return dev, ""
    try:
        info = roku_info(dev.get("host", ""), _http=_http)
        if info.get("serial") and not dev.get("serial"):  # learn the serial for next time
            dev = dict(dev, serial=info["serial"])
            _update_device(store, dev)
        return dev, ""
    except Exception:  # noqa: BLE001
        pass
    key = (dev.get("id"), dev.get("host"))
    if time.time() - _SEARCHED_LATELY.get(key, 0) < SEARCH_COOLDOWN:  # searched a moment ago and it wasn't
        return dev, ""                                              # there — don't make every tap wait again
    try:
        new = relocate(store, dev, _find=_find)
    except Exception:  # noqa: BLE001
        new = None
    if not new or new.get("host") == dev.get("host"):
        _SEARCHED_LATELY[key] = time.time()
    else:
        _SEARCHED_LATELY.pop(key, None)
    if new and new.get("host") != dev.get("host"):
        return new, f" (Your TV had moved to {new['host']} — found it and updated it.)"
    return dev, ""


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
                                          else f"{name}: {ROKU_LOCKED}" if status == 403
                                          else f"{name} didn't do it: {_plainerr.http_words(status)}.")}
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
        return {"ok": False, "message": unreachable(name, action)}


def unreachable(name: str, action: str = "") -> str:
    """Plain words for "the TV didn't answer" — no error-class names like (OSError) (build 253)."""
    if action == "power_off":
        return (f"Couldn't reach {name} — it isn't answering on the Wi-Fi. If it's unplugged or the power "
                "went out, it's already off.")
    return f"Couldn't reach {name} — it isn't answering. Is it plugged in and on the same Wi-Fi?"


# ---------- one-tap setup: find Roku TVs on the home network ----------
# Roku documents SSDP discovery for ECP: a multicast M-SEARCH with ST "roku:ecp"; only Roku
# devices answer, each with a LOCATION header (http://<ip>:8060/). This is the same standard
# announcement the official Roku phone app uses — a question Rokus answer, not a scan or probe.
SSDP_ADDR = ("239.255.255.250", 1900)
ROKU_SEARCH = (b"M-SEARCH * HTTP/1.1\r\nHost: 239.255.255.250:1900\r\n"
               b"Man: \"ssdp:discover\"\r\nST: roku:ecp\r\nMX: 2\r\n\r\n")
_LOC_RE = re.compile(r"^location:\s*http://([^/:\s]+):8060/?\s*$", re.I | re.M)
_ST_RE = re.compile(r"^st:\s*roku:ecp\s*$", re.I | re.M)


def parse_ssdp_response(text: str) -> str:
    """The Roku's home-network address from one SSDP reply, or '' if it isn't a Roku reply."""
    if not _ST_RE.search(text or ""):
        return ""
    m = _LOC_RE.search(text)
    host = m.group(1) if m else ""
    return host if host and is_home_address(host) else ""


def find_rokus(_sock: Callable[[], Any] | None = None, _http: Http | None = None,
               wait: float = 3.0, _clock: Callable[[], float] | None = None) -> dict:
    """Ask the network 'any Rokus here?' and describe each one that answers. Never raises."""
    import time as _t
    clock = _clock or _t.monotonic
    hosts: list[str] = []
    try:
        s = (_sock or (lambda: socket.socket(socket.AF_INET, socket.SOCK_DGRAM)))()
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "rokus": [], "message": "Couldn't search the network — is this PC connected to your home Wi-Fi?"}
    try:
        s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
        s.settimeout(0.5)
        for _ in range(2):  # UDP can drop a packet; ask twice
            s.sendto(ROKU_SEARCH, SSDP_ADDR)
        end = clock() + wait
        while clock() < end and len(hosts) < 20:
            try:
                data, _addr = s.recvfrom(4096)
            except (socket.timeout, TimeoutError):
                continue
            host = parse_ssdp_response(data.decode("utf-8", "replace"))
            if host and host not in hosts:
                hosts.append(host)
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "rokus": [], "message": "Couldn't search the network — is this PC connected to your home Wi-Fi?"}
    finally:
        try:
            s.close()
        except Exception:  # noqa: BLE001
            pass
    rokus = []
    for h in hosts:
        try:
            info = roku_info(h, _http=_http)
        except Exception:  # noqa: BLE001 — still list it; the name is just unknown
            info = {"name": "", "model": "", "power": "", "serial": ""}
        rokus.append({"host": h, "name": info["name"] or "Roku", "model": info["model"],
                      "power": info["power"], "serial": info.get("serial", "")})
    return {"ok": True, "rokus": rokus}


def roku_active_app(host: str, _http: Http | None = None) -> str:
    """What's on the TV right now (documented ECP /query/active-app). Read-only."""
    status, body = (_http or _default_http)("GET", f"http://{host}:{ROKU_PORT}/query/active-app", 5)
    if status != 200:
        raise RuntimeError(f"TV answered {status}")
    app = ET.fromstring(body).find("app")
    return (app.text or "").strip() if app is not None else ""


def roku_wiggle(dev: dict, _http: Http | None = None) -> dict:
    """A real control test that leaves nothing changed: volume up one, then back down."""
    up = control(dev, "volume_up", _http=_http)
    if not up["ok"]:
        return {"ok": False, "message": "Control test failed: " + up["message"]}
    down = control(dev, "volume_down", _http=_http)
    if not down["ok"]:
        return {"ok": False, "message": "Volume went up but not back down: " + down["message"]}
    return {"ok": True, "message": f"✓ {dev.get('name', 'TV')} took two commands (volume up, then "
                                   "back down). Control works."}


# ---------- PlayStation: LOOK-ONLY status ----------
# Sony publishes no local control API for PlayStation. Consoles do answer a small discovery
# question ("SRCH", UDP 9302 for PS5 / 987 for PS4) — the same one Sony's Remote Play app uses to
# find them. BRAVO only ASKS (is it on? what's running?). It never wakes, registers with or
# controls the console.
PS_PORTS = {9302: b"SRCH * HTTP/1.1\ndevice-discovery-protocol-version:00030010\n",
            987: b"SRCH * HTTP/1.1\ndevice-discovery-protocol-version:00020020\n"}


def parse_ddp(text: str) -> dict:
    """A console's discovery reply -> {state, name, type, app, system} ({} if not one)."""
    lines = [ln.strip() for ln in (text or "").replace("\r", "").split("\n") if ln.strip()]
    if not lines or not lines[0].upper().startswith("HTTP/1.1"):
        return {}
    code = lines[0].split()[1] if len(lines[0].split()) > 1 else ""
    kv = {}
    for ln in lines[1:]:
        if ":" in ln:
            k, v = ln.split(":", 1)
            kv[k.strip().lower()] = v.strip()
    if "host-type" not in kv and "host-id" not in kv:
        return {}
    return {"state": {"200": "on", "620": "resting"}.get(code, "unknown"),
            "name": kv.get("host-name", "PlayStation"), "type": kv.get("host-type", ""),
            "app": kv.get("running-app-name", ""), "system": kv.get("system-version", "")}


def find_playstations(_sock: Callable[[], Any] | None = None, wait: float = 2.0,
                      _clock: Callable[[], float] | None = None) -> dict:
    """Ask 'any PlayStations here?' and report what answers. Look-only. Never raises."""
    import time as _t
    clock = _clock or _t.monotonic
    found: dict[str, dict] = {}
    try:
        s = (_sock or (lambda: socket.socket(socket.AF_INET, socket.SOCK_DGRAM)))()
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "consoles": [], "message": "Couldn't search the network — is this PC connected to your home Wi-Fi?"}
    try:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        s.settimeout(0.5)
        for port, msg in PS_PORTS.items():
            s.sendto(msg, ("255.255.255.255", port))
        end = clock() + wait
        while clock() < end and len(found) < 10:
            try:
                data, addr = s.recvfrom(4096)
            except (socket.timeout, TimeoutError):
                continue
            info = parse_ddp(data.decode("utf-8", "replace"))
            ip = addr[0] if addr else ""
            if info and is_home_address(ip) and ip not in found:
                found[ip] = dict(info, host=ip)
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "consoles": [], "message": "Couldn't search the network — is this PC connected to your home Wi-Fi?"}
    finally:
        try:
            s.close()
        except Exception:  # noqa: BLE001
            pass
    return {"ok": True, "consoles": list(found.values())}


# ---------- apps on the TV (documented ECP: /query/apps, /launch/<id>) ----------
_APP_ID_RE = re.compile(r"^[\w.]{1,40}$")


def roku_apps(host: str, _http: Http | None = None) -> list[dict]:
    """Installed channels/apps (and TV inputs like HDMI on Roku TVs): [{id, name, type}]."""
    status, body = (_http or _default_http)("GET", f"http://{host}:{ROKU_PORT}/query/apps", 5)
    if status != 200:
        raise RuntimeError(f"TV answered {status}")
    return [{"id": a.get("id", ""), "name": (a.text or "").strip(), "type": a.get("type", "")}
            for a in ET.fromstring(body).findall("app") if a.get("id")]


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def match_app(query: str, apps: list[dict]) -> dict | None:
    """Best app for what the owner said: exact name, then starts-with, then contains."""
    q = _norm(query)
    if not q:
        return None
    for test in (lambda n: n == q, lambda n: n.startswith(q), lambda n: q in n):
        hits = [a for a in apps if test(_norm(a["name"]))]
        if hits:
            return min(hits, key=lambda a: len(a["name"]))
    m = re.fullmatch(r"(hdmi|av|component)(\d?)", q)  # an input the owner renamed ("PlayStation")
    if m:
        want = f"tvinput.{m.group(1)}{m.group(2)}"
        return next((a for a in apps if a["id"].lower() == want), None)
    return None


def roku_launch(dev: dict, app: dict, _http: Http | None = None,
                _sleep: Callable[[float], None] | None = None, tries: int = 4) -> dict:
    """Open an app, then VERIFY it's what the TV shows before saying it worked. Never raises."""
    import time as _t
    sleep = _sleep or _pause
    name, host = dev.get("name", "TV"), dev.get("host", "")
    if not is_home_address(host):
        return {"ok": False, "verified": False, "message": "That address isn't on your home network."}
    if not _APP_ID_RE.match(str(app.get("id", ""))):
        return {"ok": False, "verified": False, "message": "That app id doesn't look right."}
    http = _http or _default_http
    try:
        status, _ = http("POST", f"http://{host}:{ROKU_PORT}/launch/{app['id']}", 8)
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "verified": False,
                "message": unreachable(name)}
    if not 200 <= status < 300:
        return {"ok": False, "verified": False, "message": f"{name} didn't open {app['name']}: {_plainerr.http_words(status)}."}
    now = ""
    for i in range(tries):
        if i:
            sleep(1.0)
        try:
            now = roku_active_app(host, _http=_http)
        except Exception:  # noqa: BLE001
            now = ""
        if _norm(now) == _norm(app["name"]):
            return {"ok": True, "verified": True, "message": f"✓ {name} is showing {app['name']}."}
    return {"ok": True, "verified": False,
            "message": f"Asked {name} to open {app['name']}" + (f", but it still shows {now}." if now
                                                                  else " — couldn't confirm it opened.")}
