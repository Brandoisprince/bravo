"""Build 378: "is Bob Smith late?", "when is Ace Plumbing's invoice due?" and "cancel the Bob Smith invoice" went to the
AI. They answer from your invoices now (with the due date), cancelling is undo-able, and "is my flight late?" is left alone."""
from tests.test_web import wait, web  # noqa: F401


def say(web, t):
    r = web("/api/chat", {"text": t})
    return wait(web, r["job"])["result"] if r.get("handled") else "→AI"


def test_late_and_due(web, store):
    say(web, "invoiced Bob Smith 1200 on dec 1")
    say(web, "billed Ace Plumbing 4500")
    assert "Bob Smith $1,200 was due" in say(web, "is Bob Smith late?") and "days late" in say(web, "is Bob Smith late?")
    r = say(web, "when is Ace Plumbing's invoice due")
    assert r.startswith("💵 Ace Plumbing $4,500 is due ") and "Say “Ace Plumbing paid”" in r


def test_not_a_customer(web, store):
    say(web, "billed Ace Plumbing 4500")
    assert say(web, "is my flight late") == "→AI" and say(web, "is the truck late") == "→AI"


def test_cancel_and_undo(web, store):
    say(web, "billed Bob Smith 1200")
    assert say(web, "cancel the Bob Smith invoice").startswith("🧾 Cancelled the invoice: “Get paid: Bob Smith $1,200")
    assert store.todos() == []
    assert say(web, "undo").startswith("↩️ Put “Get paid: Bob Smith $1,200")
    assert len(store.todos()) == 1
    assert say(web, "void the invoice for Bob Smith").startswith("🧾 Cancelled")


def test_cancel_unknown_goes_on(web, store):
    say(web, "billed Bob Smith 1200")
    assert say(web, "delete the Zebra invoice") == "→AI" and len(store.todos()) == 1
