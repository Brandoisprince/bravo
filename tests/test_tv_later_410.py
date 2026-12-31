"""Build 410: "mute the TV at midnight" pressed Mute right away (the old "can't time it" check came after Mute and
didn't know "midnight"). Any TV command with a later time now presses nothing and says so, with a reminder hint."""
import pytest

from bravo import commands
from tests.test_commands import TV
from tests.test_web import wait, web  # noqa: F401


@pytest.mark.parametrize("t", ["mute the tv at midnight", "turn off the tv in 30 minutes", "turn the tv off at 11pm",
                               "put abc on the tv tonight", "turn off the tv at 11:30", "mute the tv at noon",
                               "turn off the tv before bed", "put netflix on the tv and turn it up at noon"])
def test_later_presses_nothing(t):
    r = commands.parse(t, [TV])
    assert r == {"ask": commands.LATER_SAY}


@pytest.mark.parametrize("t,action", [("mute the tv", "mute"), ("turn on the tv", "power_on"),
                                      ("what's on the tv at 9", "status"), ("volume up 5", "volume_up")])
def test_now_still_works(t, action):
    assert commands.parse(t, [TV])["action"] == action


def test_reminder_hint_works(web, store):
    r = wait(web, web("/api/chat", {"text": "remind me at 11:59pm to mute the TV"})["job"])["result"]
    assert any(t["text"].lower().startswith("mute the tv") for t in store.todos()), r
