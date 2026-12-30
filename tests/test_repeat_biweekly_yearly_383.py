"""Build 383: "every other monday" made a one-off to-do called "Call the bank every other", "every year on march 1"
one called "Renew my license every year", and "every 2 weeks remind me…" / "remind me on the 1st of every month…" went
to the AI. Now: real every-other-week and yearly repeats, and both phrasings work."""
import time

import pytest

from bravo import todochat, when
from tests.test_web import wait, web  # noqa: F401

NOW = time.mktime((2026, 12, 30, 15, 0, 0, 0, 0, -1))  # a Wednesday afternoon


@pytest.mark.parametrize("t,rule,rest", [
    ("call the bank every other monday", "biweekly:0", "call the bank"),
    ("change the blade every 2 weeks", "biweekly:2", "change the blade"),
    ("payroll biweekly", "biweekly:2", "payroll"),
    ("renew my license every year on march 1", "yearly:3-1", "renew my license"),
    ("renew every march 1st", "yearly:3-1", "renew"),
    ("pay rent on the 1st of every month", "monthly:1", "pay rent"),
    ("send invoices every monday", "weekly:0", "send invoices")])
def test_rules(t, rule, rest):
    assert when.repeat_from(t, NOW) == (rule, rest)


def test_every_other_week_dates():
    first = when.next_due("biweekly:0", NOW, 9, 0, first=True)
    second = when.next_due("biweekly:0", first, 9, 0)
    assert time.localtime(first)[:3] == (2027, 1, 4) and time.localtime(second)[:3] == (2027, 1, 18)
    assert time.localtime(when.next_due("biweekly:0", second, 9, 0))[:3] == (2027, 2, 1)


def test_yearly_dates():
    y = when.next_due("yearly:3-1", NOW, 9, 0)
    assert time.localtime(y)[:4] == (2027, 3, 1, 9) and time.localtime(when.next_due("yearly:3-1", y, 9, 0))[:3] == (2028, 3, 1)
    assert when.repeat_label("biweekly:0") == "every other Monday"
    assert when.repeat_label("yearly:3-1") == "every year on March 1"


@pytest.mark.parametrize("t", ["remind me every other monday to call the bank", "every 2 weeks remind me to change the blade",
                               "remind me on the 1st of every month to pay rent",
                               "remind me every year on march 1 to renew my license"])
def test_parse_adds(t):
    assert todochat.parse(t).get("add")


def test_through_chat(web, store):
    r = wait(web, web("/api/chat", {"text": "remind me every other monday to call the bank"})["job"])["result"]
    assert r.startswith("🔁 Added “Call the bank” — every other Monday at 9:00 AM.")
    t = store.todos()[0]
    assert t["text"] == "Call the bank" and t["repeat"] == "biweekly:0"
    r = wait(web, web("/api/chat", {"text": "remind me every year on march 1 to renew my license"})["job"])["result"]
    assert "every year on March 1" in r and store.todos()[0]["repeat"] == "yearly:3-1"
