"""Business mileage log (build 407). "drove 45 miles to the Smith job", "log 30 miles", "how many miles did I drive
this year?". Only what the owner types — never the car's GPS. Goes into the year spreadsheet for the accountant.
No dollar figure: the per-mile rate changes every year, so the accountant applies it."""
from __future__ import annotations

import re
import time
from typing import Any

_N = r"(?P<n>\d{1,4}(?:\.\d)?)"
_LOG = re.compile(
    r"^(?:(?:i|we) )?(?:just )?(?:(?:i|we) )?(?:drove|driven|went|log(?:ged)?|put|did|add|record|made a|(?=\d))(?: (?:a|the))? ?"
    rf"{_N}(?: |-)?(?:business |work |job )?(?:miles?|mi|kms?|kilometers|kilometres)(?P<rt> round[- ]trip)?(?P<d1> today| yesterday)?"
    r"(?: (?:to|for|from|at|on) (?P<note>.{2,80}?))?(?P<rt2> (?:round[- ]trip|there and back))?(?P<d2> today| yesterday)?$")
# build 408: a personal drive isn't a business mile — ask instead of logging it
_PERSONAL = re.compile(r"\b(?:vacation|holiday|personal|family|cottage|camping|road trip|for fun|visit(?:ing)? (?:my |the )?"
                       r"(?:mom|dad|parents|family|grandma|grandpa|in-laws|friends?))\b")
_TOTAL = re.compile(
    r"^(?:how many|total|what are my|what'?s my|show(?: me)?(?: my)?) (?:business |work )?(?:miles|mileage)"
    r"(?: (?:have i|did i)(?: driven| drive| logged| log)?)?(?: (?:this|last) (?P<p>year|month|week))?$"
    r"|^(?:my )?(?:business |work )?(?:mileage|miles)(?: log)?(?: (?:for )?(?:this|last) (?P<p2>year|month|week))?$")


def parse(text: str) -> dict | None:
    t = re.sub(r"[?!.]+$", "", re.sub(r"\s+", " ", (text or "").strip().lower()))
    if re.fullmatch(r"(?:show|list|see)(?: me)? (?:my |the )?(?:(?:business|work|mileage) )?trips(?: this year)?|my (?:mileage |business )?trips", t):
        return {"list": True}  # build 409
    m = re.fullmatch(r"(?:delete|remove|take off|cancel|erase) (?:the |my )?(?:(?:last|latest) (?:trip|mileage)"
                     rf"|{_N}[- ]?(?:mile|mi|miles)(?: trip| drive| one)?(?: (?:to|for) (?P<note>.{{2,80}}))?)", t)
    if m:
        return {"delete": float(m.group("n")) if m.group("n") else None, "note": (m.group("note") or "").strip()}
    # build 421: "drove the truck 45 miles…", "45 miles in the truck", "log 30 miles on my truck" — the vehicle words
    # aren't part of the trip (they sent it to the Car answers, which only read the odometer)
    tl = re.sub(r"^((?:(?:i|we) )?(?:just )?(?:drove|took|drive|ran|put)) (?:the|my|our) (?:truck|car|van|vehicle|work truck)\b",
                r"\1", t)
    tl = re.sub(r" (?:in|on|with) (?:the|my|our) (?:truck|car|van|vehicle|work truck)\b", "", tl)
    tl = re.sub(r"^((?:(?:i|we) )?(?:just )?)took ", r"\1drove ", tl)
    # build 426: a past day — "drove 30 miles to the job on dec 29", "…last friday", "…2 days ago" (it was logged
    # today, with "on dec 29" left in the note: the wrong year for taxes)
    from .expenses import _PAST
    day = None
    dm = re.search(_PAST.pattern.replace("$", r"(?=\s+(?:to|for|from)\b|$)"), tl)
    if dm:
        day, tl = dm.group("d"), (tl[:dm.start()] + tl[dm.end():]).strip()
    m = _LOG.match(tl)
    if m:
        if t[:1].isdigit() and not m.group("note"):
            return None  # build 408: "5 miles" alone may answer "how far is it?" — not a log
        n = float(m.group("n"))
        if not 0 < n <= 2000:
            return None
        km = bool(re.search(r"\b(?:kms?|kilomet)", t))
        if _PERSONAL.search(t) and not re.search(r"\b(?:business|work|job|client|customer|supplier)\b", t):
            return {"personal": True}
        return {"log": round(n * 0.621371, 1) if km else n, "km": n if km else None,
                "note": ((m.group("note") or "").strip() + (" (round trip)" if m.group("rt") or m.group("rt2") else "")).strip(),
                "yesterday": " yesterday" in (m.group("d1") or "") + (m.group("d2") or ""), **({"day": day} if day else {})}
    mm = re.fullmatch(r"(?:how many |total |my |what are my |what'?s my )?(?:business |work )?(?:miles|mileage)"
                      r"(?: (?:have i|did i)(?: driven| drive| logged| log)?)? (?:in|for|during) "
                      r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*(?: (20\d\d))?", t)
    if mm:  # build 427: "business miles in December", "how many miles did I drive in december"
        return {"total": "named", "month": _MONS.index(mm.group(1)) + 1, "year": int(mm.group(2)) if mm.group(2) else None}
    m = _TOTAL.match(t)
    if m:
        p = m.group("p") or m.group("p2") or "year"
        return {"total": p, "last": " last " in f" {t} "}
    return None


_MONS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]


