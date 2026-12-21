"""Build 160: time words that used to land on the wrong hour or leave junk in the to-do."""
import time

import pytest

from bravo import when

NOW = time.mktime((2026, 12, 21, 10, 30, 0, 0, 0, -1))  # Monday 10:30 AM


@pytest.mark.parametrize("text,said,left", [
    ("call joe tonight at 9", "today at 9:00 PM", "call joe"),
    ("call joe this evening at 7", "today at 7:00 PM", "call joe"),
    ("call at 7", "today at 7:00 PM", "call"),             # said mid-morning: tonight, not tomorrow 7 AM
    ("call at 7 tomorrow", "tomorrow at 7:00 AM", "call"),
    ("call at 11", "today at 11:00 AM", "call"),
    ("meet at 9am", "tomorrow at 9:00 AM", "meet"),       # an explicit AM is respected
    ("in half an hour call joe", "today at 11:00 AM", "call joe"),
    ("call in 2 weeks", "Jan 4 at 10:30 AM", "call"),
    ("quote due by friday", "Friday at 9:00 AM", "quote due"),
    ("call joe tomorrow evening at 6", "tomorrow at 6:00 PM", "call joe"),
])
def test_time_words(text, said, left):
    assert when.say(when.due_from(text, NOW), NOW) == said
    assert " ".join(when.strip(text).split()) == left


@pytest.mark.parametrize("text", ["order in 30 boxes", "order 2 sheets", "frame at 2 houses tonight"])
def test_counts_are_not_times(text):
    d = when.due_from(text, NOW)
    assert d is None or time.localtime(d).tm_hour == 20  # "tonight" alone is fine; never "2 o'clock"
