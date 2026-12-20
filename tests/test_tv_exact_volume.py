"""Build 133: "set the TV volume to 10" can't be done on a Roku — say so instead of silence or a wrong press."""
import pytest
from bravo import commands

TVS = [{"id": "d1", "protocol": "roku", "name": "Living Room TV", "host": "192.168.0.50"}]


@pytest.mark.parametrize("text", [
    "set the tv volume to 10", "tv volume to 20", "put the tv volume at five", "turn the tv volume to max",
    "tv volume 15",
])
def test_exact_volume_explains(text):
    r = commands.parse(text, TVS)
    assert "ask" in r and "exact volume" in r["ask"] and "didn't press" in r["ask"]


@pytest.mark.parametrize("text,action,rep", [
    ("turn the tv up 5", "volume_up", 5), ("turn the tv down by 3", "volume_down", 3),
    ("tv volume up", "volume_up", 1),
])
def test_relative_volume_still_works(text, action, rep):
    r = commands.parse(text, TVS)
    assert r["action"] == action and r["repeat"] == rep


def test_volume_question_not_blocked():
    r = commands.parse("why is the tv volume at 10", TVS)
    assert r is None or "exact volume" not in r.get("ask", "")
