"""The real date and time for the AI — a model can't know it on its own."""
from __future__ import annotations

import re as _re
import time

MARK = "Right now it is"


def now_line(now: float | None = None) -> str:
    """'Right now it is Friday, December 18th, 2026, 3:05 PM (the owner's local time)…'"""
    from .morning import spoken_date
    lt = time.localtime(now if now is not None else time.time())
    hour = lt.tm_hour % 12 or 12
    return (f"{MARK} {spoken_date(lt)}, {lt.tm_year}, {hour}:{lt.tm_min:02d} "
            f"{'AM' if lt.tm_hour < 12 else 'PM'} (the owner's local time). Use this for any date, "
            "deadline or 'today/tomorrow' — never guess the date.")


_TIME_Q = _re.compile(r"^(?:hey |ok |okay )?(?:bravo[, ]+)?(?:what(?:'?s| is) the time|what time is it|"
                      r"what(?:'?s| is) the time (?:right )?now|time (?:check|please))(?: (?:right )?now)?\??$")
_DATE_Q = _re.compile(r"^(?:hey |ok |okay )?(?:bravo[, ]+)?(?:what(?:'?s| is) (?:the |today'?s )?date"
                      r"(?: today)?|what day is (?:it|today)|what(?:'?s| is) today|what(?:'?s| is) the day"
                      r"(?: today)?|what(?:'?s| is) today'?s date)\??$")


_MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
           "november", "december"]
_HOLIDAYS = {"christmas": (12, 25), "xmas": (12, 25), "christmas eve": (12, 24), "new year": (1, 1),
             "new years": (1, 1), "new year's": (1, 1), "new year's day": (1, 1), "new years day": (1, 1),
             "new year's eve": (12, 31), "new years eve": (12, 31), "halloween": (10, 31),
             "valentine's day": (2, 14), "valentines day": (2, 14), "valentine's": (2, 14),
             "the fourth of july": (7, 4), "fourth of july": (7, 4), "july 4th": (7, 4), "independence day": (7, 4)}
_PRE = r"^(?:hey |ok |okay )?(?:bravo[, ]+)?"
_UNTIL = _re.compile(_PRE + r"(?:how many days (?:until|till|til|to|left until|left till|left before|before)|"
                     r"how long (?:until|till|til|before)|days (?:until|till|to)) (.+?)\??$")
_YEAR_Q = _re.compile(_PRE + r"what(?:'?s| is) (?:the )?(year|month)(?: is it)?(?: now)?\??$|" + _PRE +
                      r"what (year|month) is it\??$")
_TOMORROW_Q = _re.compile(_PRE + r"(?:what(?:'?s| is) (?:the date tomorrow|tomorrow'?s date|tomorrow)|"
                          r"what day is tomorrow|what(?:'?s| is) the date for tomorrow)\??$")
_BARE = _re.compile(r"^(time|date|the time|the date|today)\??$")


_WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
_MOVING = {"memorial day": (5, 0, -1), "labor day": (9, 0, 1), "thanksgiving": (11, 3, 4),
           "thanksgiving day": (11, 3, 4), "mlk day": (1, 0, 3), "martin luther king day": (1, 0, 3),
           "presidents day": (2, 0, 3), "presidents' day": (2, 0, 3), "mother's day": (5, 6, 2), "mothers day": (5, 6, 2),
           "father's day": (6, 6, 3), "fathers day": (6, 6, 3), "columbus day": (10, 0, 2)}
# build 447: "what date is next friday", "when is memorial day", "what day is the 15th", "weeks until march 1"
_WHEN_Q = _re.compile(_PRE + r"(?:what(?:'?s| is) the date (?:of|on|for)|what date is|what day is|when(?:'?s| is)) (.+?)"
                      r"(?: this year)?\??$")
