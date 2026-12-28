"""Build 344: "any lights on?" / "which lights are on" went to the AI, which can't see the house and could guess.
They're now a local read of the home devices (or the honest "not connected yet")."""
import pytest

from tests.test_web import wait, web  # noqa: F401

ASK = ["any lights on", "Any lights on?", "which lights are on", "what lights are on", "are any doors unlocked",
       "any doors open", "which doors are unlocked right now", "are any of the lights still on"]


@pytest.mark.parametrize("t", ASK)
def test_answered_locally(web, t):
    r = web("/api/chat", {"text": t})
    assert r.get("handled"), t
    assert "aren't connected to BRAVO yet" in wait(web, r["job"])["result"]


@pytest.mark.parametrize("t", ["which lights should I buy", "any lights on sale", "what lights are on the truck",
                               "the lights cost 300"])
def test_not_home(web, t):
    r = web("/api/chat", {"text": t})
    res = wait(web, r["job"])["result"] if r.get("handled") else ""
    assert "aren't connected to BRAVO yet" not in res, t
