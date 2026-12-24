"""Build 230: on the 1st, the brief opens the new month with last month's numbers."""
import time

from bravo import morning
from bravo import todochat as tc


def at(y, m, d, h, mi=0):
    return time.mktime((y, m, d, h, mi, 0, 0, 0, -1))


def seed(store, monkeypatch):
    dec = at(2026, 12, 10, 12)
    monkeypatch.setattr(time, "time", lambda: dec)
    for x in ("billed Bob Smith 4500", "billed Ace Plumbing 2000", "Ace Plumbing paid"):
        tc.run(tc.parse(x), store)
    store.add_lead("Deck job", "")
    store.set_lead_status(store.leads()[0]["id"], "won")
    monkeypatch.undo()


def test_first_of_month(store, monkeypatch):
    seed(store, monkeypatch)
    b = morning.compose(store, now=at(2027, 1, 1, 7, 30))
    assert ("December wrap-up: $2,000 collected, $6,500 billed, 1 job won, 1 new lead. "
            "Tap This month in Money for the detail.") in b
    assert "wrap-up" in morning.spoken(b)


def test_other_days_and_empty(store, monkeypatch):
    seed(store, monkeypatch)
    assert "wrap-up" not in morning.compose(store, now=at(2027, 1, 2, 7, 30))
    assert "wrap-up" not in morning.compose(store, now=at(2027, 1, 1, 2, 0))  # 2 AM: still last night
    assert morning.month_wrap(store, at(2027, 3, 1, 8)) == ""  # nothing in February
