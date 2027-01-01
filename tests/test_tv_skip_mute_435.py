"""Build 435: "skip ahead a bit" / "shut the tv up" went to the AI; "skip 30 seconds" now says plainly a Roku can't jump
forward a set time (no guessing)."""
import pytest

from bravo import commands
from tests.test_commands import TV


@pytest.mark.parametrize("t,action", [("fast forward a bit", "fast_forward"), ("skip ahead a little", "fast_forward"),
                                      ("shut the tv up", "mute"), ("silence the tv", "mute")])
def test_press(t, action):
    assert commands.parse(t, [TV])["action"] == action


@pytest.mark.parametrize("t", ["fast forward 30 seconds", "skip 30 seconds", "skip 2 minutes"])
def test_cant(t):
    r = commands.parse(t, [TV])
    assert "action" not in r and "can't skip ahead a set time" in r["ask"]


@pytest.mark.parametrize("t", ["shut up", "skip this song", "skip the intro"])
def test_left_alone(t):
    assert commands.parse(t, [TV]) is None


def test_no_tv():
    assert all(commands.parse(t, []) is None for t in ["skip 30 seconds", "shut the tv up", "fast forward a bit"])
