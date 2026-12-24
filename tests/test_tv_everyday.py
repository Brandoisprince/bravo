"""Build 231: "it's too loud", "I can't hear it", "stop the TV" (asks: pause or off?)."""
import pytest

from bravo import commands

TV = [{"id": 1, "name": "Living Room TV", "protocol": "roku", "host": "x"}]


@pytest.mark.parametrize("s,action", [("it's too loud", "volume_down"), ("too loud", "volume_down"),
                                      ("that's way too loud", "volume_down"), ("the tv is too loud", "volume_down"),
                                      ("it's too quiet", "volume_up"), ("I can't hear it", "volume_up")])
def test_volume_feelings(s, action):
    c = commands.parse(s, TV)
    assert c["action"] == action and c["device"]["id"] == 1 and c["repeat"] >= 3


@pytest.mark.parametrize("s", ["my music is too loud", "the neighbors are too loud", "it's too loud in here",
                               "stop talking about tv", "stop it"])
def test_left_alone(s):
    assert commands.parse(s, TV) is None


def test_no_tv_no_press():
    assert commands.parse("it's too loud", []) is None


@pytest.mark.parametrize("s", ["stop the tv", "stop the living room tv"])
def test_stop_asks(s):
    c = commands.parse(s, TV)
    assert "Pause it or turn it off?" in c["ask"] and "action" not in c
