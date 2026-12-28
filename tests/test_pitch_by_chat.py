"""Build 337: "write a pitch for Sun Valley Pools" in Chat does what ✍️ Write pitch does — a draft from the lead's saved
facts, saved to Documents, nothing sent. And the chat history shows what you asked, not BRAVO's long internal prompt."""
from bravo import leadchat
from tests.test_web import wait, web  # noqa: F401


def test_chat_pitch_uses_lead_facts(web, store):
    lid = store.add_lead("Sun Valley Pools", "no website · (555) 222-3333")
    r = web("/api/chat", {"text": "write a pitch for Sun Valley Pools"})
    j = wait(web, r["job"])
    assert j["status"] == "done" and not r.get("handled")  # went to the writer, not a canned reply
    assert "Sun Valley Pools" in j.get("input", "") and "(555) 222-3333" in j.get("input", "")  # the lead's facts
    users = [m["content"] for m in store.chat_history(10) if m["role"] == "user"]
    assert users[-1] == "write a pitch for Sun Valley Pools"  # not the long internal prompt
    assert store.lead(lid)["status"] == "new"  # nothing sent, nothing moved


def test_button_history_is_short(web, store):
    lid = store.add_lead("Joe's Roofing", "few reviews")
    r = web("/api/lead/pitch", {"id": lid})
    wait(web, r["job"])
    users = [m["content"] for m in store.chat_history(10) if m["role"] == "user"]
    assert users[-1] == "✍️ Write a pitch for Joe's Roofing"


def test_only_for_known_leads():
    L = [{"id": 1, "name": "Sun Valley Pools", "status": "new", "note": ""}]
    assert leadchat.parse("pitch me an idea", L) is None
    assert leadchat.parse("write a pitch for my business", L) is None
    assert leadchat.parse("pitch Ace Hardware", L) is None
    assert leadchat.parse("can you write me a pitch for the Sun Valley Pools lead", L) == {"pitch": 1}
