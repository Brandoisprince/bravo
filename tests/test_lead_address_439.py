"""Build 439: "Maria Garcia lives at 12 Main St" / "the Garcia job is at 40 Oak Ave" went to the AI — saved on the lead
now. Only a street address (house number first). Part of a name asks, for addresses and "'s number is" alike."""
import pytest

from bravo import leadchat
from tests.test_web import wait, web  # noqa: F401

L = [{"id": 1, "name": "Maria Garcia", "status": "contacted"}, {"id": 2, "name": "Ace Plumbing", "status": "new"}]


@pytest.mark.parametrize("t,lid,addr", [("Maria Garcia lives at 12 Main St", 1, "12 Main St"),
                                        ("the maria garcia job is at 40 Oak Ave, Springfield", 1, "40 Oak Ave, Springfield"),
                                        ("ace plumbing is at 900 Industrial Pkwy", 2, "900 Industrial Pkwy")])
def test_address(t, lid, addr):
    assert leadchat.parse(t, L) == {"note_for": lid, "note": f"address: {addr}"}


@pytest.mark.parametrize("t", ["garcia lives at 12 main st", "garcia's number is 555-1234"])
def test_part_name_asks(t):
    assert "Did you mean Maria Garcia?" in leadchat.parse(t, L)["ask"]


@pytest.mark.parametrize("t", ["maria garcia is at lunch", "ace plumbing is at the job", "my truck is at 12 main st"])
def test_left_alone(t):
    assert leadchat.parse(t, L) is None


def test_chat(web, store):
    store.add_lead("Maria Garcia")
    r = web("/api/chat", {"text": "Maria Garcia lives at 12 Main St"})
    assert r.get("handled") and wait(web, r["job"])["result"] == "📝 Noted on Maria Garcia: “address: 12 Main St”. (Wrong? Say “undo”.)"
