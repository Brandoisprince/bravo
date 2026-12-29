"""Build 357: "remind me to call bob last friday" saved “Call bob last” due THIS Friday; "…yesterday at 3pm" saved
“Buy drywall yesterday” due today. A reminder can't be in the past — BRAVO now says so and asks when."""
import pytest

from bravo import chatfix, todochat


def run(store, t):
    c = todochat.parse(chatfix.tidy(t) or t)
    return todochat.run(c, store) if c else ""


@pytest.mark.parametrize("t,what", [
    ("remind me to buy drywall yesterday at 3pm", "buy drywall"), ("remind me to buy drywall yesterday", "buy drywall"),
    ("remind me to call bob last friday", "call bob"), ("remind me to call bob 2 days ago", "call bob"),
    ("add call bob yesterday to my list", "call bob"), ("remind me to call bob last night at 9", "call bob")])
def test_past_is_refused_with_a_way_forward(store, t, what):
    r = run(store, t)
    assert "has already passed, so I can't remind you then" in r and f"“remind me to {what} today at 3”" in r
    assert store.todos() == []


@pytest.mark.parametrize("t,saved", [
    ("remind me to ask Bob about yesterday's delivery", "Ask Bob about yesterday's delivery"),
    ("remind me to call the guy from yesterday tomorrow", "Call the guy from yesterday"),
    ("remind me to review last week tomorrow", "Review last week"),
    ("remind me to ask about last night tomorrow", "Ask about last night"),
    ("remind me to call bob friday", "Call bob")])
def test_still_added(store, t, saved):
    run(store, t)
    assert [x["text"] for x in store.todos()] == [saved]
