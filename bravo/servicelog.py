"""Build 450: the truck's maintenance log, by chat — "changed the oil today at 45,000 miles", "got the tires rotated
yesterday for 40" → "when did I last change the oil?". Only what the owner types; never a command to the car."""
from __future__ import annotations

import re
import time
from typing import Any

# what → (emoji, how it's said back, the words that name it)
KINDS = {
    "oil change": ("🛢️", "oil change", r"(?:changed|change) the oil|oil (?:change|changed)|did the oil"),
    "tire rotation": ("🛞", "tire rotation", r"(?:rotated|rotate) the tires|tires? rotat\w*|tire rotation"),
    "new tires": ("🛞", "new tires", r"new tires|(?:replaced|put on) the tires"),
    "brakes": ("🛑", "brake job", r"(?:did|done|replaced|changed) the brakes|brakes? (?:done|job|pads?)|new brakes"),
    "air filter": ("🌬️", "air filter", r"(?:changed|replaced) the air filter|new air filter|air filter"),
    "inspection": ("📋", "inspection", r"(?:got (?:it|the truck|the van|the car) )?inspected|passed (?:the )?inspection|inspection done"),
}
_VEH = r"(?: (?:on|in|for) (?:the|my) (?:truck|van|car|rig))?"
_MILES = r"(?: at ([\d,]{3,7}|\d{1,3}(?:\.\d)?k) ?(?:mi|miles)?)?"
_AMT = r"(?: for \$?([\d,]+(?:\.\d\d)?))?"


def _kind_re(words: str) -> str:
    return rf"(?:i |we )?(?:just )?(?:got |had |did )?(?:an? |the |my )?(?:{words})"


def _num(s: str | None) -> float | None:
    if not s:
        return None
    s = s.replace(",", "")
    return float(s[:-1]) * 1000 if s.endswith("k") else float(s)


_HISTORY = re.compile(r"(?:show(?: me)? |list |what'?s (?:in )?|read me )?(?:my |the )?(?:(?:truck|van|car)(?:'?s)? )?"
                      r"(?:service|maintenance) (?:log|history|records?)(?: (?:for|on) (?:the|my) (?:truck|van|car))?|"
                      r"what (?:work|maintenance|service) (?:has been|have i|did i) (?:done|do|had done)?(?: on| to) (?:the|my) "
                      r"(?:truck|van|car)(?: lately| so far)?")


def parse(text: str) -> dict | None:
    t = re.sub(r"\s+", " ", (text or "").lower().replace("’", "'").strip()).rstrip(" .!?")
    if not t or len(t) > 160:
        return None
    if _HISTORY.fullmatch(t):  # build 451: the whole log
        return {"history": True}
    t = re.sub(r"^((?:an? |the )?(?:oil change|tire rotation|brake job|inspection)) done\b", r"did \1", t)  # 451
    for what, (_e, _say, words) in KINDS.items():
        # "when did I last change the oil?", "when was my last oil change", "last oil change"
        if re.fullmatch(rf"(?:when (?:did i|did we|was (?:my|the|our)) (?:last )?|(?:my )?last )(?:{words}){_VEH}(?: last)?", t) \
                or re.fullmatch(rf"when (?:did i|did we) (?:last )?(?:get|have|do) (?:an? |the |my )?(?:{words}){_VEH}(?: last| done)?", t):
            return {"last": what}
    # a log needs a DONE word — "change the oil" is a to-do, "oil change?" a question
    if not re.search(r"\b(?:changed|rotated|replaced|did|done|got|had|passed|inspected|put on)\b", t):
        return None
    from .expenses import _PAST
    past = None
    dm = re.search(r"\s+(today|yesterday)\b", t)  # "changed the oil today at 45,000 miles"
    if dm:
        past, t = dm.group(1), (t[:dm.start()] + t[dm.end():]).strip()
    else:
        pm = _PAST.search(t)
        if pm:
            past, t = pm.group("d"), t[:pm.start()]
    for what, (_e, _say, words) in KINDS.items():
        words = words.replace("(?:changed|change)", "changed").replace("(?:rotated|rotate)", "rotated")
        m = re.fullmatch(_kind_re(words) + _VEH + _MILES + _AMT + _VEH, t)
        if m:
            miles, amt = _num(m.group(1)), _num(m.group(2))
            if miles is not None and not 100 <= miles < 2_000_000:
                return None
            return {"log": what, "miles": miles, "amt": amt, "past": past}
    return None


