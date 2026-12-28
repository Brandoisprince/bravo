"""Build 301: "good morning", "brief me", "how's my day look?" went to the AI, which can't see your list or your
money. Now they get today's brief from your own records (without the daily question)."""
import time

import pytest

from bravo import morning, todochat as tc
from tests.test_web import wait, web  # noqa: F401


@pytest.mark.parametrize("q", ["good morning", "Good morning!", "morning", "gm", "brief me", "what's my day look like",
                               "how's my day looking", "catch me up", "what's on today", "morning, bravo",
                               "give me the rundown", "what did I miss"])
def test_asks(store, q):
    assert morning.chat_brief(q, store).startswith(("☀️ Good ", "☀️ You're up late"))


@pytest.mark.parametrize("q", ["good morning to you too, can you write a poem", "what's the brief history of rome",
                               "morning sickness remedies", "catch me up on the news", "write a brief for the client"])
def test_not_asks(store, q):
    assert morning.chat_brief(q, store) == ""


def test_has_the_day_and_no_question(store):
    tc.run(tc.parse("remind me to call the inspector today at 11:59pm"), store)
    real = time.time
    time.time = lambda: real() - 20 * 86400
    try:
        tc.run(tc.parse("billed Ace Plumbing 4500"), store)
    finally:
        time.time = real
    out = morning.chat_brief("good morning", store)
    assert "Ace Plumbing $4,500" in out and "Call the inspector" in out
    assert morning.QUESTION_PREFIX not in out


def test_through_chat(web, store):  # noqa: F811
    r = web("/api/chat", {"text": "good morning"})
    assert r.get("handled") and wait(web, r["job"])["result"].startswith(("☀️ Good ", "☀️ You're up late"))
