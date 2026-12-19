"""To-dos by chat — "add call the supplier to my to-do list", "remind me to order drywall",
"what's on my to-do list?". A fixed parser (no AI): works with no brain set up, and only ever adds
to or reads the owner's own list (nothing is sent anywhere, nothing is deleted)."""
from __future__ import annotations

import re
from typing import Any

MAX_WORDS = 40
_LIST = r"(?:to-?do|todo|to do)(?: list)?s?|list|tasks?"
_ADD = [
    re.compile(rf"^(?:please )?(?:add|put|stick|write down) (.+?) (?:to|on|onto|in) (?:my|the) (?:{_LIST})$"),
    re.compile(rf"^(?:please )?(?:add|put) (?:to|on) (?:my|the) (?:{_LIST})[:,]? (.+)$"),
    re.compile(r"^(?:to-?do|todo|new task|add (?:a )?task)[:,]? (.+)$"),
    re.compile(r"^(?:please )?remind me to (.+)$"),
    re.compile(r"^(?:please )?(?:don'?t let me forget|make sure i) (?:to )?(.+)$"),
]
_SHOW = re.compile(rf"^(?:what(?:'?s| is) on |show(?: me)? |read(?: me)? |check )(?:my|the) (?:{_LIST})"
                   r"(?: for today| today)?\??$|^what do i (?:have|need) to do(?: today)?\??$|^my (?:to-?dos?|todo list)\??$")
_WHEN = re.compile(r"\b(?:tomorrow|tonight|today|later|at \d{1,2}(?::\d\d)?(?: ?[ap]m)?|in \d+ "
                   r"(?:min|minutes|hours?|days?)|on (?:mon|tues|wednes|thurs|fri|satur|sun)day|next week)\b")


def _clean(text: str) -> str:
    t = (text or "").strip().replace("’", "'")
    t = re.sub(r"^(?:hey |ok |okay )?bravo[,:]?\s*", "", t, flags=re.I)
    return re.sub(r"\s+", " ", t).rstrip(" .!")


def parse(text: str) -> dict | None:
    """{'add': text} / {'show': True} / None (not a to-do message → the AI)."""
    t = _clean(text)
    low = t.lower()
    if not t or len(t.split()) > MAX_WORDS:
        return None
    if _SHOW.match(low):
        return {"show": True}
    for rx in _ADD:
        m = rx.match(low)
        if m:
            start = m.start(1)
            item = t[start:start + len(m.group(1))].strip(" :,-\"'")   # keep the owner's own capitals
            if 2 <= len(item) <= 300:
                return {"add": item[0].upper() + item[1:]}
    return None


def run(cmd: dict, store: Any) -> str:
    if cmd.get("show"):
        todos = store.todos()
        if not todos:
            return "✅ Your to-do list is empty."
        lines = [f"• {t['text']}" for t in todos[:15]]
        more = f"\n…and {len(todos) - 15} more in the ✅ To-do tab." if len(todos) > 15 else ""
        return f"✅ {len(todos)} on your list:\n" + "\n".join(lines) + more
    item = cmd["add"]
    same = next((t for t in store.todos() if t["text"].strip().lower() == item.lower()), None)
    if same:
        return f"✅ “{item}” is already on your to-do list."
    store.add_todo(item)
    note = (" I can't remind you at a set time yet — it's on your list in the ✅ To-do tab."
            if _WHEN.search(item.lower()) else "")
    return f"✅ Added to your to-do list: “{item}”.{note}"
