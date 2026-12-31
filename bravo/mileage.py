"""Business mileage log (build 407). "drove 45 miles to the Smith job", "log 30 miles", "how many miles did I drive
this year?". Only what the owner types — never the car's GPS. Goes into the year spreadsheet for the accountant.
No dollar figure: the per-mile rate changes every year, so the accountant applies it."""
from __future__ import annotations

import re
import time
from typing import Any

_N = r"(?P<n>\d{1,4}(?:\.\d)?)"
_LOG = re.compile(
    rf"^(?:i )?(?:drove|driven|log(?:ged)?|put|did|add|record)(?: (?:a|the))? {_N} (?:business |work |job )?(?:miles|mi|kms?|kilometers|kilometres)"
    r"(?: (?:to|for|from|at|on) (?P<note>.{2,80}?))?(?: today| yesterday)?$")
_TOTAL = re.compile(
    r"^(?:how many|total|what are my|what'?s my|show(?: me)?(?: my)?) (?:business |work )?(?:miles|mileage)"
    r"(?: (?:have i|did i)(?: driven| drive| logged| log)?)?(?: (?:this|last) (?P<p>year|month|week))?$"
    r"|^(?:my )?(?:business |work )?mileage(?: log)?(?: (?:this|last) (?P<p2>year|month|week))?$")


def parse(text: str) -> dict | None:
    t = re.sub(r"[?!.]+$", "", re.sub(r"\s+", " ", (text or "").strip().lower()))
    m = _LOG.match(t)
    if m:
        n = float(m.group("n"))
        if not 0 < n <= 2000:
            return None
        km = bool(re.search(r"\b(?:kms?|kilomet)", t))
        return {"log": round(n * 0.621371, 1) if km else n, "km": n if km else None,
                "note": (m.group("note") or "").strip(), "yesterday": t.endswith(" yesterday")}
    m = _TOTAL.match(t)
    if m:
        p = m.group("p") or m.group("p2") or "year"
        return {"total": p, "last": " last " in f" {t} "}
    return None


def _range(p: str, last: bool, now: float) -> tuple[float, float, str]:
    lt = time.localtime(now)
    if p == "year":
        y = lt.tm_year - (1 if last else 0)
        return (time.mktime((y, 1, 1, 0, 0, 0, 0, 0, -1)), time.mktime((y + 1, 1, 1, 0, 0, 0, 0, 0, -1)), str(y))
    if p == "month":
        y, mo = lt.tm_year, lt.tm_mon
        if last:
            y, mo = (y - 1, 12) if mo == 1 else (y, mo - 1)
        ny, nm = (y + 1, 1) if mo == 12 else (y, mo + 1)
        return (time.mktime((y, mo, 1, 0, 0, 0, 0, 0, -1)), time.mktime((ny, nm, 1, 0, 0, 0, 0, 0, -1)),
                "last month" if last else "this month")
    start = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday - lt.tm_wday - (7 if last else 0), 0, 0, 0, 0, 0, -1))
    return (start, time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday - lt.tm_wday + (0 if last else 7), 0, 0, 0, 0, 0, -1)),
            "last week" if last else "this week")


def _mi(x: float) -> str:
    return f"{x:,.1f}".replace(".0", "") + " mi"


def run(cmd: dict, store: Any, now: float | None = None) -> str:
    now = now if now is not None else time.time()
    if "log" in cmd:
        at = now - 86400 if cmd.get("yesterday") else now
        tid = store.add_trip(cmd["log"], cmd.get("note", ""), at=at)
        from . import todochat
        todochat.remember_undo(trip=tid)
        s, e, _ = _range("year", False, now)
        total = sum(r["miles"] for r in store.trips(s, e))
        what = f" — {cmd['note']}" if cmd.get("note") else ""
        conv = f" ({cmd['km']:g} km)" if cmd.get("km") else ""
        return (f"🚗 Logged {_mi(cmd['log'])}{conv}{what}. Business miles this year: {_mi(total)}. "
                "They go in the 📤 year spreadsheet for your accountant. (Say “undo” if that's wrong.)")
    s, e, label = _range(cmd["total"], cmd.get("last", False), now)
    rows = store.trips(s, e)
    if not rows:
        return (f"🚗 No business miles logged {label if not label.isdigit() else 'in ' + label}. "
                "Tell me after a work drive: “drove 45 miles to the Smith job”.")
    return (f"🚗 Business miles {label if not label.isdigit() else 'in ' + label}: {_mi(sum(r['miles'] for r in rows))} "
            f"on {len(rows)} trip{'s' if len(rows) != 1 else ''}. Your accountant applies the per-mile rate.")
