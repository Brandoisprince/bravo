"""Build 135: more natural win/loss phrases, and a won/lost deal is never silently reopened."""
import pytest
from bravo import leadchat

L = [{"id": 1, "name": "Ace Plumbing"}, {"id": 2, "name": "Bob Smith"}]


@pytest.mark.parametrize("text,status", [
    ("we won Ace Plumbing", "won"), ("Ace Plumbing said yes", "won"), ("Ace Plumbing signed", "won"),
    ("Ace Plumbing hired us", "won"), ("we lost Ace Plumbing", "lost"), ("Bob Smith is a no", "lost"),
    ("Bob Smith backed out", "lost"), ("I called Bob Smith", "contacted"), ("we texted Bob Smith", "contacted"),
])
def test_new_stage_phrases(text, status):
    r = leadchat.parse(text, L)
    assert r["status"] == status and not r.get("explicit")


@pytest.mark.parametrize("text", ["we won the lottery", "I called my mom", "we lost power", "the deal signed"])
def test_unknown_names_stay_sentences(text):
    assert leadchat.parse(text, L) is None


def test_mark_is_explicit():
    assert leadchat.parse("mark Ace Plumbing contacted", L)["explicit"] is True


def test_won_deal_not_reopened_by_followup(store):
    a = store.add_lead("Ace Plumbing")
    store.set_lead_status(a, "won")
    out = leadchat.run(leadchat.parse("emailed Ace Plumbing", store.leads()), store)
    assert "left it alone" in out and store.lead(a)["status"] == "won"
    out = leadchat.run(leadchat.parse("mark Ace Plumbing contacted", store.leads()), store)
    assert store.lead(a)["status"] == "contacted"
