"""Turn the time words in a to-do into a due time: "tomorrow at 3pm", "in 2 hours", "on Friday".

Fixed rules, no AI, local time. Returns None when there's no clear time ("later", "soon")."""
from __future__ import annotations

import re
import time

_DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
_AT = re.compile(r"\b(?:at|by|around) (\d{1,2})(?::(\d\d))? ?(am|pm|a\.m\.|p\.m\.)?(?![\d:])")
_BARE = re.compile(r"\b(\d{1,2})(?::(\d\d))? ?(am|pm|a\.m\.|p\.m\.)(?![a-z])")
_NOON = re.compile(r"\b(?:at |by )?(noon|midday|midnight)\b")
_IN = re.compile(r"\bin (\d{1,3}|an?|one|two|three|four|five|ten|twenty|thirty) ?(min|mins|minutes?|hours?|hrs?|days?|weeks?|wks?)\b")
_HALF = re.compile(r"\bin (?:a )?half (?:an )?hour\b")
_PM_WORDS = re.compile(r"\b(?:tonight|evening|afternoon|night)\b")
# build 425: things done in the evening — a bare 7–11 with these is PM ("dinner at 7", "turn off the TV at 10")
_EVE_WORDS = re.compile(r"\b(?:dinner|supper|bed|bedtime|go to sleep|turn off the (?:tv|lights)|lock up|"
                        r"lock the (?:doors?|house)|take (?:out )?the (?:trash|garbage|bins?)|movie|date night|"
                        r"happy hour|after work|kids? to bed)\b")
_WORDNUM = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "ten": 10, "twenty": 20, "thirty": 30}
_TIME_OK = {"today", "tomorrow", "tonight", "on", "this", "next", "o'clock", "oclock", "and", "to", "for",
            "with", "in", "then", "please", "monday", "tuesday", "wednesday", "thursday", "friday",
            "saturday", "sunday", "sharp", "latest"}
LATE_NIGHT_END = 4  # 12–4 AM still counts as "last night": "tomorrow" = the day that's starting
DEFAULT_HOUR = 9  # "tomorrow" / "on Friday" with no time → 9 AM


def _at(lt: time.struct_time, day_offset: int, hour: int, minute: int) -> float:
    return time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday + day_offset, hour, minute, 0, 0, 0, -1))


# build 347: "on"/"by" no longer required — "call the bank dec 28", "pay rent jan 1st at 3pm" (that one was set for
# TODAY at 3). A bare 12/28 only counts at the end or before a time, so "2/4" mid-sentence isn't a date.
_ON_DATE = re.compile(r"(?:\b(on|by) |(?<=\s))(?:(\d{1,2})/(\d{1,2})(?(1)|(?=\s*(?:$|at\b|@)))|"
                      r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? (\d{1,2})(?:st|nd|rd|th)?)(?![\d/])")
_MON3 = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]


# build 393: holidays — "call mom on New Year's Day" had no date; "Christmas Eve dinner at 6pm" was set for TONIGHT.
# US dates (the floating ones are the US rule); the reply always shows the date, so a wrong guess is visible.
HOLIDAY = re.compile(r"(?:\b(before|by|on|for|after) )?\b(new year'?s? eve|new year'?s?(?: day)?(?! eve)|christmas eve|"
                     r"christmas(?: day)?|xmas eve|xmas|valentine'?s?(?: day)?|halloween|st\.? patrick'?s?(?: day)?|"
                     r"(?:the )?fourth of july|(?:the )?4th of july|independence day|veterans'? day|thanksgiving(?: day)?|"
                     r"labou?r day|memorial day|mother'?s? day|father'?s? day|easter(?: sunday)?|"
                     r"mlk day|martin luther king(?: jr\.?)? day|president'?s'? day)\b")


def _nth(y: int, mon: int, wd: int, n: int) -> tuple[int, int]:
    """(mon, day) of the n-th weekday wd (Mon=0) of a month; n = -1 → the last one."""
    import calendar
    days = [d for d in range(1, calendar.monthrange(y, mon)[1] + 1) if calendar.weekday(y, mon, d) == wd]
    return mon, days[n] if n < 0 else days[n - 1]


def _easter(y: int) -> tuple[int, int]:
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_) // 451
    mon = (h + l_ - 7 * m + 114) // 31
    return mon, (h + l_ - 7 * m + 114) % 31 + 1


def holiday_date(name: str, y: int) -> tuple[int, int]:
    n = name.replace("'", "").replace(".", "")
    if "eve" in n:
        return (12, 31) if "new year" in n else (12, 24)
    if n.startswith("new year"):
        return 1, 1
    if "christmas" in n or "xmas" in n:
        return 12, 25
    if "valentine" in n:
        return 2, 14
    if "halloween" in n:
        return 10, 31
    if "patrick" in n:
        return 3, 17
    if "july" in n or "independence" in n:
        return 7, 4
    if "veteran" in n:
        return 11, 11
    if "thanksgiving" in n:
        return _nth(y, 11, 3, 4)
    if "labo" in n:
        return _nth(y, 9, 0, 1)
    if "memorial" in n:
        return _nth(y, 5, 0, -1)
    if "mother" in n:
        return _nth(y, 5, 6, 2)
    if "father" in n:
        return _nth(y, 6, 6, 3)
    if "mlk" in n or "luther" in n:
        return _nth(y, 1, 0, 3)
    if "president" in n:
        return _nth(y, 2, 0, 3)
    return _easter(y)


