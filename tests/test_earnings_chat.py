"""Build 186: "how much did I make this year?" answered from the Leads list — no AI needed."""
import time

import pytest

from bravo import leadchat as lc
from tests.test_web import wait, web  # noqa: F401

NOW = time.mktime((2026, 12, 22, 10, 0, 0, 0, 0, -1))  # Tuesday
DAY = 86400


def won(store, name, value, when):
    i = store.add_lead(name)
    if value:
        store.set_lead_value(i, value)
    store.set_lead_status(i, "won")
    store.db.execute("UPDATE leads SET updated=? WHERE id=?", (when, i))
    return i


@pytest.mark.parametrize("ask,which,unit", [
    ("how much did I make this year?", "this", "year"), ("how much money have I made", None, None),
    ("what did I win this month", "this", "month"), ("how much did I earn last month", "last", "month"),
    ("what are my sales this week", "this", "week"), ("how much did I make last year?", "last", "year"),
])
def test_parse(ask, which, unit):
    assert lc.parse(ask, []) == {"earnings": True, "which": which, "unit": unit}


@pytest.mark.parametrize("ask", ["how much did I make on the Ace job", "how much did i spend this year",
                                 "how much should I charge", "what's my total"])
def test_not_earnings(ask):
    p = lc.parse(ask, [])
    assert not (p and p.get("earnings"))


def test_totals_by_period(store):
    won(store, "Ace Plumbing", 4500, NOW - 1 * DAY)                  # Monday this week
    won(store, "Bob Smith", 12000, NOW - 30 * DAY)                   # November
    won(store, "Cole Roofing", 0, NOW - 10 * DAY)                    # December, no price
    won(store, "Old Job", 8000, time.mktime((2025, 6, 1, 9, 0, 0, 0, 0, -1)))
    y = lc.earnings(store, "this", "year", NOW)
    assert y.startswith("💵 3 jobs won in 2026 so far — $16,500. Biggest: Bob Smith ($12,000).")
    assert "1 has no price yet" in y and "not your bank account" in y
    assert lc.earnings(store, "this", "month", NOW).startswith("💵 2 jobs won in December so far — $4,500.")
    assert lc.earnings(store, "last", "month", NOW).startswith("💵 1 job won in November — $12,000.")
    assert lc.earnings(store, "this", "week", NOW).startswith("💵 1 job won this week (since Monday) — $4,500.")
    assert lc.earnings(store, "last", "year", NOW).startswith("💵 1 job won in 2025 — $8,000.")
    assert "No jobs marked won" in lc.earnings(store, "last", "week", NOW)


def test_january_last_month_is_december(store):
    won(store, "Ace", 1000, time.mktime((2026, 12, 10, 9, 0, 0, 0, 0, -1)))
    jan = time.mktime((2027, 1, 5, 9, 0, 0, 0, 0, -1))
    assert lc.earnings(store, "last", "month", jan).startswith("💵 1 job won in December — $1,000.")


def test_through_chat(web, store):  # noqa: F811
    won(store, "Ace Plumbing", 4500, time.time() - 60)
    r = web("/api/chat", {"text": "how much did I make this year?"})
    assert r.get("handled")
    assert "$4,500" in wait(web, r["job"])["result"]
