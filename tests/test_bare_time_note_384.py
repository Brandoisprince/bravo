"""Build 384: "remind me to load the truck at 6:30" (no am/pm) was set for 6:30 PM without a word — a contractor's
6:30 is often the morning. BRAVO still reads it the same way, but now says so and how to fix it."""
import time

import pytest

from bravo import when
from tests.test_web import wait, web  # noqa: F401


@pytest.fixture
def afternoon(monkeypatch):
    t = time.mktime((2026, 12, 30, 15, 0, 0, 0, 0, -1))
    monkeypatch.setattr(time, "time", lambda: t)
    return t


@pytest.mark.parametrize("t,clock", [("load the truck at 6:30", "6:30"), ("call bob at 5", "5:00"), ("pour at 7", "7:00")])
def test_note_when_read_as_evening(afternoon, t, clock):
    d = when.due_from(t, afternoon)
    assert time.localtime(d).tm_hour >= 17
    assert when.early_hour_note(t, d) == (f" (I took {clock} as the evening. Meant the morning? Say “undo” and add it "
                                          f"again with “{clock}am”.)")


@pytest.mark.parametrize("t", ["call bob at 3", "load truck 6:30am", "dinner tonight at 6", "call at 6pm", "call at 18:00"])
def test_no_note(afternoon, t):
    assert when.early_hour_note(t, when.due_from(t, afternoon)) == ""


def test_in_chat_reply_and_repeating(web, store):
    r = wait(web, web("/api/chat", {"text": "remind me to load the truck at 6:30"})["job"])["result"]
    assert "I took 6:30 as the evening" in r and "“6:30am”" in r
    r = wait(web, web("/api/chat", {"text": "remind me every weekday at 6:30 to check the schedule"})["job"])["result"]
    assert "every weekday at 6:30 PM" in r and "I took 6:30 as the evening" in r
    r = wait(web, web("/api/chat", {"text": "remind me every weekday at 6:30am to stretch"})["job"])["result"]
    assert "6:30 AM" in r and "as the evening" not in r
