"""Build 261: everyday ways to say "billed" and "got paid" work without the AI — and "got a check from Ace for
1200" no longer files the payer as "Ace for 1200"."""
import pytest

from bravo import todochat as tc


def say(store, t):
    return tc.run(tc.parse(t), store)


@pytest.mark.parametrize("text", ["invoice Johnson 5500", "bill Johnson $5,500", "send an invoice to Johnson for 5500",
                                  "invoice Johnson 5.5k for the deck"])
def test_billing(store, text):
    out = say(store, text)
    assert "Johnson" in out and "watch for" in out
    inv = tc.open_invoices(store)
    assert len(inv) == 1 and inv[0]["amount"] == 5500 and inv[0]["who"] == "Johnson"


@pytest.mark.parametrize("text", ["got a check from Ace Plumbing for 1200", "got a 1200 check from ace plumbing",
                                  "Ace Plumbing sent a check for 1200", "got a deposit from Ace Plumbing for 1.2k"])
def test_part_payment(store, text):
    say(store, "billed Ace Plumbing 4500")
    out = say(store, text)
    assert "$1,200" in out and "$3,300 still owed" in out


def test_check_for_the_full_amount_closes_it(store):
    say(store, "billed Ace Plumbing 1200")
    say(store, "got a check from Ace Plumbing for 1200")
    assert not tc.open_invoices(store)


@pytest.mark.parametrize("text", ["invoice the client", "bill Johnson",
                                  "send an invoice template"])  # "sent the deposit" → asks how much (293)
def test_no_amount_still_goes_to_the_ai(text):
    assert tc.parse(text) is None
