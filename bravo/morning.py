"""Morning brief: what happened while you slept, in under a minute of reading (or listening).

Built straight from memory, with no AI call, so it costs nothing, never fails because a
brain is down, and never invents anything. BRAVO_MORNING_AT=07:30 makes it ready at that
time each day; BRAVO_MORNING_SPEAK=on also reads it aloud on the PC.
"""
from __future__ import annotations

import os
import random
import re
import time

from .store import Store

QUESTIONS = [
    "What's the one thing that would make today a win?",
    "What are you avoiding that would take 20 minutes?",
    "Who would be glad to hear from you today?",
    "What did you learn yesterday that you could use today?",
    "If you could only finish one thing today, which one?",
    "What would you build if you knew nobody would copy it for a year?",
    "What's something you believe that most people around you don't?",
]


def at() -> str:
    """The time of day the brief is due, as HH:MM, or "" when it's off."""
    v = os.environ.get("BRAVO_MORNING_AT", "07:30").strip()
    if v.lower() in ("", "off", "no", "0"):
        return ""
    try:
        h, m = (int(x) for x in v.split(":"))
        return f"{h:02d}:{m:02d}" if 0 <= h < 24 and 0 <= m < 60 else "07:30"
    except ValueError:
        return "07:30"


def speak_on_pc() -> bool:
    return os.environ.get("BRAVO_MORNING_SPEAK", "off").strip().lower() in ("on", "1", "yes", "true")


def _overdue(due: float, now: float) -> str:
    """'overdue since 3:00 PM' (today) / 'a day overdue' / '3 days overdue' — not just 'overdue'."""
    from .todochat import late_days
    n = late_days(due, now) or 0
    if n == 0:
        lt = time.localtime(due)
        return f"overdue since {lt.tm_hour % 12 or 12}:{lt.tm_min:02d} {'AM' if lt.tm_hour < 12 else 'PM'}"
    return "a day overdue" if n == 1 else f"{n} days overdue"


def _unpaid_line(late_inv: list[dict], now: float) -> str:
    """One invoice: 'Unpaid: Bob Smith $4,500 (1 day late).' Several: a total first, and the lateness said once
    when it's the same for all — read aloud, '(3 days late)' three times in a row is noise."""
    from .todochat import late_days, owed_line
    tail = " Say “<name> paid” when it comes in."
    # most overdue first, and the biggest first among equally late — that's the one to chase
    late_inv = sorted(late_inv, key=lambda x: (-(late_days(x.get("due"), now) or 0), -(x.get("amount") or 0)))
    if len(late_inv) == 1:
        return "Unpaid: " + owed_line(late_inv[0], now) + "." + tail
    total = sum(x.get("amount") or 0 for x in late_inv)
    head = f"Unpaid: {_cash(total) + ' from ' if total else ''}{len(late_inv)} customers"
    whens = [owed_line(x, now).rsplit(" (", 1) for x in late_inv]
    shown = whens[:4]
    more = f"; and {len(whens) - 4} more" if len(whens) > 4 else ""
    if len({w[1] for w in whens}) == 1:
        return f"{head}, all {whens[0][1].rstrip(')')} — " + "; ".join(w[0] for w in shown) + more + "." + tail
    return f"{head} — " + "; ".join(f"{w[0]} ({w[1]}" for w in shown) + more + "." + tail


def _greeting(hour: int) -> str:
    if hour < 4:
        return "You're up late"  # 12–4 AM: "Good morning" sounds like a glitch
    return "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"


_DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
_MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September",
           "October", "November", "December")


def _ordinal(n: int) -> str:
    return f"{n}{'th' if 11 <= n % 100 <= 13 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def spoken_date(lt: time.struct_time) -> str:
    """'Friday, December 8th' — reads naturally aloud (no 'zero eight'), same on any PC language."""
    return f"{_DAYS[lt.tm_wday]}, {_MONTHS[lt.tm_mon - 1]} {_ordinal(lt.tm_mday)}"


