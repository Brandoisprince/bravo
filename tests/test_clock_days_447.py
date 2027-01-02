"""Build 447: "how many days till friday", "what date is next friday", "what day is the 15th", "when is memorial day",
"how many weeks until march 1" went to the AI (only "days until Christmas"-style worked)."""
import time

import pytest

from bravo import clock
from tests.test_web import wait, web  # noqa: F401

SAT = time.mktime((2027, 1, 2, 6, 43, 0, 0, 0, -1))


@pytest.mark.parametrize("t,want", [
    ("what day is the 15th", "📅 The 15th is in 13 days — Friday, January 15th."),
    ("how many days till friday", "📅 6 days until Friday (Friday, January 8th)."),
    ("what date is next friday", "📅 Friday is in 6 days — Friday, January 8th."),
    ("how many weeks until march 1", "📅 8 weeks and 2 days until March 1 (Monday, March 1st)."),
    ("when is memorial day", "📅 Memorial Day is in 149 days — Monday, May 31st."),
    ("when is thanksgiving", "📅 Thanksgiving is in 327 days — Thursday, November 25th."),
    ("how many days till saturday", "📅 Saturday is today — Saturday, January 2nd!"),
])
def test_answers(t, want):
    assert clock.answer(t, SAT) == want


def test_next_friday_on_a_friday_is_a_week_out():
    fri = time.mktime((2027, 1, 8, 10, 0, 0, 0, 0, -1))
    assert clock.answer("what date is next friday", fri) == "📅 Friday is in 7 days — Friday, January 15th."
    assert clock.answer("what date is friday", fri) == "📅 Friday is today — Friday, January 8th."


@pytest.mark.parametrize("t", ["when is the game", "when is it", "when is bob's invoice due"])
def test_not_a_date(t):
    assert clock.answer(t, SAT) == ""


def test_chat(web):
    r = web("/api/chat", {"text": "when is memorial day?"})
    assert r.get("handled") and "Memorial Day is" in wait(web, r["job"])["result"]