_NTH = re.compile(r"\b(?:on|by|before) the (\d{1,2})(?:st|nd|rd|th)\b(?! of\b| (?:floor|coat|story|storey|row|place|time|round|"
                  r"draft|grade|base|layer|level|step|phase|door|house|lot|unit|stair|shift|try|one|guy|job|day)s?\b)")


_MONTH_FULL = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december"]
_ORD = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8,
        "ninth": 9, "tenth": 10, "eleventh": 11, "twelfth": 12, "fifteenth": 15, "twentieth": 20, "thirtieth": 30}
_SUF = {1: "st", 2: "nd", 3: "rd", 21: "st", 22: "nd", 23: "rd", 31: "st"}


def _days_norm(t: str, lt: time.struct_time) -> str:
    """Build 412: "on the first", "first of the month", "the 3rd of january", "the 5th of next month",
    "end of the month" → forms the date readers know ("on the 1st", "on jan 3")."""
    def nth(n: int) -> str:
        return f"{n}{_SUF.get(n, 'th')}"
    t = re.sub(r"\bthe (" + "|".join(_ORD) + r")\b(?! (?:floor|coat|time|round|one|thing|step|draft|day|week|of the year))",
               lambda m: "the " + nth(_ORD[m.group(1)]), t)
    t = re.sub(r"(?<!the )\b(" + "|".join(_ORD) + r") of (?:the |this |next )?month\b",
               lambda m: f"the {nth(_ORD[m.group(1)])} of " + ("next month" if " next month" in m.group(0) else "the month"), t)
    y, mon = (lt.tm_year + 1, 1) if lt.tm_mon == 12 else (lt.tm_year, lt.tm_mon + 1)
    t = re.sub(r"\bthe (\d{1,2})(?:st|nd|rd|th) of next month\b", lambda m: f"on {_MONTH_FULL[mon - 1]} {min(int(m.group(1)), _mdays(y, mon))}", t)
    t = re.sub(r"\b(?:on |by |before )?the (\d{1,2})(?:st|nd|rd|th) of (?:the |this )month\b", r"on the \1th", t)
    t = re.sub(r"\b(?:on |by |before )?the (\d{1,2})(?:st|nd|rd|th) of (jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b",
               r"on \2 \1", t)
    # build 413: "on monday the 5th" — the date decides (it gave Monday the 15th); "next month" = the 1st of it
    def wd_nth(m: re.Match) -> str:  # the next month where the Nth IS that weekday; else just the next Nth
        wd, dd = _DAYS.index(m.group(1) + "day"), int(m.group(2))
        yy, mm = lt.tm_year, lt.tm_mon
        for _ in range(28):
            if dd <= _mdays(yy, mm) and time.localtime(time.mktime((yy, mm, dd, 12, 0, 0, 0, 0, -1))).tm_wday == wd \
                    and time.mktime((yy, mm, dd, 23, 59, 0, 0, 0, -1)) >= time.mktime(lt):
                return f"on {_MONTH_FULL[mm - 1]} {dd}"
            yy, mm = (yy + 1, 1) if mm == 12 else (yy, mm + 1)
        return f"on the {m.group(2)}{m.group(3)}"
    t = re.sub(r"\b(?:on |this |next |by )?(mon|tues|wednes|thurs|fri|satur|sun)day,? the (\d{1,2})(st|nd|rd|th)\b",
               wd_nth, t)
    if re.search(r"\b(?:the )?end of (?:the )?next month\b", t):
        t = re.sub(r"\b(?:by |at |before )?(?:the )?end of (?:the )?next month\b",
                   f"on {_MONTH_FULL[mon - 1]} {_mdays(y, mon)}", t) + ("" if re.search(r"\d ?(?:am|pm)\b|\bat \d", t) else " at 5pm ")
    t = re.sub(r"\b(?:sometime |early |in |by )?next month\b(?!'s| is)", f"on {_MONTH_FULL[mon - 1]} 1", t)
    if re.search(r"\b(?:by |at |before )?(?:the )?end of (?:the |this )?month\b", t):
        last = _mdays(lt.tm_year, lt.tm_mon)
        t = re.sub(r"\b(?:by |at |before )?(?:the )?end of (?:the |this )?month\b", f"on the {nth(last)}", t)
        if not re.search(r"\d(?::\d\d)? ?(?:am|pm)\b|\bat \d", t):
            t += " at 5pm "  # "end of the month" = the last day, end of the work day
    return t


def _mdays(y: int, mon: int) -> int:
    import calendar
    return calendar.monthrange(y, mon)[1]


