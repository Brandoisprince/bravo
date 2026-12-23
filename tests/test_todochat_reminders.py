"""Build 165: more natural reminder phrasings, and "what's due today?"."""
import time

import pytest

from bravo import todochat


@pytest.mark.parametrize("text,item", [
    ("don't forget to email the inspector tomorrow", "Email the inspector tomorrow"),
    ("I need to remember to pay the electric bill friday", "Pay the electric bill friday"),
    ("remind me about the permit friday", "The permit friday"),
    ("remind me of the meeting at 3", "The meeting at 3"),
])
def test_timed_reminders_are_added(text, item):
    assert todochat.parse(text) == {"add": item}


@pytest.mark.parametrize("text", [
    "don't forget to include tax in the quote",   # an instruction for the AI's answer
    "I need to remember to breathe",
    "remind me of the price you said",
    "remind me about what we talked about",
])
def test_untimed_ones_go_to_the_ai(text):
    assert todochat.parse(text) is None


def test_added_reminder_gets_its_due_time_and_clean_text(store):
    msg = todochat.run(todochat.parse("don't forget to email the inspector tomorrow"), store)
    [t] = store.todos()
    assert t["text"] == "Email the inspector" and t["due"] and ("⏰ Due tomorrow" in msg or (time.localtime().tm_hour < 4 and "⏰ Due today" in msg))


@pytest.mark.parametrize("text", ["what's due today", "what's due", "anything due today?", "is anything due"])
def test_whats_due_parses(text):
    assert todochat.parse(text) == {"show": True, "due": True}


def test_whats_due_lists_only_due_items(store):
    store.add_todo("Call the inspector", due=time.time() - 60)
    store.add_todo("Order lumber")
    out = todochat.run({"show": True, "due": True}, store)
    assert "1 due today" in out and "Call the inspector" in out and "Order lumber" not in out


def test_nothing_due_says_so(store):
    store.add_todo("Order lumber")
    out = todochat.run({"show": True, "due": True}, store)
    assert out.startswith("⏰ Nothing due today.") and "1 open" in out
