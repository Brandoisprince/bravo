"""A year of money as a spreadsheet (CSV) for the accountant (build 352): every payment in, every expense, every
invoice sent — the same records "how much did I make this year?" adds up, so the totals match."""
from __future__ import annotations

import csv
import io
import json
import re
import time
from typing import Any


def _amt(text: str) -> float:
    from .todochat import _AMT_IN
    m = _AMT_IN.search(text or "")
    return float(m.group(1).replace(",", "")) if m else 0.0


def _who(text: str) -> str:
    """'Get paid: Ace Plumbing $4,500 (invoiced Dec 1)' → 'Ace Plumbing'."""
    t = re.sub(r"^(?:get paid|written off):\s*", "", text or "", flags=re.I)
    return re.split(r"\s+\$|\s+\(", t, maxsplit=1)[0].strip()


def _cell(v: str) -> str:
    """Text a spreadsheet must not run as a formula (build 353): a customer name from a Google listing or anything
    typed that starts with = + - @ (or a tab / return) is shown as text, not executed by Excel or Sheets."""
    v = str(v or "")
    return "'" + v if v[:1] in ("=", "+", "-", "@", "\t", "\r") else v


def year_rows(store: Any, year: int) -> list[dict]:
    start = time.mktime((year, 1, 1, 0, 0, 0, 0, 0, -1))
    end = time.mktime((year + 1, 1, 1, 0, 0, 0, 0, 0, -1))
    todos = store.todos(include_done=True, limit=5000)
    inv = {t["id"]: t for t in todos if (t.get("text") or "").lower().startswith(("get paid:", "written off:"))}
    rows: list[dict] = []
    for t in inv.values():
        off = t["text"].lower().startswith("written off:")  # build 403: a write-off is not money in
        if off and t.get("done") and start <= (t.get("done_at") or 0) < end:
            rows.append({"at": t["done_at"], "type": "Written off", "who": _who(t["text"]), "job": "",
                         "amount": _amt(t["text"]), "note": "bad debt — never paid"})
        elif t.get("done") and start <= (t.get("done_at") or 0) < end:  # the (rest of the) invoice paid
            rows.append({"at": t["done_at"], "type": "Money in", "who": _who(t["text"]), "job": "",
                         "amount": _amt(t["text"]), "note": "invoice paid"})
        if start <= (t.get("created") or 0) < end:
            m = re.search(r"\$([\d,]+(?:\.\d{1,2})?) paid so far", t["text"])
            billed = _amt(t["text"]) + (float(m.group(1).replace(",", "")) if m else 0.0)
            rows.append({"at": t["created"], "type": "Invoice sent", "who": _who(t["text"]), "job": "",
                         "amount": billed, "note": "written off" if off else "paid" if t.get("done") else "still owed"})
    for a in store.audit_log(since=start, limit=5000):
        if a.get("event") not in ("money.part", "money.in") or (a.get("created") or 0) >= end:
            continue
        try:
            d = json.loads(a.get("detail") or "{}")
            amount = float(d["amt"])
        except (ValueError, KeyError, TypeError):
            continue
        who = d.get("who", "") if a["event"] == "money.in" else _who(inv.get(int(d.get("todo", 0)), {}).get("text", ""))
        rows.append({"at": a["created"], "type": "Money in", "who": who, "job": "", "amount": amount,
                     "note": "part payment" if a["event"] == "money.part" else "payment"})
    names = {d["id"]: d["name"] for d in store.leads()}
    for e in store.expenses(start, end):
        rows.append({"at": e["created"], "type": "Expense", "who": e["what"], "job": names.get(e.get("lead_id") or 0, ""),
                     "amount": float(e["amount"]), "note": ""})
    try:  # build 407: business miles — the miles go in the "note" column; no dollar amount (rate is the accountant's)
        trips = store.trips(start, end)
    except Exception:  # noqa: BLE001
        trips = []
    for tr in trips:
        rows.append({"at": tr["created"], "type": "Business miles", "who": tr.get("note") or "", "job": "",
                     "amount": 0.0, "note": f"{tr['miles']:g} mi", "miles": float(tr["miles"])})
    rows.sort(key=lambda r: (r["at"], r["type"]))
    return rows