def due_from(text: str, now: float | None = None) -> float | None:
    t = " " + (text or "").lower().replace("’", "'") + " "
    now = time.time() if now is None else now
    lt = time.localtime(now)
    t = _days_norm(t, lt)
    hd = HOLIDAY.search(t)
    if hd and not hd.group(1) and (t[:hd.start()].strip() or not (_AT.search(t) or _BARE.search(t) or not t[hd.end():].strip())):
        hd = None  # "buy halloween decorations" / "christmas lights" aren't due ON the day — only "on/by/before/
        # after X", X first with a time ("christmas eve dinner at 6pm"), or the holiday alone (⏰ box, "move X to easter")
    if hd and not _ON_DATE.search(t):
        for y in (lt.tm_year, lt.tm_year + 1):
            mon, dd = holiday_date(hd.group(2), y)
            if hd.group(1) in ("before", "after"):
                step = -86400 if hd.group(1) == "before" else 86400
                prev = time.localtime(time.mktime((y, mon, dd, 12, 0, 0, 0, 0, -1)) + step)
                y_, mon, dd = prev.tm_year, prev.tm_mon, prev.tm_mday
            else:
                y_ = y
            if time.mktime((y_, mon, dd, 23, 59, 0, 0, 0, -1)) >= now:
                break
            if hd.group(1) == "after":  # "after christmas" said on Dec 31 — that's now, not next December
                return due_from(t[:hd.start()] + " " + t[hd.end():], now)
        midnight = time.mktime((y_, mon, dd, 0, 0, 1, 0, 0, -1))
        hm = due_from(t[:hd.start()] + " " + t[hd.end():], midnight)
        h, mi = (time.localtime(hm).tm_hour, time.localtime(hm).tm_min) \
            if hm and time.localtime(hm).tm_mday == dd else (DEFAULT_HOUR, 0)
        return time.mktime((y_, mon, dd, h, mi, 0, 0, 0, -1))
    d = _ON_DATE.search(t)  # build 308: "call the inspector on 12/30", "invoice Rivera by dec 30 at 3"
    if d:
        mon, dd = (int(d.group(2)), int(d.group(3))) if d.group(2) else (_MON3.index(d.group(4)) + 1, int(d.group(5)))
        if 1 <= mon <= 12 and 1 <= dd <= 31:
            y = lt.tm_year + (time.mktime((lt.tm_year, mon, dd, 23, 59, 0, 0, 0, -1)) < now)
            midnight = time.mktime((y, mon, dd, 0, 0, 1, 0, 0, -1))
            hm = due_from(t[:d.start()] + " " + t[d.end():], midnight)
            h, mi = (time.localtime(hm).tm_hour, time.localtime(hm).tm_min) \
                if hm and time.localtime(hm).tm_mday == dd else (DEFAULT_HOUR, 0)
            return time.mktime((y, mon, dd, h, mi, 0, 0, 0, -1))
    d = _NTH.search(t)  # build 411: "pay rent on the 1st", "call the bank on the 15th" had no due date at all
    if d and not re.search(r"\bevery\b|\beach\b", t):
        dd, y, mon = int(d.group(1)), lt.tm_year, lt.tm_mon
        if 1 <= dd <= 31:
            for _ in range(13):  # this month if the day's still ahead, else the next month that has that day
                if dd <= _mdays(y, mon) and time.mktime((y, mon, dd, 23, 59, 0, 0, 0, -1)) >= now:
                    break
                y, mon = (y + 1, 1) if mon == 12 else (y, mon + 1)
            midnight = time.mktime((y, mon, dd, 0, 0, 1, 0, 0, -1))
            hm = due_from(t[:d.start()] + " " + t[d.end():], midnight)
            h, mi = (time.localtime(hm).tm_hour, time.localtime(hm).tm_min) \
                if hm and time.localtime(hm).tm_mday == dd else (DEFAULT_HOUR, 0)
            return time.mktime((y, mon, dd, h, mi, 0, 0, 0, -1))
    m = _IN.search(t)
    if m:
        n = int(m.group(1)) if m.group(1).isdigit() else _WORDNUM[m.group(1)]
        unit = m.group(2)
        secs = 60 if unit.startswith("m") else 3600 if unit.startswith("h") else \
            604800 if unit.startswith("w") else 86400
        return now + n * secs
    if _HALF.search(t):
        return now + 1800
    hour = minute = None
    m = _AT.search(t) or _BARE.search(t)  # "at 3pm", or just "3pm" / "3:30 pm"
    if m and not m.group(3) and not m.group(2):
        nxt = re.match(r"\s*([a-z']+)", t[m.end():])
        if nxt and nxt.group(1) not in _TIME_OK:
            m = None  # "at 2 houses", "around 3 sheets" is a count, not a time
    if m:
        hour, minute, ap = int(m.group(1)), int(m.group(2) or 0), (m.group(3) or "").replace(".", "")
        if hour > 23 or minute > 59 or (ap and not 1 <= hour <= 12):
            return None
        if ap == "pm" and hour < 12:
            hour += 12
        elif ap == "am" and hour == 12:
            hour = 0
        elif not ap and 1 <= hour <= 6:
            hour += 12  # "at 3" on a work list means 3 PM
        elif not ap and hour < 12 and _PM_WORDS.search(t):
            hour += 12  # "tonight at 9" is 9 PM
        elif not ap and 7 <= hour <= 11 and _EVE_WORDS.search(t):
            hour += 12  # build 425: "dinner at 7", "turn off the TV at 10"
    m2 = _NOON.search(t)
    if m2 and hour is None:
        hour, minute = (0, 0) if m2.group(1) == "midnight" else (12, 0)
    eod = re.search(r"\b(?:(?:by )?(?:the )?end of (?:the )?(?:day|work ?day)|eod|by close(?: of business)?|cob)\b", t)
    if eod and hour is None:
        hour, minute = 17, 0  # "end of day" = 5 PM
    day = None
    if re.search(r"\btomorrow\b", t):
        # past midnight, before 4 AM you haven't slept yet: "tomorrow" means the day that's starting
        day = 0 if lt.tm_hour < LATE_NIGHT_END else 1
    elif eod and not re.search(r"\b(?:on|this|next|by) (?:" + "|".join(_DAYS) + r")\b", t):
        day = 0 if _at(lt, 0, hour, minute or 0) > now else 1
    elif re.search(r"\b(?:today|tonight|this (?:morning|afternoon|evening))\b", t):
        day = 0
        if hour is None:
            hour = 20 if "tonight" in t or "evening" in t else 15 if "afternoon" in t else \
                9 if "morning" in t else 17  # plain "today" = by end of the work day
    elif re.search(r"\bnext week\b", t):
        day = (7 - lt.tm_wday) % 7 or 7  # next Monday
    else:
        m3 = (re.search(r"\b(?:on|this|next|by) (" + "|".join(_DAYS) + r")\b", t)
              or re.search(r"\b(" + "|".join(_DAYS) + r") $", t)  # not "the Monday order"
              or re.search(r"\b(" + "|".join(_DAYS) + r") (?:at |by )?\d{1,2}(?::\d\d)? ?(?:am|pm|a\.m\.|p\.m\.)", t))
        if m3:
            day = (_DAYS.index(m3.group(1)) - lt.tm_wday) % 7 or 7
    if day is None and hour is None:
        return None
    if hour is None:
        hour, minute = DEFAULT_HOUR, 0
    if day is None:  # just a time: today if it's still ahead, else tomorrow
        due = _at(lt, 0, hour, minute or 0)
        if due <= now and m and not m.group(3) and 7 <= hour <= 11 and _at(lt, 0, hour + 12, minute or 0) > now:
            return _at(lt, 0, hour + 12, minute or 0)  # "call at 7" said at 10:30 AM means tonight
        return due if due > now else _at(lt, 1, hour, minute or 0)
    due = _at(lt, day, hour, minute or 0)
    if day == 0 and due <= now and re.search(r"\b(?:today|tonight|this (?:morning|afternoon|evening))\b", t):
        # "call Bob tonight" at 11:50 PM, "this morning" at 2 PM: the default hour has passed —
        # due now, not hours ago (it'd be overdue the moment it's added)
        return now + 60
    return due


