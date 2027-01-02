"""Build 336: lead lookups ("tell me about X", "what's X's number"), notes by chat, "add X as a lead",
"X is a new lead", bare "won X", and "how many leads" when none are open."""
import pytest

from bravo import leadchat, prospect
from tests.test_web import wait, web  # noqa: F401


def say(web, t):
    r = web("/api/chat", {"text": t})
    return wait(web, r["job"])["result"] if r.get("handled") else "→AI"


@pytest.mark.parametrize("t,name", [("add Joe's Roofing as a lead", "Joe's Roofing"), ("Bob Smith is a new lead", "Bob Smith"),
                                    ("save Ace Plumbing as a lead", "Ace Plumbing")])
def test_add_forms(t, name):
    assert leadchat.parse(t, [])["add"].lower() == name.lower()


@pytest.mark.parametrize("t", ["this is a new lead", "he is a lead", "that is a potential lead", "it is a lead"])
def test_not_a_name(t):
    assert leadchat.parse(t, []) is None


def test_info_note_won_count(web, store):
    say(web, "new lead: Sun Valley Pools — no website · (555) 222-3333 · https://sunvalley.example")
    for q in ("tell me about Sun Valley Pools", "what's Sun Valley Pools' number", "what do I know about Sun Valley Pools",
              "phone number for Sun Valley Pools"):
        r = say(web, q)
        assert r.startswith("📇 Sun Valley Pools — not contacted yet") and "📞 (555) 222-3333" in r, q
    assert say(web, "note for Sun Valley Pools: wants it done by March") == "📝 Noted on Sun Valley Pools: “wants it done by March”. (Wrong? Say “undo”.)"
    assert "wants it done by March" in say(web, "tell me about Sun Valley Pools")
    assert "WON" in say(web, "won Sun Valley Pools")
    assert say(web, "how many leads do I have") == "📇 0 open leads (plus 1 won).\nNobody to chase right now."
    assert say(web, "tell me about Ace Hardware") == "→AI"  # not a lead → the AI


def test_add_as_lead_after_a_search_not_in_results(store):
    prospect._LAST[:] = [{"name": "Joe's Roofing", "in_leads": False, "ideas": ["x"]}]
    try:
        assert prospect.chat_parse("add Bob Smith as a lead") is None  # → a normal new lead
        assert prospect.chat_parse("add Joe's Roofing as a lead") == {"pick_name": "joe's roofing"}
    finally:
        prospect._LAST.clear()
