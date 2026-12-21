"""Ask about your car in Chat — "is my car locked?", "car battery?", "where's my truck?".

READ-ONLY by design. A fixed parser (no AI) answers from automotive.status(), with the same
permission gates, "unknown" (never 0) and "as of N min ago" staleness as the Car tab. Anything that
would CHANGE the car (lock, unlock, climate, charging) is never done from chat: BRAVO points to the
Car tab, where every command asks first and is verified. Readings show in US units.
"""
from __future__ import annotations

import re
import time
from typing import Any

from . import automotive as au
from .commands import _clean

MAX_WORDS = 10
_CAR = r"\b(?:my|the|our) (?:car|truck|vehicle|van|suv|ride)\b|^(?:car|truck|vehicle)\b"
# phrases that can only mean the car, so "what's my tire pressure?" works without saying "my truck"
_CAR_ONLY = (r"\btire pressures?\b|\btyre pressures?\b|\bcheck engine(?: light)?\b|\bodometer\b|"
             r"\bhow much (?:gas|fuel) (?:do i|is|have i|left|in)\b|\bfuel level\b|\bgas tank\b|"
             r"\bhow full is (?:my|the) tank\b")
# …but not general car questions: "check engine light meaning P0420", "odometer rollback laws",
# "fuel level sensor replacement cost", "tire pressure for a F-150", "fuel left in the budget"
_GENERAL = re.compile(r"\b(?:mean|means|meaning|code|p[0-3]\d{3}|cost|costs|price|prices|laws?|legal|"
                      r"replace|replacement|sensor|budget|recommended|for an?|on an?|in an?|should)\b")
_CONTROL = re.compile(r"^(?:remote ?start|lock|unlock|start|stop|turn|warm|cool|heat|charge|open|close|honk|flash|"
                      r"drive|move|park|pre ?heat|precondition|set)\b")
_OFFTOPIC = re.compile(r"^(?:where should|how much (?:does|is|would|will)|how do|should i|why|when should)\b")

# advice / shopping questions about the car are for the AI, not a sensor reading
_ADVICE = re.compile(r"\b(?:should i|what brand|which (?:brand|one|kind|type)|recommend|worth|best|cheapest|"
                     r"resale|price of|cost to|how much (?:does|is|would|will|to|for)|needs? new|buy|sell)\b")

TOPICS = [  # (pattern, readings) — first match order is the reply order
    (r"\b(?:locked|unlocked|locks?)\b", ("lock_state",)),
    (r"\bbattery\b|\bcharge level\b|\bhow much charge\b", ("battery_level", "estimated_range")),
    (r"\brange\b|\bhow (?:many miles|far)\b", ("estimated_range",)),
    (r"\bcharging\b|\bplugged in\b", ("charging_state",)),
    (r"\b(?:fully )?charged\b", ("battery_level", "charging_state")),
    (r"\bdoors?\b", ("door_states",)),
    (r"\b(?:climate|heater|heat|ac|air|temperature|temp|warm|cold|hot)\b", ("climate_state", "cabin_temp_c")),
    (r"\b(?:tires?|tyres?|pressure)\b", ("tire_pressure_kpa",)),
    (r"\b(?:service|maintenance|warnings?|alerts?|check engine)\b", ("maintenance_alerts",)),
    (r"\b(?:mileage|odometer|miles on)\b", ("odometer_km",)),
    (r"\bwhere(?:'?s| is)\b|\blocation\b|\bparked\b|\bwhere did (?:i|we) (?:park|leave)\b", ("location",)),
    (r"\b(?:fuel|gas|tank)\b", ("fuel_level",)),
    (r"\bstatus\b|^(?:how'?s|how is|check(?: on)?) (?:my|the) (?:car|truck|vehicle)|^(?:my|the) (?:car|truck)$|^is (?:my|the|our) (?:car|truck|vehicle|van) (?:ok|okay|alright|all right|good|fine)$",
     ("lock_state", "battery_level", "estimated_range", "charging_state", "climate_state")),
]

LABEL = {"battery_level": "battery", "estimated_range": "range", "charging_state": "charging",
         "fuel_level": "fuel", "lock_state": "locks", "door_states": "doors", "climate_state": "climate",
         "cabin_temp_c": "inside", "odometer_km": "odometer", "tire_pressure_kpa": "tires",
         "maintenance_alerts": "service alerts", "location": "location"}
