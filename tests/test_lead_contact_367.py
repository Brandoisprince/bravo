"""Build 367: "Ace Plumbing's number is 555-123-4567" went to the AI and was lost. Now it's noted on the lead (with
the original spelling), and "what's Ace Plumbing's number?" finds it. Only for a lead you have."""
from tests.test_web import wait, web  # noqa: F401


def say(web, t):
    r = web("/api/chat", {"text": t})
    return wait(web, r["job"])["result"] if r.get("handled") else "→AI"


def test_number_and_email_saved(web, store):
    lid = store.add_lead("Ace Plumbing", "")
    assert say(web, "Ace Plumbing's number is 555-123-4567") == "📝 Noted on Ace Plumbing: “phone: 555-123-4567”. (Wrong? Say “undo”.)"
    assert say(web, "Ace Plumbing's email is Bob@AcePlumb.com") == "📝 Noted on Ace Plumbing: “email: Bob@AcePlumb.com”. (Wrong? Say “undo”.)"
    note = store.lead(lid)["note"]
    assert "phone: 555-123-4567" in note and "email: Bob@AcePlumb.com" in note
    assert "📞 555-123-4567" in say(web, "what's Ace Plumbing's number")


def test_not_a_lead(web, store):
    store.add_lead("Ace Plumbing", "")
    for t in ["my number is 555-1234", "Zebra's number is 5", "the wifi password is abc"]:
        assert say(web, t) == "→AI"
