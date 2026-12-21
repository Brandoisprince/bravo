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
    re.compile(r"^(?:add (?:a )?(?:new )?lead|new lead)[:,]? (.+)$"),
    re.compile(r"^lead ?[:\-–—] ?(.+)$"),          # bare "lead" needs a colon: "lead paint rules" is a question
    re.compile(rf"^(?:add|put) (.+?) (?:to|on|in) (?:my|the) {_PIPE}$"),
]
_SHOW = re.compile(r"^(?:who (?:do i|should i) (?:need to )?(?:follow up with|call back|chase)|"
                   r"who(?:'?s| is| has)? (?:replied|waiting)|(?:show|check|what(?:'?s| is) in) (?:my|the) "
                   rf"{_PIPE}|my {_PIPE})(?: today)?\??$")
_SPLIT = re.compile(r"\s+(?:[-–—]|because|since)\s+|[:;(]\s*|,\s+(?=(?:wants?|needs?|asked|asking|looking|"
                    r"interested|has|had|no|called|from|via|referred|said|met|saw|re|about)\b)")


def _clean(text: str) -> str:
    t = (text or "").strip().replace("’", "'")
    t = re.sub(r"^(?:hey |ok |okay )?bravo[,:]?\s*", "", t, flags=re.I)
    return re.sub(r"\s+", " ", t).rstrip(" .!)")


_STAGE = {"contacted": "contacted", "pitched": "contacted", "replied": "replied", "won": "won", "lost": "lost"}
_MOVE = [
    (re.compile(r"^mark (.+?) (?:as )?(contacted|pitched|replied|won|lost)$"), None),
    (re.compile(r"^(.+?) (?:replied|got back to me|wrote back|called (?:me )?back|answered)$"), "replied"),
    (re.compile(r"^(.+?) (?:said no|passed|went with someone else|isn'?t interested|not interested)$"), "lost"),
    (re.compile(r"^(?:i |we )?(?:won|landed|closed|got) (?:the )?(.+?)(?: job| deal| contract)$"), "won"),
    (re.compile(r"^(?:i |we )(?:won|landed|closed) (.+)$"), "won"),
    (re.compile(r"^(?:i |we )lost (.+)$"), "lost"),
    (re.compile(r"^(.+?) (?:said yes|signed|hired us|hired me|accepted|booked us|booked me|is a go|is a yes)$"), "won"),
    (re.compile(r"^(.+?) (?:is a no|backed out|cancell?ed|ghosted (?:me|us))$"), "lost"),
    (re.compile(r"^(?:i |we )(?:called|texted|left a message for|left a voicemail for) (.+)$"), "contacted"),
    (re.compile(r"^(?:i |we )?(?:pitched|contacted|emailed|messaged|reached out to) (.+)$"), "contacted"),
    # sending a price is pitching it: "sent the quote to Bob", "emailed Bob the estimate"
    (re.compile(r"^(?:i |we )?(?:sent|emailed|texted|gave|mailed|dropped off) (?:the |a |my |our )?"
                r"(?:quote|estimate|bid|proposal|price|pricing) (?:to|for) (.+)$"), "contacted"),
    (re.compile(r"^(?:i |we )?(?:sent|emailed|texted|gave) (.+?) (?:the |a |my |our )?"
                r"(?:quote|estimate|bid|proposal|price|pricing)$"), "contacted"),
    (re.compile(r"^(.+?) signed (?:the |our |my )?(?:contract|deal|paperwork|estimate|quote|proposal)$"), "won"),
    (re.compile(r"^lost (?:the )?(.+?)(?: job| deal| contract| bid)?$"), "lost"),
]


_VALUE_TAIL = re.compile(r"\s+(?:for|at|worth)\s+\$\s?([\d,]+(?:\.\d{1,2})?)\s?(k|thousand)?$")
_VALUE_SET = re.compile(r"^(?:the )?(.+?)(?: job| quote| deal)? (?:is worth|was worth|is quoted at|quote is|is) "
                        r"\$\s?([\d,]+(?:\.\d{1,2})?)\s?(k|thousand)?$"
                        # "is worth 4500" (no $) — only after a money verb, never a bare "is 4500"
                        r"|^(?:the )?(.+?)(?: job| quote| deal)? (?:is worth|was worth|is quoted at|quote is) "
                        r"([\d,]+(?:\.\d{1,2})?)\s?(k|thousand|dollars|bucks)?$")


def _dollars(num: str, scale: str | None) -> float | None:
    try:
        v = float(num.replace(",", "")) * (1000 if scale else 1)
    except ValueError:
        return None
    return v if 0 < v < 1e9 else None


def match_lead(leads: list[dict], name: str) -> list[dict]:
    """Open-or-closed leads whose name is (or contains) what was typed — exact first."""
    q = " ".join(name.lower().split()).strip(" '\"")
    if len(q) < 2:
        return []
    def norm(d: dict) -> str:
        return " ".join(str(d["name"]).lower().split())
    exact = [d for d in leads if norm(d) == q]
    if exact:
        return exact
    # a SHORT form only counts when it's most of the name and starts it on a word boundary:
    # "ace plumbing" → "Ace Plumbing Co" yes; "mom" → "Mom's Bakery" / "home" → "Home Depot" NO
    return [d for d in leads if re.match(rf"{re.escape(q)}\b", norm(d)) and len(q) >= 0.6 * len(norm(d))]


