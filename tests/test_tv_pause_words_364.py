"""Build 364: "pause it", "hit play", "press pause", "pause the movie" went to the AI — which can't press anything and
might answer "Paused!". With a TV added they press the Roku's play/pause button now; with no TV, nothing changes."""
import pytest

from bravo import commands

D = [{"id": 1, "name": "Living Room TV", "protocol": "roku"}]


@pytest.mark.parametrize("t", ["pause it", "hit play", "press pause", "pause the movie", "resume it", "hit pause",
                               "press the play button", "pause the show"])
def test_presses_play_pause(t):
    assert commands.parse(t, D)["action"] == "play"


@pytest.mark.parametrize("t", ["pause it", "hit play", "press pause"])
def test_no_tv_no_press(t):
    assert commands.parse(t, []) is None


def test_bare_play_still_left_alone():
    assert commands.parse("play", D) is None  # one play/pause button — bare "play" during a show would pause it
