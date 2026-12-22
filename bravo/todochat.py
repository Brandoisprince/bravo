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
    re.compile(r"^(?:to-?do|todo) ?[:\-–—] ?(.+)$"),      # "todo apps you recommend" is a question
    re.compile(r"^(?:new task|add (?:a )?task)[:,]? (.+)$"),
    re.compile(r"^(?:please )?remind me to (.+)$"),
    re.compile(r"^(?:please )?(?:don'?t let me forget|make sure i) (?:to )?(.+)$"),
]
# "don't forget to include tax" / "remind me of what you said" are for the AI — a to-do only when it names a time
_ADD_TIMED = [
    re.compile(r"^(?:please )?(?:don'?t|do not) forget to (.+)$"),
    re.compile(r"^i (?:need|have|gotta|got|must) (?:to )?remember to (.+)$"),
    re.compile(r"^(?:please )?remind me (?:about|of) (.+)$"),  # "remind me of the price you said" → the AI
    # "follow up with Bob Smith next week" — only with a time; "call Bob" alone is not a to-do
    re.compile(r"^(?:i (?:need|have|gotta|got|should) (?:to )?)?((?:follow up|check in|check back|circle back|"
               r"call back|call|text|email|get back to|go see|meet|stop by) .+)$"),
]
_DUE_SHOW = re.compile(r"^(?:what(?:'?s| is)|anything|is anything|whats) due(?: today| now| soon)?\??$"
                       r"|^what(?:'?s| is) (?:due|coming up) (?:today|on my (?:to-?do|todo|to do)(?: list)?)\??$")
_SHOW = re.compile(rf"^(?:what(?:'?s| is) on |show(?: me)? |read(?: me)? |check )(?:my|the) (?:{_LIST})"
                   r"(?: for today| today)?\??$|^what do i (?:have|need) to do(?: today)?\??$|^my (?:to-?dos?|todo list)\??$"
                   rf"|^what(?:'?s| is| are) (?:my (?:{_LIST})|the (?:to-?do|todo|to do)(?: list)?s?)(?: for today| today)?\??$"
                   r"|^(?:my |the )?(?:to-?do|todo|to do)(?: list)?s?\??$")
_WHEN = re.compile(r"\b(?:tomorrow|tonight|today|later|at \d{1,2}(?::\d\d)?(?: ?[ap]m)?|in \d+ "
                   r"(?:min|minutes|hours?|days?)|on (?:mon|tues|wednes|thurs|fri|satur|sun)day|next week)\b")


def _clean(text: str) -> str:
    t = (text or "").strip().replace("’", "'")
    t = re.sub(r"^(?:hey |ok |okay )?bravo[,:]?\s*", "", t, flags=re.I)
    return re.sub(r"\s+", " ", t).rstrip(" .!")


_DONE = [
    re.compile(r"^(?:done|finished|completed)[:,] (.+)$"),
    re.compile(r"^(?:mark|tick|check off|cross off) (.+?)(?: as)? (?:done|complete|completed|finished|off)$"),
    re.compile(rf"^(?:tick|check|cross) off (.+?)(?: (?:on|from) (?:my|the) (?:{_LIST}))?$"),
    re.compile(rf"^(?:remove|take|delete|erase|scratch) (.+?) (?:from|off) (?:my|the) (?:{_LIST})$"),
]


def _words(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9']+", s.lower()) if w not in ("the", "a", "an", "to", "my")}


def find(store: Any, query: str) -> list[dict]:
    """Open to-dos matching what the owner typed: exact, then contains, then all its words."""
    todos, q = store.todos(), query.strip().lower()
    for test in (lambda t: t == q, lambda t: q in t, lambda t: _words(q) <= _words(t)):
        hits = [x for x in todos if test(x["text"].strip().lower())]
        if hits:
            return hits
    return []


def parse(text: str) -> dict | None:
    """{'add': text} / {'show': True} / {'done': text} / None (not a to-do message → the AI)."""
    t = _clean(text)
    low = t.lower()
    if not t or len(t.split()) > MAX_WORDS:
        return None
    if _SHOW.match(low):
        return {"show": True}
    if _DUE_SHOW.match(low):
        return {"show": True, "due": True}
    for i, rx in enumerate(_DONE):
        m = rx.match(low)
        if m and 2 <= len(m.group(1).strip()) <= 300:
            # "done: X" is clearly about the list; "tick off the boxes in this checklist" may not be —
            # if nothing on the list matches, the loose forms go to the AI instead of "couldn't find"
            loose = i in (1, 2) and not re.search(rf"\b(?:my|the) (?:{_LIST})\b", low)
            return {"done": m.group(1).strip(" :,-\"'"), "loose": loose}
    for rx in _ADD:
        m = rx.match(low)
        if m:
            start = m.start(1)
            item = t[start:start + len(m.group(1))].strip(" :,-\"'")   # keep the owner's own capitals
            if 2 <= len(item) <= 300 and not re.match(r"remind you\b", item.lower()):
                return {"add": item[0].upper() + item[1:]}
    for rx in _ADD_TIMED:
        m = rx.match(low)
        if m:
            from . import when
            start = m.start(1)
            item = t[start:start + len(m.group(1))].strip(" :,-\"'")
            if 2 <= len(item) <= 300 and when.due_from(item):
                return {"add": item[0].upper() + item[1:]}
    return None


def run(cmd: dict, store: Any) -> str:
    if cmd.get("done"):
        hits = find(store, cmd["done"])
        if not hits and cmd.get("loose"):
            return ""  # not about the to-do list after all → the AI answers
        if not hits:
            return f"✅ I couldn't find “{cmd['done']}” on your list. Say “what's on my to-do list?” to see it."
        if len(hits) > 1:
            opts = "; ".join(f"“{h['text']}”" for h in hits[:4])
            return f"✅ Which one? {opts}. Say it a bit more exactly."
        store.complete_todo(int(hits[0]["id"]))
        return f"✅ Ticked off: “{hits[0]['text']}”. (Mis-tap? Untick it in the ✅ To-do tab today.)"
    if cmd.get("due"):
        import time as _t
        from . import when
        now = _t.time()
        lt = _t.localtime(now)
        end = _t.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 23, 59, 59, 0, 0, -1))
        due = store.due_todos(now=now, within=end - now)
        if not due:
            n = len(store.todos())
            return "⏰ Nothing due today." + (f" {n} open on your list — say “what's on my to-do list?”." if n else "")
        lines = [f"• {d['text']} — {'overdue' if d['due'] < now - 3600 else when.say(d['due'], now)}" for d in due[:15]]
        return f"⏰ {len(due)} due today:\n" + "\n".join(lines)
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
    from . import when
    due = when.due_from(item)
    if due:
        item = when.strip(item)
        item = item[:1].upper() + item[1:]
        same = next((t for t in store.todos() if t["text"].strip().lower() == item.lower()), None)
        if same:
            return f"✅ “{item}” is already on your to-do list."
    store.add_todo(item, due)
    if due:
        note = (f" ⏰ Due {when.say(due)} — when it's due it shows at the top of BRAVO on your phone "
                f"and in the morning brief. (Your phone won't buzz if BRAVO isn't open.)")
    elif _WHEN.search(item.lower()):
        note = " I couldn't tell the exact time, so it has no due time — it's on your list in the ✅ To-do tab."
    else:
        note = ""
    return f"✅ Added to your to-do list: “{item}”.{note}"
