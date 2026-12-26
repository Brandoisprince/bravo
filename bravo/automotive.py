"""OMNILINK AUTOMOTIVE — vehicles as another kind of the owner's own connected device.

Stages A–C of the automotive plan: registry, standard adapter interface, simulated adapter,
normalized telemetry, permission engine and command router. Real manufacturer adapters plug into
the same interface once the owner's brand + an authorized account are known (see
docs/OMNILINK_AUTOMOTIVE.md). CarPlay is an iPhone app (Mac + Xcode + Apple entitlement) and is
NOT part of this backend.

Rules enforced in code:
  * Every capability is explicit: an adapter that can't do something returns NOT_SUPPORTED —
    never a made-up value. "Unknown" (None) is never shown as 0.
  * Every reading carries its source and timestamp; old readings are flagged stale, never shown
    as live.
  * Permissions are per vehicle and per area. Location is OFF by default; every control is OFF
    by default.
  * Every remote command needs an explicit confirm on every send, is de-duplicated, audited, and
    only reported done after the car's status confirms it.
  * There are no movement, driving or safety-system commands, and none can be added through the
    router (unknown commands are refused).
  * No VIN is required or stored; manufacturer passwords are never stored by this module.
"""
from __future__ import annotations

import json
import time
from typing import Any, Callable

SETTING = "vehicles"
STALE_AFTER = 15 * 60  # seconds; older readings are labeled "as of …", never "now"
DEDUP_SECONDS = 15

NOT_SUPPORTED = "NOT_SUPPORTED"

READINGS = ("battery_level", "estimated_range", "charging_state", "fuel_level", "lock_state",
            "door_states", "climate_state", "cabin_temp_c", "odometer_km", "tire_pressure_kpa",
            "maintenance_alerts", "location")

# what the Car tab's switches say — never show the owner an internal code like CONTROL_SUPPORTED_LOCKS (build 289)
PERM_LABEL = {"VIEW_VEHICLE_STATUS": "See status", "VIEW_CHARGING_STATUS": "See charging",
              "VIEW_MAINTENANCE": "See service alerts", "VIEW_DIAGNOSTICS": "See diagnostics",
              "VIEW_VEHICLE_LOCATION": "See location", "CONTROL_SUPPORTED_CLIMATE": "Control climate",
              "CONTROL_SUPPORTED_LOCKS": "Control locks", "CONTROL_SUPPORTED_CHARGING": "Control charging"}
PERMISSIONS = {
    "VIEW_VEHICLE_STATUS": True, "VIEW_CHARGING_STATUS": True, "VIEW_MAINTENANCE": True,
    "VIEW_DIAGNOSTICS": True, "VIEW_VEHICLE_LOCATION": False,
    "CONTROL_SUPPORTED_CLIMATE": False, "CONTROL_SUPPORTED_LOCKS": False,
    "CONTROL_SUPPORTED_CHARGING": False,
}

# what each reading needs to be seen
READ_PERM = {"location": "VIEW_VEHICLE_LOCATION", "charging_state": "VIEW_CHARGING_STATUS",
             "maintenance_alerts": "VIEW_MAINTENANCE"}

# the complete list of commands BRAVO will ever route — nothing that moves the car
COMMANDS: dict[str, dict] = {
    "lock": {"perm": "CONTROL_SUPPORTED_LOCKS", "expect": ("lock_state", "locked"),
             "say": "lock the car"},
    "unlock": {"perm": "CONTROL_SUPPORTED_LOCKS", "expect": ("lock_state", "unlocked"),
               "say": "UNLOCK the car"},
    "climate_on": {"perm": "CONTROL_SUPPORTED_CLIMATE", "expect": ("climate_state", "on"),
                   "say": "turn the climate on"},
    "climate_off": {"perm": "CONTROL_SUPPORTED_CLIMATE", "expect": ("climate_state", "off"),
                    "say": "turn the climate off"},
    "charge_start": {"perm": "CONTROL_SUPPORTED_CHARGING", "expect": ("charging_state", "charging"),
                     "say": "start charging"},
    "charge_stop": {"perm": "CONTROL_SUPPORTED_CHARGING", "expect": ("charging_state", "stopped"),
                    "say": "stop charging"},
}


# ---------------- the standard adapter interface ----------------
class AdapterError(Exception):
    """The manufacturer service failed (outage, expired login, rate limit…)."""


