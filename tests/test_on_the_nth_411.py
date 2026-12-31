"""Build 411: "remind me on the 1st to pay rent" saved a to-do with NO due date — it never reminded. Now "on/by the
Nth" is the next time that day comes (this month if it's still ahead; skips months without a 31st)."""
import time

import pytest

from bravo import when
from tests.test_web import wait, web  # noqa: F401

NOW = time.mktime((2027, 2, 10, 10, 0, 0, 0, 0, -1))


def _d(t, now=NOW):
    d = when.due_from(t, now)
    return d and time.strftime("%Y-%m-%d %H:%M", time.localtime(d))


@pytest.mark.parametrize("t,want", [("pay rent on the 1st", "2027-03-01 09:00"),
                                    ("call the bank on the 15th", "2027-02-15 09:00"),
                                    ("file on the 31st", "2027-03-31 09:00"),
                                    ("send invoices by the 5th at 3pm", "2027-03-05 15:00"),
                                    ("call on the 10th at 4pm", "2027-02-10 16:00")])
def test_nth(t, want):
    assert _d(t) == want


@pytest.mark.parametrize("t", ["buy 2 on the 1st floor", "pay rent every month on the 1st", "paint on the 2nd coat"])
def test_not_a_date(t):
    assert _d(t) is None


def test_new_years_eve_rent():
    assert _d("pay rent on the 1st", time.mktime((2026, 12, 31, 23, 30, 0, 0, 0, -1))) == "2027-01-01 09:00"


def test_chat_gets_a_due(web, store):
    wait(web, web("/api/chat", {"text": "remind me on the 15th to call the bank"})["job"])
    t = store.todos()[0]
    assert t["due"] and time.localtime(t["due"]).tm_mday == 15
