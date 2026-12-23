"""Build 207: a message that is just a remote button ("pause", "volume up 3") goes to the owner's TV."""
import pytest

from bravo import commands as c

ONE = [{"id": 1, "name": "Living Room TV", "protocol": "roku", "host": "x"}]
TWO = ONE + [{"id": 2, "name": "Bedroom TV", "protocol": "roku", "host": "y"}]


@pytest.mark.parametrize("s,action,rep", [
    ("pause", "play", 1), ("resume", "play", 1), ("mute", "mute", 1), ("volume up", "volume_up", 1),
    ("volume down 3", "volume_down", 3), ("louder", "volume_up", 1), ("quieter", "volume_down", 1),
    ("rewind", "rewind", 1), ("fast forward", "fast_forward", 1), ("go home", "home", 1),
    ("go back", "back", 1), ("please pause", "play", 1), ("Pause.", "play", 1)])
def test_one_tv(s, action, rep):
    r = c.parse(s, ONE)
    assert r["device"]["id"] == 1 and r["action"] == action and r["repeat"] == rep


def test_two_tvs_asks_which():
    assert "Which TV" in c.parse("pause", TWO)["ask"]


def test_no_tv_goes_to_the_ai():
    assert c.parse("pause", []) is None


@pytest.mark.parametrize("s", ["turn it off", "off", "stop", "pause the project", "play some music",
                               "go home early", "i need to go back to the job", "volume up the heat", "play"])
def test_not_bare_buttons(s):
    assert c.parse(s, ONE) is None
