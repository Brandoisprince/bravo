"""Build 169: lead chat fixes — no backward moves, comma notes, 'worth 4500' without $."""
import pytest

from bravo import leadchat

L = [{"id": 1, "name": "Ace Plumbing", "status": "new"},
     {"id": 2, "name": "Kitchen Remodel", "status": "contacted"},
     {"id": 3, "name": "Bob Smith", "status": "replied"}]


@pytest.mark.parametrize("text,name,note", [
    ("new lead: Maria Lopez, wants a deck", "Maria Lopez", "wants a deck"),
    ("new lead: Tom Reed, referred by Ace", "Tom Reed", "referred by Ace"),
    ("add lead Smith, Jones & Co", "Smith, Jones & Co", ""),   # a comma inside a business name stays
])
def test_comma_note(text, name, note):
    assert leadchat.parse(text, L) == {"add": name, "note": note}


@pytest.mark.parametrize("text,value", [
    ("ace plumbing is worth 4500", 4500), ("ace plumbing is worth 4.5k", 4500),
    ("the kitchen remodel quote is 18000 dollars", 18000), ("kitchen remodel is worth $18k", 18000),
])
def test_worth_without_dollar_sign(text, value):
    c = leadchat.parse(text, L)
    assert c["value"] == value


def test_bare_is_number_is_not_a_value():
    assert leadchat.parse("ace plumbing is 4500", L) is None


def test_emailing_a_replied_lead_keeps_it_hot(store):
    lid = store.add_lead("Bob Smith")
    store.set_lead_status(lid, "replied")
    leads = store.leads()
    out = leadchat.run(leadchat.parse("emailed bob smith", leads), store)
    assert store.lead(lid)["status"] == "replied" and "already replied" in out


def test_mark_contacted_still_moves_it_on_purpose(store):
    lid = store.add_lead("Bob Smith")
    store.set_lead_status(lid, "replied")
    leadchat.run(leadchat.parse("mark bob smith contacted", store.leads()), store)
    assert store.lead(lid)["status"] == "contacted"


@pytest.mark.parametrize("text,lid,status", [
    ("sent the estimate to ace plumbing", 1, "contacted"),
    ("I sent the quote to ace plumbing", 1, "contacted"),
    ("emailed ace plumbing the quote", 1, "contacted"),
    ("we gave kitchen remodel our bid", 2, "contacted"),
    ("bob smith signed the contract", 3, "won"),
    ("lost the kitchen remodel", 2, "lost"),
    ("lost the kitchen remodel job", 2, "lost"),
])
def test_build_170_phrases(text, lid, status):
    c = leadchat.parse(text, L)
    assert c["move"] == [lid] and c["status"] == status


@pytest.mark.parametrize("text", ["lost my keys", "sent the quote to the printer", "i sent the invoice to ace plumbing"])
def test_build_170_non_lead_sentences(text):
    assert leadchat.parse(text, L) is None
