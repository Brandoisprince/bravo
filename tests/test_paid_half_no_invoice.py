"""Build 277: "Bob Smith paid half" with no invoice used to say "Bob Smith paid" and drop the "half"."""
from bravo import leadchat, recap, todochat as tc


def say(store, t):
    return tc.run(tc.parse(t), store)


def test_half_of_the_quote_is_logged(store):
    store.add_lead("Bob Smith")
    leadchat.run(leadchat.parse("quoted Bob Smith 12k", store.leads()), store)
    out = say(store, "Bob Smith paid half")
    assert out.startswith("💵 Nice — $6,000 in from Bob Smith (half of the $12,000 job). Logged")
    assert "💵 Collected: $6,000" in recap.month_summary(store)


def test_half_with_no_price_asks(store):
    store.add_lead("Bob Smith")
    assert say(store, "Bob Smith paid half").startswith("💵 Half of what?")
    assert "nothing marked paid yet" in recap.month_summary(store)


def test_half_with_an_invoice_unchanged(store):
    store.add_lead("Ace Plumbing")
    say(store, "billed Ace Plumbing 4000")
    assert "$2,000 in from Ace Plumbing. $2,000 still owed" in say(store, "Ace Plumbing paid half")
