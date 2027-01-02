"""Build 448: "is Monday a holiday?" and "what week of the year is it?" went to the AI."""
import time

import pytest

from bravo import clock

SAT = time.mktime((2027, 1, 2, 7, 43, 0, 0, 0, -1))


@pytest.mark.parametrize("t,want", [
    ("is monday a holiday", "📅 No — Monday, January 4th isn't a holiday. The next one is MLK Day (Monday, January 18th)."),
    ("is the 18th a holiday", "📅 Yes — Monday, January 18th is MLK Day."),
    ("is memorial day a holiday", "📅 Yes — Memorial Day is Monday, May 31st."),
    ("is the fourth of july a holiday", "📅 Yes — the Fourth of July is Sunday, July 4th."),
    ("what week of the year is it",
     "📅 It's still week 53 of 2026 by the standard count — week 1 of 2027 starts Monday, January 4."),
])
def test_answers(t, want):
    assert clock.answer(t, SAT) == want


def test_week_number_midyear():
    assert clock.answer("what week is it", time.mktime((2027, 3, 10, 9, 0, 0, 0, 0, -1))) == \
        "📅 It's week 10 of 2027 (weeks run Monday–Sunday)."


def test_holiday_names():
    assert clock.holiday_name(time.localtime(time.mktime((2027, 11, 25, 12, 0, 0, 0, 0, -1)))) == "Thanksgiving"
    assert clock.holiday_name(time.localtime(time.mktime((2027, 11, 26, 12, 0, 0, 0, 0, -1)))) is None
