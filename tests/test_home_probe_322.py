"""Build 322: home probe — "set the lights to blue", "bedroom lights 50%", "run the dishwasher", "make it warmer in
here" went to the AI (which could say "Done!" with nothing sent). Typed-to-Alexa messages ("alexa turn off the
lights") now say plainly that BRAVO can't pass them on — no unofficial Alexa logins."""
import pytest

from bravo import chatfix, homechat


def parse(q):
    return homechat.parse(chatfix.tidy(q) or q)


@pytest.mark.parametrize("q", ["set the lights to blue", "bedroom lights 50%", "lights to 30 percent",
                               "make it warmer in here", "run the dishwasher", "start the washer"])
def test_changes_never_reach_the_ai(q):
    m = parse(q)
    assert m == {"ask": "change"}
    assert "didn't do anything" in homechat.reply(m, False, q)
    assert "nothing was sent" in homechat.reply(m, True, q)


@pytest.mark.parametrize("q", ["alexa turn off the lights", "Alexa, play music", "hey alexa what time is it",
                               "alexa turn off the tv", "alexa, is it raining"])
def test_alexa(q):
    m = parse(q)
    assert m == {"ask": "alexa"}
    out = homechat.reply(m, True, q)
    assert out.startswith("🗣 I can't pass things on to Alexa") and "nothing was sent" in out


@pytest.mark.parametrize("q", ["make it warmer", "make the email warmer", "set the meeting to 3", "the lights are blue",
                               "run the numbers", "washer replacement cost", "alexa ward called",
                               "alexa from the bank emailed", "echo is loud", "alexa is on"])
def test_left_alone(q):
    assert parse(q) is None