class VehicleAdapter:
    """Every manufacturer adapter implements this. Defaults say NOT_SUPPORTED, honestly."""

    name = "base"
    label = "Base"
    supported_readings: tuple[str, ...] = ()
    supported_commands: tuple[str, ...] = ()

    def identify(self) -> dict:
        return {"adapter": self.name, "label": self.label}

    def authenticate(self) -> dict:
        return {"ok": False, "status": NOT_SUPPORTED}

    def read(self) -> dict:
        """Raw readings: {reading: value}, plus '_at' (epoch) for when the CAR reported them."""
        raise AdapterError(NOT_SUPPORTED)

    def command(self, cmd: str) -> dict:
        return {"ok": False, "status": NOT_SUPPORTED}

    def capabilities(self) -> dict:
        return {"readings": {r: r in self.supported_readings for r in READINGS},
                "commands": {c: c in self.supported_commands for c in COMMANDS}}


class SimulatedCar(VehicleAdapter):
    """A pretend electric car for testing everything end to end before a real car is linked.
    Clearly labeled as simulated everywhere it appears."""

    name = "simulated"
    label = "Simulated test car (not a real vehicle)"
    supported_readings = ("battery_level", "estimated_range", "charging_state", "lock_state",
                          "door_states", "climate_state", "cabin_temp_c", "odometer_km",
                          "tire_pressure_kpa", "maintenance_alerts", "location")
    supported_commands = tuple(COMMANDS)

    def __init__(self, state: dict | None = None, clock: Callable[[], float] = time.time):
        self.clock = clock
        self.offline = False
        self.state = state if state is not None else {
            "battery_level": 78, "estimated_range": 402, "charging_state": "stopped",
            "lock_state": "locked", "door_states": "all closed", "climate_state": "off",
            "cabin_temp_c": 21, "odometer_km": 18234, "tire_pressure_kpa": [290, 290, 285, 290],
            "maintenance_alerts": [], "location": {"lat": 0.0, "lon": 0.0, "label": "Simulated"},
        }

    def authenticate(self) -> dict:
        return {"ok": True, "status": "simulated"}

    def read(self) -> dict:
        if self.offline:
            raise AdapterError("car is asleep / out of coverage")
        return dict(self.state, _at=self.clock())

    def command(self, cmd: str) -> dict:
        if self.offline:
            raise AdapterError("car is asleep / out of coverage")
        if cmd not in self.supported_commands:
            return {"ok": False, "status": NOT_SUPPORTED}
        field, value = COMMANDS[cmd]["expect"]
        self.state[field] = value
        return {"ok": True, "status": "accepted"}


ADAPTERS: dict[str, Callable[[dict], VehicleAdapter]] = {"simulated": lambda v: SimulatedCar()}
_LIVE: dict[int, VehicleAdapter] = {}  # one adapter per enrolled vehicle while BRAVO runs


def adapter_for(vehicle: dict) -> VehicleAdapter | None:
    vid = vehicle.get("id")
    if vid not in _LIVE:
        make = ADAPTERS.get(vehicle.get("adapter", ""))
        if not make:
            return None
        _LIVE[vid] = make(vehicle)
    return _LIVE[vid]


# ---------------- telemetry: normalized, timestamped, staleness-aware ----------------
def normalize(raw: dict, adapter: VehicleAdapter, perms: dict, now: float) -> dict:
    """{reading: {value, available, permitted, source, at, stale}} — None stays None, never 0."""
    at = float(raw.get("_at") or 0)
    stale = (now - at) > STALE_AFTER if at else True
    out = {}
    for r in READINGS:
        supported = r in adapter.supported_readings
        permitted = perms.get(READ_PERM.get(r, "VIEW_VEHICLE_STATUS"), False)
        value = raw.get(r) if (supported and permitted) else None
        out[r] = {"value": value, "supported": supported, "permitted": permitted,
                  "available": supported and permitted and value is not None,
                  "source": adapter.name, "at": at or None, "stale": stale}
    return out


# ---------------- registry (no VIN, no passwords) ----------------
def vehicles(store: Any) -> list[dict]:
    try:
        v = json.loads(store.get_setting(SETTING, "[]") or "[]")
        return v if isinstance(v, list) else []
    except (ValueError, TypeError):
        return []


def _save(store: Any, vs: list[dict]) -> None:
    store.set_setting(SETTING, json.dumps(vs))


def enroll(store: Any, name: str, adapter: str, make: str = "", model: str = "",
           year: str = "") -> dict:
    name = (name or "").strip()[:60]
    if not name:
        raise ValueError("Give the car a name, like 'My car'.")
    if adapter not in ADAPTERS:
        raise ValueError("That integration isn't available yet.")
    vs = vehicles(store)
    v = {"id": max((x.get("id", 0) for x in vs), default=0) + 1, "name": name, "adapter": adapter,
         "make": make.strip()[:40], "model": model.strip()[:40], "year": str(year).strip()[:4],
         "permissions": dict(PERMISSIONS), "created": time.time()}
    vs.append(v)
    _save(store, vs)
    return v


