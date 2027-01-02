"""Build 458: "remind Ace Plumbing to pay" / "text Ace about the invoice" went to the AI. Now BRAVO writes a reminder
DRAFT from the invoice (amount, date, days late) for the owner to send himself — nothing is sent."""
import pytest

from bravo import todochat
from tests.test_web import wait, web  # noqa: F401


def _say(web, t):
    r = web("/api/chat", {"text": t})
    return wait(web, r["job"])["result"] if r.get("handled") else "→AI"


@pytest.mark.parametrize("t", ["remind ace plumbing to pay", "write a payment reminder for ace plumbing",
                               "text ace plumbing about the invoice", "email Ace Plumbing about the bill",
                               "draft a reminder for ace plumbing", "send a payment reminder to ace plumbing"])
def test_parse(t):
    assert todochat.parse(t)["nudge"].lower() == "ace plumbing"


@pytest.mark.parametrize("t", ["remind me to pay the phone bill", "text mom about dinner", "remind me about the invoice"])
def test_not_a_nudge(t):
    assert not (todochat.parse(t) or {}).get("nudge")


def test_draft(web, store):
    _say(web, "billed ace plumbing 1200 on dec 1")
    _say(web, "invoice bob smith 800")
    out = _say(web, "remind ace plumbing to pay")
    assert out.startswith("✍️ Here's a reminder you can send Ace Plumbing (I didn't send anything")
    assert "“Hi there, just a friendly reminder that the invoice for $1,200 from Dec 1 is now" in out
    assert "days past due" in out or "day past due" in out
    assert "“Hi Bob, just a friendly reminder that the invoice for $800" in _say(web, "text bob smith about the invoice")
    assert len(store.todos()) == 2  # nothing changed


def test_unknown_and_paid(web, store):
    assert _say(web, "remind bob to pay") == "→AI"
    _say(web, "invoice bob smith 800")
    _say(web, "bob smith paid")
    assert "no unpaid invoice" in _say(web, "remind bob smith to pay")


def test_how_late(web, store):
    _say(web, "billed ace plumbing 1200 on dec 1")
    assert "days late" in _say(web, "how late is ace plumbing on paying?")
