"""Build 275: change orders add to the open invoice (if billed) or the lead's job value (if not yet)."""
import pytest

from bravo import leadchat, todochat as tc


def say(store, t):
    cmd = tc.parse(t)
    return tc.run(cmd, store) if cmd else None


@pytest.mark.parametrize("t,who,amt", [("Bob Smith wants a change order for 1500", "Bob Smith", 1500),
                                       ("change order for Bob Smith 1,500", "Bob Smith", 1500),
                                       ("add a 2k change order for Bob Smith", "Bob Smith", 2000),
                                       ("add a change order to Bob Smith for $750", "Bob Smith", 750)])
def test_parse(t, who, amt):
    assert tc.parse(t) == {"change_order": who, "amount": amt}


@pytest.mark.parametrize("t", ["what is a change order", "change order for the deck", "how do I write a change order"])
def test_not_a_change_order(t):
    assert not (tc.parse(t) or {}).get("change_order")


def test_adds_to_the_lead_value(store):
    store.add_lead("Bob Smith")
    leadchat.run(leadchat.parse("quoted Bob Smith 12k", store.leads()), store)
    out = say(store, "Bob Smith wants a change order for 1500")
    assert out.startswith("📇 Added a change order of $1,500 to Bob Smith — job value now $13,500 (was $12,000).")
    assert store.leads()[0]["value"] == 13500


def test_adds_to_the_open_invoice(store):
    store.add_lead("Ace Plumbing")
    say(store, "billed Ace Plumbing 4500")
    out = say(store, "change order for Ace Plumbing 500")
    assert "now $5,000 owed" in out
    inv = tc.open_invoices(store)[0]
    assert inv["amount"] == 5000 and "+$500 change order" in inv["text"]
    assert say(store, "Ace Plumbing paid 5000").startswith("💵 Paid in full")


def test_stranger_goes_to_the_ai(store):
    assert say(store, "Mary wants a change order for 300") == ""
