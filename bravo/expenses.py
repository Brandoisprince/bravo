"""Expenses by chat (build 330): "spent 300 on lumber", "how much did I spend this month?".

Kept on the owner's PC only (BRAVO's database). Nothing is sent anywhere. Not tax or accounting advice — a running
tally so "how am I doing" can show money out next to money in.
"""
from __future__ import annotations

import re
import time
from typing import Any

_AMT = r"(?:like |about |around |roughly |almost |nearly |over |just over |just under )?\$?\s?(\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?|\d+(?:\.\d{1,2})?)\s?(k\b)?(?: ?(?:dollars|bucks))?"
_WHAT = r"(?P<what>[a-z0-9][\w &'/.-]{1,80}?)"
_LOG = [
    re.compile(rf"^(?:i |we )?(?:just )?(?:spent|dropped|blew) {_AMT} (?:on|at|for) (?:the |some )?{_WHAT}(?: today| yesterday)?$"),
    re.compile(rf"^(?:i |we )?(?:just )?paid {_AMT} (?:for|on|at) (?:the |some )?{_WHAT}(?: today| yesterday)?$"),
    re.compile(rf"^(?:i |we )?(?:just )?bought (?:the |some )?{_WHAT} for {_AMT}(?: today| yesterday)?$"),
    re.compile(rf"^(?:i |we )?(?:just )?bought {_AMT} (?:of|worth of|in) (?:the |some )?{_WHAT}(?: today| yesterday)?$"),
    re.compile(rf"^(?:add (?:an? )?)?expense[:,]? {_AMT}(?: for| on)? {_WHAT}$"),
    re.compile(rf"^(?:add (?:an? )?)?expense[:,]? {_WHAT}[:,]? {_AMT}$"),
    re.compile(rf"^{_WHAT} (?:cost|was|came to|ran me|set me back) (?:me )?{_AMT}(?: today| yesterday)?$"),
    # build 461: "picked up lumber for 300", "grabbed gas for 60", "got a parking ticket for 60", "bought lunch 40"
    re.compile(rf"^(?:i |we )?(?:just )?(?:picked up|grabbed|got) "
               rf"(?!(?:a |an |the |my |some |new |another |more )*(?:job|work|client|customer|contract|deal|gig|bid|quote|offer|"
               rf"check|cheque|payment|deposit|tip|refund|raise|lead|paid|money|cash|bonus|rebate|credit)s?\b)"
               rf"(?:a |an |the |some |new |a new )?{_WHAT} "
               rf"for {_AMT}(?: today| yesterday)?$"),
    re.compile(rf"^(?:i |we )?(?:just )?bought (?:a |an |the |some |new |a new )?{_WHAT} {_AMT}(?: today| yesterday)?$"),
    # build 434: "put 60 in the tank", "put $60 of gas in the truck", "filled the truck for 85", "60 to fill up"
    re.compile(rf"^(?:i |we )?(?:just )?put {_AMT}(?: (?:worth )?of (?:gas|fuel|diesel))? in(?:to)? (?:the |my )?"
               r"(?:tank|truck|van|car)(?P<what>)(?: today| yesterday)?$"),
    re.compile(rf"^(?:i |we )?(?:just )?filled (?:the |my )?(?:truck|van|car|tank)(?: up)? for {_AMT}(?P<what>)(?: today| yesterday)?$"),
    re.compile(rf"^{_AMT} (?:to fill up|for a fill-?up|fill-?up)(?: the (?:truck|van|car))?(?P<what>)(?: today| yesterday)?$"),
    # build 338: "filled up the truck for 90", "got gas for 60", "gassed up for 75" — saved as gas
    re.compile(rf"^(?:i |we )?(?:just )?(?:filled up|fill(?:ed)? up|gassed up|topped up|got gas|got fuel|fueled up)"
               rf"(?: (?:the |my )?(?:truck|tank|car|van|suv|rig))?(?: with (?:gas|fuel|diesel))?(?: for| at)? {_AMT}"
               rf"(?P<what>)(?: today| yesterday)?$"),
]
_PERIOD = (r"(?P<p>today|yesterday|this week|last week|this month|last month|this year|last year|so far|in total|"
           r"all time|ever|in 20\d\d|in (?:january|february|march|april|may|june|july|august|september|october|november|december))")
