"""Build 101: everyday TV phrases that used to fall through to the AI (or open the wrong thing)."""
import pytest

from bravo import commands, smarthome

TVS = [{"id": "d1", "protocol": "roku", "name": "Living Room TV", "host": "192.168.0.50"}]


@pytest.mark.parametrize("text,action,rep", [
    ("shut the tv off", "power_off", 1),
    ("shut off the tv", "power_off", 1),
    ("turn the tv down a bit", "volume_down", 1),
    ("turn the tv down a little bit", "volume_down", 1),
    ("turn the tv up a lot", "volume_up", 5),
    ("turn the tv way up", "volume_up", 5),
    ("turn the tv up 3", "volume_up", 3),
])
def test_phrases(text, action, rep):
    r = commands.parse(text, TVS)
    assert r["action"] == action and r["repeat"] == rep


def test_shut_up_is_not_power_off():
    # build 435: it means mute (harmless, undoable) — never power off
    assert commands.parse("shut the tv up", TVS)["action"] == "mute"


@pytest.mark.parametrize("text", ["turn the tv to hdmi 2", "set the tv to hdmi 2", "switch the tv to hdmi 2"])
def test_input_switch(text):
    r = commands.parse(text, TVS)
    assert r["action"] == "launch" and r["app"] == "hdmi 2"


def test_renamed_input_still_found():
    apps = [{"id": "12", "name": "Netflix", "type": "appl"},
            {"id": "tvinput.hdmi1", "name": "PlayStation", "type": "tvin"}]
    assert smarthome.match_app("hdmi 1", apps)["id"] == "tvinput.hdmi1"
    assert smarthome.match_app("hdmi 3", apps) is None
    assert smarthome.match_app("netflix", apps)["id"] == "12"


@pytest.mark.parametrize("text,action,extra", [
    ("play youtube on the tv", "launch", {"app": "youtube"}),
    ("play netflix on living room tv", "launch", {"app": "netflix"}),
    ("play the tv", "play", {}),
    ("play the movie on the tv", "play", {}),
    ("lower the tv", "volume_down", {}),
    ("raise the tv volume", "volume_up", {}),
    ("tv up", "volume_up", {}),
    ("tv down", "volume_down", {}),
    ("the tv is too loud", "volume_down", {"repeat": 3}),
    ("i cant hear the tv", "volume_up", {"repeat": 3}),
])
def test_build_114_phrases(text, action, extra):
    r = commands.parse(text, TVS)
    assert r["action"] == action
    for k, v in extra.items():
        assert r[k] == v


def test_question_about_loudness_does_nothing():
    assert commands.parse("is the tv too loud?", TVS) is None
