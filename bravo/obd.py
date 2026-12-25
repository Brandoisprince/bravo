"""Engine check — read-only OBD-II diagnostics through a plug-in ELM327 Wi-Fi adapter.

OMNILINK AUTOMOTIVE stage F. Plug a Wi-Fi ELM327 adapter (~$20) into the car's OBD-II port (under
the dashboard, every US car since 1996), join the PC to the adapter's Wi-Fi, tap "Check engine".

READ-ONLY by construction: the only things ever sent are ELM setup commands and the standard
SAE J1979 read requests in ALLOWED (live data mode 01, stored trouble codes mode 03, pending codes
mode 07). Clearing codes (mode 04) and everything else is refused before it reaches the car.
No VIN is read or stored. The adapter must be on a private/home address.
"""
from __future__ import annotations

from . import plainerr as _plainerr
import re
import socket
import time
from typing import Any, Callable

from .smarthome import is_home_address

DEFAULT_HOST, DEFAULT_PORT = "192.168.0.10", 35000  # the usual Wi-Fi ELM327 address

SETUP = ("ATZ", "ATE0", "ATL0", "ATS0", "ATH0", "ATSP0")
LIVE = {  # mode 01 PID → (name, bytes, decode)
    "0C": ("rpm", 2, lambda a, b: round((a * 256 + b) / 4)),
    "0D": ("speed_mph", 1, lambda a: round(a * 0.621371)),
    "05": ("coolant_f", 1, lambda a: round((a - 40) * 9 / 5 + 32)),
    "2F": ("fuel_pct", 1, lambda a: round(a * 100 / 255)),
    "42": ("battery_v", 2, lambda a, b: round((a * 256 + b) / 1000, 1)),
    "01": ("check_engine_on", 1, lambda a: bool(a & 0x80)),
}
ALLOWED = set(SETUP) | {"01" + p for p in LIVE} | {"03", "07"}

# a few very common generic codes in plain English (SAE J2012 generic meanings)
MEANINGS = {
    "P0300": "Random/multiple cylinder misfire", "P0301": "Cylinder 1 misfire",
    "P0302": "Cylinder 2 misfire", "P0303": "Cylinder 3 misfire", "P0304": "Cylinder 4 misfire",
    "P0171": "Engine running lean (bank 1)", "P0174": "Engine running lean (bank 2)",
    "P0420": "Catalytic converter efficiency below threshold (bank 1)",
    "P0128": "Coolant below thermostat temperature (thermostat may be stuck open)",
    "P0442": "Small evaporative (EVAP) leak — often a loose gas cap",
    "P0455": "Large evaporative (EVAP) leak — check the gas cap",
    "P0456": "Very small evaporative (EVAP) leak", "P0401": "EGR flow insufficient",
    "P0113": "Intake air temperature sensor high", "P0135": "O2 sensor heater circuit (bank 1 sensor 1)",
    "P0500": "Vehicle speed sensor", "P0700": "Transmission control system fault (read the transmission codes)",
}


class ObdError(Exception):
    pass


def _hex_bytes(text: str) -> list[int]:
    return [int(x, 16) for x in re.findall(r"[0-9A-Fa-f]{2}", text)]


def parse_live(pid: str, reply: str) -> Any:
    """Decode one mode-01 reply ('41 0C 1A F8' or '410C1AF8'); None if the car didn't answer it."""
    clean = re.sub(r"\s+", "", reply.upper())
    m = re.search("41" + pid + r"([0-9A-F]+)", clean)
    if not m or pid not in LIVE:
        return None
    _, n, fn = LIVE[pid]
    data = _hex_bytes(m.group(1))[:n]
    return fn(*data) if len(data) == n else None


def decode_dtc(b1: int, b2: int) -> str:
    letter = "PCBU"[b1 >> 6]
    return f"{letter}{(b1 >> 4) & 3}{b1 & 0xF:X}{b2 >> 4:X}{b2 & 0xF:X}"


def parse_codes(reply: str, mode: str = "03") -> list[str]:
    """Trouble codes from a mode 03/07 reply. Handles one or more ECU lines; drops 0000 padding."""
    head = "43" if mode == "03" else "47"
    codes: list[str] = []
    for line in re.split(r"[\r\n>]+", reply.upper()):
        clean = re.sub(r"[^0-9A-F]", "", line)
        if not clean.startswith(head):
            continue
        data = _hex_bytes(clean[2:])
        if len(data) % 2:  # CAN replies carry a count byte first
            data = data[1:]
        for i in range(0, len(data) - 1, 2):
            if data[i] or data[i + 1]:
                c = decode_dtc(data[i], data[i + 1])
                if c not in codes:
                    codes.append(c)
    return codes