_BIZ_WORDS = (r"(?:gas|fuel|diesel|lumber|materials?|supplies|tools?|parts|(?:truck |van )?(?:repairs?|tires?|oil change)|"
              r"tolls?|parking|permits?|dump fees?|dumpster|concrete|drywall|paint|plywood|insurance|phone bill)")
# build 455: "the truck" covers what the truck costs, not only expenses with the word "truck" in them
_VEHICLE = re.compile(r"^(?:the |my |our )?(?:truck|van|car|vehicle|rig|pickup)s?$")
_VEHICLE_COSTS = re.compile(r"\b(?:truck|van|car|vehicle|rig|pickup|gas|fuel|diesel|fill-?up|oil change|oil|tires?|"
                            r"tire rotation|brakes?|brake job|air filter|inspection|registration|tolls?|parking|"
                            r"car wash|wipers?|alignment|transmission|muffler|windshield|tow(?:ing)?)\b", re.I)


def fits(on: str, what: str) -> bool:
    """Does the expense 'what' belong to what was asked about ('lumber', 'gas', 'the truck')?"""
    if _VEHICLE.match(on.lower().strip()):
        return bool(_VEHICLE_COSTS.search(what))
    return on.lower().rstrip("s") in what.lower()


_ASK = [
    re.compile(rf"^(?:so )?how much (?:did|have) (?:i|we) (?:spend|spent|paid out)(?: on (?P<on>[\w &'/-]+?))?(?: {_PERIOD})?\??$"),
    re.compile(rf"^(?:so )?how much (?:money )?(?:have i|did i|i) (?:spend|spent|put out)(?: on (?P<on>[\w &'/-]+?))?(?: {_PERIOD})?\??$"),
    re.compile(rf"^(?:what(?:'?s| is| are| were)|show(?: me)?|list) (?:my |the )?(?:expenses|spending|costs)(?: {_PERIOD})?\??$"),
    re.compile(rf"^(?:my )?(?:expenses|spending)(?: {_PERIOD})?\??$"),
    # build 455: "what has the truck cost me", "how much on lumber", "gas this month", "total gas"
    re.compile(rf"^what (?:has|did|have) (?P<on>(?:the |my |our )?(?:truck|van|car|vehicle|rig|pickup)) cost(?: me| us)?(?: {_PERIOD})?\??$"),
    re.compile(rf"^how much (?:on|for) (?P<on>[\w &'/-]+?)(?: {_PERIOD})?\??$"),
    re.compile(rf"^(?:total )?(?P<on>{_BIZ_WORDS})(?: spending| spent| costs?| total)? {_PERIOD}\??$"),
    re.compile(rf"^total (?P<on>{_BIZ_WORDS})(?: spending| spent| costs?)?\??$"),
    re.compile(rf"^what did (?:i|we) spend (?:money )?on(?: {_PERIOD})?\??$"),
    # build 369: "what did I spend on gas", "what have I spent on lumber this year", "total spending", "spending total"
    re.compile(rf"^what (?:did|have) (?:i|we) (?:spend|spent) on (?P<on>[\w &'/-]+?)(?: {_PERIOD})?\??$"),
    re.compile(rf"^(?:my )?(?:total (?:spending|spent|expenses)|(?:spending|expense|expenses) total)(?: {_PERIOD})?\??$"),
    # build 386: "what did I spend this week" (no "on")
    re.compile(rf"^what (?:did|have) (?:i|we) (?:spend|spent)(?: money)? {_PERIOD}\??$"),
]
# build 386: "what was my biggest expense", "biggest expense this month", "what did I spend the most on"
_BIG = [re.compile(x) for x in (
    rf"^(?:what(?:'?s| is| was| were)|show(?: me)?) (?:my |the )?(?:biggest|largest|highest|most expensive|top) "
    rf"(?:expenses?|purchases?|costs?|spending)(?: {_PERIOD})?$",
    rf"^(?:my )?(?:biggest|largest|highest|top) (?:expenses?|purchases?|costs?)(?: {_PERIOD})?$",
    rf"^what (?:did|have) (?:i|we) (?:spend|spent) (?:the )?most (?:money )?on(?: {_PERIOD})?$",
    rf"^where(?:'?s| is| did| does) (?:all )?my money (?:go|going|went)(?: {_PERIOD})?$")]
# build 369: "delete the gas expense", "remove the lumber expense" (the last one with that word)
_DEL_ITEM = re.compile(r"^(?:delete|remove|scratch|cancel|take off|get rid of) (?:the |that |my )?(?:last )?"
                       r"(?:\$?[\d,.]+ )?(?P<w>[\w &'/-]+?) (?:expense|purchase|receipt|charge)$")