def _ago(at: float, now: float) -> str:
    d = int((time.mktime(time.localtime(now)[:3] + (0, 0, 0, 0, 0, -1)) -
             time.mktime(time.localtime(at)[:3] + (0, 0, 0, 0, 0, -1))) // 86400)
    return "today" if d <= 0 else "yesterday" if d == 1 else f"{d} days ago" if d < 60 else f"about {round(d / 30)} months ago"


def run(cmd: dict, store: Any, now: float | None = None) -> str:
    now = now or time.time()
    if cmd.get("history"):
        rows = store.services(limit=12)
        if not rows:
            return ("🔧 Nothing on your truck's service log yet. Say “changed the oil today at 45,000 miles” "
                    "(or tires rotated, brakes, inspection) and I'll keep track.")
        lines = []
        for r in rows:
            lt = time.localtime(r["created"])
            day = f"{time.strftime('%b', lt)} {lt.tm_mday}" + (f", {lt.tm_year}" if lt.tm_year != time.localtime(now).tm_year else "")
            emoji, say, _w = KINDS.get(r["what"], ("🔧", r["what"], ""))
            lines.append(f"• {emoji} {day} — {say}" + (f" at {int(r['miles']):,} mi" if r.get("miles") else ""))
        return "🔧 Truck service log (newest first):\n" + "\n".join(lines)
    if cmd.get("last"):
        emoji, say, _w = KINDS[cmd["last"]]
        rows = store.services(cmd["last"], limit=1)
        if not rows:
            ex = {"oil change": "changed the oil today at 45,000 miles", "tire rotation": "rotated the tires today",
                  "new tires": "got new tires today for 800", "brakes": "did the brakes today",
                  "air filter": "replaced the air filter today", "inspection": "passed inspection today"}[cmd["last"]]
            return f"{emoji} No {say} logged yet. Next time say “{ex}” and I'll remember it."
        r = rows[0]
        lt = time.localtime(r["created"])
        day = f"{time.strftime('%b', lt)} {lt.tm_mday}" + (f", {lt.tm_year}" if lt.tm_year != time.localtime(now).tm_year else "")
        mi = f" at {int(r['miles']):,} mi" if r.get("miles") else ""
        return f"{emoji} Last {say}: {day} ({_ago(r['created'], now)}){mi}."
    emoji, say, _w = KINDS[cmd["log"]]
    at = None
    if cmd.get("past") and cmd["past"] != "today":
        from .expenses import past_day
        at = now - 86400 if cmd["past"] == "yesterday" else past_day(cmd["past"], now)
    sid = store.add_service(cmd["log"], cmd.get("miles"), at)
    extra = ""
    eid = None
    if cmd.get("amt"):
        eid = store.add_expense(cmd["amt"], say, at=at)
        extra = f" ${cmd['amt']:,.0f} saved as an expense too."
    # a matching open to-do ("Change the oil") gets ticked off too — only when exactly one fits
    key = {"oil change": r"\boil\b", "tire rotation": r"\brotat", "new tires": r"\btires?\b", "brakes": r"\bbrakes?\b",
           "air filter": r"\bair filter\b", "inspection": r"\binspect"}[cmd["log"]]
    fits = [x for x in store.todos() if not x["done"] and re.search(key, x["text"].lower())
            and not x["text"].lower().startswith("get paid:")]
    tid = None
    if len(fits) == 1:
        tid = int(fits[0]["id"])
        store.complete_todo(tid)
        extra += f" ✅ Ticked off “{fits[0]['text']}”."
    from .todochat import remember_undo
    remember_undo(service=sid, service_expense=eid, service_todo=tid)
    when_ = "today" if not at else _ago(at, now)
    mi = f" at {int(cmd['miles']):,} mi" if cmd.get("miles") else ""
    return (f"{emoji} Logged: {say} {when_}{mi}.{extra} Ask “when did I last …?” any time. (Wrong? Say “undo”.)")
