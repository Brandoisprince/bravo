"""Build 190: "who owes me money?" + late invoices stay in the brief however late they get."""
import time

import pytest

from bravo import morning, todochat as tc
from tests.test_web import wait, web  # noqa: F401

DAY = 86400


@pytest.mark.parametrize("ask", ["who owes me money?", "who owes me", "what am I owed", "how much am I owed?",
                                 "who hasn't paid me yet", "unpaid invoices", "any outstanding invoices",
                                 "show my open invoices", "who do I need to collect from"])
def test_parse(ask):
    assert tc.parse(ask) == {"owed": True}


def test_list_and_total(store):
    tc.run({"invoice": "Bob Smith", "amount": 4500}, store)
    tc.run({"invoice": "Ace Plumbing", "amount": None}, store)
    old = next(x for x in store.todos() if "Bob" in x["text"])
    store.set_todo_due(old["id"], time.time() - 3 * DAY)          # Bob is 3 days late
    out = tc.run({"owed": True}, store)
    assert out.startswith("💵 2 open invoices — $4,500 owed, 1 late:")
    assert "• Bob Smith $4,500 (3 days late)" in out and "• Ace Plumbing (not due yet)" in out
    assert "1 without an amount" in out
    tc.run(tc.parse("Bob Smith paid"), store)
    tc.run(tc.parse("Ace Plumbing paid"), store)
    assert tc.run({"owed": True}, store).startswith("💵 Nobody owes you")


def test_brief_keeps_very_late_invoices(store, monkeypatch):
    from bravo import clock
    monkeypatch.setattr(clock, "next_holiday", lambda now: None)  # real clock: on a holiday the wording softens
    tc.run({"invoice": "Bob Smith", "amount": 4500}, store)
    t = store.todos()[0]
    store.set_todo_due(t["id"], time.time() - 30 * DAY)          # a month late: past the to-do week window
    b = morning.compose(store)
    assert "Unpaid: Bob Smith $4,500 (30 days late)" in b
    assert "Due today: Get paid" not in b                        # not listed twice
    assert "Quiet night" not in b
    assert "Bob Smith $4,500" in morning.spoken(b)               # read aloud, near the top


def test_through_chat(web, store):  # noqa: F811
    out = wait(web, web("/api/chat", {"text": "who owes me money?"})["job"])["result"]
    assert out.startswith("💵 Nobody owes you")


def at(y, m, d, h, mi=0):
    return time.mktime((y, m, d, h, mi, 0, 0, 0, -1))


@pytest.mark.parametrize("due,now,want", [
    (at(2026, 1, 5, 9), at(2026, 1, 5, 15), "due today"),          # hours past the time, same day
    (at(2026, 1, 5, 9), at(2026, 1, 6, 0, 5), "1 day late"),       # just after midnight
    (at(2026, 1, 5, 9), at(2026, 1, 6, 23, 53), "1 day late"),     # late evening next day (said "2 days")
    (at(2026, 1, 5, 9), at(2026, 1, 8, 8), "3 days late"),
    (at(2026, 1, 5, 9), at(2026, 1, 5, 8), "not due yet"),
    (at(2026, 3, 1, 9), at(2026, 3, 10, 9), "9 days late"),        # across the spring clock change
    (at(2026, 12, 31, 9), at(2027, 1, 1, 0, 30), "1 day late"),    # across New Year
])
def test_calendar_days_late(due, now, want):
    inv = {"who": "Bob Smith", "amount": 4500.0, "due": due}
    assert tc.owed_line(inv, now) == f"Bob Smith $4,500 ({want})"


def test_brief_uses_calendar_days(store):
    tc.run({"invoice": "Bob Smith", "amount": 4500}, store)
    t = store.todos()[0]
    store.set_todo_due(t["id"], at(2026, 1, 5, 9))
    assert "Unpaid: Bob Smith $4,500 (1 day late)" in morning.compose(store, now=at(2026, 1, 6, 23, 53))
