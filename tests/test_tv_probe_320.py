"""Build 320: TV probe — "put the ps5 on" (input switch only), "lower the volume", "close netflix" went to the AI;
"volume 20" / "rewind 30 seconds" can't be done by a Roku as asked — now said plainly instead of guessed."""
import pytest

from bravo import chatfix, commands

TV = [{"id": 1, "name": "Living Room TV", "protocol": "roku", "host": "192.168.0.50"}]


def parse(q, devs=TV):
    return commands.parse(chatfix.tidy(q) or q, devs)


@pytest.mark.parametrize("q,action", [("put the ps5 on", "console"), ("throw the xbox on", "console"),
                                      ("lower the volume", "volume_down"), ("bring the volume down a bit", "volume_down"),
                                      ("raise the volume", "volume_up"), ("close netflix", "home"),
                                      ("exit youtube", "home"), ("get out of netflix", "home")])
def test_new_words(q, action):
    assert parse(q)["action"] == action


@pytest.mark.parametrize("q,start", [("volume 20", "🔊 A Roku can't jump to a set volume"),
                                     ("set the volume to 15", "🔊 A Roku can't jump"),
                                     ("rewind 5 minutes", "⏪ I can't skip back a set time"),
                                     ("go back 2 minutes", "⏪ I can't skip back")])  # seconds → ↺ replay (387)
def test_says_what_it_cant(q, start):
    assert parse(q)["ask"].startswith(start)


@pytest.mark.parametrize("q", ["lower the price", "close the deal", "put the kettle on", "close the garage", "volume"])
def test_not_tv(q):
    assert parse(q) is None


def test_no_tv_no_cant_message():
    assert parse("volume 20", []) is None