class Elm:
    """A Wi-Fi ELM327 adapter on the car. Sends ONLY commands in ALLOWED."""

    def __init__(self, host: str = DEFAULT_HOST, port: int = DEFAULT_PORT,
                 _connect: Callable[..., Any] | None = None, timeout: float = 4.0):
        if not is_home_address(host):
            raise ObdError("The adapter must be on a private address (like 192.168.0.10).")
        self.sock = (_connect or socket.create_connection)((host, int(port)), timeout)
        self.timeout = timeout

    def ask(self, cmd: str) -> str:
        if cmd not in ALLOWED:
            raise ObdError(f"Refused: {cmd!r} isn't a read-only request.")
        self.sock.sendall((cmd + "\r").encode())
        buf, end = b"", time.monotonic() + self.timeout
        while b">" not in buf and time.monotonic() < end:
            chunk = self.sock.recv(1024)
            if not chunk:
                # the adapter hung up (unplugged, ignition off): an empty reply here must never be
                # read as "no codes" — that would be a false all-clear
                raise ObdError("The adapter disconnected part-way through the check.")
            buf += chunk
        if b">" not in buf:
            raise ObdError("The adapter stopped answering part-way through the check.")
        return buf.decode("ascii", "replace").replace(">", "").strip()

    def close(self) -> None:
        try:
            self.sock.close()
        except Exception:  # noqa: BLE001
            pass


def check(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT, _connect: Callable[..., Any] | None = None) -> dict:
    """One read-only engine check. Never raises."""
    try:
        elm = Elm(host, port, _connect=_connect)
    except ObdError as e:
        return {"ok": False, "message": str(e)}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "message": f"Couldn't reach the OBD adapter at {host} ({_plainerr.why(e)}). "
                                        "Is it plugged in, the car's ignition ON, and this PC on the adapter's Wi-Fi?"}
    try:
        for c in SETUP:
            elm.ask(c)
        live = {}
        for pid, (name, _, _) in LIVE.items():
            r = elm.ask("01" + pid)
            if "UNABLE TO CONNECT" in r.upper() or "CAN ERROR" in r.upper():
                return {"ok": False, "message": "The adapter answered, but the car didn't. Turn the ignition ON and try again."}
            live[name] = parse_live(pid, r)
        r03, r07 = elm.ask("03"), elm.ask("07")
        for reply, head in ((r03, "43"), (r07, "47")):
            flat = re.sub(r"[^0-9A-Z ]", "", reply.upper())
            if head not in re.sub(r"\s", "", flat) and "NO DATA" not in flat:
                return {"ok": False, "message": "The car didn't give a clear answer about trouble codes, so I "
                                                "can't say it's all clear. Check the adapter is pushed in fully "
                                                "and try again."}
        stored = parse_codes(r03, "03")
        pending = [c for c in parse_codes(r07, "07") if c not in stored]
    except ObdError as e:
        return {"ok": False, "message": f"{e} Nothing was saved — check the adapter is pushed in fully and try again."}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "message": f"The check stopped part-way ({_plainerr.why(e)}). Try again."}
    finally:
        elm.close()
    codes = [{"code": c, "meaning": MEANINGS.get(c, "Look this code up for your make/model"), "pending": False}
             for c in stored] + [{"code": c, "meaning": MEANINGS.get(c, "Look this code up for your make/model"),
                                  "pending": True} for c in pending]
    return {"ok": True, "live": live, "codes": codes,
            "message": ("No trouble codes stored. ✓" if not codes else
                        f"{len(codes)} code{'s' * (len(codes) > 1)} found.")}


# ---------- the last check, kept so chat can quote it ("running hot?") with its age ----------
_LAST_KEY = "obd_last"
HOT_F = 230  # most engines sit around 195–220 °F once warm; past this, treat it as running hot


def remember(store: Any, result: dict, now: float | None = None) -> None:
    """Keep the last good check (live numbers + codes). Never raises."""
    import json as _json
    import time as _time
    if not result.get("ok"):
        return
    try:
        store.set_setting(_LAST_KEY, _json.dumps({"at": now or _time.time(), "live": result.get("live") or {},
                                                  "codes": result.get("codes") or []}))
    except Exception:  # noqa: BLE001
        pass


def last(store: Any) -> dict | None:
    import json as _json
    try:
        d = _json.loads(store.get_setting(_LAST_KEY, "") or "null")
        return d if isinstance(d, dict) and d.get("at") else None
    except Exception:  # noqa: BLE001
        return None


def ago(at: float, now: float | None = None) -> str:
    import time as _time
    mins = max(0, round(((now or _time.time()) - float(at)) / 60))
    if mins < 1:
        return "just now"
    if mins < 60:
        return f"{mins} min ago"
    if mins < 48 * 60:
        h = round(mins / 60)
        return f"{h} hour{'s' * (h != 1)} ago"
    return f"{round(mins / 1440)} days ago"
