"""Leads by chat — "new lead: Ace Plumbing — no website", "add Bay Builders to my leads",
"who do I need to follow up with?". Fixed parser, no AI: works with no brain set up. Only adds a
lead or reads the pipeline — never contacts anyone, never changes or deletes a lead."""
from __future__ import annotations

import re
import time
from typing import Any

FOLLOW_UP_DAYS = 3
_PIPE = r"(?:leads?|pipeline|prospects?|lead list)"
_ADD = [
    re.compile(r"^(?:add (?:a )?(?:new )?lead|new lead|lead)[:,]? (.+)$"),
    re.compile(rf"^(?:add|put) (.+?) (?:to|on|in) (?:my|the) {_PIPE}$"),
]
_SHOW = re.compile(r"^(?:who (?:do i|should i) (?:need to )?(?:follow up with|call back|chase)|"
                   r"who(?:'?s| is| has)? (?:replied|waiting)|(?:show|check|what(?:'?s| is) in) (?:my|the) "
                   rf"{_PIPE}|my {_PIPE})(?: today)?\??$")
_SPLIT = re.compile(r"\s+(?:[-–—]|because|since)\s+|[:;(]\s*")


def _clean(text: str) -> str:
    t = (text or "").strip().replace("’", "'")
    t = re.sub(r"^(?:hey |ok |okay )?bravo[,:]?\s*", "", t, flags=re.I)
    return re.sub(r"\s+", " ", t).rstrip(" .!)")


def parse(text: str) -> dict | None:
    t = _clean(text)
    low = t.lower()
    if not t or len(t.split()) > 40:
        return None
    if _SHOW.match(low):
        return {"show": True}
    for rx in _ADD:
        m = rx.match(low)
        if m:
            raw = t[m.start(1):m.start(1) + len(m.group(1))].strip(" :,-\"'")
            parts = _SPLIT.split(raw, maxsplit=1)
            name = parts[0].strip(" ,-\"'")
            note = parts[1].strip(" ,-\"'") if len(parts) > 1 else ""
            if (2 <= len(name) <= 120 and len(name.split()) <= 8
                    and not re.match(r"(?:to|for|from|in|on|my) ", name.lower() + " ")
                    and name.lower() not in ("a lead", "lead", "leads", "a new lead", "someone",
                                             "a client", "a customer", "a business")):
                return {"add": name, "note": note}
    return None


def run(cmd: dict, store: Any, now: float | None = None) -> str:
    if cmd.get("show"):
        now = now or time.time()
        leads = store.leads()
        replied = [d["name"] for d in leads if d["status"] == "replied"]
        waiting = [d["name"] for d in leads if d["status"] == "contacted"
                   and (d.get("updated") or 0) <= now - FOLLOW_UP_DAYS * 86400]
        new = [d["name"] for d in leads if d["status"] == "new"]
        if not (replied or waiting or new):
            return "📇 Nobody to chase right now." + ("" if leads else " Add a lead: “new lead: Ace Plumbing — no website”.")
        out = []
        if replied:
            out.append("🔥 Replied — follow up now: " + ", ".join(replied[:5]))
        if waiting:
            out.append(f"⏰ No reply after {FOLLOW_UP_DAYS}+ days — nudge: " + ", ".join(waiting[:5]))
        if new:
            out.append("✍️ Not pitched yet: " + ", ".join(new[:5]))
        return "\n".join(out) + "\n(Details in 💰 Money → Leads.)"
    name, note = cmd["add"], cmd.get("note", "")
    same = store.find_open_lead(name)
    if same:
        return f"📇 “{same['name']}” is already in your leads."
    store.add_lead(name, note)
    return f"📇 Added lead: “{name}”" + (f" — {note}" if note else "") + ". Write the pitch from 💰 Money → Leads."
