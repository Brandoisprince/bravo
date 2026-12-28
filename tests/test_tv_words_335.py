"""Build 335: "play netflix", "i want to watch netflix", "let's watch youtube" and "what is playing" went to the AI
while "open youtube" / "what's on the tv" worked."""
import pytest

from bravo import commands, expenses, prospect, todochat

TV = [{"id": 1, "name": "Living Room TV", "protocol": "roku", "host": "192.168.1.50", "kind": "tv"}]


@pytest.mark.parametrize("t,app", [("play netflix", "netflix"), ("play youtube", "youtube"),
                                   ("i want to watch netflix", "netflix"), ("let's watch youtube", "youtube"),
                                   ("can you put on hulu", "hulu"), ("please open disney plus", "disney plus"),
                                   ("i wanna watch youtube on the tv", "youtube")])
def test_launch(t, app):
    c = commands.parse(t, TV)
    assert c["action"] == "launch" and c["app"] == app
    assert not todochat.parse(t) and not expenses.parse(t) and not prospect.chat_parse(t)  # nothing grabs it first


@pytest.mark.parametrize("t", ["what is playing", "what's playing", "what is playing on the tv"])
def test_status(t):
    assert commands.parse(t, TV)["action"] == "status"


@pytest.mark.parametrize("t", ["play the news", "play music", "what's on tv tonight", "what is on my list",
                               "i want to watch the game", "what's on"])
def test_not_tv_commands(t):
    assert commands.parse(t, TV) is None
