"""Build 424: with expenses but no payments logged, the month recap said "Kept: -$300 (… more went out than came in)"
and the year summary "(-$300 kept)" — alarming when payments just weren't logged. With payments, unchanged."""
import time

from bravo import recap
from tests.test_web import web  # noqa: F401


def test_month_no_payments(store):
    store.add_expense(300, "lumber")
    out = recap.month_summary(store)
    assert "🛒 Spent: $300" in out and "Kept" not in out and "more went out" not in out
    assert "nothing marked paid yet" in out


def test_year_no_payments(store):
    store.add_expense(300, "lumber")
    out = recap.year_summary(store, "this")
    assert "$300 spent" in out and "kept" not in out


def test_month_with_payment_keeps_line(store):
    store.add_expense(300, "lumber")
    tid = store.add_todo("Get paid: Bob $1,000 (invoiced Jan 1)", time.time())
    store.complete_todo(tid, True)
    out = recap.month_summary(store)
    assert "• 💰 Kept: $700" in out


def test_week_no_payments(web, store):
    from tests.test_web import wait
    wait(web, web("/api/chat", {"text": "spent 900 on a new saw"})["job"])
    r = wait(web, web("/api/chat", {"text": "how much did I make this week"})["job"])["result"]
    assert "🛒 $900 spent." in r and "kept" not in r
