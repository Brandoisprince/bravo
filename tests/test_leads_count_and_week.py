"""Build 315: "how many leads do I have", "list my leads", "what leads do I have", "any new leads", "how's my week
looking", "what's coming up" went to the AI (which can't see the list). "How many" now says the number first."""
import time

import pytest

from bravo import chatfix, leadchat, todochat as tc


def ask(store, q):
    t = chatfix.tidy(q) or q
    c = tc.parse(t)
    if c:
        return tc.run(c, store)
    lc = leadchat.parse(t, store.leads())
    return leadchat.run(lc, store) if lc else None


@pytest.mark.parametrize("q", ["how many leads do I have", "how many leads", "list my leads", "what leads do I have",
                               "any new leads"])
def test_leads_questions(store, q):
    for n in ["Sun Valley Roofing", "Ace Plumbing", "Bob Smith"]:
        store.add_lead(n, "")
    leadchat.run(leadchat.parse("Bob Smith signed", store.leads()), store)
    out = ask(store, q)
    assert "Ace Plumbing" in out and "Sun Valley Roofing" in out
    if q.startswith(("how many", "what leads", "list")):
        assert out.startswith("📇 2 open leads (plus 1 won).")


def test_no_leads(store):
    assert ask(store, "how many leads do I have").startswith("📇 No leads yet.")


@pytest.mark.parametrize("q", ["how's my week looking", "what's my week look like", "what's coming up",
                               "anything coming up", "how does the week ahead look"])
def test_week(store, q):
    store.add_todo("Call the inspector", time.time() + 2 * 86400)
    out = ask(store, q)
    assert out.startswith("📅 1 in the next 7 days") and "Call the inspector" in out


@pytest.mark.parametrize("q", ["how many leads should I chase per day", "what's coming up in the market",
                               "how's the weather looking", "any new leads on roofing jobs in my area"])
def test_left_for_the_ai(store, q):
    assert ask(store, q) is None