def say(due: float, now: float | None = None) -> str:
    """'today at 3:00 PM' / 'tomorrow at 9:00 AM' / 'Friday at 9:00 AM' / 'Dec 28 at 9:00 AM'."""
    now = time.time() if now is None else now
    d, n = time.localtime(due), time.localtime(now)
    clock = time.strftime("%I:%M %p", d).lstrip("0")
    days = (time.mktime((d.tm_year, d.tm_mon, d.tm_mday, 0, 0, 0, 0, 0, -1))
            - time.mktime((n.tm_year, n.tm_mon, n.tm_mday, 0, 0, 0, 0, 0, -1))) / 86400
    days = round(days)
    if days == 0:
        return f"today at {clock}"
    if days == 1:
        return f"tomorrow at {clock}"
    if 1 < days < 7:
        return f"{time.strftime('%A', d)} at {clock}"
    # build 346: a date ~a year off says its year — "Jan 3" said on Jan 4 is saved for next year, and must read so
    yr = f", {d.tm_year}" if abs(days) > 300 or (d.tm_year != n.tm_year and abs(days) > 45) else ""
    return f"{time.strftime('%b', d)} {d.tm_mday}{yr} at {clock}"


_STRIP = [
    r"\bin (?:\d{1,3}|an?|one|two|three|four|five|ten|twenty|thirty) ?(?:min|mins|minutes?|hours?|hrs?|days?|weeks?|wks?)\b",
    r"\b(?:at |by )?(?:noon|midday|midnight)\b",
    r"\b(?:in (?:a )?half (?:an )?hour)\b",
    r"\b(?:tomorrow(?: (?:morning|afternoon|evening|night))?|today|tonight|this (?:morning|afternoon|evening)|next week)\b",
    r"\b(?:(?:by )?(?:the )?end of (?:the )?(?:day|work ?day)|eod|by close(?: of business)?|cob)\b",
    # a weekday only when it's clearly WHEN ("on Friday", "this Friday", or the last word) — not "the Monday order"
    r"\b(?:on|this|next|by) (?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b",
    r"\b(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)$",
    r"\b(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)(?= (?:at |by )?\d{1,2}(?::\d\d)? ?(?:am|pm|a\.m\.|p\.m\.))",
    r"\b\d{1,2}(?::\d\d)? ?(?:am|pm|a\.m\.|p\.m\.)$",  # a bare "10am" only as the last word
    r"(?:\b(on|by) |\b)(?:\d{1,2}/\d{1,2}(?(1)|(?=\s*(?:$|at\b|@)))|"
    r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? \d{1,2}(?:st|nd|rd|th)?)(?![\d/])",
]
_AT_STRIP = re.compile(r"\b(?:at|by|around) (\d{1,2})(?::(\d\d))? ?(am|pm|a\.m\.|p\.m\.)?"
                       r"(?: sharp| latest| o'?clock)?(?![\d:])", re.I)