def compose(store: Store, pc_line: str = "", now: float | None = None, hours: float = 16) -> str:
    """The brief, as plain sentences that also sound right read aloud."""
    now = now or time.time()
    since = now - hours * 3600
    lt = time.localtime(now)
    parts = [f"{_greeting(lt.tm_hour)}. It's {spoken_date(lt)}."]
    hol = None
    try:
        from .clock import next_holiday
        hol = next_holiday(now)
    except Exception:  # noqa: BLE001 — optional
        pass
    if hol:
        name, n = hol
        parts[0] += (" " + {"Christmas": "Merry Christmas!", "New Year's Day": "Happy New Year!"}.get(
                         name, f"Happy {name.replace('the ', '')}!") if n == 0 else
                     f" {name[:1].upper() + name[1:]} is tomorrow." if n == 1 else f" {n} days to {name}.")

    try:  # build 375: today's weather, once the owner has told BRAVO their town
        from .weather import brief_line
        wx = brief_line(store)
    except Exception:  # noqa: BLE001 — optional
        wx = ""
    if wx:
        parts.append(wx)

    thoughts = store._all("SELECT title FROM memory WHERE kind='thought' AND created>=? ORDER BY id DESC LIMIT 3", since)
    if thoughts:
        parts.append(f"Overnight I had {len(thoughts)} thought{'s' * (len(thoughts) > 1)}. The latest: "
                     + "; ".join(t["title"] for t in thoughts) + ".")
    found = store._all("SELECT title FROM memory WHERE kind IN ('finding','decision') AND created>=? "
                       "ORDER BY id DESC LIMIT 3", since)
    if found:
        parts.append("New findings: " + "; ".join(f["title"] for f in found) + ".")
    done = store._all("SELECT text FROM objectives WHERE status='done' AND updated>=? ORDER BY id DESC LIMIT 3", since)
    if done:
        parts.append("Finished: " + "; ".join(d["text"][:80] for d in done) + ".")
    running = store._all("SELECT text FROM objectives WHERE status IN ('open','running') LIMIT 3")
    if running:
        parts.append("Still working on: " + "; ".join(r["text"][:80] for r in running) + ".")
    alerts = store._all("SELECT title FROM memory WHERE kind='alert' AND created>=? ORDER BY id DESC LIMIT 3", since)
    if alerts:
        parts.append("Security: " + "; ".join(a["title"] for a in alerts) + ". Details in PC, Security watch.")
    car = car_line(store, now)
    if car:
        parts.append(car)
    waiting = store.approvals()
    if waiting:
        n = len(waiting)
        parts.append(f"{n} thing{'s' * (n > 1)} waiting for your OK in Approvals.")
    try:  # to-dos with a due time today (or overdue this week)
        lt0 = time.localtime(now)
        end = time.mktime((lt0.tm_year, lt0.tm_mon, lt0.tm_mday, 23, 59, 59, 0, 0, -1))
        due = store.due_todos(now=now, within=end - now)
    except Exception:  # noqa: BLE001 — optional line
        due = []
    try:  # unpaid invoices past due — however late (the to-do window above stops at a week)
        from .todochat import open_invoices, owed_line
        late_inv = sorted((x for x in open_invoices(store) if (x["due"] or now) < now), key=lambda x: x["due"])
    except Exception:  # noqa: BLE001
        late_inv = []
    if late_inv:
        late_ids = {x["id"] for x in late_inv}
        due = [d for d in due if d["id"] not in late_ids]
        line = _unpaid_line(late_inv, now)
        if hol and hol[1] == 0:  # on the holiday: the list stays, the push to chase doesn't
            line = line.replace("Unpaid: ", "Still unpaid, for after the holiday: ", 1).replace(
                " Say “<name> paid” when it comes in.", "")
        parts.append(line)
    jobs = job_cost_line(store)  # build 356: a job whose costs passed (or nearly passed) its price
    if jobs:
        parts.append(jobs)
    if due:
        from . import when
        owes = _owed_by_name(store)
        parts.append("Due today: " + "; ".join(
            f"{d['text']} ({_overdue(d['due'], now) if d['due'] < now - 3600 else when.say(d['due'], now).replace('today at ', '')})"
            + _owes_note(d["text"], owes)
            for d in due[:4]) + "." + (f" Plus {len(due) - 4} more — see the ✅ To-do tab." if len(due) > 4 else ""))
    money = money_nudge(store, now)
    if money and hol and hol[1] >= 1:
        try:  # customers vanish over a holiday: say so while there's still a working day left to reach them
            waiting_on = [r for r in store.leads() if r["status"] in ("contacted", "replied")]
        except Exception:  # noqa: BLE001
            waiting_on = []
        if waiting_on:
            money += f" People go quiet over {hol[0]} — reach them before then."
    if money and hol and hol[1] == 0 and money.startswith("To chase today: "):
        # the holiday itself: don't tell the owner to chase customers on Christmas morning
        money = "When you're back at it: " + money[len("To chase today: "):]
    if money:
        parts.append(money)
    if lt.tm_mday == 1 and lt.tm_hour >= LATE_NIGHT_END_HOUR:  # month wrap-up, once, on the morning of the 1st
        wrap = month_wrap(store, now)
        if wrap:
            parts.append(wrap)
        if lt.tm_mon == 1:  # build 417: New Year's morning — the whole year, from the accountant spreadsheet's numbers
            yw = year_wrap(store, lt.tm_year - 1)
            if yw:
                parts.append(yw)
    if not (thoughts or found or done or running or waiting or alerts):
        # only "quiet" about BRAVO's own overnight work — never "nothing new" above a due to-do or a hot lead
        quiet = ("Nothing new from me overnight." if (due or money or late_inv) else "Quiet night: nothing new.")
        parts.insert(1, quiet + ("" if hol and hol[1] == 0 else
                                 " Turn on free thinking in the Mind tab and I'll have something for you tomorrow."))
    if pc_line:
        parts.append(pc_line)
    parts.append("Question for you: " + random.Random(int(now // 86400)).choice(QUESTIONS))
    return "\n\n".join(parts)


def job_cost_line(store: Store) -> str:
    """'Job costs: Bob Smith is $1,080 over its $8,000 price.' — jobs (not lost) whose logged costs are past 90%."""
    try:
        costs = store.job_costs()
        leads = {d["id"]: d for d in store.leads() if d.get("status") != "lost"}
    except Exception:  # noqa: BLE001
        return ""
    over, close = [], []
    for lid, spent in costs.items():
        d = leads.get(lid)
        v = float((d or {}).get("value") or 0)
        if not d or v <= 0:
            continue
        if spent > v:
            over.append((spent - v, f"{d['name']} is {_cash(spent - v)} over its {_cash(v)} price"))
        elif spent >= 0.9 * v:
            close.append((v - spent, f"{d['name']} has {_cash(v - spent)} left of {_cash(v)}"))
    if not (over or close):
        return ""
    bits = [b for _, b in sorted(over, reverse=True)] + [b for _, b in sorted(close)]
    return "Job costs: " + "; ".join(bits[:3]) + "."


def car_line(store: Store, now: float | None = None) -> str:
    """"Before you drive: Truck — front right tire low (26 psi)." Only when something needs a look (build 272).
    Read-only, from the same readings and permission switches as the Car tab; never raises."""
    try:
        from . import automotive as au, carchat
        out = []
        for v in au.vehicles(store)[:3]:
            st = au.status(store, v["id"], now=now)
            warn = carchat.heads_up(st.get("readings") or {}) if st.get("ok") else []
            if warn:
                out.append(f"{v['name']}" + (" (test car)" if st.get("simulated") else "") + " — " + "; ".join(warn))
        return ("Before you drive: " + ". ".join(out) + ".") if out else ""
    except Exception:  # noqa: BLE001 — the brief never fails because of the car
        return ""


LATE_NIGHT_END_HOUR = 4  # before 4 AM it's still "last night", not the new month's morning


def _cash(v: float) -> str:
    from .todochat import _cash as c
    return c(v)


def month_wrap(store: Store, now: float) -> str:
    """'November wrap-up: $12,400 collected, $15,000 billed, 3 jobs won, 7 new leads.' — or '' if nothing happened."""
    try:
        from . import recap
        n = recap.month_summary(store, now=now, last=True, numbers=True)
    except Exception:  # noqa: BLE001 — extra line; never break the brief
        return ""
    if not n or not (n["collected"] or n["billed"] or n["won"] or n["new"] or n.get("spent")):
        return ""
    bits = [f"{_cash(n['collected'])} collected" if n["collected"] else "no payments logged"]
    if n.get("spent") and not n["collected"]:  # build 418
        bits.append(f"{_cash(n['spent'])} spent")
    elif n.get("spent"):  # build 333: money out too, and what was left
        kept = n["collected"] - n["spent"]
        bits.append(f"{_cash(n['spent'])} spent (" + (f"{_cash(-kept)} more out than in" if kept < 0
                                                         else f"{_cash(kept)} kept") + ")")
    if n["billed"]:
        bits.append(f"{_cash(n['billed'])} billed")
    if n["won"]:
        bits.append(f"{n['won']} job{'s' * (n['won'] != 1)} won")
    if n["new"]:
        bits.append(f"{n['new']} new lead{'s' * (n['new'] != 1)}")
    return f"{n['name']} wrap-up: " + ", ".join(bits) + ". Tap This month in Money for the detail."


def year_wrap(store: Store, year: int) -> str:
    """'🎉 2026 in one line: $48,000 collected, $12,300 spent, 1,240 business miles…' — or '' if nothing was recorded."""
    try:
        from . import export
        d = export.year_csv(store, year)
    except Exception:  # noqa: BLE001 — extra line; never break the brief
        return ""
    if not (d["money_in"] or d["expenses"] or d["invoiced"] or d.get("miles")):
        return ""
    bits = [f"{_cash(d['money_in'])} collected" if d["money_in"] else "no payments logged"]
    if d["expenses"] and not d["money_in"]:  # build 418: not "$12,300 more out than in" — payments just weren't logged
        bits.append(f"{_cash(d['expenses'])} spent")
    elif d["expenses"]:
        kept = d["money_in"] - d["expenses"]
        bits.append(f"{_cash(d['expenses'])} spent (" + (f"{_cash(-kept)} more out than in" if kept < 0
                                                         else f"{_cash(kept)} kept") + ")")
    if d["invoiced"]:
        bits.append(f"{_cash(d['invoiced'])} billed")
    if d.get("written_off"):
        bits.append(f"{_cash(d['written_off'])} written off")
    if d.get("miles"):
        bits.append(f"{d['miles']:,.1f}".replace(".0", "") + " business miles")
    return (f"🎉 {year} in one line: " + ", ".join(bits) + f". Say “how was {year}?” for the month by month, "
            "and 💰 Money → 📤 Year for my accountant has the spreadsheet.")


FOLLOW_UP_DAYS = 3  # same rule as the Leads list's "⏰ time to follow up"


def _tagged(lead: dict) -> str:
    v = lead.get("value") or 0
    return f"{lead['name']} (${v:,.0f})" if v > 0 else lead["name"]


def money_nudge(store: Store, now: float | None = None) -> str:
    """A short money-to-chase line for today: leads to follow up and open tasks. '' if nothing."""
    try:
        counts = store.lead_counts()
        lt = time.localtime(now or time.time())
        eod = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 23, 59, 59, 0, 0, -1))
        all_todos = store.todos()
        # invoices have their own "Unpaid:" line and today's/overdue ones are in "Due today:" — don't count twice
        rest = [t for t in all_todos if not t["text"].lower().startswith("get paid:")
                and not (t.get("due") and t["due"] <= eod)]
        todos = len(rest)
        listed = len(rest) < len(all_todos)
        cutoff = (now or time.time()) - FOLLOW_UP_DAYS * 86400
        leads = store.leads()
        # lead with the one that matters most: the longest wait, the biggest job that answered
        stale = [_tagged(r) for r in sorted(
            (r for r in leads if r["status"] == "contacted" and (r["updated"] or 0) <= cutoff),
            key=lambda r: (r["updated"] or 0))]
        replied = [_tagged(r) for r in sorted(
            (r for r in leads if r["status"] == "replied"),
            key=lambda r: (-(r.get("value") or 0), -(r["updated"] or 0)))]
    except Exception:  # noqa: BLE001  — a brief must never fail on an optional line
        return ""
    bits = []
    if stale:
        who = stale[0] if len(stale) == 1 else f"{stale[0]} and {len(stale) - 1} more"
        bits.append(f"no reply yet from {who} after {FOLLOW_UP_DAYS}+ days — send a follow-up")
    if replied:  # name them: "Ace Plumbing replied" is something you can act on, "1 lead" isn't
        who = replied[0] if len(replied) == 1 else f"{replied[0]} and {len(replied) - 1} more"
        bits.append(f"{who} replied — follow up")
    if counts.get("new"):
        n = counts["new"]
        bits.append(f"{n} new lead{'s' * (n > 1)} to pitch")
    if todos:
        bits.append(f"{todos}{' more' if listed else ''} to-do{'s' * (todos > 1)} on your list")
    return "To chase today: " + ", ".join(bits) + "." if bits else ""


def pc_line() -> str:
    """One spoken-friendly sentence about the PC, or "" when that can't be read."""
    try:
        from . import pc
        s = pc.status(top=0)
        bits = []
        if s.get("disk_free_gb") is not None:
            bits.append(f"{s['disk_free_gb']:.0f} gigabytes free on the disk")
        if s.get("ram_pct") is not None:
            bits.append(f"memory {s['ram_pct']:.0f} percent used")
        return ("Your PC: " + ", ".join(bits) + ".") if bits else ""
    except Exception:  # noqa: BLE001
        return ""


def latest(store: Store) -> dict | None:
    return store._one("SELECT id, title, body, created FROM memory WHERE kind='brief' ORDER BY id DESC LIMIT 1")


def due(store: Store, now: float | None = None) -> bool:
    """True once a day, at or after the chosen time, if today's brief isn't made yet."""
    when = at()
    if not when:
        return False
    now = now or time.time()
    lt = time.localtime(now)
    if time.strftime("%H:%M", lt) < when:
        return False
    last = latest(store)
    return not last or not last["title"].endswith(time.strftime("%Y-%m-%d", lt))


def make(store: Store, now: float | None = None) -> str:
    text = compose(store, pc_line(), now=now)
    store.remember("brief", "Morning brief " + time.strftime("%Y-%m-%d", time.localtime(now or time.time())),
                   text, tags="morning", source="bravo")
    return text


# ---------- speaking the brief out loud: short, at a sensible hour, never a quiz ----------
SPEAK_WINDOW_H = 3  # only read it aloud within 3 hours of the chosen time — never late at night
QUESTION_PREFIX = "Question for you: "


def question_of(text: str) -> str:
    """The day's question from a brief ('' if none) — shown on the phone with an answer box."""
    for line in (text or "").splitlines():
        if line.startswith(QUESTION_PREFIX):
            return line[len(QUESTION_PREFIX):].strip()
    return ""


def speak_when() -> str:
    """'anytime' (default — the owner is happy for BRAVO to talk whenever) or 'morning'
    (only within SPEAK_WINDOW_H hours of the chosen time)."""
    v = os.environ.get("BRAVO_SPEAK_WHEN", "anytime").strip().lower()
    return "morning" if v == "morning" else "anytime"


def may_speak(now: float | None = None) -> bool:
    """Whether the brief may be read aloud now: any time, or only shortly after the chosen time."""
    when = at()
    if not when or not speak_on_pc():
        return False
    if speak_when() == "anytime":
        return True
    lt = time.localtime(now or time.time())
    h, m = (int(x) for x in when.split(":"))
    minutes_since = (lt.tm_hour * 60 + lt.tm_min) - (h * 60 + m)
    return 0 <= minutes_since <= SPEAK_WINDOW_H * 60


def spoken(text: str, limit: int = 380) -> str:
    """What the PC says out loud: the news, then today's question WITH where to answer it (asked
    with no way to reply, it just sounds like the PC is quizzing you), then where the rest is."""
    keep = [p.strip() for p in (text or "").split("\n\n")
            if p.strip() and not p.strip().startswith(QUESTION_PREFIX)]
    q = question_of(text)
    ask = (f" Today's question: {q} Answer in the Brief tab on your phone if you like — "
           "or just think about it.") if q and len(q) < 160 else ""
    tail = ask + " The full brief is in the Brief tab."
    out = ""
    for p in sorted(keep, key=_speak_rank):   # what you must act on first; a long line is skipped,
        rank = _speak_rank(p)                 # not allowed to silence everything after it
        p = _say(p)
        if len(out) + len(p) + 1 + len(tail) > limit and rank < 9:
            # a line you must act on (money, due, security) is never dropped for today's question:
            # read it shorter — its first clauses — and give up the question first if needed
            for room_tail in (tail, " The full brief is in the Brief tab."):
                short = _shorten(p, limit - len(out) - 1 - len(room_tail))
                if short:
                    p, tail = short, room_tail
                    break
        if len(out) + len(p) + 1 + len(tail) > limit:
            continue
        out = (out + " " + p).strip()
    return (out + tail).strip()


def _shorten(p: str, room: int) -> str:
    """'To chase today: A replied — follow up, 2 to-dos. People go quiet…' cut to whole clauses that fit."""
    if len(p) <= room:
        return p
    first = p.split(". ")[0].rstrip(".")
    # never cut inside the heading: "Still unpaid, for after the holiday: Ace $4,500" must not become
    # "Still unpaid." (build 291) — clauses are counted only after the "Heading: " part
    head, sep, body = first.partition(": ")
    if not sep:
        head, body = "", first
    joint = "; " if "; " in body else ", "  # "Ace $4,500 (13 days late); Bob $200 …" → read the first ones
    clauses = body.split(joint)
    total = len(clauses)
    while clauses:
        left = total - len(clauses)
        # build 303: a cut list says so — "Ace $4,500; Bob $12,000" alone sounded like ALL who owe you
        more = f"; and {left} more" if left and joint == "; " else ""
        cut = (head + sep if sep else "") + joint.join(clauses) + more + "."
        if len(cut) <= room:
            return cut
        clauses.pop()
    return ""


# Read-aloud order: greeting, security, approvals, money, then the rest in their written order.
def _owed_by_name(store) -> dict:  # noqa: ANN001
    """{customer name (lower case): open invoice total} — so "Call Bob Smith" can say Bob still owes you."""
    try:
        from .todochat import open_invoices
        out: dict = {}
        for x in open_invoices(store):
            k = " ".join(str(x.get("who", "")).split()).lower()
            if len(k) >= 3 and x.get("amount"):
                out[k] = out.get(k, 0) + float(x["amount"])
        return out
    except Exception:  # noqa: BLE001
        return {}


def _owes_note(text: str, owes: dict) -> str:
    """" — still owes you $2,500" when a due to-do names a customer with an open invoice (build 258)."""
    low = " ".join(text.split()).lower()
    if low.startswith("get paid:"):
        return ""
    for who, amt in sorted(owes.items(), key=lambda kv: -len(kv[0])):  # longest name first
        if re.search(r"(?<![a-z0-9])" + re.escape(who) + r"(?![a-z0-9])", low):
            from .todochat import _cash
            return f" — still owes you {_cash(amt)}"
    return ""


_RANK = (("Good ", 0), ("Security:", 1), ("Weather:", 1), ("Before you drive:", 1), ("Unpaid:", 2), ("Still unpaid, for after", 4), ("Due today:", 2), ("Job costs:", 2), ("waiting for your OK", 2), ("To chase today", 3), ("When you're back at it", 4), (" wrap-up: ", 3), (" in one line: ", 3))


def _speak_rank(p: str) -> int:
    if p.startswith(("Good ", "You're up late")):
        return 0  # only the greeting — not "Finished: Good news from the supplier"
    return next((r for k, r in _RANK[1:] if k in p), 9)


def _say(p: str) -> str:
    """Text that sounds right aloud: '3+ days' → '3 days or more'."""
    p = p.replace(" Say “<name> paid” when it comes in.", "")  # a typing hint — read aloud it came out garbled
    p = re.sub(r"(\d+)\+ (\w+)", r"\1 \2 or more", p)
    p = re.sub(r" \((\d{1,2}(?::\d\d)?) ?(AM|PM)\)", r" at \1 \2", p)  # "Call the supplier (9:00 AM)" → "… at 9 AM"
    p = re.sub(r"\b(\d{1,2}):00 (AM|PM)\b", r"\1 \2", p)          # "9:00 AM" is read "nine oh-oh"; "9 AM" isn't
    # build 334: "2x4s" was read "two ex four ess", "@ city hall" "at sign city hall", "-$400" "dash dollar 400"
    p = re.sub(r"\b(\d+)\s?x\s?(\d+)(s?)\b", r"\1 by \2\3", p)
    p = re.sub(r"\s@\s?", " at ", p)
    p = re.sub(r"(?<![\w$])-\$(\d)", r"minus $\1", p)
    p = p.replace(" Tap This month in Money for the detail.", " The detail is in the Money tab.")
    p = re.sub(r" Say “how was \d{4}\?” for the month by month, and .*? has the spreadsheet\.", " The detail is in the Money tab.", p)
    p = p.replace("🎉 ", "").replace(" in one line: ", ", the whole year: ")  # build 418
    p = re.sub(r"(-?\d+)\s?°\s?[FC]\b", r"\1 degrees", p)  # build 380: "52°F" could be read "52 degree sign F"
    p = re.sub(r"\b(\d+) mph\b", r"\1 miles an hour", p)
    p = re.sub(r"[*_`#>]+", "", p)                       # markdown marks would be read out
    p = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]", "", p)  # so would emoji names
    return re.sub(r"  +", " ", p).strip()


