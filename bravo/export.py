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
    t = re.sub(r"^get paid:\s*", "", text or "", flags=re.I)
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
    inv = {t["id"]: t for t in todos if (t.get("text") or "").lower().startswith("get paid:")}
    rows: list[dict] = []
    for t in inv.values():
        if t.get("done") and start <= (t.get("done_at") or 0) < end:  # the (rest of the) invoice paid
            rows.append({"at": t["done_at"], "type": "Money in", "who": _who(t["text"]), "job": "",
                         "amount": _amt(t["text"]), "note": "invoice paid"})
        if start <= (t.get("created") or 0) < end:
            m = re.search(r"\$([\d,]+(?:\.\d{1,2})?) paid so far", t["text"])
            billed = _amt(t["text"]) + (float(m.group(1).replace(",", "")) if m else 0.0)
            rows.append({"at": t["created"], "type": "Invoice sent", "who": _who(t["text"]), "job": "",
                         "amount": billed, "note": "paid" if t.get("done") else "still owed"})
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
    rows.sort(key=lambda r: (r["at"], r["type"]))
    return rows


def year_csv(store: Any, year: int) -> dict:
    rows = year_rows(store, year)
    got = sum(r["amount"] for r in rows if r["type"] == "Money in")
    out = sum(r["amount"] for r in rows if r["type"] == "Expense")
    billed = sum(r["amount"] for r in rows if r["type"] == "Invoice sent")
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Date", "Type", "Customer / item", "Job", "Amount", "Note"])
    for r in rows:
        w.writerow([time.strftime("%Y-%m-%d", time.localtime(r["at"])), r["type"], _cell(r["who"]), _cell(r["job"]),
                    f"{r['amount']:.2f}", _cell(r["note"])])
    w.writerow([])
    w.writerow(["", "Total money in", "", "", f"{got:.2f}", ""])
    w.writerow(["", "Total expenses", "", "", f"{out:.2f}", ""])
    w.writerow(["", "Money in minus expenses", "", "", f"{got - out:.2f}", ""])
    w.writerow(["", "Total invoiced", "", "", f"{billed:.2f}", ""])
    w.writerow(["", "Made by BRAVO from what you told it — check it against your bank before filing.", "", "", "", ""])
    return {"year": year, "filename": f"bravo-money-{year}.csv", "csv": buf.getvalue(), "rows": len(rows),
            "money_in": round(got, 2), "expenses": round(out, 2), "invoiced": round(billed, 2)}
