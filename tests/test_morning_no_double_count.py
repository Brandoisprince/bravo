"""Build 216: "To chase today: … 7 to-dos" counted invoices (already under "Unpaid:") and today's/overdue
to-dos (already under "Due today:") a second time. Now it's only what isn't listed above."""
import time

from bravo import morning
from bravo import todochat as tc


def at(y, m, d, h, mi=0):
    return time.mktime((y, m, d, h, mi, 0, 0, 0, -1))


def test_counts_only_the_rest(store):
    for x in ("billed Bob Smith 4500", "billed Zed Co 1200"):
        tc.run(tc.parse(x), store)
    store.add_todo("Order lumber", due=at(2026, 12, 22, 15))
    store.add_todo("Call the inspector", due=at(2026, 12, 23, 15))
    store.add_todo("Buy screws")
    store.add_todo("Quote the deck", due=at(2026, 12, 28, 9))
    b = morning.compose(store, now=at(2026, 12, 23, 7))
    assert "To chase today: 2 more to-dos on your list." in b
    assert "Due today: Order lumber (a day overdue); Call the inspector (3:00 PM)." in b


def test_plain_count_when_nothing_listed_above(store):
    store.add_todo("Buy screws")
    assert "To chase today: 1 to-do on your list." in morning.compose(store, now=at(2026, 12, 23, 7))


def test_no_line_when_everything_is_listed_above(store):
    tc.run(tc.parse("billed Bob Smith 4500"), store)
    store.add_todo("Order lumber", due=at(2026, 12, 23, 15))
    assert "To chase today" not in morning.compose(store, now=at(2026, 12, 23, 7))