_HOLI_Q = _re.compile(_PRE + r"is (.+?) a (?:holiday|day off|bank holiday|federal holiday)\??$")  # build 448
_WEEKNO = _re.compile(_PRE + r"what(?:'?s| is) (?:the )?week (?:number|of the year)(?: is it)?(?: now| today)?\??$|" + _PRE +
                      r"what week (?:number )?(?:of the year )?is (?:it|this)\??$")
_WEEKS = _re.compile(_PRE + r"how many weeks (?:until|till|til|to|left until|before) (.+?)\??$")


def _target_day(name: str, lt: time.struct_time) -> tuple[str, float] | None:
    """('Christmas', midnight that day) for the next occurrence of a holiday or 'March 15th'."""
    n = name.strip().lower().replace("’", "'")
    n = _re.sub(r"^(?:the )?(?:next )?", "", n)
    md = _HOLIDAYS.get(n)
    label = " ".join(w[:1].upper() + w[1:] for w in n.split()) if md else ""  # "New Year's", not "New Year'S"
    today0 = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))
    # build 447: weekdays, "the 15th", and the holidays that move (Memorial Day …)
    wd = _re.fullmatch(r"(?:this )?(monday|tuesday|wednesday|thursday|friday|saturday|sunday)", n)
    if wd:
        k = (_WEEKDAYS.index(wd.group(1)) - lt.tm_wday) % 7 or (7 if name.strip().lower().startswith("next") else 0)
        return wd.group(1).title(), time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday + k, 0, 0, 0, 0, 0, -1))
    nth = _re.fullmatch(r"(\d{1,2})(?:st|nd|rd|th)", n)
    if nth and 1 <= int(nth.group(1)) <= 31:
        d = int(nth.group(1))
        for k in range(0, 14):  # this month or the next one that has that day
            y, mo = lt.tm_year + (lt.tm_mon - 1 + k) // 12, (lt.tm_mon - 1 + k) % 12 + 1
            t = time.mktime((y, mo, d, 0, 0, 0, 0, 0, -1))
            if time.localtime(t).tm_mday == d and t >= today0:
                return f"the {n}", t
        return None
    if n in _MOVING:
        for y in (lt.tm_year, lt.tm_year + 1):
            mon, wk, k = _MOVING[n]
            t = time.mktime((y, mon, _nth_weekday(y, mon, wk, k), 0, 0, 0, 0, 0, -1))
            if t >= today0:
                return " ".join(w[:1].upper() + w[1:] for w in n.split()), t
        return None
    if not md:
        m = _re.fullmatch(r"(" + "|".join(_MONTHS) + r") (\d{1,2})(?:st|nd|rd|th)?", n) or \
            _re.fullmatch(r"(\d{1,2})(?:st|nd|rd|th)? of (" + "|".join(_MONTHS) + r")", n)
        if not m:
            return None
        mon, day = (m.group(1), m.group(2)) if not m.group(1).isdigit() else (m.group(2), m.group(1))
        md = (_MONTHS.index(mon) + 1, int(day))
        label = f"{mon.title()} {int(day)}"
    today = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))
    for year in (lt.tm_year, lt.tm_year + 1):
        try:
            t = time.mktime((year, md[0], md[1], 0, 0, 0, 0, 0, -1))
        except (OverflowError, ValueError):
            return None
        if time.localtime(t).tm_mon != md[0]:
            return None  # "February 30"
        if t >= today:
            return label, t
    return None


def lt_date(lt: time.struct_time):
    import datetime
    return datetime.date(lt.tm_year, lt.tm_mon, lt.tm_mday)


def _week1_start(year: int) -> str:
    import datetime
    d = datetime.date.fromisocalendar(year, 1, 1)
    return f"{d.strftime('%B')} {d.day}"


