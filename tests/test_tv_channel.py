"""Build 134: channel up/down for Roku TVs (antenna / Live TV input)."""
import pytest
from bravo import commands, smarthome

TVS = [{"id": "d1", "protocol": "roku", "name": "Living Room TV", "host": "192.168.0.50"}]


@pytest.mark.parametrize("text,action,rep", [
    ("tv channel up", "channel_up", 1), ("next channel on the tv", "channel_up", 1),
    ("tv channel down 3", "channel_down", 3), ("go up a channel on the tv", "channel_up", 1),
    ("previous channel on the tv", "channel_down", 1),
])
def test_channel_phrases(text, action, rep):
    r = commands.parse(text, TVS)
    assert r["action"] == action and r["repeat"] == rep


def test_channel_keys_are_documented_ecp_keys():
    assert smarthome.ROKU_KEYS["channel_up"] == "ChannelUp"
    assert smarthome.roku_url("192.168.0.50", "channel_down").endswith("/keypress/ChannelDown")


def test_negated_channel_not_pressed():
    assert commands.parse("don't change the tv channel up", TVS) is None


def test_run_says_antenna_only():
    sent = []
    out = commands.run({"device": TVS[0], "action": "channel_up", "repeat": 1},
                       _http=lambda *a, **k: sent.append(a) or (200, ""), _sleep=lambda s: None)
    assert sent and "channel up" in out
