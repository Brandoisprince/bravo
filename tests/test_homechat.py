"""Build 206: home-device words in chat get an honest fixed reply — never the AI (which could say "Done!")."""
import pytest

from bravo import homechat
from tests.test_web import wait, web  # noqa: F401

YES = ["turn off the lights", "can you turn the heat up", "is the garage door closed", "unlock the front door",
       "lights off", "please close the garage", "set the thermostat to 70", "turn on the kitchen lights",
       "are the lights on", "did I lock the front door", "hey bravo, turn off all the lights",
       "dim the living room lamp", "lock the door", "turn the lights off at 10", "is the porch light on?"]
NO = ["turn off the tv", "lock the truck", "remind me to fix the door", "how much to install a light",
      "quote for a garage door", "replace the front door at the Smith job", "is it going to rain", "turn it up",
      "close the deal with Bob", "open youtube", "the door guy called", "set a reminder", "start my truck",
      "stop", "is the client happy", "is the door guy coming", "is the camera guy here today",
      "pause", "volume up", "what's the weather like tomorrow", "turn off the lights when you leave is good advice"]


@pytest.mark.parametrize("s", YES)
def test_caught(s):
    assert homechat.parse(s)


@pytest.mark.parametrize("s", NO)
def test_left_alone(s):
    assert homechat.parse(s) is None


def test_replies_never_claim_success():
    for m in ({"ask": "change"}, {"ask": "check"}):
        for conn in (True, False):
            r = homechat.reply(m, conn).lower()
            assert "done" not in r and ("nothing was sent" in r or "didn't do" in r or "don't check" in r or "can't check" in r)  # 452


def test_chat_route_skips_the_ai(web):  # noqa: F811
    r = web("/api/chat", {"text": "turn off the lights"})
    assert r["handled"]
    out = wait(web, r["job"])["result"]
    assert "aren't connected to BRAVO yet, so I didn't do anything" in out