_NAMED = [("New Year's Day", 1, 1, None), ("MLK Day", 1, 0, 3), ("Presidents' Day", 2, 0, 3),
          ("Valentine's Day", 2, 14, None), ("Mother's Day", 5, 6, 2), ("Memorial Day", 5, 0, -1),
          ("Father's Day", 6, 6, 3), ("Juneteenth", 6, 19, None), ("the Fourth of July", 7, 4, None),
          ("Labor Day", 9, 0, 1), ("Columbus Day", 10, 0, 2), ("Halloween", 10, 31, None),
          ("Veterans Day", 11, 11, None), ("Thanksgiving", 11, 3, 4), ("Christmas Eve", 12, 24, None),
          ("Christmas", 12, 25, None), ("New Year's Eve", 12, 31, None)]


def holiday_name(dl: time.struct_time) -> str | None:
    """'Memorial Day' when that date is one of the holidays in _NAMED (build 448)."""
    for name, mon, a, k in _NAMED:
        if dl.tm_mon != mon:
            continue
        day = a if k is None else _nth_weekday(dl.tm_year, mon, a, k)
        if dl.tm_mday == day:
            return name
    return None


def _next_named(after: float) -> tuple[str, float] | None:
    for k in range(1, 367):
        t = time.localtime(after + 12 * 3600 + k * 86400)
        n = holiday_name(t)
        if n:
            return n, time.mktime((t.tm_year, t.tm_mon, t.tm_mday, 0, 0, 0, 0, 0, -1))
    return None


def _nth_weekday(year: int, month: int, weekday: int, n: int) -> int:
    """Day of month of the nth weekday (Mon=0); n=-1 = the last one."""
    import calendar
    days = [d for d in range(1, calendar.monthrange(year, month)[1] + 1)
            if calendar.weekday(year, month, d) == weekday]
    return days[n if n < 0 else n - 1]


def next_holiday(now: float | None = None, within: int = 7) -> tuple[str, int] | None:
    """('Christmas', 3) when a big US holiday — the days job sites and customers go quiet — is 0..within days off."""
    lt = time.localtime(now if now is not None else time.time())
    today = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))
    best = None
    for y in (lt.tm_year, lt.tm_year + 1):
        days = [("New Year's Day", 1, 1), ("Memorial Day", 5, _nth_weekday(y, 5, 0, -1)),
                ("the Fourth of July", 7, 4), ("Labor Day", 9, _nth_weekday(y, 9, 0, 1)),
                ("Thanksgiving", 11, _nth_weekday(y, 11, 3, 4)), ("Christmas", 12, 25)]
        for name, mon, day in days:
            n = round((time.mktime((y, mon, day, 0, 0, 0, 0, 0, -1)) - today) / 86400)
            if 0 <= n <= within and (best is None or n < best[1]):
                best = (name, n)
    return best