_ORDW = r"(?:\d{1,2}(?:st|nd|rd|th)|first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth|fifteenth|twentieth|thirtieth)"
_NTH_STRIP = [  # build 414: once the date is stored, "Call Ace on Monday the 5th" → "Call Ace" (was "Call Ace the 5th")
    r"\b(?:on |this |next |by )?(?:mon|tues|wednes|thurs|fri|satur|sun)day,? the \d{1,2}(?:st|nd|rd|th)\b",
    rf"\b(?:(?:on|by|before) )?the {_ORDW} of (?:the |this |next )?month\b",
    rf"\b(?:(?:on|by|before) )?the {_ORDW} of (?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b",
    r"\b(?:on |by |before )?(?:the )?(?:first|1st) of (?:the |this |next )?month\b",
    rf"\b(?:on|by|before) the {_ORDW}\b(?! (?:floor|coat|story|storey|row|place|time|round|draft|grade|base|layer|level|step|phase|door|house|lot|unit|stair|shift|try|one|guy|job|day|thing)s?\b)",
    r"\b(?:by |at |before )?(?:the )?end of (?:the |this |next )?month\b",
    r"\b(?:sometime |early |in |by )?next month\b(?!'s| is)",
]


def strip(text: str) -> str:
    """The task without its time words, once the time is stored separately:
    'Call Ace tomorrow at 3pm' → 'Call Ace' (so it never says 'tomorrow' on the day after)."""
    def at(m: re.Match) -> str:
        if not m.group(2) and not m.group(3):
            nxt = re.match(r"\s*([a-z']+)", m.string[m.end():].lower())
            if nxt and nxt.group(1) not in _TIME_OK:
                return m.group(0)  # "at 2 houses" is a count — keep it
        return " "
    out = text
    for pat in _NTH_STRIP:
        out = re.sub(pat, " ", out, flags=re.I)
    for pat in _STRIP[:3]:
        out = re.sub(pat, " ", out, flags=re.I)
    out = _AT_STRIP.sub(at, out)
    for pat in _STRIP[3:]:
        out = re.sub(pat, " ", re.sub(r"\s+", " ", out).strip(), flags=re.I)
    out = re.sub(r"\s+", " ", out).strip(" ,.-–—")
    out = re.sub(r"\s+(?:and|then|,)$", "", out, flags=re.I).strip()
    return out if len(out) >= 2 else text


# --- the ⏰ box on a to-do (build 307) -------------------------------------------------------------------------
# There the WHOLE text is a time, so short forms are safe to read: "tmrw 3pm", "fri 9am", "saturday 8", "12/30",
# "dec 30 at 10", "@7". The chat reader above stays strict ("sat" / "at 2 houses" mean other things in a sentence).
_ABBR = {"tmrw": "tomorrow", "tmr": "tomorrow", "tmw": "tomorrow", "tomorow": "tomorrow", "tommorow": "tomorrow",
         "tommorrow": "tomorrow", "tonite": "tonight", "mon": "monday", "tue": "tuesday", "tues": "tuesday",
         "wed": "wednesday", "weds": "wednesday", "thu": "thursday", "thur": "thursday", "thurs": "thursday",
         "fri": "friday", "sat": "saturday", "sun": "sunday", "hr": "hour", "hrs": "hours"}
_MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
_DATE_MD = re.compile(r"\b(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?\b")
_DATE_NAME = re.compile(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? (\d{1,2})(?:st|nd|rd|th)?\b")
_PART = {"morning": "9am", "afternoon": "3pm", "evening": "8pm", "night": "8pm"}


def early_hour_note(text: str, due: float | None, box: bool = False) -> str:
    """Build 384: a bare time with no am/pm ("at 6:30", "at 5", "pour at 7") that BRAVO read as the evening — say so,
    so a contractor's early start isn't silently set for 6:30 PM. "At 3" (3 PM) and "tonight at 9" need no note."""
    if not due or time.localtime(due).tm_hour < 17:
        return ""
    t = (text or "").lower()
    m = _AT.search(t) or re.search(r"(?<![\d:])(\d{1,2}):(\d\d)(?![\d:])", t)
    if not m or (m.lastindex and m.lastindex >= 3 and m.group(3)) or _PM_WORDS.search(t):
        return ""
    if re.search(r"\b(?:pm|p\.m\.)\b", t) or not 1 <= int(m.group(1)) <= 11:
        return ""
    clock = f"{int(m.group(1))}:{m.group(2) or '00'}"
    if box:  # build 385: typed in the phone's boxes — fix it with the ⏰ button
        return f" (I took {clock} as the evening. Meant the morning? Tap ⏰ and type “{clock}am”.)"
    return (f" (I took {clock} as the evening. Meant the morning? Say “undo” and add it again with “{clock}am”.)")


def due_from_box(words: str, now: float | None = None) -> float | None:
    now = time.time() if now is None else now
    t = " " + (words or "").lower().replace("’", "'").replace("@", " at ").replace(",", " ") + " "
    t = re.sub(r"\b([a-z]+)\b", lambda m: _ABBR.get(m.group(1), m.group(1)), t)
    t = re.sub(r"\b(\d{1,2}(?::\d\d)?) ?([ap])\b", r"\1\2m", t)  # "9a" → "9am"
    t = re.sub(r"\b(?:the )?weekend\b", "saturday", t)
    t = re.sub(r"\bafter lunch\b", "at 1pm", t)
    lt = time.localtime(now)
    t = _days_norm(t, lt)
    # build 413: "on march 1" in the box came out at 5 PM (the leftover "on" read as "today"); the date is enough
    t = re.sub(r"\b(?:on|by) (?=(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? \d)", "", t)
    target = None  # a calendar date: "12/30", "dec 30", "january 2nd"
    m = _DATE_MD.search(t)
    if m and 1 <= int(m.group(1)) <= 12 and 1 <= int(m.group(2)) <= 31:
        mon, dd, yy = int(m.group(1)), int(m.group(2)), m.group(3)
    else:
        m = _DATE_NAME.search(t)
        mon, dd, yy = (_MONTHS.index(m.group(1)) + 1, int(m.group(2)), None) if m else (0, 0, None)
    if m and mon and 1 <= dd <= 31:
        y = (int(yy) + (2000 if len(yy) == 2 else 0)) if yy else lt.tm_year
        target = (y, mon, dd)
        t = t[:m.start()] + " " + t[m.end():]
        if not yy and time.mktime((y, mon, dd, 23, 59, 0, 0, 0, -1)) < now:
            target = (y + 1, mon, dd)  # "1/2" said in December = next January
    nm = None if target else re.search(r"(?:^| )(?:on |by |before )?(?:the )?(\d{1,2})(?:st|nd|rd|th)(?= |$)", t)
    if nm and 1 <= int(nm.group(1)) <= 31:  # build 412: "the 15th at 2pm" in the ⏰ box was today at 2pm
        dd, y, mon = int(nm.group(1)), lt.tm_year, lt.tm_mon
        for _ in range(13):
            if dd <= _mdays(y, mon) and time.mktime((y, mon, dd, 23, 59, 0, 0, 0, -1)) >= now:
                break
            y, mon = (y + 1, 1) if mon == 12 else (y, mon + 1)
        target = (y, mon, dd)
        t = t[:nm.start()] + " " + t[nm.end():]
    # a bare number is the time here: "saturday 8", "tomorrow 7", "next tuesday 2:30"
    t = re.sub(r"(?<!at )(?<!in )(?<!by )\b(\d{1,2}(?::\d\d)?(?: ?(?:am|pm))?)(?= |$)(?! ?(?:min|mins|minutes?|hours?|days?|weeks?))",
               r"at \1", t)
    day_names = "|".join(_DAYS)
    t = re.sub(rf"(?<!on )(?<!this )(?<!next )(?<!by )\b({day_names})\b", r"on \1", t)
    for part, at_ in _PART.items():  # "monday morning" → Monday 9 AM (unless a time was given)
        if not re.search(r"\bat \d", t):
            t = re.sub(rf"\b((?:on|this|next|by) (?:{day_names})) {part}\b", rf"\1 at {at_}", t)
    t = " ".join(t.split())
    if target:
        y, mon, dd = target
        hm = due_from(("today " + t) if t else "", now=time.mktime((y, mon, dd, 0, 0, 1, 0, 0, -1))) if t else None
        h, mi = (time.localtime(hm).tm_hour, time.localtime(hm).tm_min) if hm else (DEFAULT_HOUR, 0)
        return time.mktime((y, mon, dd, h, mi, 0, 0, 0, -1))
    return due_from(t, now) or due_from("at " + t, now)


# --- repeating reminders (build 310) ----------------------------------------------------------------------------
# rule: "daily" | "weekdays" | "weekly:<0-6>" (Monday = 0) | "biweekly:<0-6>" | "monthly:<1-31>" | "yearly:<m>-<d>"
_MONTH_NAMES = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
                "november", "december"]
