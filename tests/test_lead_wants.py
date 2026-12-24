"""Build 233: "Bob Smith wants the deck done by Friday" → dated note on the lead + a to-do when a day is named."""
import pytest

from bravo import leadchat as lc
from tests.test_web import no_proxy, wait, web  # noqa: F401


@pytest.fixture
def two(store):
    store.add_lead("Bob Smith", "deck")
    store.add_lead("Ace Plumbing", "")
    return store


def test_with_a_day(two):
    c = lc.parse("Ace Plumbing needs a quote by tomorrow", two.leads())
    out = lc.run(c, two)
    assert "Noted on Ace Plumbing: “needs a quote by tomorrow”" in out and "⏰" in out and "write a quote" in out
    t = two.todos()[0]
    assert t["text"] == "Ace Plumbing: needs a quote" and t["due"]
    assert two.lead(2)["note"].endswith(": needs a quote by tomorrow")


def test_without_a_day_goes_to_the_ai(two):
    assert lc.parse("Bob Smith asked for a call back", two.leads()) is None
    assert lc.parse("Ace Plumbing wants a quote for gutters", two.leads()) is None


def test_note_appends(two):
    lc.run(lc.parse("Bob Smith wants me to start Monday", two.leads()), two)
    note = two.lead(1)["note"].split("\n")
    assert note[0] == "deck" and note[1].endswith(": wants me to start Monday")


@pytest.mark.parametrize("s", ["my wife wants a new car", "Bob wants pizza", "the customer wants a refund"])
def test_not_a_lead(two, s):
    assert lc.parse(s, two.leads()) is None


def test_via_chat(web):  # noqa: F811
    wait(web, web("/api/chat", {"text": "new lead: Bob Smith"})["job"])
    out = wait(web, web("/api/chat", {"text": "Bob Smith wants the deck done by Friday"})["job"])["result"]
    assert "Noted on Bob Smith" in out and "Bob Smith: wants the deck done" in out
