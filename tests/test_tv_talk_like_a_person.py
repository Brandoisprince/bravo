"""Build 294: everyday TV talk went to the AI — "put ESPN on", "throw on YouTube", "make it louder", "mute it",
"what's playing", "put the TV on". "Put the game on" asks which app (BRAVO doesn't guess). Everyday
sentences that aren't about the TV ("put the kettle on", "crank the heat") are left alone."""
import pytest

from bravo import commands, smarthome
from tests.test_web import wait, web  # noqa: F401

TV = [{"id": 1, "name": "Living Room TV", "protocol": "roku", "host": "192.168.0.50"}]


@pytest.mark.parametrize("q,action,extra", [
    ("put espn on", "launch", {"app": "espn"}), ("throw on youtube", "launch", {"app": "youtube"}),
    ("put on netflix", "launch", {"app": "netflix"}), ("put hulu on the tv", "launch", {"app": "hulu"}),
    ("put the tv on", "power_on", {}), ("make it louder", "volume_up", {}), ("make it a bit quieter", "volume_down", {}),
    ("crank it up", "volume_up", {"repeat": 3}), ("quiet down the tv", "volume_down", {}), ("mute it", "mute", {}),
    ("what's playing", "status", {})])
def test_everyday(q, action, extra):
    c = commands.parse(q, TV)
    assert c and c.get("action") == action, c
    for k, v in extra.items():
        assert c[k] == v


@pytest.mark.parametrize("q", ["put the game on", "put on the game", "turn on the game", "put the fight on"])
def test_game_asks_which_app(q):
    assert commands.parse(q, TV)["ask"].startswith("Which app has the game")


@pytest.mark.parametrize("q", ["what's on", "what's on today", "put the kettle on", "put my boots on", "play golf",
                               "make it work", "put the heat on", "crank the heat", "put the game on my calendar",
                               "mute my phone", "throw on a load of laundry"])
def test_not_the_tv(q):
    assert commands.parse(q, TV) is None


def test_bare_play_is_not_pressed():  # one play/pause button: "play" mid-show would pause it
    assert commands.parse("play", TV) is None


def test_no_tv_no_game_question():
    assert commands.parse("put the game on", []) is None


@pytest.mark.parametrize("q", ["put espn on", "make it louder", "put the game on", "mute it"])
def test_through_chat(web, store, monkeypatch, q):  # noqa: F811
    smarthome.add_device(store, "Living Room TV", "roku", "192.168.0.50", "")
    r = web("/api/chat", {"text": q})
    assert r.get("handled") or r.get("reply") or r.get("ask"), r
    assert not store.todos()
