"""Build 282: an invoice for $128,450.75 was saved as $128,451 — paying the exact amount then left "$0.25 still owed".
Also: a link added to the list kept a capital "Https://"."""
from bravo import morning, todochat as tc


def say(store, t):
    return tc.run(tc.parse(t), store)


def test_cents_kept_and_exact_payment_closes_it(store):
    store.add_lead("Bob Smith")
    say(store, "billed Bob Smith 128,450.75")
    assert [t["text"] for t in store.todos()] == ["Get paid: Bob Smith $128,450.75 (invoiced " +
                                                  store.todos()[0]["text"].split("(invoiced ")[1]]
    assert "Bob Smith $128,450.75 (not due yet)" in say(store, "who owes me")
    assert say(store, "Bob Smith paid 128450.75").startswith("💵 Paid in full")
    assert not store.todos()


def test_whole_dollars_unchanged(store):
    store.add_lead("Ace Plumbing")
    say(store, "billed Ace Plumbing 4500")
    assert store.todos()[0]["text"].startswith("Get paid: Ace Plumbing $4,500 (")
    assert morning._owes_note("Call Ace Plumbing", morning._owed_by_name(store)) == " — still owes you $4,500"


def test_links_keep_lowercase():
    assert tc.parse("add https://example.com/x to my list") == {"add": "https://example.com/x"}
    assert tc.parse("remind me to order drywall") == {"add": "Order drywall"}
