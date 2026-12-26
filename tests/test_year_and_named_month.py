"""Build 291: on New Year's morning "how much did I make in December / this year / last year / in 2026?" went to
the AI (it can't see your books). Now from the records. Also: the spoken brief read "Still unpaid." alone — the
shortening cut inside the heading "Still unpaid, for after the holiday:"."""
import time

import pytest

from bravo import morning, recap, todochat as tc


def at(ts, fn):
    real = time.time
    time.time = lambda: ts
    try:
        return fn()
    finally:
        time.time = real


@pytest.fixture
def books(store):
    dec = lambda d: time.mktime((2026, 12, d, 10, 0, 0, 0, 0, -1))  # noqa: E731
    for n in ("Bob Smith", "Ace Plumbing", "Jane Doe"):
        store.add_lead(n)
    at(dec(3), lambda: tc.run(tc.parse("billed Bob Smith 12,000.50"), store))
    at(dec(5), lambda: tc.run(tc.parse("billed Ace Plumbing 4500"), store))
    at(dec(10), lambda: tc.run(tc.parse("Bob Smith paid 12000.50"), store))
    at(dec(12), lambda: tc.run(tc.parse("Jane Doe paid 800"), store))
    return store


NY = time.mktime((2027, 1, 1, 7, 0, 0, 0, 0, -1))


@pytest.mark.parametrize("q,cmd", [("how much did I make in December", {"month_of": 12, "year": None}),
                                   ("what did I bring in during november", {"month_of": 11, "year": None}),
                                   ("how much did I make in march 2026", {"month_of": 3, "year": 2026}),
                                   ("how much did I make this year", {"year_of": "this"}),
                                   ("how much did I make last year", {"year_of": "last"}),
                                   ("how much did I make in 2026", {"year_of": 2026})])
def test_parse(q, cmd):
    assert tc.parse(q) == cmd


def test_answers_on_new_years_morning(books):
    dec = at(NY, lambda: tc.run(tc.parse("how much did I make in December"), books))
    assert dec.startswith("📊 December 2026:\n• 💵 Collected: $12,800.50")
    yr = at(NY, lambda: tc.run(tc.parse("how much did I make last year"), books))
    assert yr.startswith("📊 2026: $12,800.50 collected, $16,500.50 billed") and "• Dec: $12,800.50 in" in yr
    this = at(NY, lambda: tc.run(tc.parse("how much did I make this year"), books))
    assert "how much did I make last year" in this


def test_spoken_keeps_the_unpaid_names():
    p = "Still unpaid, for after the holiday: Ace Plumbing $4,500 (13 days late); Bob $200 (2 days late)."
    short = morning._shorten(p, 90)
    assert short.startswith("Still unpaid, for after the holiday: Ace Plumbing") and short != "Still unpaid."
    assert morning._shorten(p, 50) == ""  # too short to say anything useful → skip, never "Still unpaid."


def test_future_month():
    assert "hasn't started yet" in recap.named_month(None, 5, 2030, now=NY)