def answer(text: str, now: float | None = None) -> str:
    """'' unless the WHOLE message just asks the time or date — then the PC clock answers it."""
    from .morning import spoken_date
    t = _re.sub(r"\s+", " ", (text or "").lower().replace("’", "'").strip()).rstrip(".!")
    lt = time.localtime(now if now is not None else time.time())
    hour = lt.tm_hour % 12 or 12
    clock_s = f"{hour}:{lt.tm_min:02d} {'AM' if lt.tm_hour < 12 else 'PM'}"
    if _TIME_Q.match(t):
        return f"🕒 It's {clock_s} — {spoken_date(lt)}."
    if _DATE_Q.match(t) or (_BARE.match(t) and "time" not in t):
        return f"📅 Today is {spoken_date(lt)}, {lt.tm_year}. (It's {clock_s}.)"
    if _BARE.match(t):
        return f"🕒 It's {clock_s} — {spoken_date(lt)}."
    m = _YEAR_Q.match(t)
    if m:
        what = m.group(1) or m.group(2)
        return f"📅 It's {time.strftime('%B', lt)} {lt.tm_year}." if what == "month" else f"📅 It's {lt.tm_year}."
    if _TOMORROW_Q.match(t):
        tm = time.localtime(time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday + 1, 12, 0, 0, 0, 0, -1)))
        return f"📅 Tomorrow is {spoken_date(tm)}, {tm.tm_year}."
    if _WEEKNO.match(t):  # build 448: the standard (ISO, Monday-start) week count
        iso = lt_date(lt).isocalendar()
        if iso[0] != lt.tm_year:  # Jan 1–3 can still be the old year's last week
            return (f"📅 It's still week {iso[1]} of {iso[0]} by the standard count — week 1 of {lt.tm_year} "
                    f"starts Monday, {_week1_start(lt.tm_year)}.")
        return f"📅 It's week {iso[1]} of {lt.tm_year} (weeks run Monday–Sunday)."
    m = _HOLI_Q.match(t)
    if m:  # build 448: "is Monday a holiday?" — US federal holidays + the big family ones, said plainly
        q = m.group(1).strip()
        hit = ("today", time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))) \
            if q in ("it", "today") else _target_day(q, lt)
        if hit:
            dl = time.localtime(hit[1] + 12 * 3600)
            name = holiday_name(dl)
            when = spoken_date(dl)
            if name:
                return (f"📅 Yes — {name} is {when}." if name.lower().lstrip("the ") in hit[0].lower()
                        else f"📅 Yes — {when} is {name}.")
            nxt = _next_named(hit[1])
            return (f"📅 No — {when} isn't a holiday." +
                    (f" The next one is {nxt[0]} ({spoken_date(time.localtime(nxt[1] + 12 * 3600))})." if nxt else ""))
    m = _WEEKS.match(t)
    if m:
        hit = _target_day(m.group(1), lt)
        if hit:
            today = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))
            n = round((hit[1] - today) / 86400)
            w, d = divmod(n, 7)
            span = f"{w} week{'s' if w != 1 else ''}" + (f" and {d} day{'s' if d != 1 else ''}" if d else "")
            return f"📅 {span} until {hit[0]} ({spoken_date(time.localtime(hit[1] + 12 * 3600))})." if n else \
                f"📅 {hit[0]} is today!"
    m = _WHEN_Q.match(t)
    if m and m.group(1) not in ("it", "today", "tomorrow"):
        hit = _target_day(m.group(1), lt)
        if hit:
            today = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))
            n = round((hit[1] - today) / 86400)
            when = spoken_date(time.localtime(hit[1] + 12 * 3600))
            lab = hit[0][:1].upper() + hit[0][1:]
            return f"📅 {lab} is " + ("today" if n == 0 else "tomorrow" if n == 1 else f"in {n} days") + f" — {when}."
    m = _UNTIL.match(t)
    if m:
        hit = _target_day(m.group(1), lt)
        if hit:
            label, day = hit
            today = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))
            n = round((day - today) / 86400)
            when = spoken_date(time.localtime(day + 12 * 3600))
            if n == 0:
                return f"📅 {label} is today — {when}!"
            if n == 1:
                return f"📅 {label} is tomorrow ({when})."
            return f"📅 {n} days until {label} ({when})."
    return ""


_HELP = _re.compile(r"^(?:hey |ok |okay )?(?:bravo[, ]+)?(?:help(?: me)?|commands|what can i say(?: without a brain)?|"
                    r"what works without (?:a |the )?brain|what can you do(?: without a brain)?|what do you do|"
                    r"how do i use (?:you|this|bravo)|what (?:can i|should i) (?:ask|type|say)(?: you)?|"
                    r"what are (?:the|your) commands)\??$")

