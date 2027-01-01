"""Build 419: "lost Bob Smith to a cheaper guy", "Ace Plumbing called", "Bob texted me" and "how much is Ace Plumbing
worth?" went to the AI. Only existing leads move; "mom called" / "the inspector called" stay chat."""
from tests.test_web import wait, web  # noqa: F401


def _say(web, t):
    r = web("/api/chat", {"text": t})
    return wait(web, r["job"])["result"] if r.get("handled") else "→AI"


def test_lead_phrases(web, store):
    _say(web, "new lead: Ace Plumbing")
    _say(web, "new lead: Bob Smith")
    assert "→ replied" in _say(web, "ace plumbing called")
    assert "No price saved for it yet" in _say(web, "how much is ace plumbing worth")
    _say(web, "ace plumbing is worth 5000")
    assert "💵 Worth $5,000." in _say(web, "what's the ace plumbing job worth")
    assert "→ lost" in _say(web, "lost bob smith to a cheaper guy")
    st = {d["name"]: d["status"] for d in store.leads()}
    assert st == {"Ace Plumbing": "replied", "Bob Smith": "lost"}


def test_not_leads(web, store):
    _say(web, "new lead: Ace Plumbing")
    for t in ["mom called", "the inspector called", "i called"]:
        assert _say(web, t) == "→AI", t