def _named(month: int, year: int | None, now: float) -> tuple[float, float, str]:
    lt = time.localtime(now)
    y = year or (lt.tm_year if month <= lt.tm_mon else lt.tm_year - 1)  # the latest one that has started
    ny, nm = (y + 1, 1) if month == 12 else (y, month + 1)
    s = time.mktime((y, month, 1, 0, 0, 0, 0, 0, -1))
    return s, time.mktime((ny, nm, 1, 0, 0, 0, 0, 0, -1)), time.strftime("%B %Y", time.localtime(s))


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
    if cmd.get("list"):
        rows = store.trips(limit=10)
        if not rows:
            return "🚗 No trips logged yet. Tell me after a work drive: “drove 45 miles to the Smith job”."
        lines = [f"• {time.strftime('%b %d', time.localtime(r['created']))}: {_mi(r['miles'])}"
                 + (f" — {r['note']}" if r["note"] else "") for r in rows]
        return "🚗 Your latest trips:\n" + "\n".join(lines) + "\nWrong one? Say “delete the 45 mile trip”."
    if "delete" in cmd:
        rows = store.trips(limit=500)
        if cmd["delete"] is not None:
            rows = [r for r in rows if abs(r["miles"] - cmd["delete"]) < 0.05
                    and (not cmd["note"] or cmd["note"] in r["note"].lower())]
        if not rows:
            return "🚗 I don't see that trip. Say “show my trips” to see them."
        r = rows[0]  # the most recent match
        store.delete_trip(r["id"])
        return (f"🗑️ Deleted the {_mi(r['miles'])} trip from {time.strftime('%b %d', time.localtime(r['created']))}"
                + (f" ({r['note']})" if r["note"] else "") + ". It's off your mileage log.")
    if cmd.get("personal"):
        return ("🚗 That sounds like a personal drive, so I didn't put it in your business mileage log — only work drives "
                "count for taxes. If it was for work, say “drove 300 work miles to …”.")
    if "log" in cmd:
        at = now - 86400 if cmd.get("yesterday") else now
        if cmd.get("day"):
            from .expenses import past_day
            at = past_day(cmd["day"], now) or at
        tid = store.add_trip(cmd["log"], cmd.get("note", ""), at=at)
        from . import todochat
        todochat.remember_undo(trip=tid)
        s, e, yl = _range("year", False, at)  # build 426: the year the trip was in
        total = sum(r["miles"] for r in store.trips(s, e))
        what = f" — {cmd['note']}" if cmd.get("note") else ""
        conv = f" ({cmd['km']:g} km)" if cmd.get("km") else ""
        when_ = f" ({time.strftime('%b %d', time.localtime(at))})" if cmd.get("day") else ""
        yr = "this year" if time.localtime(at).tm_year == time.localtime(now).tm_year else f"in {yl}"
        return (f"🚗 Logged {_mi(cmd['log'])}{conv}{what}{when_}. Business miles {yr}: {_mi(total)}. "
                "They go in the 📤 year spreadsheet for your accountant. (Say “undo” if that's wrong.)")
    s, e, label = (_named(cmd["month"], cmd.get("year"), now) if cmd["total"] == "named"
                   else _range(cmd["total"], cmd.get("last", False), now))
    rows = store.trips(s, e)
    if not rows:
        lt = time.localtime(now)
        if cmd["total"] == "year" and not cmd.get("last") and lt.tm_mon <= 3:  # build 415
            ps, pe, py = _range("year", True, now)
            if store.trips(ps, pe):
                return (f"🚗 No business miles logged in {label} yet — the year just started. For {py}, say "
                        "“business miles last year”.")
        return (f"🚗 No business miles logged {label if label.startswith(('this', 'last')) else 'in ' + label}. "
                "Tell me after a work drive: “drove 45 miles to the Smith job”.")
    return (f"🚗 Business miles {label if label.startswith(('this', 'last')) else 'in ' + label}: {_mi(sum(r['miles'] for r in rows))} "
            f"on {len(rows)} trip{'s' if len(rows) != 1 else ''}. Your accountant applies the per-mile rate.")
