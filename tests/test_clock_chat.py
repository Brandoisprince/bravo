"""Build 120: time/date questions answered by the PC clock (no AI); honest 'no brain' message."""
import time

import pytest

from bravo import clock
from tests.test_web import web, wait  # noqa: F401

NOON = time.mktime((2026, 12, 19, 16, 5, 0, 0, 0, -1))


@pytest.mark.parametrize("text", ["what time is it", "What time is it?", "bravo, what time is it", "time please"])
def test_time(text):
    assert clock.answer(text, NOON) == "🕒 It's 4:05 PM — Saturday, December 19th."


@pytest.mark.parametrize("text", ["what's the date", "what day is it", "What's today's date?"])
def test_date(text):
    assert clock.answer(text, NOON).startswith("📅 Today is Saturday, December 19th, 2026.")


@pytest.mark.parametrize("text", ["what time is it in Tokyo", "what time is my meeting",
                                  "what date should I start the job", "write me a poem about time"])
def test_other_questions_go_to_the_ai(text):
    assert clock.answer(text, NOON) == ""


def test_chat_answers_time_without_a_brain(web):
    r = web("/api/chat", {"text": "what time is it?"})
    assert r["handled"]


@pytest.mark.parametrize("text", ["help", "Help!", "commands", "what can I say without a brain?"])
def test_help_lists_no_ai_commands(text):
    out = clock.help_answer(text)
    assert "no AI needed" in out and "remind me to" in out and "new lead:" in out


def test_help_does_not_catch_real_questions():
    assert clock.help_answer("help me write an estimate") == ""


def test_no_brain_starter_chips_are_no_ai_commands():
    from bravo import web as w
    assert '(noBrain?[["What can I say without a brain?","chat"]' in w.PAGE
