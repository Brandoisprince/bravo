"""Build 237: the spoken brief says "at 9 AM" (not "(9:00 AM)"), and late invoices go biggest-first."""
import time

from bravo import morning
from bravo import todochat as tc


def test_say_times():
    s = morning._say("Due today: Call the supplier (9:00 AM); Pick up permits (2:30 PM). Overdue since 3:00 PM.")
    assert s == "Due today: Call the supplier at 9 AM; Pick up permits at 2:30 PM. Overdue since 3 PM."


def test_unpaid_biggest_first(store, monkeypatch):
    base = time.mktime((2027, 1, 4, 9, 0, 0, 0, 0, -1))
    monkeypatch.setattr(time, "time", lambda: base - 20 * 86400)
    for x in ("billed Bay Builders 800", "billed Ace Plumbing 12000", "billed Bob Smith 4500"):
        tc.run(tc.parse(x), store)
    monkeypatch.undo()
    b = morning.compose(store, now=base)
    assert "Ace Plumbing $12,000; Bob Smith $4,500; Bay Builders $800." in b
    said = morning.spoken(b)
    assert "(" not in said.split("Unpaid:")[1].split(".")[0]
