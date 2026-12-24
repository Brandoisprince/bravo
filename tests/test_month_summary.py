"""Build 228: "how am I doing this month?" / "how's business" / "how much did I make last month" — from the records."""
import time

import pytest

from bravo import recap
from bravo import todochat as tc


@pytest.mark.parametrize("s,which", [("how am I doing this month", "this"), ("how's business", "this"),
                                     ("how much did I make this month?", "this"), ("how's the month going", "this"),
                                     ("how much did I make last month", "last"), ("month so far", "this"),
                                     ("how are we doing", "this")])
def test_parse(s, which):
    assert tc.parse(s) == {"month": which}


@pytest.mark.parametrize("s", ["how am I doing", "how am I doing today", "how am i doing with my health",
                               "how much did I make on the deck job"])
def test_not_month(s):
    assert tc.parse(s) is None


def test_summary(store):
    for x in ("billed Bob Smith 4500", "billed Ace Plumbing 2000", "Ace Plumbing paid", "Bob Smith paid 1000"):
        tc.run(tc.parse(x), store)
    store.add_lead("Deck job", "")
    store.set_lead_status(store.leads()[0]["id"], "won")
    out = tc.run(tc.parse("how am I doing this month"), store)
    month = time.strftime("%B")
    assert out.startswith(f"📊 {month} so far:")
    assert "💵 Collected: $3,000 (1 invoice paid, plus 1 part-payment)" in out
    assert "🧾 Billed: $6,500 on 2 invoices" in out
    assert "🏆 Won: 1 job" in out and "📇 New leads: 1" in out
    assert "⏳ Still owed (all months): $3,500 on 1 invoice" in out


def test_empty_and_last_month(store):
    assert "Nothing recorded yet" in recap.month_summary(store)
    now = time.mktime((2027, 1, 15, 12, 0, 0, 0, 0, -1))
    assert recap.month_summary(store, now=now, last=True).startswith("📊 December:")
    assert recap.month_summary(store, now=time.mktime((2027, 1, 2, 9, 0, 0, 0, 0, -1)), last=True).startswith("📊 December:")
