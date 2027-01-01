"""Weekly pipeline recap — a plain-language summary of where your money stands.

Reads the leads pipeline and says, in everyday words, what moved this week and what to chase next.
Pure and defensive: the summary core takes plain data so it's easy to test, and the public entry
point never raises (a recap must never crash the Money tab).
"""
from __future__ import annotations

import re
import time
from typing import Any

WEEK = 7 * 24 * 3600

_OPEN = ("new", "contacted", "replied")



def _cash(v: float) -> str:  # exact money (collected / billed / owed) keeps its cents — build 284
    from .todochat import _cash as c
    return c(v)

def _plural(n: int, word: str) -> str:
    return f"{n} {word}" + ("" if n == 1 else "s")


def summarize(leads: list[dict], now: float) -> dict:
    """Build the recap from raw lead rows. Pure — no store, no clock, so tests pin `now`."""
    since = now - WEEK

    def recent(d: dict, field: str) -> bool:
        try:
            return float(d.get(field) or 0) >= since
        except (TypeError, ValueError):
            return False

    open_leads = [d for d in leads if d.get("status") in _OPEN]
    to_pitch = [d for d in leads if d.get("status") == "new"]
    replied = sorted((d for d in leads if d.get("status") == "replied"),  # biggest job first
                     key=lambda d: -(d.get("value") or 0) if isinstance(d.get("value"), (int, float)) else 0)
    new_this_week = [d for d in leads if recent(d, "created")]
    # advanced = moved past 'new' and touched this week (a pitch sent, a reply logged, a win closed)
    # (a lead marked LOST is not progress — counted separately)
    advanced_this_week = [d for d in leads
                          if d.get("status") not in ("new", "lost") and recent(d, "updated")]
    lost_this_week = [d for d in leads if d.get("status") == "lost" and recent(d, "updated")]
    won_total = [d for d in leads if d.get("status") == "won"]
    won_this_week = [d for d in won_total if recent(d, "updated")]
    lt = time.localtime(now)
    year_start = time.mktime((lt.tm_year, 1, 1, 0, 0, 0, 0, 0, -1))

    def this_year(d: dict) -> bool:
        try:
            return float(d.get("updated") or 0) >= year_start
        except (TypeError, ValueError):
            return False
    won_this_year = [d for d in won_total if this_year(d)]

    def worth(rows: list[dict]) -> float:
        total = 0.0
        for d in rows:
            try:
                total += max(0.0, float(d.get("value") or 0))
            except (TypeError, ValueError):
                pass
        return total

    won_week_usd, won_all_usd, open_usd = worth(won_this_week), worth(won_total), worth(open_leads)
    won_year_usd = worth(won_this_year)
    lines: list[str] = []
    if won_week_usd:
        lines.append(f"💵 ${won_week_usd:,.0f} in jobs won this week.")
    if won_this_year and (won_year_usd > won_week_usd or len(won_this_year) > len(won_this_week)):
        # the running total for the year — worth seeing every week, and the number that matters in December
        money = f"${won_year_usd:,.0f} in " if won_year_usd else ""
        lines.append(f"📅 {money}{_plural(len(won_this_year), 'job')} won so far in {lt.tm_year}.")
    if open_usd:
        lines.append(f"💼 ${open_usd:,.0f} still in play (open leads with a price).")
    if won_this_week:
        lines.append(f"🏆 You closed {_plural(len(won_this_week), 'deal')} this week. Nice.")
    lines.append(f"📥 {_plural(len(new_this_week), 'new lead')} added in the last 7 days.")
    lines.append(f"🚀 {_plural(len(advanced_this_week), 'lead')} moved forward this week.")
    if lost_this_week:
        lines.append(f"✗ {_plural(len(lost_this_week), 'lead')} said no this week — on to the next.")
    if replied:
        names = ", ".join(d.get("name", "?") for d in replied[:3])
        extra = "" if len(replied) <= 3 else f" (+{len(replied) - 3} more)"
        lines.append(f"🔥 {_plural(len(replied), 'lead')} replied — follow up now: {names}{extra}")
    if to_pitch:
        lines.append(f"✍️ {_plural(len(to_pitch), 'lead')} still waiting for a first pitch.")

    # The one thing to do next — replies beat fresh pitches beat finding new work.
    if replied:
        focus = "Follow up with the leads that replied — that's the closest money."
    elif to_pitch:
        focus = "Send a pitch to the leads waiting on one."
    elif open_leads:
        focus = "Your pitched leads are waiting — give the quiet ones a nudge."
    else:
        focus = "Pipeline's empty. Add a few people or businesses who could use your work."

    headline = (f"{_plural(len(open_leads), 'open lead')}"
                f" · {_plural(len(won_total), 'win')} all-time"
                + (f" (${won_all_usd:,.0f})" if won_all_usd else ""))
    return {
        "ok": True,
        "headline": headline,
        "lines": lines,
        "focus": focus,
        "open": len(open_leads),
        "won_total": len(won_total),
        "won_week_usd": won_week_usd, "won_all_usd": won_all_usd, "open_usd": open_usd,
        "won_year": len(won_this_year), "won_year_usd": won_year_usd,
    }