_MON_RX = r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"


def _mon(name: str) -> int:
    return next(i for i, m in enumerate(_MONTH_NAMES, 1) if m.startswith(name[:3]))


_REPEAT = [
    # build 396: "every other day", "every 2 days", "every 3 days" — before "every day"
    (re.compile(r"\b(?:every|each) (?:other|second) day\b|\b(?:every|each) (2|3|4|5|6|two|three|four|five|six) days\b"),
     lambda m, now: f"days:{dict(two=2, three=3, four=4, five=5, six=6).get(m.group(1), m.group(1)) if m.group(1) else 2}"),
    # build 383: "every other monday", "every 2 weeks", "biweekly" — before plain weekly
    (re.compile(r"\b(?:every|each) (?:other|2nd|second) (monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b|"
                r"\b(?:every|each) (?:2|two) weeks on (monday|tuesday|wednesday|thursday|friday|saturday|sunday)s?\b"),
     lambda m, now: f"biweekly:{_DAYS.index(m.group(1) or m.group(2))}"),
    (re.compile(r"\b(?:every|each) (?:other|2|two|second) weeks?\b|\bbi-?weekly\b|\bfortnightly\b"),
     lambda m, now: f"biweekly:{time.localtime(now).tm_wday}"),
    # build 383: "every year on march 1", "every march 1st", "yearly on 3/1", "every year" (today's date)
    (re.compile(rf"\b(?:every|each) year on {_MON_RX} (\d{{1,2}})(?:st|nd|rd|th)?\b|\b(?:every|each) {_MON_RX} (\d{{1,2}})(?:st|nd|rd|th)?\b|"
                rf"\b(?:yearly|annually) on {_MON_RX} (\d{{1,2}})(?:st|nd|rd|th)?\b"),
     lambda m, now: next(f"yearly:{_mon(m.group(i))}-{int(m.group(i + 1))}" for i in (1, 3, 5) if m.group(i))),
    (re.compile(r"\b(?:every|each) year\b|\byearly\b|\bannually\b"),
     lambda m, now: f"yearly:{time.localtime(now).tm_mon}-{time.localtime(now).tm_mday}"),
    (re.compile(r"\b(?:every|each) ?(?:single )?(?:day|morning|night|evening)\b|\bdaily\b"), lambda m, now: "daily"),
    (re.compile(r"\b(?:every|each) weekday\b|\bon weekdays\b|\bweekdays\b|\b(?:every day )?monday (?:to|through|thru|-) friday\b"),
     lambda m, now: "weekdays"),
    (re.compile(r"\b(?:every|each) (monday|tuesday|wednesday|thursday|friday|saturday|sunday)s?\b|"
                r"\b(?:on )?(monday|tuesday|wednesday|thursday|friday|saturday|sunday)s\b"),
     lambda m, now: f"weekly:{_DAYS.index(m.group(1) or m.group(2))}"),
    (re.compile(r"\b(?:on )?the (\d{1,2})(?:st|nd|rd|th)? (?:of )?(?:every|each) month\b|"
                r"\b(?:every|each) (\d{1,2})(?:st|nd|rd|th)(?: of the month)?\b"),
     lambda m, now: f"monthly:{int(m.group(1) or m.group(2))}"),
    (re.compile(r"\b(?:every|each) month\b|\bmonthly\b"), lambda m, now: f"monthly:{time.localtime(now).tm_mday}"),
    (re.compile(r"\b(?:every|each) week\b|\bweekly\b"), lambda m, now: f"weekly:{time.localtime(now).tm_wday}"),
]


def repeat_from(text: str, now: float | None = None) -> tuple[str, str]:
    """('weekly:0', 'send invoices') from 'send invoices every monday'; ('', text) when it doesn't repeat."""
    now = time.time() if now is None else now
    low = (text or "").lower().replace("’", "'")
    for rx, rule in _REPEAT:
        m = rx.search(low)
        if m:
            r = rule(m, now)
            if r.startswith("monthly:") and not 1 <= int(r.split(":")[1]) <= 31:
                return "", text
            if r.startswith("yearly:") and not 1 <= int(r.split("-")[1]) <= 31:
                return "", text
            part = re.search(r"\b(?:every|each) (morning|night|evening)\b", low)
            rest = (text[:m.start()] + " " + text[m.end():]).strip()
            if part:  # "every morning" → 9 AM unless a time is given
                rest += {"morning": " at 9am", "night": " at 8pm", "evening": " at 8pm"}[part.group(1)]
            return r, re.sub(r"\s+", " ", rest).strip(" ,.-")
    return "", text


def _slot(y: int, mo: int, d: int, h: int, mi: int) -> float:
    import calendar
    while mo > 12:
        y, mo = y + 1, mo - 12
    d = min(d, calendar.monthrange(y, mo)[1])  # "the 31st" in a short month → its last day
    return time.mktime((y, mo, d, h, mi, 0, 0, 0, -1))