_UNDO = re.compile(r"^(?:delete|remove|undo|scratch|cancel) (?:the |that |my )?(?:last )?expense$")
_TIME_WORDS = re.compile(r"\b(?:today|yesterday)\b")
_NOT_WHAT = re.compile(r"^(?:it|that|this|them|him|her|you|me|ace\b|a lead|invoice)", re.I)
_MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
           "november", "december"]


def _amount(num: str, k: str | None) -> float:
    v = float(num.replace(",", ""))
    return v * 1000 if k else v


_WD = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
_NUMW = {"a": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}
_PAST = re.compile(r"\s+(?:on |this past )?(?P<d>(?:last )?(?:mon|tues|wednes|thurs|fri|satur|sun)day|"
                   r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? \d{1,2}(?:st|nd|rd|th)?|"
                   r"\d{1,2}/\d{1,2}|(?:\d{1,2}|a|one|two|three|four|five|six) days? ago|last week)$")


def past_day(words: str, now: float) -> float | None:
    """'dec 20' / '12/20' / 'monday' / 'last friday' / '2 days ago' / 'last week' → noon that day (never the future)."""
    w = words.lower().strip()
    lt = time.localtime(now)
    noon = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 12, 0, 0, 0, 0, -1))
    m = re.fullmatch(r"(\d{1,2}|a|one|two|three|four|five|six) days? ago", w)
    if m:
        return noon - 86400 * (int(m.group(1)) if m.group(1).isdigit() else _NUMW[m.group(1)])
    if w == "last week":
        return noon - 7 * 86400
    m = re.fullmatch(r"(last )?(\w+day)", w)
    if m and m.group(2) in _WD:
        back = (lt.tm_wday - _WD.index(m.group(2))) % 7
        if back == 0 and m.group(1):
            back = 7
        return noon - back * 86400
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})", w)
    mn = re.fullmatch(r"([a-z]{3})[a-z]*\.? (\d{1,2})(?:st|nd|rd|th)?", w)
    if m:
        mon, dd = int(m.group(1)), int(m.group(2))
    elif mn and mn.group(1) in _MON3:
        mon, dd = _MON3.index(mn.group(1)) + 1, int(mn.group(2))
    else:
        return None
    if not (1 <= mon <= 12 and 1 <= dd <= 31):
        return None
    at = time.mktime((lt.tm_year, mon, dd, 12, 0, 0, 0, 0, -1))
    return at if at <= noon else time.mktime((lt.tm_year - 1, mon, dd, 12, 0, 0, 0, 0, -1))


_MON3 = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]


