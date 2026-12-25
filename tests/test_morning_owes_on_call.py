"""Build 258: "Call Bob Smith" due today, and Bob owes you — the brief puts the number next to the call."""
import time

from bravo import morning, todochat as tc


def at(y, m, d, h, mi=0):
    return time.mktime((y, m, d, h, mi, 0, 0, 0, -1))


def _setup(store, monkeypatch):
    monkeypatch.setattr(time, "time", lambda: at(2026, 12, 1, 12))
    for t in ("billed Bob Smith 4500", "billed Deck Co 8000"):
        tc.run(tc.parse(t), store)
    tc.run(tc.parse("Bob Smith paid 2000"), store)
    monkeypatch.setattr(time, "time", lambda: at(2027, 1, 12, 9))
    for t in ("remind me to call bob smith wednesday at 9am", "remind me to order drywall wednesday at 10am",
              "remind me to email Deck Co about the railing wednesday at 2pm"):
        tc.run(tc.parse(t), store)
    monkeypatch.undo()


def test_due_call_carries_what_they_owe(store, monkeypatch):
    _setup(store, monkeypatch)
    b = morning.compose(store, now=at(2027, 1, 13, 6, 30))
    assert "Call bob smith (9:00 AM) — still owes you $2,500" in b
    assert "Email Deck Co about the railing (2:00 PM) — still owes you $8,000" in b
    assert "Order drywall (10:00 AM);" in b  # nobody named → nothing added
    assert "still owes you $2,500" in morning.spoken(b)


def test_no_partial_name_matches():
    owes = {"bob smith": 2500.0, "ace": 100.0}
    assert morning._owes_note("Call Bob Smithson", owes) == ""
    assert morning._owes_note("Replace the face plate", owes) == ""
    assert morning._owes_note("Get paid: Bob Smith $2,500", owes) == ""
    assert morning._owes_note("Call ACE back", owes) == " — still owes you $100"
