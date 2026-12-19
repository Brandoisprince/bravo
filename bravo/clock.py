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


def answer(text: str, now: float | None = None) -> str:
    """'' unless the WHOLE message just asks the time or date — then the PC clock answers it."""
    from .morning import spoken_date
    t = _re.sub(r"\s+", " ", (text or "").lower().replace("’", "'").strip()).rstrip(".!")
    lt = time.localtime(now if now is not None else time.time())
    hour = lt.tm_hour % 12 or 12
    clock_s = f"{hour}:{lt.tm_min:02d} {'AM' if lt.tm_hour < 12 else 'PM'}"
    if _TIME_Q.match(t):
        return f"🕒 It's {clock_s} — {spoken_date(lt)}."
    if _DATE_Q.match(t):
        return f"📅 Today is {spoken_date(lt)}, {lt.tm_year}. (It's {clock_s}.)"
    return ""


_HELP = _re.compile(r"^(?:help|commands|what can i say(?: without a brain)?|what works without (?:a |the )?brain)\??$")

HELP_TEXT = (
    "Things you can type that work right away — no AI needed:\n"
    "• “what time is it?” / “what's the date?”\n"
    "• “remind me to call the supplier” · “what's on my to-do list?” · “done: call the supplier”\n"
    "• “new lead: Ace Plumbing — no website” · “who do I need to follow up with?” · “Ace Plumbing replied”\n"
    "• “turn off the TV” · “TV volume up 3” · “open YouTube on the TV” · “is the TV on?”\n"
    "• “is my truck locked?” · “where did I park my truck?” (once your car is added)\n"
    "Anything else goes to BRAVO's brain — set one up in the orange bar if you haven't.")


def help_answer(text: str) -> str:
    t = _re.sub(r"\s+", " ", (text or "").lower().replace("’", "'").strip()).rstrip(".!")
    return HELP_TEXT if _HELP.match(t) else ""