def parse(text: str) -> dict | None:
    t = re.sub(r"\s+", " ", (text or "").strip().replace("’", "'")).rstrip(" .!")
    low = t.lower()
    # build 428: "expenses for december", "december expenses", "show me december spending", "2026 expenses"
    _per = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*|20\d\d"
    nm = (re.fullmatch(rf"(?:show(?: me)? |list |see )?(?:my |the )?(?:expenses|spending|costs) (?:for|from|during) ({_per})\??", low)
          or re.fullmatch(rf"(?:show(?: me)? |list |see )?(?:my |the )?({_per}) (?:expenses|spending|costs)\??", low))
    if nm:
        t = low = f"my expenses in {nm.group(1)}"
    # build 433: bare notes "gas 60", "$60 gas", "truck repair 1200 yesterday" — only these business words, so
    # "channel 60" / "volume 20" / "room 12" can never be logged as money
    _w = _BIZ_WORDS
    bm = (re.fullmatch(rf"({_w}) \$?(\d[\d,]*(?:\.\d\d)?)( yesterday| today)?", low)
          or re.fullmatch(rf"\$?(\d[\d,]*(?:\.\d\d)?) (?:on |for )?({_w})( yesterday| today)?", low))
    if bm:
        w, n = (bm.group(1), bm.group(2)) if not bm.group(1)[0].isdigit() else (bm.group(2), bm.group(1))
        t = low = f"spent {n} on {w}{bm.group(3) or ''}".replace(" today", "")
    if _UNDO.match(low):
        return {"undo": True}
    dm = _DEL_ITEM.match(low)
    if dm and dm.group("w").strip() not in ("last", "that", "this", "an", "a"):
        return {"undo": True, "item": dm.group("w").strip()}
    bm = next((m for m in (rx.match(low.rstrip("? ")) for rx in _BIG) if m), None)
    if bm:
        return {"ask": bm.group("p") or "this month", "on": "", "biggest": True}
    for rx in _ASK:
        m = rx.match(low)
        if m:
            d = m.groupdict()
            on = (d.get("on") or "").strip()
            return {"ask": (d.get("p") or ("this year" if on else "this month")), "on": on}
    pm = _PAST.search(low)  # build 348: "spent 300 on lumber on dec 20" → dated Dec 20, item "lumber"
    if pm:
        cmd = parse(t[:pm.start()])
        if cmd and "log" in cmd:
            return dict(cmd, past=pm.group("d"))
    for rx in _LOG:
        m = rx.match(low)
        if not m:
            continue
        nums = [g for g in m.groups() if g and re.fullmatch(r"[\d,]+(?:\.\d+)?", g)]
        if not nums:
            continue
        ks = [g for g in m.groups() if g == "k"]
        amt = _amount(nums[0], ks[0] if ks else None)
        what = m.group("what").strip(" ,.") or "gas"
        if not 0 < amt < 10_000_000 or _NOT_WHAT.match(what):
            return None
        if m.group("what"):
            start = m.start("what")
            what = t[start:start + len(m.group("what"))].strip(" ,.")  # the owner's own capitals
        what = re.sub(r"^(?:an?|the|some|my|our) (?!(?:lot|bunch|couple|few|little) of\b)", "", what, flags=re.I) or what  # "an oil change" → "oil change"
        if what.isupper() and len(what) > 3:  # "SPENT 300 ON LUMBER" → "lumber"
            what = what.lower()
        if "diesel" in low and what == "gas":
            what = "diesel"
        return {"log": amt, "what": what, "yesterday": " yesterday" in low}
    return None


def _range(p: str, now: float) -> tuple[float, float, str]:
    from .recap import _month_start
    lt = time.localtime(now)
    day0 = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))
    if p == "today":
        return day0, now + 1, "today"
    if p == "yesterday":
        return day0 - 86400, day0, "yesterday"
    if p in ("this week", "last week"):
        mon = day0 - lt.tm_wday * 86400
        return (mon, now + 1, "this week (since Monday)") if p == "this week" else (mon - 7 * 86400, mon, "last week")
    if p == "this month":
        return _month_start(now), now + 1, "this month"
    if p == "last month":
        s = _month_start(now, 1)
        return s, _month_start(now), "in " + time.strftime("%B", time.localtime(s))
    if p in ("this year", "last year"):
        y = lt.tm_year - (p == "last year")
        s, e = time.mktime((y, 1, 1, 0, 0, 0, 0, 0, -1)), time.mktime((y + 1, 1, 1, 0, 0, 0, 0, 0, -1))
        return s, min(e, now + 1), "this year" if p == "this year" else f"in {y}"
    if re.fullmatch(r"in 20\d\d", p):  # build 401: "how much did I spend in 2026"
        y = int(p[3:])
        s, e = time.mktime((y, 1, 1, 0, 0, 0, 0, 0, -1)), time.mktime((y + 1, 1, 1, 0, 0, 0, 0, 0, -1))
        return s, min(e, now + 1), f"in {y}"
    if p.startswith("in ") and p[3:] in _MONTHS:
        mon = _MONTHS.index(p[3:]) + 1
        y = lt.tm_year if mon <= lt.tm_mon else lt.tm_year - 1
        s = time.mktime((y, mon, 1, 0, 0, 0, 0, 0, -1))
        e = time.mktime((y + (mon == 12), mon % 12 + 1, 1, 0, 0, 0, 0, 0, -1))
        return s, e, f"in {p[3:].title()}" + (f" {y}" if y != lt.tm_year else "")
    return 0, now + 1, "in total"


_JOB = re.compile(r"^(?P<item>.+?) (?:for|on|at) (?:the )?(?P<job>.+?)(?:'s)?(?: job| project| site| house| place| reno| deck| kitchen| bathroom| roof)?$", re.I)
_JOB_ONLY = re.compile(r"^(?:the )?(?P<job>.+?)(?:'s)?(?: job| project| site| house| place| reno)$", re.I)


