"""Build 440: "where does Maria Garcia live", "Maria Garcia's email", "where is the Garcia job", "give me … info" went to
the AI; the card shows 📍 address and ✉️ email lines; "what's Garcia's number" asks which lead."""
import pytest

from bravo import leadchat
from tests.test_web import wait, web  # noqa: F401

L = [{"id": 1, "name": "Maria Garcia", "status": "contacted"}, {"id": 2, "name": "Ace Plumbing", "status": "new"}]


@pytest.mark.parametrize("t", ["where does maria garcia live", "where is the maria garcia job", "maria garcia's email",
                               "give me maria garcia's info", "what's maria garcia's address"])
def test_parse(t):
    assert leadchat.parse(t, L) == {"info": 1}


def test_worth_still_flagged():
    assert leadchat.parse("how much is ace plumbing worth", L) == {"info": 2, "worth": True}


def test_part_name_asks_to_look_up():
    assert leadchat.parse("what's garcia's number", L) == {
        "ask": "📇 Did you mean Maria Garcia? Say “what's Maria Garcia's number” and I'll look it up."}


@pytest.mark.parametrize("t", ["where does my mom live", "where is the bathroom", "my wife's number"])
def test_left_alone(t):
    assert leadchat.parse(t, L) is None


def test_card_lines(web, store):
    store.add_lead("Maria Garcia")
    say = lambda t: wait(web, web("/api/chat", {"text": t})["job"])["result"]  # noqa: E731
    say("Maria Garcia lives at 12 Main St")
    say("maria garcia's email is m@example.com")
    out = say("where does maria garcia live?")
    assert "📍 12 Main St" in out and "✉️ m@example.com" in out
