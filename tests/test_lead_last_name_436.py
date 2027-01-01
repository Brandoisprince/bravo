"""Build 436: "garcia called" (a last name) went to the AI and "delete the ace lead" said no such lead. Both now ask
"Did you mean …?" with the exact words — nothing is changed or deleted on a guess."""
import pytest

from bravo import leadchat
from tests.test_web import wait, web  # noqa: F401

L = [{"id": 1, "name": "Maria Garcia", "status": "new"}, {"id": 2, "name": "Ace Plumbing", "status": "new"},
     {"id": 3, "name": "Bob Smith", "status": "new"}, {"id": 4, "name": "Home Depot", "status": "new"}]


@pytest.mark.parametrize("t,who", [("garcia called", "Maria Garcia"), ("garcia said no", "Maria Garcia"),
                                   ("smith signed", "Bob Smith")])
def test_last_name_asks(t, who):
    assert f"Did you mean {who}?" in leadchat.parse(t, L)["ask"]


@pytest.mark.parametrize("t,who", [("delete the ace lead", "Ace Plumbing"), ("delete the plumbing lead", "Ace Plumbing")])
def test_delete_asks(t, who):
    assert leadchat.parse(t, L) == {"drop_ask": f"Did you mean “{who}”? Say “delete the {who} lead”."}


@pytest.mark.parametrize("t", ["i emailed home", "depot called", "ace emailed me"])
def test_business_word_left_alone(t):
    assert leadchat.parse(t, L) is None


def test_chat_changes_nothing(web, store):
    store.add_lead("Maria Garcia")
    r = web("/api/chat", {"text": "garcia called"})
    assert r.get("handled") and "Did you mean Maria Garcia?" in wait(web, r["job"])["result"]
    assert store.leads()[0]["status"] == "new"