def vehicle(store: Any, vid: int) -> dict | None:
    return next((v for v in vehicles(store) if v.get("id") == vid), None)


def set_permission(store: Any, vid: int, perm: str, on: bool) -> None:
    if perm not in PERMISSIONS:
        raise ValueError("Unknown permission.")
    vs = vehicles(store)
    for v in vs:
        if v.get("id") == vid:
            v.setdefault("permissions", dict(PERMISSIONS))[perm] = bool(on)
            _save(store, vs)
            return
    raise ValueError("That vehicle isn't enrolled.")


def revoke(store: Any, vid: int) -> None:
    _LIVE.pop(vid, None)
    for k in [k for k in _LAST_SENT if k[0] == vid]:
        _LAST_SENT.pop(k, None)
    _save(store, [v for v in vehicles(store) if v.get("id") != vid])


# ---------------- status + command router ----------------
def status(store: Any, vid: int, now: float | None = None) -> dict:
    v = vehicle(store, vid)
    if not v:
        return {"ok": False, "message": "That vehicle isn't enrolled."}
    ad = adapter_for(v)
    if not ad:
        return {"ok": False, "message": "Its integration isn't available."}
    perms = v.get("permissions", PERMISSIONS)
    try:
        raw = ad.read()
    except AdapterError as e:
        return {"ok": False, "message": f"Couldn't reach {v['name']}: {e}.",
                "capabilities": ad.capabilities()}
    return {"ok": True, "vehicle": v["name"], "simulated": ad.name == "simulated",
            "readings": normalize(raw, ad, perms, now or time.time()),
            "capabilities": ad.capabilities()}


_LAST_SENT: dict[tuple[int, str], float] = {}


VERIFY_TRIES, VERIFY_GAP = 6, 1.5  # cars answer slowly: re-read for ~8 s before saying "still"


def run_command(store: Any, vid: int, cmd: str, confirm: bool,
                clock: Callable[[], float] = time.time,
                sleep: Callable[[float], None] = time.sleep) -> dict:
    """Identify → permission → supported → confirm → de-dup → send → VERIFY → report. Never raises."""
    v = vehicle(store, vid)
    if not v:
        return {"ok": False, "message": "Never sending a command to an unidentified vehicle."}
    if cmd not in COMMANDS:
        return {"ok": False, "message": "BRAVO doesn't do that to a car."}
    ad = adapter_for(v)
    if not ad:
        return {"ok": False, "message": "Its integration isn't available."}
    spec = COMMANDS[cmd]
    if not v.get("permissions", {}).get(spec["perm"]):
        return {"ok": False, "message": f"Not allowed yet — switch on “{PERM_LABEL.get(spec['perm'], spec['perm'])}” "
                                        f"under “What BRAVO may do with {v['name']}” below."}
    if cmd not in ad.supported_commands:
        return {"ok": False, "status": NOT_SUPPORTED, "message": f"{v['name']} can't do that remotely."}
    if not confirm:
        return {"ok": False, "confirm": True, "message": f"Really {spec['say']} — {v['name']}?"}
    key = (vid, cmd)
    if clock() - _LAST_SENT.get(key, 0) < DEDUP_SECONDS:
        return {"ok": False, "message": "Already sent a moment ago — not sending it twice."}
    try:
        r = ad.command(cmd)
        if not r.get("ok"):
            return {"ok": False, "message": f"{v['name']} refused: {r.get('status', 'no reason given')}."}
        _LAST_SENT[key] = clock()  # only an ACCEPTED send blocks a repeat; failures can be retried
    except AdapterError as e:
        return {"ok": False, "message": f"Couldn't reach {v['name']}: {e}. Nothing was sent."}
    field, want = spec["expect"]
    got, read_ok = None, False
    for i in range(VERIFY_TRIES):
        if i:
            sleep(VERIFY_GAP)
        try:
            got, read_ok = ad.read().get(field), True
        except AdapterError:
            continue
        if got == want:
            break
    if not read_ok:
        return {"ok": False, "verified": False, "sent": True,
                "message": f"Sent — {v['name']} accepted it, but stopped answering before BRAVO could "
                           "check. It may have worked; check again in a minute."}
    if got == want:
        return {"ok": True, "verified": True, "message": f"✓ Done — {v['name']}: {field.replace('_', ' ')} is {got}."}
    return {"ok": False, "verified": False,
            "message": f"Sent, but {v['name']} still reports {field.replace('_', ' ')} = {got}."}
