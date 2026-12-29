"""Build 368: "follow up with Ace Plumbing" (or "I need to…", "check in on…") went to the AI and nothing was saved.
For a lead you have it now puts “Follow up with Ace Plumbing” on the to-do list (undo-able) and says where the lead is."""
from tests.test_web import wait, web  # noqa: F401


def say(web, t):
    r = web("/api/chat", {"text": t})
    return wait(web, r["job"])["result"] if r.get("handled") else "→AI"


def test_follow_up_adds_todo(web, store):
    store.add_lead("Ace Plumbing", "")
    r = say(web, "follow up with Ace Plumbing")
    assert r.startswith("✅ Added to your to-do list: “Follow up with Ace Plumbing”.")
    assert "Ace Plumbing is not contacted yet" in r and "“pitch Ace Plumbing”" in r
    assert say(web, "I need to follow up with Ace Plumbing").startswith("✅ “Follow up with Ace Plumbing” is already")
    assert len(store.todos()) == 1


def test_undo(web, store):
    store.add_lead("Ace Plumbing", "")
    say(web, "check in on Ace Plumbing")
    assert say(web, "undo").startswith("↩️ Took “Follow up with Ace Plumbing” back off")
    assert store.todos() == []


def test_not_a_lead(web, store):
    store.add_lead("Ace Plumbing", "")
    assert say(web, "follow up with my doctor") == "→AI"