def parse(text: str, leads: list[dict] | None = None) -> dict | None:
    t = _clean(text)
    low = t.lower()
    if not t or len(t.split()) > 40:
        return None
    if _SHOW.match(low):
        return {"show": True}
    vs = _VALUE_SET.match(low)     # "Ace Plumbing is worth $4,500" / "the Ace Plumbing job is $4.5k"
    if vs and leads:
        who, num, scale = (vs.group(1), vs.group(2), vs.group(3)) if vs.group(1) else \
            (vs.group(4), vs.group(5), vs.group(6) if vs.group(6) in ("k", "thousand") else None)
        hits = match_lead(leads, who)
        v = _dollars(num, scale)
        if hits and v is not None:
            return {"value": v, "for": [h["id"] for h in hits]}
    value = None
    vt = _VALUE_TAIL.search(low)  # "we won Ace Plumbing for $4,500"
    if vt and leads:
        value = _dollars(vt.group(1), vt.group(2))
        if value is not None:
            low = low[:vt.start()]
    for rx, stage in _MOVE:  # only for a lead the owner already has — else it's just a sentence
        m = rx.match(low)
        if m and leads:
            hits = match_lead(leads, m.group(1))
            if hits:
                st = stage or _STAGE[m.group(2)]
                cmd = {"move": [h["id"] for h in hits], "status": st}
                if stage is None:
                    cmd["explicit"] = True  # "mark X won" — the owner chose the stage on purpose
                if value is not None:
                    cmd["value"] = value
                return cmd
    if value is not None:
        return None  # "$" tail on something that isn't a lead move → the AI
    for rx in _ADD:
        m = rx.match(low)
        if m:
            raw = t[m.start(1):m.start(1) + len(m.group(1))].strip(" :,-\"'")
            parts = _SPLIT.split(raw, maxsplit=1)
            name = parts[0].strip(" ,-\"'")
            note = parts[1].strip(" ,-\"'") if len(parts) > 1 else ""
            if (2 <= len(name) <= 120 and len(name.split()) <= 8
                    and not re.match(r"(?:to|for|from|in|on|my) ", name.lower() + " ")
                    and not re.match(r"(?:ideas?|tips?|generation|sources?|strateg\w*|lists?|ways?|help)\b",
                                     name.lower())
                    and name.lower() not in ("a lead", "lead", "leads", "a new lead", "someone",
                                             "a client", "a customer", "a business")):
                return {"add": name, "note": note}
    return None


_SAY = {"contacted": "contacted (waiting on them)", "replied": "replied 🔥 — follow up now",
        "won": "WON 🏆", "lost": "lost — on to the next"}


def run(cmd: dict, store: Any, now: float | None = None) -> str:
    if cmd.get("for"):  # set what a job is worth
        ids = cmd["for"]
        if len(ids) > 1:
            names = "; ".join(f"“{store.lead(i)['name']}”" for i in ids[:4] if store.lead(i))
            return f"📇 Which lead? {names}. Say the full name."
        ld = store.lead(ids[0])
        if not ld:
            return "📇 That lead is gone."
        store.set_lead_value(ids[0], cmd["value"])
        return f"📇 “{ld['name']}” is worth ${cmd['value']:,.0f}. (It counts in your weekly recap.)"
    if cmd.get("move") and cmd.get("value") is not None and len(cmd["move"]) == 1 and store.lead(cmd["move"][0]):
        store.set_lead_value(cmd["move"][0], cmd["value"])
        out = run({k: v for k, v in cmd.items() if k != "value"}, store, now)
        return out + f" Job value: ${cmd['value']:,.0f}."
    if cmd.get("move"):
        ids = cmd["move"]
        if len(ids) > 1:
            names = "; ".join(f"“{store.lead(i)['name']}”" for i in ids[:4] if store.lead(i))
            return f"📇 Which lead? {names}. Say the full name."
        ld = store.lead(ids[0])
        if not ld:
            return "📇 That lead is gone."
        if ld["status"] == cmd["status"]:
            return f"📇 “{ld['name']}” is already marked {cmd['status']}."
        if ld["status"] in ("won", "lost") and not cmd.get("explicit"):
            # "emailed Ace Plumbing" after you WON them is a follow-up, not a reason to reopen the deal
            return (f"📇 “{ld['name']}” is marked {ld['status']}, so I left it alone. "
                    f"To reopen it, say “mark {ld['name']} {cmd['status']}”.")
        if ld["status"] == "replied" and cmd["status"] == "contacted" and not cmd.get("explicit"):
            # "emailed Bob" after Bob REPLIED is you answering them — don't lose that they're hot
            return (f"📇 “{ld['name']}” already replied, so it stays at replied 🔥 — the ball's in your court. "
                    f"(To change it, say “mark {ld['name']} contacted”.)")
        store.set_lead_status(ids[0], cmd["status"])
        return (f"📇 “{ld['name']}” → {_SAY[cmd['status']]}. "
                f"(Wrong? Tap ↩ on it in 💰 Money → Leads.)")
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
