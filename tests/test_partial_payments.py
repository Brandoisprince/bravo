"""Build 209: partial payments lower what's owed instead of ticking the whole invoice off (or going to the AI)."""
import time

import pytest

from bravo import recap
from bravo import todochat as tc


def say(store, s):
    c = tc.parse(s)
    assert c, s
    return tc.run(c, store)


@pytest.mark.parametrize("s,part", [("Bob Smith paid 2000 of the 4500", 2000), ("Bob Smith paid me $2,000", 2000),
                                    ("got $500 from Bob Smith", 500), ("Bob Smith paid half", "half"),
                                    ("Bob Smith paid 1.5k so far", 1500)])
def test_parse(s, part):
    assert tc.parse(s) == {"paid": "Bob Smith", "part": part}


@pytest.mark.parametrize("s", ["my wife paid 50", "he paid 300", "I paid 500", "the client paid 2 of them"])
def test_not_partial(s):
    assert "part" not in (tc.parse(s) or {})


def test_flow(store):
    say(store, "billed Bob Smith 4500")
    assert "$2,500 still owed" in say(store, "Bob Smith paid 2000 of the 4500")
    t = store.todos()[0]
    assert not t["done"] and t["text"].startswith("Get paid: Bob Smith $2,500 (invoiced ") and \
        t["text"].endswith("; $2,000 paid so far)")
    assert "Bob Smith $2,500" in say(store, "who owes me")
    assert "$1,250 still owed" in say(store, "Bob Smith paid half")
    assert "$3,250 paid so far" in store.todos()[0]["text"]
    out = say(store, "Bob Smith paid 2000")
    assert "Paid in full" in out and "$750 more" in out
    lines = recap.money_lines(store.todos(include_done=True), time.time())
    assert lines == ["✅ $4,500 collected this week (1 invoice)."]


def test_no_total_stays_open(store):
    say(store, "billed Ace Plumbing")
    assert "stays open" in say(store, "Ace Plumbing paid 300")
    assert not store.todos()[0]["done"]


def test_exact_amount_closes(store):
    say(store, "billed Zed Co 1000")
    assert "Paid in full" in say(store, "Zed Co paid 1000") and store.todos(include_done=True)[0]["done"]
