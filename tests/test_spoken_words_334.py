"""Build 334: the spoken brief read "2x4s" as "two ex four ess", "@ city hall" as "at sign", "-$400" as "dash dollar",
and told a listener to "Tap This month in Money"."""
import time

import pytest

from bravo import morning


@pytest.mark.parametrize("raw,said", [
    ("Order 2x4s for the Smith deck", "Order 2 by 4s for the Smith deck"),
    ("Buy 4 x 8 sheets", "Buy 4 by 8 sheets"),
    ("Pick up permits @ city hall", "Pick up permits at city hall"),
    ("Kept: -$900", "Kept: minus $900"),
    ("1 new lead. Tap This month in Money for the detail.", "1 new lead. The detail is in the Money tab."),
    ("email bob@site.com", "email bob@site.com"),
    ("Hours 9-5", "Hours 9-5"),
])
def test_say(raw, said):
    assert morning._say(raw) == said


def test_wrap_more_out_than_in(store):
    lt = time.localtime()
    first = time.mktime((lt.tm_year, lt.tm_mon, 1, 12, 0, 0, 0, 0, -1))
    store.add_expense(1650, "lumber", first - 5 * 86400)
    out = morning.month_wrap(store, time.time())
    assert "$1,650 spent" in out and "-$" not in out  # build 418: no payments logged → no "more out than in"
