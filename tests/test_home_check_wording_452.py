"""Build 452: with no home devices connected, a QUESTION ("is the front door locked?") said "so I didn't do anything"
— it now says it can't check. Commands keep "nothing was done"."""
import pytest

from tests.test_web import wait, web  # noqa: F401


def _say(web, t):
    r = web("/api/chat", {"text": t})
    return wait(web, r["job"])["result"] if r.get("handled") else "→AI"


@pytest.mark.parametrize("t", ["is the front door locked", "what's the temperature inside", "is the garage open"])
def test_question(web, t):
    assert _say(web, t).startswith("I can't check that — your home devices aren't connected to BRAVO yet.")


@pytest.mark.parametrize("t", ["turn off the lights", "lock the front door"])
def test_command(web, t):
    assert _say(web, t).startswith("Your home devices aren't connected to BRAVO yet, so I didn't do anything.")