HELP_TEXT = (
    "Things you can type that work right away — no AI needed:\n"
    "• “what time is it?” · “what's the date?” · “how many days until Christmas?”\n"
    "• “what's the weather?” · “will it rain tomorrow?” (tell me your town once: “my weather city is Austin, TX”)\n"
    "• “remind me to call the supplier tomorrow at 3” · “what's left?” · “what's next?” · “what's due today?” · “what do I have tomorrow?” · "
    "“push the supplier call to Friday” · “done with the supplier call”\n"
    "• “billed Ace Plumbing 4500” · “Ace Plumbing paid 2000” · “Ace Plumbing paid” · “who owes me money?”\n"
    "• “did Ace Plumbing pay?” · “how am I doing this month?”\n"
    "• “new lead: Ace Plumbing — no website” · “who do I need to follow up with?” · “Ace Plumbing replied”\n"
    "• “spent 300 on lumber for the Ace Plumbing job” · “how much did I spend this month?” · “delete the last expense”\n"
    "• “drove 45 miles to the Smith job” · “how many business miles this year?” · “show my trips”\n"
    "• “changed the oil today at 45,000 miles” · “when did I last change the oil?” · “show my service log”\n"
    "• “find roofers in Mississauga” (Google Maps — link it in 💰 Money → 🔎 Find) · then “add 1” to save one as a lead\n"
    "• “I quoted Ace Plumbing 4500” · “Ace Plumbing signed the contract” · “what's my pipeline worth?” · "
    "“how much did I make this year?” · “how much did I make in December?”\n"
    "• “how much does Ace Plumbing owe me?” · “what did I quote Ace Plumbing?” · “undo”\n"
    "• “Ace Plumbing won't pay” (your options) · “write off Ace Plumbing” · “what was my biggest expense?” · “which leads are hot?”\n"
    "• “turn off the TV” · “pause” · “volume up 3” · “open YouTube on the TV” · “rewind the TV” · “switch the TV to HDMI 2” · “is the TV on?” · “press down 2 times” · “go back 10 seconds” · “turn the TV on and open YouTube”\n"
    "• “is my truck locked?” · “is the truck running hot?” · “how are the tires?” · “any codes on the truck?” (once your car is added)\n"
    "• “good morning” / “brief me” — today's brief: what's due, who owes you, the truck\n"
    "• “remind me to send invoices every Monday” — repeats (also every other Friday, every 3 days, every year on March 1); “what repeats” / “change the invoices reminder to Thursdays” / “stop the invoices reminder”\n"
    "• “remind me to call Mom on New Year's Day” — holidays are dates\n"
    "• “what's new?” — the latest BRAVO improvements\n"
    "Anything else goes to BRAVO's brain — set one up in the orange bar if you haven't.")


def help_answer(text: str) -> str:
    t = _re.sub(r"\s+", " ", (text or "").lower().replace("’", "'").strip()).rstrip(".!")
    return HELP_TEXT if _HELP.match(t) else ""


# build 302: "thanks" waited on the AI (seconds, and costs a call) just to hear "you're welcome". Only thanks —
# never "ok"/"yes"/"sure": those are often the answer to a question the AI just asked ("Want me to draft it?")
_THANKS = _re.compile(r"^(?:(?:ok(?:ay)?|cool|great|perfect|awesome|nice|got it|sweet)[, ]+)?(?:thanks|thank you|thank u|thx|"
                      r"ty|tysm|cheers|appreciate it|much appreciated|thanks a lot|thanks so much|thank you so much|"
                      r"thanks a bunch|many thanks)(?: (?:bravo|buddy|man|bud|again|a lot|so much))?(?: 🙏| 👍)?[.! ]*$")


_NIGHT = _re.compile(r"^(?:(?:ok(?:ay)?|alright|thanks|thank you)[, ]+)?(?:good ?night|goodnight|nite|night|gn|"
                     r"night night|nighty night|g'?night)(?:[, ]+(?:bravo|buddy|man|bud|all))?(?: 🌙| 😴)?[.! ]*$")


def thanks_answer(text: str) -> str:
    t = " ".join((text or "").lower().replace("’", "'").split())
    if _NIGHT.match(t):  # build 318: "good night" went to the AI
        return "🌙 Good night. Your morning brief will be ready when you're up — just say “good morning”."
    return "👍 Anytime." if _THANKS.match(t) else ""