def job_lead(words: str, store: Any) -> dict | None:
    """'the Smith job' / 'Sun Valley' → the one lead (open or won) it names, else None. A bare word ('lumber') only
    counts through the full lead matcher, so a lead called "Lumber Co" can't take over "spent on lumber"."""
    m = _JOB_ONLY.match(words.strip())
    if not m:
        from .leadchat import match_lead
        hits = [d for d in match_lead(store.leads(), re.sub(r"^the ", "", words.strip(), flags=re.I))
                if d.get("status") != "lost"]
        return hits[0] if len(hits) == 1 else None
    q = (m.group("job") if m else words).lower()
    ws = re.findall(r"[a-z0-9']+", q)
    if not ws or ws[0] in ("the", "a", "my", "it", "this", "that"):
        return None
    hits = []
    for d in store.leads():
        if d.get("status") == "lost":
            continue
        name = re.findall(r"[a-z0-9']+", str(d["name"]).lower())
        if all(w in name or w.rstrip("s") in name or (w.endswith("'s") and w[:-2] in name) for w in ws):
            hits.append(d)
    return hits[0] if len(hits) == 1 else None


def split_job(what: str, store: Any) -> tuple[str, dict | None]:
    """'lumber for the Smith job' → ('lumber', the Bob Smith lead). Only when the name is a lead you have."""
    m = _JOB.match(what)
    if m:
        tail = what[m.start("job"):]  # keep "job"/"project" so job_lead knows a job was named
        lead = job_lead(tail, store)
        if lead:
            return m.group("item").strip(), lead
    return what, None


def _margin(lead: dict, spent_on_job: float) -> str:
    v = float(lead.get("value") or 0)
    if not v:
        return ""
    left = v - spent_on_job
    return (f" The job is worth {money(v)}, so {money(left)} is left after costs." if left >= 0 else
            f" The job is worth {money(v)} — costs are {money(-left)} over that.")


def _day(ts: float) -> str:
    lt = time.localtime(ts)  # no "%-d": Windows' strftime doesn't have it
    return f"{time.strftime('%b', lt)} {lt.tm_mday}"


def money(v: float) -> str:
    return f"${v:,.2f}".replace(".00", "")


def spent(store: Any, start: float, end: float) -> float:
    return sum(e["amount"] for e in store.expenses(start, end))


