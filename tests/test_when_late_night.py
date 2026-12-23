"""Build 202: due times said at awkward hours. 'tomorrow' at 12:30 AM = the day that's starting; 'tonight' at
11:50 PM / 'this morning' at 2 PM = due now (not hours in the past); 'end of day' = 5 PM."""
import time

import pytest

from bravo import when


def at(y, m, d, h, mi=0):
    return time.mktime((y, m, d, h, mi, 0, 0, 0, -1))


@pytest.mark.parametrize("now,text,due", [
    (at(2026, 12, 23, 0, 30), "call Bob tomorrow", at(2026, 12, 23, 9)),
    (at(2026, 12, 23, 3, 59), "call Bob tomorrow at 9", at(2026, 12, 23, 9)),
    (at(2026, 12, 23, 4, 0), "call Bob tomorrow", at(2026, 12, 24, 9)),
    (at(2026, 12, 23, 22, 0), "call Bob tomorrow", at(2026, 12, 24, 9)),
    (at(2026, 12, 31, 22, 0), "call Bob tomorrow", at(2027, 1, 1, 9)),
    (at(2026, 12, 23, 10, 0), "call Bob end of day", at(2026, 12, 23, 17)),
    (at(2026, 12, 23, 18, 0), "call Bob by end of day", at(2026, 12, 24, 17)),
    (at(2026, 12, 23, 10, 0), "send the quote eod", at(2026, 12, 23, 17)),
    (at(2026, 12, 23, 10, 0), "send the quote by friday end of day", at(2026, 12, 25, 17)),
    (at(2026, 12, 23, 10, 0), "call Bob tonight", at(2026, 12, 23, 20)),
])
def test_due(now, text, due):
    assert when.due_from(text, now=now) == due


@pytest.mark.parametrize("now,text", [(at(2026, 12, 23, 23, 50), "call Bob tonight"),
                                      (at(2026, 12, 23, 14, 0), "call Bob this morning"),
                                      (at(2026, 12, 23, 21, 0), "call Bob this afternoon")])
def test_passed_daypart_is_due_now_not_in_the_past(now, text):
    d = when.due_from(text, now=now)
    assert now < d <= now + 120


def test_late_night_reply_says_today():
    now = at(2026, 12, 23, 0, 30)
    assert when.say(when.due_from("call Bob tomorrow", now=now), now) == "today at 9:00 AM"


def test_strip_eod():
    assert when.strip("send the quote by end of day") == "send the quote"
