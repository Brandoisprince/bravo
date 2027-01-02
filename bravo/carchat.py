"""Ask about your car in Chat — "is my car locked?", "car battery?", "where's my truck?".

READ-ONLY by design. A fixed parser (no AI) answers from automotive.status(), with the same
permission gates, "unknown" (never 0) and "as of N min ago" staleness as the Car tab. Anything that
would CHANGE the car (lock, unlock, climate, charging) is never done from chat: BRAVO points to the
Car tab, where every command asks first and is verified. Readings show in US units.
"""
from __future__ import annotations

from . import plainerr as _plainerr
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
             r"\bhow full is (?:my|the) tank\b|\bengine (?:is )?(?:running hot|overheating|temp(?:erature)?)\b|"
             # build 218 — said without "my truck" but only ever about the car (when one is added)
             r"\bmileage\b|\bwhere did (?:i|we) park$|\b(?:warning|dash(?:board)?) lights?\b|\boil change\b|"
             r"\bdo i need (?:gas|fuel)\b|\bhow far can i (?:go|get|drive)\b|\bmiles (?:do i have )?left (?:in|on) (?:the|this|my) tank\b|"
             r"\bmy tires\b|\bhow are (?:the|my) tires\b|\b(?:the|my) tires? (?:ok|okay|low|flat|good)\b|\bflat tire\b|\bis the engine (?:on|running|off)\b|\bengine still (?:on|running)\b|^(?:honk|beep)(?: the)?(?: horn)?$|^flash (?:the )?headlights$"
             # build 321: car-only commands said without "the truck" went to the AI, which could answer "Done!"
             r"|^(?:open|pop|close|shut|lock|unlock) (?:the |my )?(?:trunk|tailgate|frunk|liftgate|hatch(?:back)?)$"
             # build 360: "oil life", "is the tailgate open?" — readings, said without "the truck"
             r"|\boil life\b|\bhow(?:'?s| is) (?:my|the) oil\b"
             r"|^(?:is|did i leave) (?:the |my )?(?:trunk|tailgate|frunk|liftgate|hatch(?:back)?) (?:still )?(?:open|closed|shut|up|down)$"
             r"|^roll (?:down|up) (?:the |my )?windows$|^(?:flash|blink) (?:the |my )?(?:headlights|hazards)$"
             r"|^(?:defrost|defog|de-ice)\b|^(?:start|stop|pause|resume) (?:the )?charging$"
             r"|^(?:what'?s|how'?s|check) (?:the |my )?battery(?: at| level| looking)?$"
             r"|\bnext (?:service|oil change|maintenance)\b|\bservice due\b"
             # build 406: said without "the truck" — the car's battery (when a car is added), and "safe to drive?"
             r"|^is (?:the |my )?battery (?:ok|okay|good|low|dead|fine|alright|all right|charged)$"
             # build 449: "what's my range?", "any codes?", "is the engine hot?" — said without "the truck"
             r"|^what(?:'?s| is) (?:my|the) range$|^how much range (?:do i have(?: left)?|is left|left)$"
             r"|^any (?:trouble |engine |error |fault )?codes$|^(?:check|read) (?:the |for )?codes$"
             r"|^is (?:the |my )?engine (?:hot|too hot|overheating|running hot)$"
             r"|^(?:is it|is (?:my |the )?(?:car|truck|vehicle|van)|is it ok(?:ay)? to) ?(?:safe|ok|okay|good|alright|fine)? ?to drive(?: it| today| (?:my|the) (?:car|truck))?$")
# the ENGINE's heat — never answer with the cabin thermometer (a comfy cabin says nothing about coolant)
_ENGINE_HOT = re.compile(r"\brunning hot\b|\boverheat\w*|\bengine (?:temp\w*|hot|heat|is hot)\b|\bcoolant\b|"
                         r"\btemp(?:erature)? gauge\b|\bsteam\w*\b|\bsmok\w+\b")
# "what's wrong with my truck?", "any codes on the truck?" — the car's alerts + where the real codes are
_CODES = re.compile(r"\bwhat'?s wrong\b|^why (?:is|did|does) (?:my|the) check engine light\b|\bwhat is wrong\b|\b(?:any|trouble|engine|error|fault) codes?\b|"
                    r"\bcodes? on\b|\bcheck engine light (?:is |came |went )?on\b|^(?:check|read) (?:the |for )?codes$")
# …but not general car questions: "check engine light meaning P0420", "odometer rollback laws",
# "fuel level sensor replacement cost", "tire pressure for a F-150", "fuel left in the budget"
_GENERAL = re.compile(r"\b(?:mean|means|meaning|code|p[0-3]\d{3}|cost|costs|price|prices|laws?|legal|"
                      r"replace|replacement|sensor|budget|recommended|for an?|on an?|in an?|should|"
                      r"rate|rates|reimburs\w*|deduct\w*|tax\w*|irs|log|logs)\b")
