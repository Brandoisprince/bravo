"""Build 302: "thanks" went to the AI just to hear "you're welcome". Now answered at once. "ok"/"yes" still go to
the AI — they're often the answer to a question it just asked."""
import pytest

from bravo import clock
from tests.test_web import web  # noqa: F401


@pytest.mark.parametrize("q", ["thanks", "Thanks!", "thank you", "thx", "ty", "cheers", "appreciate it",
                               "thanks bravo", "ok thanks", "great, thank you so much", "thanks again", "Thank you 🙏"])
def test_thanks(q):
    assert clock.thanks_answer(q) == "👍 Anytime."


@pytest.mark.parametrize("q", ["ok", "yes", "sure", "thanks, can you also draft the invoice", "thanks for nothing",
                               "thank you notes for clients", "no thanks"])
def test_not_thanks(q):
    assert clock.thanks_answer(q) == ""


def test_through_chat(web):  # noqa: F811
    assert web("/api/chat", {"text": "thanks"}).get("handled")
    assert not web("/api/chat", {"text": "ok"}).get("handled")
