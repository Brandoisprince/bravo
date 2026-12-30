"""Build 379: "what came in this week?", "how much did I collect today?" went to the AI, which can't see your money.
They total what you were paid (full + part payments) for that span. "What came in the mail today" is left alone."""
from bravo import todochat
from tests.test_web import wait, web  # noqa: F401


def say(web, t):
    r = web("/api/chat", {"text": t})
    return wait(web, r["job"])["result"] if r.get("handled") else "→AI"


def test_parse():
    assert todochat.parse("what came in this week") == {"came_in": "this week"}
    assert todochat.parse("how much did I get paid last week") == {"came_in": "last week"}
    assert todochat.parse("what came in this month") == {"month": "this"}
    assert todochat.parse("what came in the mail today") is None


def test_totals(web, store):
    assert say(web, "what came in today").startswith("💵 Nothing came in today")
    say(web, "billed Bob Smith 1200")
    say(web, "billed Ace Plumbing 500")
    say(web, "Bob Smith paid 200 cash")
    say(web, "Ace Plumbing paid")
    assert say(web, "what came in today") == "💵 $700 came in today. (Say “who owes me?” for what's still out.)"
    assert say(web, "how much did I collect this week").startswith("💵 $700 came in this week (since Monday).")