def year_csv(store: Any, year: int) -> dict:
    rows = year_rows(store, year)
    got = sum(r["amount"] for r in rows if r["type"] == "Money in")
    out = sum(r["amount"] for r in rows if r["type"] == "Expense")
    billed = sum(r["amount"] for r in rows if r["type"] == "Invoice sent")
    lost = sum(r["amount"] for r in rows if r["type"] == "Written off")
    miles = round(sum(r.get("miles", 0) for r in rows), 1)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Date", "Type", "Customer / item", "Job", "Amount", "Note"])
    for r in rows:
        w.writerow([time.strftime("%Y-%m-%d", time.localtime(r["at"])), r["type"], _cell(r["who"]), _cell(r["job"]),
                    "" if "miles" in r else f"{r['amount']:.2f}", _cell(r["note"])])
    w.writerow([])
    w.writerow(["", "Total money in", "", "", f"{got:.2f}", ""])
    w.writerow(["", "Total expenses", "", "", f"{out:.2f}", ""])
    w.writerow(["", "Money in minus expenses", "", "", f"{got - out:.2f}", ""])
    w.writerow(["", "Total invoiced", "", "", f"{billed:.2f}", ""])
    if lost:
        w.writerow(["", "Total written off (bad debt)", "", "", f"{lost:.2f}", ""])
    if miles:
        w.writerow(["", "Total business miles", "", "", "", f"{miles:g} mi"])
    w.writerow(["", "Made by BRAVO from what you told it — check it against your bank before filing.", "", "", "", ""])
    return {"year": year, "filename": f"bravo-money-{year}.csv", "csv": buf.getvalue(), "rows": len(rows),
            "money_in": round(got, 2), "expenses": round(out, 2), "invoiced": round(billed, 2),
            "written_off": round(lost, 2), "miles": miles}


# build 402: "export my numbers for taxes", "I need my 2026 numbers for my accountant" — say where the button is and
# what it'll hold. BRAVO never emails or uploads it: the owner sends it on.
_YR = r"(?:20\d\d |last year'?s? |this year'?s? |year'?s? |year[- ]end |my |the |a |an )*"
_FOR = (r"(?: (?:of|for|from) (?:my )?(?:money|expenses|20\d\d|last year|this year))?"
        r"(?: (?:for|to) (?:my |the )?(?:taxes|tax time|accountant|bookkeeper|cpa|tax guy|tax lady))?"
        r"(?: (?:in|as|to|into) (?:a |an )?(?:excel|spreadsheet|csv)(?: file)?)?")
_ASK = re.compile(
    r"^(?:(?:can you |could you |please |how do i |how can i )?"
    rf"(?:(?:export|download|pull)(?: me)? {_YR}(?:numbers|books|money|expenses|spending|income|records|spreadsheet|csv)"
    rf"|(?:get|make|give|send|print)(?: me)? {_YR}(?:spreadsheet|csv|excel(?: file| sheet)?|tax (?:report|numbers|summary)"
    rf"|(?:numbers|books|records|expenses|income) (?:for|to) (?:my |the )?(?:taxes|accountant|bookkeeper|cpa)))"
    rf"{_FOR}"
    r"|i need my (?:20\d\d |last year'?s? )?(?:numbers|books|expenses|income|records) for (?:my |the )?"
    r"(?:taxes|accountant|bookkeeper|cpa)|(?:my )?tax (?:report|summary|numbers)(?: for 20\d\d)?"
    r"|export (?:to|as) (?:excel|a spreadsheet|csv))$")


def chat_answer(text: str, store: Any, now: float | None = None) -> str:
    t = re.sub(r"\s+", " ", (text or "").lower().replace("’", "'")).strip(" ?.!")
    if not _ASK.match(t):
        return ""
    now = time.time() if now is None else now
    lt = time.localtime(now)
    m = re.search(r"\b(20\d\d)\b", t)
    year = int(m.group(1)) if m and 2000 <= int(m.group(1)) <= lt.tm_year else \
        lt.tm_year if "this year" in t else lt.tm_year - 1 if ("last year" in t or lt.tm_mon <= 3) else lt.tm_year
    d = year_csv(store, year)
    rows = d.get("rows", 0)
    what = f"{rows} line{'s' * (rows != 1)}" if rows else "nothing logged yet"
    return (f"📤 Your {year} spreadsheet ({what}): 💰 Money tab → “📤 Year for my accountant”. It saves a .csv "
            f"(opens in Excel or Google Sheets) with every payment, expense and invoice, plus the totals. "
            "I never email or upload it — you send it to your accountant yourself."
            + ("" if rows else " Log money as you go (“Ace paid 2000”, “spent 300 on lumber”) and it fills in."))