def weekly_pipeline(store: Any, now: float | None = None) -> dict:
    """On-demand weekly recap for the Money tab. Never raises."""
    now = now if now is not None else time.time()
    try:
        leads = store.leads()
    except Exception:  # noqa: BLE001
        return {"ok": False, "headline": "", "lines": [],
                "focus": "Couldn't read your pipeline right now — try again in a moment.",
                "open": 0, "won_total": 0}
    out = summarize(list(leads), now)
    try:
        out["lines"][1:1] = money_lines(store.todos(include_done=True, limit=5000), now, part_payments(store, now))
    except Exception:  # noqa: BLE001 — the invoice lines are extra; never break the recap
        pass
    return out


def part_payments(store, now: float) -> list[dict]:
    """Part-payments logged this week: [{'todo': id, 'amt': 2000.0}] (from the audit log, build 210)."""
    import json as _json
    out = []
    for a in store.audit_log(since=now - WEEK, limit=1000):
        if a.get("event") in ("money.part", "money.in"):
            try:
                d = _json.loads(a.get("detail") or "{}")
                out.append({"todo": int(d["todo"]), "amt": float(d["amt"])} if a["event"] == "money.part"
                           else {"todo": None, "amt": float(d["amt"]), "who": d.get("who", "")})
            except (ValueError, KeyError, TypeError):
                continue
    return out


def money_lines(todos: list[dict], now: float, parts: list[dict] | None = None) -> list[str]:
    """Invoices: what came in this week and what's still owed (from the 'Get paid: …' to-dos). `parts` = this
    week's part-payments, so money that came in counts the week it came in — even on invoices still open."""
    from .todochat import _AMT_IN

    def amt(t: dict) -> float:
        m = _AMT_IN.search(t.get("text") or "")
        return float(m.group(1).replace(",", "")) if m else 0.0
    inv = [t for t in todos if (t.get("text") or "").lower().startswith("get paid:")]
    paid = [t for t in inv if t.get("done") and (t.get("done_at") or 0) >= now - WEEK]
    owed = [t for t in inv if not t.get("done")]
    late = [t for t in owed if t.get("due") and t["due"] < now]
    lines = []
    direct = [p for p in (parts or []) if p["todo"] is None]  # "Bob paid 6000" with no invoice (build 273)
    parts = [p for p in (parts or []) if p["todo"] in {t.get("id") for t in inv}]
    if paid or parts or direct:
        got = sum(amt(t) for t in paid) + sum(p["amt"] for p in parts + direct)
        n = len({t.get("id") for t in paid} | {p["todo"] for p in parts})
        what = ", ".join(x for x in (_plural(n, 'invoice') if n else "",
                                      _plural(len(direct), 'other payment') if direct else "") if x)
        lines.append(f"✅ {_cash(got) + ' collected' if got else 'Paid'} this week ({what}).")
    if owed:
        due = sum(amt(t) for t in owed)
        lines.append(f"🧾 {_cash(due) + ' still owed' if due else 'Still owed'} on "
                     f"{_plural(len(owed), 'invoice')}" + (f" — {len(late)} late, chase today." if late else "."))
    return lines


def collected(store: Any, start: float, end: float) -> float:
    """Money that came in between start and end: invoices paid in full + part-payments + other payments (build 316)."""
    import json as _json
    from .todochat import _AMT_IN
    got = 0.0
    for t in store.todos(include_done=True, limit=5000):
        if (t.get("text") or "").lower().startswith("get paid:") and t.get("done") \
                and start <= (t.get("done_at") or 0) < end:
            m = _AMT_IN.search(t.get("text") or "")
            got += float(m.group(1).replace(",", "")) if m else 0.0
    for a in store.audit_log(since=start, limit=5000):
        if a.get("event") in ("money.part", "money.in") and (a.get("created") or 0) < end:
            try:
                got += float(_json.loads(a.get("detail") or "{}")["amt"])
            except (ValueError, KeyError, TypeError):
                continue
    return got


