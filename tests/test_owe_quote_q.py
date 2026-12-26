"""Build 274: "how much does Bob owe me?" and "what did I quote Bob?" are answered from your own records —
strangers and general questions still go to the AI."""
import pytest

from bravo import todochat as tc


def say(store, t):
    cmd = tc.parse(t)
    return tc.run(cmd, store) if cmd else None


@pytest.fixture
def books(store):
    store.add_lead("Bob Smith"); store.add_lead("Ace Plumbing")
    from bravo import leadchat
    leadchat.run(leadchat.parse("quoted Bob Smith 12k", store.leads()), store)
    say(store, "billed Ace Plumbing 4500")
    return store


def test_owe(books):
    assert say(books, "what does Ace Plumbing owe") == \
        "💵 Ace Plumbing $4,500 (not due yet). Say “Ace Plumbing paid” when it comes in."
    assert say(books, "how much does Bob Smith owe me").startswith("💵 Nothing open for Bob Smith")
    assert say(books, "does Bob Smith still owe me").startswith("💵 Nothing open")


def test_quote(books):
    assert say(books, "what did I quote Bob Smith") == "📇 Bob Smith: $12,000 — waiting to hear back."
    assert say(books, "what was the quote for Bob Smith") == "📇 Bob Smith: $12,000 — waiting to hear back."


@pytest.mark.parametrize("t", ["how much does a roofer charge", "what does a GC owe subs", "how much does Mary owe me",
                               "what did I quote for the deck"])
def test_strangers_go_to_the_ai(books, t):
    assert not say(books, t)
