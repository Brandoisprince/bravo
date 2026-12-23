"""Build 203: the brief at odd hours — no "Good morning" at 1 AM, and overdue items say how overdue."""
import time

from bravo import morning


def at(y, m, d, h, mi=0):
    return time.mktime((y, m, d, h, mi, 0, 0, 0, -1))


def test_greetings():
    assert morning._greeting(1) == "You're up late"
    assert morning._greeting(4) == "Good morning" and morning._greeting(13) == "Good afternoon"


def test_overdue_says_how_long(store):
    store.add_todo("Call the supplier", due=at(2026, 12, 23, 15))
    store.add_todo("Order lumber", due=at(2026, 12, 22, 15))
    store.add_todo("Pay the permit", due=at(2026, 12, 19, 9))
    b = morning.compose(store, now=at(2026, 12, 23, 20))
    assert "Pay the permit (4 days overdue)" in b and "Order lumber (a day overdue)" in b
    assert "Call the supplier (overdue since 3:00 PM)" in b


def test_late_night_brief_spoken_starts_with_greeting(store):
    store.add_todo("Order lumber", due=at(2026, 12, 22, 15))
    said = morning.spoken(morning.compose(store, now=at(2026, 12, 23, 1, 30)))
    assert said.startswith("You're up late. It's Wednesday, December 23rd.")