_CONTROL = re.compile(r"^(?:remote ?start|lock|unlock|start|stop|turn|warm|cool|heat|charge|open|close|honk|beep|flash|"
                      r"pop|shut|roll|blink|defrost|defog|de-ice|pause|resume|"
                      r"drive|move|park|pre ?heat|precondition|set)\b")
_OFFTOPIC = re.compile(r"^(?:where should|how much (?:does|is|would|will)|how do|should i|"
                       r"why(?! (?:is|did|does) (?:my|the) (?:check engine|warning|dash(?:board)?) lights?)|when should)\b")

# advice / shopping questions about the car are for the AI, not a sensor reading
_ADVICE = re.compile(r"\b(?:should i|what brand|which (?:brand|one|kind|type)|recommend|worth|best|cheapest|"
                     r"resale|price of|cost to|how much (?:does|is|would|will|to|for)|needs? new|buy|sell)\b")

# "is my truck ok?" — gas and electric alike: what this car doesn't report is skipped, not listed (build 236)
STATUS = ("lock_state", "fuel_level", "battery_level", "estimated_range", "charging_state", "maintenance_alerts",
          "climate_state")
TOPICS = [  # (pattern, readings) — first match order is the reply order
    (r"\b(?:locked|unlocked|locks?)\b", ("lock_state",)),
    (r"\bbattery\b|\bcharge level\b|\bhow much charge\b", ("battery_level", "estimated_range")),
    (r"\brange\b|\bhow (?:many miles|far)\b", ("estimated_range",)),
    (r"\bcharging\b|\bplugged in\b", ("charging_state",)),
    (r"\b(?:fully )?charged\b", ("battery_level", "charging_state")),
    (r"\bdoors?\b", ("door_states",)),
    (r"\b(?:climate|heater|heat|ac|air|temperature|temp|warm|cold|hot)\b", ("climate_state", "cabin_temp_c")),
    (r"\b(?:tires?|tyres?|pressure)\b", ("tire_pressure_kpa",)),
    (r"\b(?:service|maintenance|warnings?|alerts?|check engine|dash(?:board)? lights?|problems?|issues?)\b"
     r"|\bneed (?:anything|any work|work)\b", ("maintenance_alerts",)),
    (r"\boil change\b|\boil life\b|\bhow(?:'?s| is) (?:my|the) oil\b", ("maintenance_alerts", "odometer_km")),
    (r"\b(?:trunk|tailgate|frunk|liftgate|hatch(?:back)?)\b", ("door_states",)),  # build 360: the doors reading covers it
    (r"\b(?:mileage|odometer|miles on)\b", ("odometer_km",)),
    (r"\bwhere(?:'?s| is)\b|\blocation\b|\bparked\b|\bwhere did (?:i|we) (?:park|leave)\b", ("location",)),
    (r"\b(?:fuel|gas|tank)\b", ("fuel_level",)),
    (r"\bstatus\b|^(?:how'?s|how is|check(?: on)?) (?:my|the) (?:car|truck|vehicle)|^(?:my|the) (?:car|truck)$|^is (?:my|the|our) (?:car|truck|vehicle|van) (?:ok|okay|alright|all right|good|fine)$"
     r"|^what'?s (?:up|going on|new) with (?:my|the|our) (?:car|truck|vehicle|van)$",
     STATUS),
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
    if re.search(r"\b(?:business|work) (?:miles|mileage)\b|\bmileage log\b|\b(?:have i|did i) (?:logged|log)\b"
                 r"|^(?:my |what'?s my )?mileage (?:for )?(?:this|last) (?:year|month|week)$", t):
        return None  # build 408: the business mileage log, not the odometer
    from . import mileage as _mil
    if (_mil.parse(text) or {}).get("log"):
        return None  # build 421: "log 30 miles on my truck" is a mileage-log entry, not an odometer question
    from . import servicelog as _svc
    if _svc.parse(text):
        return None  # build 450: "changed the oil today" / "when did I last change the oil?" — the owner's service log
    from . import expenses as _ex
    if "log" in (_ex.parse(text) or {}):
        return None  # build 422: "spent 80 on gas for the truck" / "paid 450 for tires" is an expense, not a reading
    if _OFFTOPIC.match(t) or _ADVICE.search(t):
        return None  # "where should I take my car for service?" is a chat question, not a reading
    if re.match(r"^(?:remote ?start|start|drive|move|park)\b", t) and not re.match(r"^start (?:the )?charging\b", t):
        return {"ask": "BRAVO never starts the engine or moves the car — that's on purpose, for safety. "
                       "To warm it up or cool it down, use Climate on in the 🚗 Car tab (if your car allows it)."}
    if _CONTROL.match(t):
        return {"ask": "I don't change the car from chat. Open the 🚗 Car tab and tap the button — "
                       "it asks you first and checks the car really did it."}
    if _ENGINE_HOT.search(t):
        return {"engine_hot": True}  # safety first, no vehicle lookup needed
    if re.search(r"\b(?:is|did i leave|i left) (?:my |the |our )?(?:car|truck|vehicle|van|engine) (?:still )?"
                 r"(?:on|running|off)\b|\bengine still (?:on|running)\b", t) and vehicles:
        # no car link reports the engine as on/off — say so, never guess (an idling truck matters)
        return {"ask": "I can't see whether the engine is running — the car's online link doesn't report it. "
                       "If you think it's idling, check it in person or with the car maker's app. "
                       "I can tell you if it's locked: “is my truck locked?”"}
    if re.search(r"\bto drive(?: it| today| (?:my|the) (?:car|truck))?$", t) and re.match(r"^is\b", t):
        if not vehicles:
            return {"ask": "No car added yet. Open the 🚗 Car tab to add one (there's a test car to try)."}
        return {"vehicle": named or vehicles[0], "readings": list(STATUS) + ["tire_pressure_kpa", "door_states"],
                "safety": True}  # build 406: the facts the car reports — never "yes, it's safe"
    wanted: list[str] = []
    if _CODES.search(t):
        wanted.append("maintenance_alerts")
    for pat, keys in TOPICS:
        if re.search(pat, t) and not (wanted == ["maintenance_alerts"] and keys[0] != "maintenance_alerts"
                                      and _CODES.search(t)):
            wanted += [k for k in keys if k not in wanted]
    if not wanted:
        return None
    if not vehicles:
        return {"ask": "No car added yet. Open the 🚗 Car tab to add one (there's a test car to try)."}
    if not named and len(vehicles) > 1:
        names = " or ".join(f"“{v['name']}”" for v in vehicles)
        return {"ask": f"Which car — {names}? Say its name."}
    out = {"vehicle": named or vehicles[0], "readings": wanted}
    if not named and re.match(r"^is (?:the |my )?battery\b", t):
        out["which_battery"] = True  # build 406: no "truck" said — say whose battery this is
    if _CODES.search(t):
        out["codes_tip"] = True
    return out


ENGINE_HOT = ("🌡️ I can't see engine temperature from chat — the car's online link reports the cabin, not the engine. "
              "For the live coolant temperature, use 🔧 Engine check (plug-in reader) in the 🚗 Car tab. "
              "If the dash temperature gauge is in the red, a warning light is on, or you see steam: pull over when "
              "it's safe, turn the engine off, and don't open the radiator cap while it's hot. "
              "Smoke or a burning smell: get everyone out and away from the car.")
CODES_TIP = (" For the actual check-engine codes, use 🔧 Engine check (plug-in reader) in the 🚗 Car tab — "
             "it only reads, it can't clear anything.")


def _last_engine(store: Any, now: float | None) -> str:
    """'🔧 Last engine check (20 min ago): coolant 201°F — normal range.' + newline, or ''."""
    from . import obd
    d = obd.last(store) if store is not None else None
    c = (d or {}).get("live", {}).get("coolant_f")
    if not isinstance(c, (int, float)):
        return ""
    when = obd.ago(d["at"], now)
    if c >= obd.HOT_F:
        verdict = f"that's HOT (most engines sit around 195–220°F)"
    elif c < 150:
        verdict = "the engine wasn't warmed up yet"
    else:
        verdict = "a normal range for a warm engine"
    stale = " That was a while ago — run 🔧 Engine check again for now." if (now or time.time()) - d["at"] > 3600 else ""
    return f"🔧 Last engine check ({when}): coolant {round(c)}°F — {verdict}.{stale}\n\n"


def _last_codes(store: Any, now: float | None) -> str:
    from . import obd
    d = obd.last(store) if store is not None else None
    if not d:
        return ""
    codes = d.get("codes") or []
    when = obd.ago(d["at"], now)
    if not codes:
        return f" Last engine check ({when}): no trouble codes."
    shown = "; ".join(f"{c.get('code')} {c.get('meaning', '')}" + (" (pending)" if c.get("pending") else "")
                      for c in codes[:4])
    return f" Last engine check ({when}) found: {shown}."



_TIRE_POS = ("front left", "front right", "rear left", "rear right")
LOW_TIRE_KPA = 207   # 30 psi — below this, or 15% under the others, is worth a look
LOW_ENERGY_PCT = 20


def heads_up(readings: dict) -> list[str]:
    """Things worth knowing even when you only asked "how's my truck?" — a door open, a low tire, low battery
    or fuel (build 270). Only from readings this car reports and you allowed; never guessed."""
    def val(k):
        r = readings.get(k) or {}
        return r.get("value") if r.get("supported") and r.get("permitted") else None
    out = []
    doors = val("door_states")
    if isinstance(doors, str) and doors.strip() and not re.search(r"\ball (?:doors )?closed\b|^closed$", doors.lower()):
        out.append(doors.strip())
    tires = val("tire_pressure_kpa")
    if isinstance(tires, list) and tires and all(isinstance(x, (int, float)) for x in tires):
        top = max(tires)
        for i, x in enumerate(tires):
            if x < LOW_TIRE_KPA or x < 0.85 * top:
                where = _TIRE_POS[i] if len(tires) == 4 else f"tire {i + 1}"
                out.append(f"{where} tire low ({round(x * 0.145038)} psi)")
    for k, word in (("battery_level", "battery"), ("fuel_level", "fuel")):
        x = val(k)
        if isinstance(x, (int, float)) and x < LOW_ENERGY_PCT:
            out.append(f"{word} low ({x:g}%)")
    return out

def run(cmd: dict, store: Any, now: float | None = None) -> str:
    """Read-only answer. Never raises; never sends a command to the car."""
    if "ask" in cmd:
        return cmd["ask"]
    if cmd.get("engine_hot"):
        return _last_engine(store, now) + ENGINE_HOT
    v = cmd["vehicle"]
    try:
        s = au.status(store, v["id"], now=now)
    except Exception as e:  # noqa: BLE001
        return f"🚗 Couldn't check {v.get('name', 'the car')} ({_plainerr.why(e)})."
    if not s.get("ok"):
        return "🚗 " + s.get("message", "Couldn't check the car.")
    now = now or time.time()
    rd = s["readings"]
    if list(cmd["readings"]) == ["fuel_level"] and not (rd.get("fuel_level") or {}).get("supported") \
            and (rd.get("battery_level") or {}).get("supported"):
        cmd = dict(cmd, readings=["battery_level", "estimated_range"], electric=True)  # "do I need gas?" on an EV
    parts, stale_at = [], None
    for k in cmd["readings"]:
        r = s["readings"].get(k) or {}
        if not r.get("supported"):
            if tuple(cmd["readings"]) != STATUS:  # in the overview, leave out what this car can't report
                parts.append(f"{LABEL[k]}: not available on this car")
        elif not r.get("permitted"):
            if tuple(cmd["readings"]) != STATUS:
                parts.append(f"{LABEL[k]}: not allowed — switch on “{PERM_NAME.get(k, 'See status')}” in the Car tab")
        else:
            parts.append(f"{LABEL[k]}: {_fmt(k, r.get('value'))}")
            if r.get("stale") and r.get("at"):
                stale_at = r["at"]
    head = f"🚗 {s.get('vehicle', v.get('name'))}" + (" (test car)" if s.get("simulated") else "")
    if tuple(cmd["readings"]) == STATUS or "maintenance_alerts" in cmd["readings"] or \
            "tire_pressure_kpa" in cmd["readings"] or "door_states" in cmd["readings"]:
        warn = heads_up(s["readings"])
        if tuple(cmd["readings"]) != STATUS and "maintenance_alerts" not in cmd["readings"]:
            # "how are the tires?" → which tire is low; a doors question already shows the doors
            keep = (" tire low",) if "tire_pressure_kpa" in cmd["readings"] else ()
            warn = [w for w in warn if any(k in w for k in keep)]
    else:
        warn = []
    tail = f" (as of {max(1, round((now - stale_at) / 60))} min ago)" if stale_at else ""
    if cmd.get("safety"):  # build 406
        warn = heads_up(s["readings"])
        return (f"{head} — what it reports: " + "; ".join(parts) + "." + tail
                + (" ⚠️ Heads up: " + "; ".join(warn) + "." if warn else "")
                + " I can only see what the car reports, so I can't tell you it's safe. A warning light on the dash, "
                  "a strange noise, smell, vibration or pull — get it checked before you drive.")
    return (f"{head} — " + ("it's electric, no gas tank: " if cmd.get("electric") else "") + "; ".join(parts) + "." + tail
            + (" ⚠️ Heads up: " + "; ".join(warn) + "." if warn else "")
            + (_last_codes(store, now) + CODES_TIP if cmd.get("codes_tip") else "")
            + (" (That's the car's battery — BRAVO can't see your phone's.)" if cmd.get("which_battery") else ""))
