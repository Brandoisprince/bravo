"""Build 232: "Ace Plumbing is ghosting me" → how long it's been + one follow-up to-do (never messages anyone)."""
import time

import pytest

from bravo import leadchat as lc
from tests.test_web import no_proxy, wait, web  # noqa: F401


@pytest.fixture
def ace(store):
    store.add_lead("Ace Plumbing", "")
    store.set_lead_status(store.leads()[0]["id"], "contacted")
    return store


@pytest.mark.parametrize("s", ["Ace Plumbing is ghosting me", "Ace Plumbing went quiet", "haven't heard from Ace Plumbing",
                               "Ace Plumbing never got back to me", "Ace Plumbing isn't answering my calls",
                               "I still haven't heard back from Ace Plumbing yet"])
def test_parse(ace, s):
    assert lc.parse(s, ace.leads()) == {"ghost": ace.leads()[0]["id"]}


@pytest.mark.parametrize("s", ["my wife is ignoring me", "the inspector never got back to me"])
def test_not_a_lead(ace, s):
    assert lc.parse(s, ace.leads()) is None


@pytest.mark.parametrize("s", ["who should I call today", "who haven't I heard from", "who's ghosting me"])
def test_show(s):
    assert lc.parse(s, []) == {"show": True}


def test_run_adds_one_followup(ace):
    c = lc.parse("Ace Plumbing is ghosting me", ace.leads())
    out = lc.run(c, ace, now=time.time() + 6 * 86400)
    assert "last update 6 days ago (contacted)" in out and "nudge" in out and "at 9 AM" in out
    assert "I don't message anyone" in out
    again = lc.run(c, ace)
    assert "already on your list" in again and "not long yet" in again
    assert [t["text"] for t in ace.todos()] == ["Follow up with Ace Plumbing"] and ace.todos()[0]["due"]


def test_closed_lead(ace):
    ace.set_lead_status(ace.leads()[0]["id"], "lost")
    assert "already closed" in lc.run({"ghost": ace.leads()[0]["id"]}, ace)
    assert ace.todos() == []


def test_via_chat(web):  # noqa: F811
    wait(web, web("/api/chat", {"text": "new lead: Ace Plumbing"})["job"])
    out = wait(web, web("/api/chat", {"text": "Ace Plumbing is ghosting me"})["job"])["result"]
    assert "📇 Ace Plumbing — last update" in out
