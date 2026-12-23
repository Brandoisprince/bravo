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


def test_brief_keeps_very_late_invoices(store):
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


def test_hours_late_counts_as_a_day(store):
    """Build 200: 15 hours overdue read 'not due yet' under 'Unpaid:' (days were rounded down)."""
    tc.run({"invoice": "Bob Smith", "amount": 4500}, store)
    t = store.todos()[0]
    store.set_todo_due(t["id"], time.time() - 15 * 3600)
    assert "Bob Smith $4,500 (1 day late)" in tc.run({"owed": True}, store)
    assert "Unpaid: Bob Smith $4,500 (1 day late)" in morning.compose(store)
