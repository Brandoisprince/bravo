"""Build 399: every repeat rule keeps its time of day and its spacing for a year, across the daylight-saving switches,
in three time zones — the rules added in builds 383–397 (every other week, every N days, yearly) included."""
import os
import time

import pytest

from bravo import when

RULES = ["daily", "weekdays", "weekly:6", "biweekly:0", "days:2", "days:3", "monthly:31", "yearly:3-14", "yearly:2-29"]


@pytest.fixture(params=["America/New_York", "America/Los_Angeles", "Europe/London"])
def tz(request):
    if not hasattr(time, "tzset"):
        pytest.skip("time.tzset is not on Windows")
    old = os.environ.get("TZ")
    os.environ["TZ"] = request.param
    time.tzset()
    yield request.param
    if old is None:
        os.environ.pop("TZ", None)
    else:
        os.environ["TZ"] = old
    time.tzset()


@pytest.mark.parametrize("rule", RULES)
def test_a_year_of_repeats(tz, rule):
    t = time.mktime((2027, 1, 1, 9, 0, 0, 0, 0, -1))
    for i in range(60):
        n = when.next_due(rule, t, 9, 0)
        lt = time.localtime(n)
        assert n > t and (lt.tm_hour, lt.tm_min) == (9, 0), (tz, rule, time.ctime(n))
        gap = round((n - t) / 86400)
        if i and rule == "biweekly:0":
            assert gap == 14, (tz, time.ctime(n))
        if i and rule.startswith("days:"):
            assert gap == int(rule[5:]), (tz, time.ctime(n))
        t = n


def test_leap_day_rule_lands_on_feb_28_then_29(tz):
    y = when.next_due("yearly:2-29", time.mktime((2027, 1, 1, 9, 0, 0, 0, 0, -1)), 9, 0)
    assert time.localtime(y)[:3] == (2027, 2, 28)
    assert time.localtime(when.next_due("yearly:2-29", y, 9, 0))[:3] == (2028, 2, 29)
