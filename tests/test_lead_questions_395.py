"""Build 395: "which leads are hot", "leads I haven't contacted" and "notes on Joe's Pizza" went to the AI, which
can't see the leads."""
import pytest

from bravo import leadchat
from tests.test_web import wait, web  # noqa: F401

L = [{"id": 1, "name": "joe's pizza", "status": "new"}]


@pytest.mark.parametrize("t", ["which leads are hot", "hot leads", "any warm leads", "leads i haven't contacted",
                               "who haven't i pitched yet", "new leads", "who's interested"])
def test_show(t):
    assert leadchat.parse(t, L) == {"show": True}


@pytest.mark.parametrize("t", ["notes on joe's pizza", "any notes on joe's pizza", "my notes for joe's pizza"])
def test_info(t):
    assert leadchat.parse(t, L) == {"info": 1}


@pytest.mark.parametrize("t", ["hot dogs for lunch", "who's interested in the old truck"])
def test_left_alone(t):
    assert leadchat.parse(t, L) is None


def test_chat(web, store):
    say = lambda t: wait(web, web("/api/chat", {"text": t})["job"])["result"]  # noqa: E731
    say("new lead joe's pizza")
    say("new lead smith roofing")
    say("smith roofing is interested")
    r = say("which leads are hot")
    assert "🔥 Replied — follow up now: smith roofing" in r and "Not pitched yet: joe's pizza" in r
    say("note for joe's pizza: owner is Joe, call after 2")
    assert "call after 2" in say("notes on joe's pizza")
