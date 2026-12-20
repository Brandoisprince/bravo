"""Build 131: a negated sentence must never press a TV button."""
import pytest
from bravo import commands

TVS = [{"id": "d1", "protocol": "roku", "name": "Living Room TV", "host": "192.168.0.50"}]


@pytest.mark.parametrize("text", [
    "don't turn off the tv", "dont turn the tv off", "do not turn the TV off", "never turn the tv off",
    "my tv won't turn on", "the tv doesn't turn off", "the tv didn't turn on", "don't open netflix on the tv",
    "do not mute the tv", "stop turning the tv off", "the tv is not turning on", "don’t turn off the tv",
    "tv isn't turning on", "I can't turn the tv off",
])
def test_negated_is_never_a_button(text):
    assert commands.parse(text, TVS) is None


@pytest.mark.parametrize("text,action", [
    ("I can't hear the tv", "volume_up"), ("cant hear the tv", "volume_up"),
    ("turn off the tv", "power_off"), ("open netflix on the tv", "launch"), ("mute the tv", "mute"),
])
def test_plain_commands_still_work(text, action):
    assert commands.parse(text, TVS)["action"] == action
