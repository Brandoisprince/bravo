"""Build 412: more ways to say a day of the month — and the ⏰ box: "the 15th at 2pm" was set for TODAY at 2pm."""
import time

import pytest

from bravo import when
from tests.test_web import wait, web  # noqa: F401

NOW = time.mktime((2027, 2, 10, 10, 0, 0, 0, 0, -1))


def _f(d):
    return d and time.strftime("%Y-%m-%d %H:%M", time.localtime(d))


@pytest.mark.parametrize("t,want", [("call on the 3rd of january", "2028-01-03 09:00"),
                                    ("call on the first", "2027-03-01 09:00"),
                                    ("pay rent on the first of the month", "2027-03-01 09:00"),
                                    ("pay by end of the month", "2027-02-28 17:00"),
                                    ("call on the 3rd of next month", "2027-03-03 09:00"),
                                    ("call on the 31st of next month", "2027-03-31 09:00")])
def test_chat_words(t, want):
    assert _f(when.due_from(t, NOW)) == want


def test_31st_of_short_next_month():
    jan = time.mktime((2027, 1, 20, 10, 0, 0, 0, 0, -1))
    assert _f(when.due_from("send it on the 31st of next month", jan)) == "2027-02-28 09:00"


@pytest.mark.parametrize("t,want", [("the 15th at 2pm", "2027-02-15 14:00"), ("the 3rd", "2027-03-03 09:00"),
                                    ("3rd", "2027-03-03 09:00"), ("first of the month", "2027-03-01 09:00"),
                                    ("end of month", "2027-02-28 17:00"), ("jan 3", "2028-01-03 09:00")])
def test_box(t, want):
    assert _f(when.due_from_box(t, NOW)) == want


@pytest.mark.parametrize("t", ["paint the first coat", "do the first thing", "the second floor needs drywall"])
def test_not_dates(t):
    assert when.due_from(t, NOW) is None


def test_box_endpoint(web, store):
    tid = store.add_todo("Call the bank", None)
    web("/api/todo/due", {"id": tid, "when": "the 15th at 2pm"})
    d = time.localtime(store.todo(tid)["due"])
    assert (d.tm_mday, d.tm_hour) == (15, 14)
