"""Build 459: "send reminders to everyone who owes me" SAVED AN INVOICE for a payer named "send reminders to everyone
who". Now it (and "remind them") drafts a reminder for each late invoice; "chase Ace", "nudge Bob", "ask Ace for the
money", "follow up with Ace about payment" draft one. Nothing is ever sent."""
import pytest

from bravo import todochat
from tests.test_web import wait, web  # noqa: F401


def _say(web, t):
    r = web("/api/chat", {"text": t})
    return wait(web, r["job"])["result"] if r.get("handled") else "→AI"


@pytest.mark.parametrize("t", ["send reminders to everyone who owes me", "remind them", "remind everyone who's late",
                               "send payment reminders to everyone who's late", "chase everyone"])
def test_all(t):
    assert todochat.parse(t) == {"nudge_all": True}


@pytest.mark.parametrize("t", ["chase ace plumbing", "nudge ace plumbing", "ask ace plumbing for the money",
                               "follow up with ace plumbing about payment", "chase up ace plumbing"])
def test_one(t):
    assert todochat.parse(t)["nudge"] == "ace plumbing"


@pytest.mark.parametrize("t", ["everyone owes me 300", "send reminders to everyone who owes me 300"])
def test_no_fake_payer(t):
    assert "invoice" not in (todochat.parse(t) or {})


def test_no_fake_invoice(web, store):
    assert _say(web, "send reminders to everyone who owes me").startswith("💵 Nobody's late")
    assert store.todos() == []


def test_bulk_drafts(web, store):
    _say(web, "billed ace plumbing 1200 on dec 1")
    _say(web, "billed bob smith 300 on dec 5")
    _say(web, "invoice garcia 800")  # not due yet — no reminder
    out = _say(web, "remind them")
    assert out.startswith("✍️ Reminders for everyone who's late (I didn't send anything")
    assert "Bob Smith:\n“Hi Bob," in out and "Ace Plumbing:\n“Hi there," in out and "Garcia" not in out
    assert len(store.todos()) == 3