def _month_start(now: float, back: int = 0) -> float:
    t = time.localtime(now)
    y, m = t.tm_year, t.tm_mon - back
    while m < 1:
        y, m = y - 1, m + 12
    return time.mktime((y, m, 1, 0, 0, 0, 0, 0, -1))


def month_summary(store: Any, now: float | None = None, last: bool = False, numbers: bool = False):
    """'How am I doing this month?' — money in, money owed, jobs won, new leads. From the records only (build 228)."""
    import json as _json
    from .todochat import _AMT_IN
    now = now if now is not None else time.time()
    start = _month_start(now, 1 if last else 0)
    end = _month_start(now) if last else now + 1
    name = time.strftime("%B", time.localtime(start))

    def amt(t: dict) -> float:
        m = _AMT_IN.search(t.get("text") or "")
        return float(m.group(1).replace(",", "")) if m else 0.0
    try:
        todos = store.todos(include_done=True, limit=5000)  # build 332: was 2000 — a busy year got cut off
        leads = store.leads(limit=5000)
        audit = store.audit_log(since=start, limit=5000)
    except Exception:  # noqa: BLE001
        return None if numbers else "Couldn't read your money records right now — try again in a moment."
    inv = [t for t in todos if (t.get("text") or "").lower().startswith("get paid:")]
    paid = [t for t in inv if t.get("done") and start <= (t.get("done_at") or 0) < end]
    parts, direct = [], []
    for a in audit:
        if a.get("event") in ("money.part", "money.in") and (a.get("created") or 0) < end:
            try:
                (parts if a["event"] == "money.part" else direct).append(
                    float(_json.loads(a.get("detail") or "{}")["amt"]))
            except (ValueError, KeyError, TypeError):
                continue
    got = sum(amt(t) for t in paid) + sum(parts) + sum(direct)
    offs = [t for t in todos if (t.get("text") or "").lower().startswith("written off:")]  # build 404
    billed = [t for t in inv + offs if start <= (t.get("created") or 0) < end]
    lost = [t for t in offs if t.get("done") and start <= (t.get("done_at") or 0) < end]
    won = [d for d in leads if d.get("status") == "won" and start <= (d.get("updated") or 0) < end]
    new = [d for d in leads if start <= (d.get("created") or 0) < end]
    owed = [t for t in inv if not t.get("done")]
    def billed_amt(t: dict) -> float:  # a part-paid invoice's text shows what's left; add back what was paid
        m = re.search(r"\$([\d,]+(?:\.\d{1,2})?) paid so far", t.get("text") or "")
        return amt(t) + (float(m.group(1).replace(",", "")) if m else 0.0)
    try:  # build 332: money out next to money in ("spent 300 on lumber")
        spent_rows = store.expenses(start, end)
    except Exception:  # noqa: BLE001
        spent_rows = []
    spent = sum(e["amount"] for e in spent_rows)
    if numbers:  # for the brief's month wrap-up (build 230)
        return {"name": name, "collected": got, "billed": sum(billed_amt(t) for t in billed), "won": len(won),
                "new": len(new), "spent": spent}
    lines = [f"📊 {name}{' so far' if not last else ''}:"]
    bits = [b for b in (f"{_plural(len(paid), 'invoice')} paid" if paid else "",
                        _plural(len(parts), 'part-payment') if parts else "",
                        _plural(len(direct), 'other payment') if direct else "") if b]
    lines.append(f"• 💵 Collected: {_cash(got)}" + (f" ({', '.join(bits)})" if bits else " — nothing marked paid yet"))
    if spent_rows:
        kept = got - spent
        lines.append(f"• 🛒 Spent: {_cash(spent)} ({_plural(len(spent_rows), 'expense')})")
    if spent_rows and got:  # build 424: no payments logged → no "-$300 kept, more went out" (payments just weren't logged)
        lines.append(f"• 💰 Kept: {'-' if kept < 0 else ''}{_cash(abs(kept))} (collected minus spent"
                     + (" — more went out than came in" if kept < 0 else "") + ")")
    if billed:
        lines.append(f"• 🧾 Billed: {_cash(sum(billed_amt(t) for t in billed))} on {_plural(len(billed), 'invoice')}")
    if lost:  # build 404: written off — not money in, but the owner should see it
        lines.append(f"• ✖️ Written off: {_cash(sum(amt(t) for t in lost))} ({_plural(len(lost), 'invoice')} never paid)")
    if won:
        val = sum(d["value"] for d in won if isinstance(d.get("value"), (int, float)))
        lines.append(f"• 🏆 Won: {_plural(len(won), 'job')}" + (f" worth ${val:,.0f}" if val else ""))
    lines.append(f"• 📇 New leads: {len(new)}")
    if not last and owed:
        late = [t for t in owed if t.get("due") and t["due"] < now]
        lines.append(f"• ⏳ Still owed (all months): {_cash(sum(amt(t) for t in owed))} on {_plural(len(owed), 'invoice')}"
                     + (f" — {len(late)} late" if late else ""))
    if not (paid or parts or billed or won or new or spent_rows):
        lines.append("Nothing recorded yet. Tell me as it happens — “billed Ace Plumbing 4500”, "
                     "“Ace Plumbing paid”, “won Bob Smith” — and this fills in.")
    return "\n".join(lines)


