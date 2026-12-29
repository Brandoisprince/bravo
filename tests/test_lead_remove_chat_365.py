"""Build 365: "delete lead Deck Co" / "remove Bob's Roofing from my leads" went to the AI (which can't delete anything
and might say "Done"). Now chat removes exactly one matching lead, with undo; "how are my leads" / "any leads" list them."""
from tests.test_web import wait, web  # noqa: F401


def say(web, t):
    r = web("/api/chat", {"text": t})
    return wait(web, r["job"])["result"] if r.get("handled") else "→AI"


def test_remove_and_undo(web, store):
    lid = store.add_lead("Deck Co", "big deck")
    store.set_lead_value(lid, 8000)
    assert say(web, "delete lead Deck Co") == "📇 Removed “Deck Co” from your leads. (Wrong? Say “undo”.)"
    assert store.leads() == []
    assert say(web, "undo") == "↩️ Put “Deck Co” back in your leads."
    ld = store.leads()[0]
    assert (ld["name"], ld["note"], ld["value"]) == ("Deck Co", "big deck", 8000)


def test_other_phrasings(web, store):
    store.add_lead("Bob's Roofing", "")
    store.add_lead("Ace Plumbing", "")
    assert say(web, "remove Bob's Roofing from my leads").startswith("📇 Removed “Bob's Roofing”")
    assert say(web, "remove the Ace Plumbing lead").startswith("📇 Removed “Ace Plumbing”")


def test_unknown_lead_removes_nothing(web, store):
    store.add_lead("Ace Plumbing", "")
    assert "nothing removed" in say(web, "delete lead Zebra") and len(store.leads()) == 1


def test_todo_removal_untouched(web, store):
    store.add_lead("Deck Co", "")
    store.add_todo("Call Deck Co")
    assert say(web, "delete Call Deck Co").startswith("🗑 Removed “Call Deck Co”")
    assert len(store.leads()) == 1


def test_how_are_my_leads(web, store):
    store.add_lead("Ace Plumbing", "")
    assert "Ace Plumbing" in say(web, "how are my leads") and "Ace Plumbing" in say(web, "any leads")