# build 301: "good morning" / "brief me" / "how's my day look?" in chat → today's brief from your own records
_ASK_BRIEF = re.compile(r"^(?:(?:hey|ok|okay|so) )?(?:bravo[, ]+)?(?:good ?morning|morning|mornin'?|gm|brief me|"
                        r"(?:give me |read me |what'?s |show me )?(?:my |the |today'?s |this morning'?s )?(?:morning |daily )?(?:brief|briefing|rundown|run ?down)|(?:morning|daily) report|"
                        r"(?:what'?s|how'?s|what does) (?:my |the )?day (?:look(?:ing)?|like|look like)(?: like)?(?: today)?|"
                        r"what'?s (?:on|up) (?:for )?today|catch me up|what did i miss|"
                        # build 453: "anything I should know?", "what's happening today?", "fill me in"
                        r"(?:is there )?anything i (?:should|need to|ought to) know(?: about)?(?: today)?|"
                        r"what(?:'?s| is) (?:happening|going on) today|fill me in|bring me up to speed|"
                        r"what do i (?:have|need to do|got) today|where do things stand)(?:,? bravo)?[?!.]*$")


def chat_brief(text: str, store: Store, now: float | None = None) -> str:
    """The brief, minus the daily question (that's for the morning screen), or '' if this isn't asking for it."""
    t = " ".join((text or "").lower().replace("’", "'").split())
    if not _ASK_BRIEF.match(t):
        return ""
    try:
        body = compose(store, now=now)
    except Exception:  # noqa: BLE001
        return ""
    keep = [p for p in body.split("\n\n") if p.strip() and not p.strip().startswith(QUESTION_PREFIX)]
    return "☀️ " + "\n\n".join(keep)