def run(cmd: dict, store: Any, now: float | None = None) -> str:
    now = time.time() if now is None else now
    if cmd.get("undo") and cmd.get("item"):
        w = cmd["item"].lower()
        hit = next((e for e in store.expenses(limit=5000) if re.search(rf"\b{re.escape(w)}\b", e["what"].lower())), None)
        if not hit:
            return f"🧾 I don't see an expense for “{cmd['item']}” — nothing removed. Say “show my expenses” to see them."
        store.delete_expense(hit["id"])
        from .todochat import remember_undo
        remember_undo(expense_row=dict(hit))
        return (f"🧾 Removed {money(hit['amount'])} — {hit['what']} ({_day(hit['created'])}). "
                "(Wrong one? Say “undo”.)")
    if cmd.get("undo"):
        last = store.expenses(limit=1)
        if not last:
            return "🧾 No expenses saved yet."
        store.delete_expense(last[0]["id"])
        return f"🧾 Removed the last expense: {money(last[0]['amount'])} — {last[0]['what']}."
    if "log" in cmd:
        at = now - 86400 if cmd.get("yesterday") else now
        when_txt = " (yesterday)" if cmd.get("yesterday") else ""
        if cmd.get("past"):
            at = past_day(cmd["past"], now) or now
            when_txt = "" if at >= now - 86400 * 0.5 and time.localtime(at).tm_mday == time.localtime(now).tm_mday \
                else f" ({_day(at)})"
        cmd = dict(cmd, yesterday=False)
        what, lead = split_job(cmd["what"], store)
        eid = store.add_expense(cmd["log"], what, at, lead["id"] if lead else None)
        from .todochat import remember_undo
        remember_undo(expense=eid, label=f"{money(cmd['log'])} — {what}")  # build 361: "undo" / "scratch that"
        if lead:
            on_job = sum(e["amount"] for e in store.job_expenses(lead["id"]))
            return (f"🧾 Saved: {money(cmd['log'])} — {what}, on the {lead['name']} job"
                    f"{when_txt}. {money(on_job)} spent on that job so far."
                    + _margin(lead, on_job) + " (Wrong? Say “undo”.)")
        s, e, label = _range("this month", now)
        if at < s:  # build 348: dated into an earlier month → total that month
            a_ = time.localtime(at)
            s = time.mktime((a_.tm_year, a_.tm_mon, 1, 0, 0, 0, 0, 0, -1))
            e = time.mktime((a_.tm_year + (a_.tm_mon == 12), a_.tm_mon % 12 + 1, 1, 0, 0, 0, 0, 0, -1))
            label = "in " + time.strftime("%B", a_) + (f" {a_.tm_year}" if a_.tm_year != time.localtime(now).tm_year else "")
        total = spent(store, s, e)
        return (f"🧾 Saved: {money(cmd['log'])} — {what}{when_txt}. "
                f"{money(total)} spent {label}. (Wrong? Say “undo”.)")
    if cmd.get("on"):
        item_hit = any(fits(cmd["on"], r["what"]) for r in store.expenses())
        lead = None if (item_hit and not _JOB_ONLY.match(cmd["on"])) else job_lead(cmd["on"], store)
        if lead:  # "how much did I spend on the Smith job"
            rows = store.job_expenses(lead["id"])
            if not rows:
                return f"🧾 Nothing spent on the {lead['name']} job yet. Say “spent 300 on lumber for the {lead['name']} job”."
            total = sum(r["amount"] for r in rows)
            lines = [f"• {money(r['amount'])} — {r['what']} ({_day(r['created'])})" for r in rows[:10]]
            return (f"🧾 {money(total)} spent on the {lead['name']} job ({len(rows)} expense{'s' * (len(rows) != 1)})."
                    + _margin(lead, total) + "\n" + "\n".join(lines))
    s, e, label = _range(cmd["ask"], now)
    rows = store.expenses(s, e)
    on = cmd.get("on") or ""
    if on:
        rows = [r for r in rows if fits(on, r["what"])]
    if not rows:
        hint = ""
        lt = time.localtime(now)
        if cmd["ask"] == "this year" and lt.tm_mon <= 3:  # build 415: early in the year, point at last year
            y = lt.tm_year - 1
            prev = store.expenses(time.mktime((y, 1, 1, 0, 0, 0, 0, 0, -1)), time.mktime((y + 1, 1, 1, 0, 0, 0, 0, 0, -1)))
            if on:
                prev = [r for r in prev if fits(on, r["what"])]
            if prev:
                hint = f" The year just started. For {y}, say “how much did I spend last year”."
        return (f"🧾 Nothing spent on {on} {label}." + hint if on else f"🧾 No expenses saved {label}." + (hint or
                " Tell me as you go: “spent 300 on lumber”."))
    total = sum(r["amount"] for r in rows)
    if cmd.get("biggest"):  # build 386
        big = max(rows, key=lambda r: r["amount"])
        cats: dict[str, list] = {}
        for r in rows:
            k = r["what"].strip().lower()
            cats.setdefault(k, [r["what"].strip(), 0.0, 0])
            cats[k][1] += r["amount"]
            cats[k][2] += 1
        out = (f"🧾 Biggest expense {label}: {money(big['amount'])} — {big['what']} ({_day(big['created'])}).")
        top = sorted(cats.values(), key=lambda c: -c[1])[:3]
        if top and top[0][2] > 1:
            out += f" Most money overall went to {top[0][0]}: {money(top[0][1])} over {top[0][2]} purchases."
        if len(rows) > 1:
            out += f"\nTotal {label}: {money(total)} ({len(rows)} expenses). Top:\n" + "\n".join(
                f"• {c[0]}: {money(c[1])}" for c in top)
        return out
    head = f"🧾 {money(total)} spent{' on ' + on if on else ''} {label} ({len(rows)} expense{'s' * (len(rows) != 1)})."
    by: dict[str, float] = {}
    for r in rows:
        k = r["what"].strip().lower()
        by[k] = by.get(k, 0) + r["amount"]
    if len(rows) == 1 or on:
        lines = [f"• {money(r['amount'])} — {r['what']} ({_day(r['created'])})"
                 for r in rows[:10]]
    else:
        top = sorted(by.items(), key=lambda kv: -kv[1])[:8]
        names = {r["what"].strip().lower(): r["what"].strip() for r in rows}
        lines = [f"• {names[k]}: {money(v)}" for k, v in top]
        if len(by) > 8:
            lines.append(f"…and {len(by) - 8} more")
    return head + "\n" + "\n".join(lines)
