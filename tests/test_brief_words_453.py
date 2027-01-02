"""Build 453: "anything I should know?", "what's happening today?", "fill me in" went to the AI — now today's brief."""
import pytest

from bravo import morning
from tests.test_web import wait, web  # noqa: F401


@pytest.mark.parametrize("t", ["anything i should know", "is there anything i need to know today", "fill me in",
                               "what's happening today", "bring me up to speed", "where do things stand"])
def test_match(t):
    assert morning._ASK_BRIEF.match(t)


def test_not_the_brief():
    assert not morning._ASK_BRIEF.match("anything i should know about the inspection")


def test_chat(web, store):
    r = web("/api/chat", {"text": "Anything I should know?"})
    assert r.get("handled") and wait(web, r["job"])["result"].startswith("☀️ Good ")