def next_due(rule: str, after: float, hour: int = DEFAULT_HOUR, minute: int = 0, first: bool = False) -> float:
    """The first time this rule comes round strictly after `after`. `first`: a brand-new reminder (an every-other-week
    one starts on the coming day, then goes every 14 days)."""
    lt = time.localtime(after)
    if rule.startswith("days:"):
        n = int(rule[5:])
        nxt = next_due("daily", after, hour, minute)
        return nxt if first else next_due("daily", after + (n - 1) * 86400 + 3 * 3600, hour, minute)
    if rule.startswith("yearly:"):
        mo, day = (int(x) for x in rule[7:].split("-"))
        for k in range(0, 3):
            t = _slot(lt.tm_year + k, mo, day, hour, minute)
            if t > after:
                return t
    if rule.startswith("biweekly:"):
        nxt = next_due("weekly:" + rule[9:], after, hour, minute)
        return nxt if first else next_due("weekly:" + rule[9:], after + 7 * 86400 + 3 * 3600, hour, minute)
    if rule.startswith("monthly:"):
        day = int(rule.split(":")[1])
        for k in range(0, 3):
            t = _slot(lt.tm_year, lt.tm_mon + k, day, hour, minute)
            if t > after:
                return t
    for k in range(0, 15):
        t = _at(lt, k, hour, minute)
        wd = time.localtime(t).tm_wday
        if t <= after:
            continue
        if rule == "daily" or (rule == "weekdays" and wd < 5) or (rule.startswith("weekly:") and wd == int(rule[7:])):
            return t
    return after + 86400


def next_after(rule: str, due: float | None, now: float, hour: int, minute: int) -> float:
    """Build 397: the next time a repeating to-do comes round after `now`, stepping from its own due date — so an
    every-other-Monday one keeps its rhythm when ticked or skipped late (from "now" it could land on the off week)."""
    if not due:
        return next_due(rule, now, hour, minute, first=True)
    n = next_due(rule, float(due), hour, minute)
    for _ in range(800):
        if n > now:
            break
        n = next_due(rule, n, hour, minute)
    return n


def repeat_label(rule: str) -> str:
    if rule == "daily":
        return "every day"
    if rule == "weekdays":
        return "every weekday"
    if rule.startswith("weekly:"):
        return "every " + _DAYS[int(rule[7:])].capitalize()
    if rule.startswith("days:"):
        return "every other day" if rule == "days:2" else f"every {rule[5:]} days"
    if rule.startswith("biweekly:"):
        return "every other " + _DAYS[int(rule[9:])].capitalize()
    if rule.startswith("yearly:"):
        mo, day = (int(x) for x in rule[7:].split("-"))
        return f"every year on {_MONTH_NAMES[mo - 1].capitalize()} {day}"
    if rule.startswith("monthly:"):
        n = int(rule[8:])
        return f"on the {n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')} of every month"
    return ""


def rolled(due: float, now: float | None = None) -> bool:
    """True when a date was pushed to next year because this year's one just went by ("jan 3" said on Jan 4)."""
    now = time.time() if now is None else now
    d, n = time.localtime(due), time.localtime(now)
    if d.tm_year != n.tm_year + 1:
        return False
    try:
        this_year = time.mktime((n.tm_year, d.tm_mon, d.tm_mday, d.tm_hour, d.tm_min, 0, 0, 0, -1))
    except (OverflowError, ValueError):
        return False
    return now - 45 * 86400 < this_year < now


def rolled_note(due: float, what: str, now: float | None = None) -> str:
    """' (That date already passed this year…)' when rolled(), else '' (builds 346–347)."""
    if not rolled(due, now) or HOLIDAY.search(" " + (what or "").lower().replace("’", "'") + " "):
        return ""  # "Christmas" said on Dec 31 obviously means next one — no "already passed" note
    return (f" (That date already passed this year, so it's set for next year. Meant soon? Say "
            f"“move {what[:40].lower()} to tomorrow”.)")


# builds 357–358: a time that's already gone — "call bob last friday", "buy drywall yesterday at 3pm"
PAST_WHEN = re.compile(r"(?:^|\s)((?:yesterday|last night|last (?:mon|tues|wednes|thurs|fri|satur|sun)day|"
                       r"(?:\d{1,2}|a|one|two|three) days? ago)(?:\s+(?:morning|afternoon|evening))?)"
                       r"(?:\s+(?:at\s+)?\d{1,2}(?::\d\d)?\s*(?:am|pm|a\.m\.|p\.m\.)?)?$", re.I)


def past_when(text: str, whole: bool = False):  # noqa: ANN201
    """The match when `text` ends in a time that has passed, else None. "ask about last night" / "review yesterday"
    don't count (the time is WHAT, not WHEN). whole=True: the ⏰ box, where the whole text is the time."""
    t = (text or "").strip().rstrip(".!?")
    m = PAST_WHEN.search(t)
    if not m:
        return None
    before = t[:m.start()].strip()
    if whole:
        return m if not before else None
    if len(before) < 2 or re.search(r"\b(?:about|for|from|of|on|since|over|review|recap|re)$", before, re.I):
        return None
    return m