PERM_NAME = {"location": "See location", "charging_state": "See charging",
             "maintenance_alerts": "See service alerts"}


def _fmt(key: str, v: Any) -> str:
    if v is None:
        return "unknown"
    if key in ("estimated_range", "odometer_km") and isinstance(v, (int, float)):
        return f"{round(v * 0.621371):,} mi"
    if key == "cabin_temp_c" and isinstance(v, (int, float)):
        return f"{round(v * 9 / 5 + 32)}°F"
    if key in ("battery_level", "fuel_level") and isinstance(v, (int, float)):
        return f"{v:g}%"
    if key == "tire_pressure_kpa" and isinstance(v, list):
        return ", ".join(str(round(x * 0.145038)) for x in v) + " psi" if v else "unknown"
    if key == "maintenance_alerts" and isinstance(v, list):
        return ", ".join(map(str, v)) if v else "none"
    if key == "location" and isinstance(v, dict):
        return str(v.get("label") or f"{v.get('lat')}, {v.get('lon')}")
    return str(v)


def parse(text: str, vehicles: list[dict]) -> dict | None:
    """{'vehicle', 'readings'} for a car question, {'ask': …} for a redirect, None if not about the car."""
    t = _clean(text)
    if not t or len(t.split()) > MAX_WORDS:
        return None
    named = next((v for v in sorted(vehicles, key=lambda v: -len(v.get("name", "")))
                  if _clean(v.get("name", "")) and re.search(rf"\b{re.escape(_clean(v['name']))}\b", t)), None)
    if not named and not re.search(_CAR, t) and not (vehicles and re.search(_CAR_ONLY, t)
                                                      and not _GENERAL.search(t)):
        return None
    if _OFFTOPIC.match(t) or _ADVICE.search(t):
        return None  # "where should I take my car for service?" is a chat question, not a reading
    if re.match(r"^(?:remote ?start|start|drive|move|park)\b", t):
        return {"ask": "BRAVO never starts the engine or moves the car — that's on purpose, for safety. "
                       "To warm it up or cool it down, use Climate on in the 🚗 Car tab (if your car allows it)."}
    if _CONTROL.match(t):
        return {"ask": "I don't change the car from chat. Open the 🚗 Car tab and tap the button — "
                       "it asks you first and checks the car really did it."}
    wanted: list[str] = []
    for pat, keys in TOPICS:
        if re.search(pat, t):
            wanted += [k for k in keys if k not in wanted]
    if not wanted:
        return None
    if not vehicles:
        return {"ask": "No car added yet. Open the 🚗 Car tab to add one (there's a test car to try)."}
    if not named and len(vehicles) > 1:
        names = " or ".join(f"“{v['name']}”" for v in vehicles)
        return {"ask": f"Which car — {names}? Say its name."}
    return {"vehicle": named or vehicles[0], "readings": wanted}


def run(cmd: dict, store: Any, now: float | None = None) -> str:
    """Read-only answer. Never raises; never sends a command to the car."""
    if "ask" in cmd:
        return cmd["ask"]
    v = cmd["vehicle"]
    try:
        s = au.status(store, v["id"], now=now)
    except Exception as e:  # noqa: BLE001
        return f"🚗 Couldn't check {v.get('name', 'the car')} ({type(e).__name__})."
    if not s.get("ok"):
        return "🚗 " + s.get("message", "Couldn't check the car.")
    now = now or time.time()
    parts, stale_at = [], None
    for k in cmd["readings"]:
        r = s["readings"].get(k) or {}
        if not r.get("supported"):
            parts.append(f"{LABEL[k]}: not available on this car")
        elif not r.get("permitted"):
            parts.append(f"{LABEL[k]}: not allowed — switch on “{PERM_NAME.get(k, 'See status')}” in the Car tab")
        else:
            parts.append(f"{LABEL[k]}: {_fmt(k, r.get('value'))}")
            if r.get("stale") and r.get("at"):
                stale_at = r["at"]
    head = f"🚗 {s.get('vehicle', v.get('name'))}" + (" (test car)" if s.get("simulated") else "")
    tail = f" (as of {max(1, round((now - stale_at) / 60))} min ago)" if stale_at else ""
    return f"{head} — " + "; ".join(parts) + "." + tail
