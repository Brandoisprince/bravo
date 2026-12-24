"""Build 245: "I called Bob Smith" moves the lead again (since 235 the past-tense to-do rule swallowed it),
and also ticks "Call Bob Smith" when that's on the list."""
from tests.test_web import no_proxy, wait, web  # noqa: F401


def say(web, t):  # noqa: F811
    return wait(web, web("/api/chat", {"text": t})["job"])["result"]


def test_called_moves_lead(web):  # noqa: F811
    say(web, "new lead: Bob Smith")
    out = say(web, "I called Bob Smith")
    assert "Bob Smith" in out and "CONTACTED" in out.upper()
    assert web("/api/leads")["leads"][0]["status"] == "contacted"


def test_called_ticks_todo_and_moves_lead(web):  # noqa: F811
    say(web, "new lead: Ace Plumbing")
    say(web, "remind me to call Ace Plumbing")
    out = say(web, "I called Ace Plumbing")
    assert "Ticked off: “Call Ace Plumbing”" in out and "CONTACTED" in out.upper()
    assert web("/api/leads")["leads"][0]["status"] == "contacted"
    assert not [t for t in web("/api/todos")["todos"] if not t["done"]]


def test_plain_past_tense_still_todo_only(web):  # noqa: F811
    say(web, "remind me to order drywall")
    assert "Ticked off: “Order drywall”" in say(web, "I ordered the drywall")
