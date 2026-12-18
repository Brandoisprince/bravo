"""The real date and time for the AI — a model can't know it on its own."""
from __future__ import annotations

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
