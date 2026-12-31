"""Build 415: on Jan 1, "how much did I spend this year?" / "business miles this year?" said "nothing" with no hint
that last year's numbers are a word away (the earnings answer already had one)."""
import time

from bravo import expenses, mileage

JAN1 = time.mktime((2027, 1, 1, 9, 0, 0, 0, 0, -1))
DEC = time.mktime((2026, 12, 20, 10, 0, 0, 0, 0, -1))


def test_spend_hint(store):
    store.add_expense(300, "lumber", at=DEC)
    out = expenses.run(expenses.parse("how much did i spend this year"), store, now=JAN1)
    assert "The year just started. For 2026, say “how much did I spend last year”." in out


def test_miles_hint(store):
    store.add_trip(45, "smith job", at=DEC)
    out = mileage.run(mileage.parse("how many business miles this year"), store, now=JAN1)
    assert "the year just started. For 2026, say “business miles last year”" in out


def test_no_hint_without_last_year(store):
    assert "Tell me as you go" in expenses.run(expenses.parse("how much did i spend this year"), store, now=JAN1)
    assert "Tell me after a work drive" in mileage.run(mileage.parse("my mileage"), store, now=JAN1)


def test_no_hint_in_summer(store):
    store.add_trip(45, "x", at=DEC)
    jul = time.mktime((2027, 7, 1, 9, 0, 0, 0, 0, -1))
    assert "just started" not in mileage.run(mileage.parse("my mileage"), store, now=jul)
