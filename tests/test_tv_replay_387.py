"""Build 387: "go back 10 seconds" on the TV answered "I can't skip back a set time". A Roku has a documented
InstantReplay key (the ↺ button) that jumps back a few seconds — BRAVO now presses that."""
import pytest

from bravo import commands, smarthome
from tests.test_commands import TV


def test_key_is_the_documented_one():
    assert smarthome.ROKU_KEYS["replay"] == "InstantReplay"
    assert smarthome.roku_url("192.168.1.20", "replay").endswith("/keypress/InstantReplay") \
        if hasattr(smarthome, "roku_url") else True


@pytest.mark.parametrize("t", ["go back 10 seconds", "rewind 30 seconds", "rewind a bit", "replay that", "instant replay",
                               "back up a few seconds", "jump back 30 secs", "go back 10 seconds on the tv"])
def test_replay(t):
    assert commands.parse(t, [TV])["action"] == "replay"


@pytest.mark.parametrize("t,action", [("go back", "back"), ("rewind", "rewind")])
def test_others_unchanged(t, action):
    assert commands.parse(t, [TV])["action"] == action


@pytest.mark.parametrize("t", ["repeat that", "replay the game", "repeat after me"])
def test_not_the_tv(t):
    assert commands.parse(t, [TV]) is None


def test_minutes_still_explained_and_no_tv():
    assert "can't skip back a set time" in commands.parse("rewind 5 minutes", [TV])["ask"]
    assert commands.parse("instant replay", []) is None


def test_reply_says_what_happened():
    calls = []
    r = commands.run(commands.parse("go back 10 seconds", [TV]), _http=lambda *a, **k: calls.append(a) or (200, ""),
                     _sleep=lambda s: None)
    assert "jumped back a few seconds" in r and any("InstantReplay" in str(c) for c in calls)
