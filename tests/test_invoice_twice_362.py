"""Build 362: "billed Ace Plumbing 4500" sent twice (a double-tap, a retry) made two identical invoices, and then
"Ace Plumbing paid" asked "Which Ace Plumbing?" between two identical lines. Now the repeat is caught; a real second
invoice is "…again"; and payments to one name go to the oldest invoice first."""
from tests.test_web import wait, web  # noqa: F401


def say(web, t):
    r = web("/api/chat", {"text": t})
    return wait(web, r["job"])["result"] if r.get("handled") else "→AI"


def test_repeat_caught_again_allowed(web, store):
    say(web, "billed Ace Plumbing 4500")
    r = say(web, "billed Ace Plumbing 4500")
    assert "is already on your list from today, so I didn't add it twice" in r
    assert "“billed Ace Plumbing 4,500 again”" in r and len(store.todos()) == 1
    assert say(web, "billed Ace Plumbing 4,500 again").startswith("🧾 Got it")
    assert len(store.todos()) == 2


def test_different_amount_is_new(web, store):
    say(web, "billed Ace Plumbing 4500")
    assert say(web, "billed Ace Plumbing 3000").startswith("🧾 Got it") and len(store.todos()) == 2


def test_same_name_pays_oldest_first(web, store):
    say(web, "billed Ace Plumbing 4500")
    say(web, "billed Ace Plumbing 3000")
    assert say(web, "Ace Plumbing paid 2000") == "💵 Got it — $2,000 in from Ace Plumbing. $2,500 still owed; it stays on your list."
    assert say(web, "Ace Plumbing paid").startswith("💵 Paid — ticked off “Get paid: Ace Plumbing $2,500")
    assert [t["text"] for t in store.todos()] == ["Get paid: Ace Plumbing $3,000 (invoiced Dec 29)"] or \
        store.todos()[0]["text"].startswith("Get paid: Ace Plumbing $3,000")


def test_different_people_still_asked(web, store):
    say(web, "billed Bob Smith 100")
    say(web, "billed Bob Jones 100")
    assert say(web, "Bob paid").startswith("💵 Which Bob?")
