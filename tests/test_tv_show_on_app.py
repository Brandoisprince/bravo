"""Build 164: "the office on Netflix" opens Netflix; rewind / fast-forward press the Roku's Rev / Fwd."""
import pytest

from bravo import commands, smarthome

TV = {"protocol": "roku", "name": "Living Room TV", "host": "192.168.0.50", "id": 1}


@pytest.mark.parametrize("text,app", [
    ("play the office on netflix on the tv", "netflix"),
    ("watch stranger things on netflix on the tv", "netflix"),
    ("watch the game on espn on the tv", "espn"),
    ("open youtube on the tv", "youtube"),
    ("put on youtube on the tv", "youtube"),
    ("open netflix on the living room tv", "netflix"),
])
def test_show_on_app_opens_the_app(text, app):
    c = commands.parse(text, [TV])
    assert c["action"] == "launch" and c["app"] == app


@pytest.mark.parametrize("text,action,rep", [
    ("rewind the tv", "rewind", 1), ("rewind the tv 3 times", "rewind", 3),
    ("fast forward the tv", "fast_forward", 1), ("tv skip ahead", "fast_forward", 1),
])
def test_rewind_and_fast_forward(text, action, rep):
    c = commands.parse(text, [TV])
    assert c["action"] == action and c["repeat"] == rep


def test_rewind_uses_the_documented_roku_keys():
    assert smarthome.ROKU_KEYS["rewind"] == "Rev" and smarthome.ROKU_KEYS["fast_forward"] == "Fwd"
    sent = []
    msg = commands.run(commands.parse("rewind the tv", [TV]), _http=lambda m, u, t: (sent.append(u), (200, ""))[1])
    assert sent == ["http://192.168.0.50:8060/keypress/Rev"] and "rewind" in msg


def test_two_things_at_once_run_both_build_389():
    assert commands.parse("turn on the tv and open netflix", [TV])["action"] == "steps"
