"""Weekly pipeline recap — a plain-language summary of where your money stands.

Reads the leads pipeline and says, in everyday words, what moved this week and what to chase next.
Pure and defensive: the summary core takes plain data so it's easy to test, and the public entry
point never raises (a recap must never crash the Money tab).
"""
from __future__ import annotations

import time
from typing import Any

WEEK = 7 * 24 * 3600

_OPEN = ("new", "contacted", "replied")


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
        leads = store.leads(limit=1000)
    except Exception:  # noqa: BLE001
        return {"ok": False, "headline": "", "lines": [],
                "focus": "Couldn't read your pipeline right now — try again in a moment.",
                "open": 0, "won_total": 0}
    out = summarize(list(leads), now)
    try:
        out["lines"][1:1] = money_lines(store.todos(include_done=True, limit=1000), now, part_payments(store, now))
    except Exception:  # noqa: BLE001 — the invoice lines are extra; never break the recap
        pass
    return out


def part_payments(store, now: float) -> list[dict]:
    """Part-payments logged this week: [{'todo': id, 'amt': 2000.0}] (from the audit log, build 210)."""
    import json as _json
    out = []
    for a in store.audit_log(since=now - WEEK, limit=1000):
        if a.get("event") == "money.part":
            try:
                d = _json.loads(a.get("detail") or "{}")
                out.append({"todo": int(d["todo"]), "amt": float(d["amt"])})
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
    parts = [p for p in (parts or []) if p["todo"] in {t.get("id") for t in inv}]
    if paid or parts:
        got = sum(amt(t) for t in paid) + sum(p["amt"] for p in parts)
        n = len({t.get("id") for t in paid} | {p["todo"] for p in parts})
        lines.append(f"✅ {'$' + format(got, ',.0f') + ' collected' if got else 'Paid'} this week "
                     f"({_plural(n, 'invoice')}).")
    if owed:
        due = sum(amt(t) for t in owed)
        lines.append(f"🧾 {'$' + format(due, ',.0f') + ' still owed' if due else 'Still owed'} on "
                     f"{_plural(len(owed), 'invoice')}" + (f" — {len(late)} late, chase today." if late else "."))
    return lines
