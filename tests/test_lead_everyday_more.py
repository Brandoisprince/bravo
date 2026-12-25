"""Build 264: more everyday ways to say won / lost, and "met with Johnson today" noted on the lead."""
import pytest

from bravo import leadchat


def say(store, t):
    cmd = leadchat.parse(t, store.leads())
    return leadchat.run(cmd, store) if cmd else None


@pytest.mark.parametrize("text", ["Johnson accepted the quote", "Johnson approved the estimate", "Johnson took the bid",
                                  "Johnson wants to go ahead", "Johnson gave us the job", "Johnson gave me the green light"])
def test_won(store, text):
    lid = store.add_lead("Johnson"); store.set_lead_status(lid, "contacted")
    assert "Johnson" in say(store, text) and store.lead(lid)["status"] == "won"


@pytest.mark.parametrize("text", ["Johnson turned us down", "Johnson declined the quote", "Johnson is not interested",
                                  "Johnson went with another contractor", "Johnson hired someone else",
                                  "Johnson went with a cheaper bid"])
def test_lost(store, text):
    lid = store.add_lead("Johnson"); store.set_lead_status(lid, "contacted")
    say(store, text)
    assert store.lead(lid)["status"] == "lost"


def test_met_moves_a_new_lead_and_notes_it(store):
    lid = store.add_lead("Johnson")
    out = say(store, "met with Johnson today")
    assert "CONTACTED" in out.upper() and store.lead(lid)["status"] == "contacted"
    assert "Talked with them" in store.lead(lid)["note"]


@pytest.mark.parametrize("status", ["contacted", "replied"])
def test_met_keeps_a_further_status(store, status):
    lid = store.add_lead("Johnson"); store.set_lead_status(lid, status)
    out = say(store, "talked to Johnson")
    assert store.lead(lid)["status"] == status and f"stays at {status}" in out and "I quoted Johnson" in out


def test_met_a_won_customer(store):
    lid = store.add_lead("Johnson"); store.set_lead_status(lid, "won")
    out = say(store, "spoke with Johnson this morning")
    assert store.lead(lid)["status"] == "won" and "quote" not in out


@pytest.mark.parametrize("text", ["talked to my wife", "met with the inspector", "Johnson accepted the delivery"])
def test_not_a_lead_move(store, text):
    store.add_lead("Johnson")
    assert say(store, text) is None
