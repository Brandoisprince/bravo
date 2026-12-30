"""Build 388: chat couldn't press the remote's arrows at all ("press down", "go left"), and "press back", "hit ok",
"go to the home screen" went to the AI. Now they press the button — only when a TV has been added."""
import pytest

from bravo import commands
from tests.test_commands import TV
from tests.test_web import wait, web  # noqa: F401


@pytest.mark.parametrize("t,action,n", [
    ("press down", "down", 1), ("press down 3 times", "down", 3), ("press the right arrow twice", "right", 2),
    ("go up", "up", 1), ("go up 2", "up", 2), ("move left", "left", 1), ("arrow down", "down", 1),
    ("press the down button on the remote", "down", 1),
    ("press back", "back", 1), ("hit the back button", "back", 1), ("hit ok", "select", 1), ("press select", "select", 1),
    ("press home", "home", 1), ("go to the home screen", "home", 1), ("take me to the home screen", "home", 1)])
def test_buttons(t, action, n):
    r = commands.parse(t, [TV])
    assert (r["action"], r["repeat"]) == (action, n)


@pytest.mark.parametrize("t", ["prices go up", "go down to the basement", "press charges", "go left at the light"])
def test_not_the_tv(t):
    assert commands.parse(t, [TV]) is None


def test_no_tv_no_press():
    assert commands.parse("press down", []) is None


def test_volume_twice_now_counts():
    assert commands.parse("turn the tv up twice", [TV])["repeat"] == 2


def test_chat_reaches_the_tv_not_the_ai(web, store):
    from bravo import smarthome
    smarthome.add_device(store, "Living Room TV", "roku", "192.168.0.50", "")
    r = web("/api/chat", {"text": "press down 3 times"})
    assert r.get("handled")  # no real TV here: the reply is "couldn't reach" — the point is it went to the TV
    assert "Living Room TV" in wait(web, r["job"])["result"]
