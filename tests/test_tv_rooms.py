"""Build 187: a TV named by room. "too loud in the break room" never touches the home TV; "the TV in the
kitchen" picks Kitchen TV; "what's on TV tonight?" is about shows, not the TV's status."""
import pytest

from bravo import commands, smarthome


@pytest.fixture
def one(store):
    smarthome.add_device(store, "Living Room TV", "roku", "192.168.0.50", "")
    return smarthome.list_devices(store)


@pytest.mark.parametrize("text", ["the TV is too loud in the break room", "turn off the tv at the office",
                                  "turn off the TV at mom's house", "mute the tv in the kitchen",
                                  "what's on tv tonight", "what's on TV tomorrow?", "what's on tv this weekend"])
def test_not_for_the_home_tv(one, text):
    assert commands.parse(text, one) is None


@pytest.mark.parametrize("text,action", [("the tv is too loud", "volume_down"),
                                         ("turn off the tv in the living room", "power_off"),
                                         ("what's on the tv", "status"), ("is the tv on", "status"),
                                         ("living room tv volume up", "volume_up")])
def test_still_works(one, text, action):
    assert commands.parse(text, one)["action"] == action


def test_room_picks_the_tv(store):
    smarthome.add_device(store, "Living Room TV", "roku", "192.168.0.50", "")
    smarthome.add_device(store, "Kitchen TV", "roku", "192.168.0.51", "")
    devs = smarthome.list_devices(store)
    assert commands.parse("mute the tv in the kitchen", devs)["device"]["name"] == "Kitchen TV"
    assert commands.parse("turn off the tv in the living room", devs)["device"]["name"] == "Living Room TV"
    assert "ask" in commands.parse("mute the tv", devs)                     # still asks which
    assert commands.parse("mute the tv in the garage", devs) is None        # neither
