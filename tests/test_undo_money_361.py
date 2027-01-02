"""Build 361: "undo" only worked for to-dos — after "spent 300 on lumber", "billed Ace 4500" or "new lead: Deck Co" it
said there was nothing to undo, and "scratch that" / "oops wrong amount" went to the AI (which can't undo anything)."""
import pytest

from tests.test_web import wait, web  # noqa: F401


def say(web, t):
    r = web("/api/chat", {"text": t})
    return wait(web, r["job"])["result"] if r.get("handled") else "→AI"


@pytest.mark.parametrize("word", ["undo", "scratch that", "oops wrong amount", "take that back", "cancel that"])
def test_undo_expense(web, store, word):
    assert "(Wrong? Say “undo”.)" in say(web, "spent 300 on lumber")
    assert say(web, word) == "↩️ Took back the expense: $300 — lumber. It's off your totals."
    assert store.expenses() == []


def test_undo_invoice_restores_the_lead(web, store):
    lid = store.add_lead("Ace Plumbing", "")
    say(web, "billed Ace Plumbing 4500")
    assert store.lead(lid)["status"] == "won" and store.lead(lid)["value"] == 4500
    assert say(web, "undo").startswith("↩️ Took back the invoice: “Get paid: Ace Plumbing $4,500")
    assert store.todos() == [] and store.lead(lid)["status"] == "new" and store.lead(lid)["value"] == 0


def test_undo_new_lead(web, store):
    say(web, "new lead: Deck Co")
    assert say(web, "take that back") == "↩️ Took back the lead “Deck Co”."
    assert store.leads() == []


def test_only_the_last_thing(web, store):
    say(web, "spent 50 on gas")
    say(web, "what time is it")  # build 456: a read-only question keeps the undo…
    say(web, "write me a poem about drywall")  # …anything else (here: the AI) ends it
    assert say(web, "undo").startswith("↩️ Nothing for me to undo right now.")
    assert len(store.expenses()) == 1
    assert say(web, "scratch that") == "→AI"  # nothing of mine to take back — it may be about something else


def test_todo_undo_still_works(web, store):
    say(web, "remind me to call bob tomorrow")
    assert say(web, "undo").startswith("↩️ Took “Call bob” back off your list")