def named_month(store: Any, month: int, year: int | None = None, now: float | None = None) -> str:
    """"How much did I make in December?" — the latest December that has started (this one if it's December now)."""
    now = now if now is not None else time.time()
    t = time.localtime(now)
    y = year or (t.tm_year if month <= t.tm_mon else t.tm_year - 1)
    if (y, month) > (t.tm_year, t.tm_mon):
        return f"📊 {time.strftime('%B', time.localtime(time.mktime((y, month, 1, 12, 0, 0, 0, 0, -1))))} {y} hasn't started yet."
    if (y, month) == (t.tm_year, t.tm_mon):
        return month_summary(store, now=now)
    ny, nm = (y + 1, 1) if month == 12 else (y, month + 1)
    after = time.mktime((ny, nm, 1, 12, 0, 0, 0, 0, -1))  # "last month" as seen from the 1st of the next one
    out = month_summary(store, now=after, last=True)
    return out.replace("📊 ", "📊 ", 1).replace(":\n", f" {y}:\n", 1) if y != t.tm_year else out


def year_summary(store: Any, which: Any = "this", now: float | None = None) -> str:
    """"How much did I make this year?" — month by month from the same records as the monthly numbers."""
    now = now if now is not None else time.time()
    t = time.localtime(now)
    y = t.tm_year if which == "this" else t.tm_year - 1 if which == "last" else int(which)
    if y > t.tm_year:
        return f"📊 {y} hasn't started yet."
    last_m = t.tm_mon if y == t.tm_year else 12
    rows, tot = [], {"collected": 0.0, "billed": 0.0, "won": 0, "new": 0, "spent": 0.0}
    for m in range(1, last_m + 1):
        if (y, m) == (t.tm_year, t.tm_mon):
            n = month_summary(store, now=now, numbers=True)
        else:
            ny, nm = (y + 1, 1) if m == 12 else (y, m + 1)
            n = month_summary(store, now=time.mktime((ny, nm, 1, 12, 0, 0, 0, 0, -1)), last=True, numbers=True)
        if not n:
            return "Couldn't read your money records right now — try again in a moment."
        for k in tot:
            tot[k] += n[k]
        if n["collected"] or n["billed"] or n["spent"]:
            rows.append(f"• {n['name'][:3]}: {_cash(n['collected'])} in" + (f", {_cash(n['billed'])} billed" if n["billed"] else "")
                        + (f", {_cash(n['spent'])} spent" if n["spent"] else ""))
    head = f"📊 {y}{' so far' if y == t.tm_year else ''}: {_cash(tot['collected'])} collected"
    head += f", {_cash(tot['billed'])} billed" if tot["billed"] else ""
    if tot["spent"]:
        kept = tot["collected"] - tot["spent"]
        head += f", {_cash(tot['spent'])} spent" + (f" ({'-' if kept < 0 else ''}{_cash(abs(kept))} kept)"
                                                      if tot["collected"] else "")  # build 424
    start = time.mktime((y, 1, 1, 0, 0, 0, 0, 0, -1))
    end = time.mktime((y + 1, 1, 1, 0, 0, 0, 0, 0, -1))
    try:
        won_val = sum(float(d["value"]) for d in store.leads(limit=5000) if d.get("status") == "won"
                      and d.get("value") and start <= (d.get("updated") or 0) < end)
    except Exception:  # noqa: BLE001
        won_val = 0.0
    head += (f", {tot['won']} job{'s' * (tot['won'] != 1)} won" + (f" worth ${won_val:,.0f}" if won_val else "")
             + f", {tot['new']} new lead{'s' * (tot['new'] != 1)}.")
    if not rows and y == t.tm_year and t.tm_mon == 1:
        return head + f"\nThe year just started. For {y - 1}, say “how much did I make last year”."
    if not rows:
        return head + "\nNothing marked paid or billed yet — tell me as it happens (“billed Ace Plumbing 4500”, “Ace Plumbing paid”)."
    return head + "\n" + "\n".join(rows)
