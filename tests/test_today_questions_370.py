"""Build 370: "what do I have today?", "what's on today?", "what's on my plate tomorrow?" went to the AI (which can't
see your list). They answer from the to-do list now; "what's on TV today" is left alone."""
import pytest

from bravo import todochat


@pytest.mark.parametrize("t", ["what do I have today", "what have I got on today",
                               "what do I have going on today"])
def test_today(t):
    assert todochat.parse(t) == {"show": True, "due": True}


@pytest.mark.parametrize("t", ["what's on my plate tomorrow", "what am I doing tomorrow", "what do i have tomorrow"])
def test_tomorrow(t):
    assert todochat.parse(t) == {"day": "tomorrow"}


@pytest.mark.parametrize("t", ["what's on tv today", "what's on netflix today", "what's on today?"])  # 373: the brief
def test_not_the_list(t):
    assert todochat.parse(t) is None


def test_answer(store):
    store.add_todo("Call the bank")
    assert todochat.run(todochat.parse("what do I have today"), store).startswith("⏰ Nothing due today. 1 open")
