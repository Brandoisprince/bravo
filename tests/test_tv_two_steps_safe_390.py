"""Build 390: build 389's two-step TV commands read everyday sentences as app names — "go home and play with the
kids" was Home + an app called "with kids", "pause it and go to the bathroom" an app called "bathroom". In a two-part
message an app must now be a real streaming app, an HDMI input or a console."""
import pytest

from bravo import commands
from tests.test_commands import TV


def steps(t):
    r = commands.parse(t, [TV])
    return [x["action"] + (":" + x["app"] if x.get("app") else "") for x in r["steps"]] \
        if r and r.get("action") == "steps" else None


@pytest.mark.parametrize("t", ["go home and play with the kids", "go back and play it again",
                               "pause it and go to the bathroom", "turn it up and play some music",
                               "go home and rest", "go back and fix the invoice", "pause and think about it",
                               "go home then call mom", "mute it and call me", "go down and get the mail"])
def test_everyday_sentences_press_nothing(t):
    assert steps(t) is None


@pytest.mark.parametrize("t,want", [("go home and open netflix", ["home", "launch:netflix"]),
                                    ("turn on the tv and switch to hdmi 2", ["power_on", "launch:hdmi 2"]),
                                    ("turn the tv on and put on disney plus", ["power_on", "launch:disney plus"]),
                                    ("turn on the tv and open prime", ["power_on", "launch:prime"])])
def test_real_apps_still_work(t, want):
    assert steps(t) == want
