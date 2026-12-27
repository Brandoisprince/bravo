"""Build 312: "billed Rivera 4800 for the deck" saved a customer named “Rivera $4800 for the deck” with NO amount —
then "Rivera paid" asked "Which Rivera?" and "who owes me" listed nonsense. Also new: "new invoice Rivera 4800",
"send Ace a bill for 900", "charge Ace 900". "send Bob 500" (you paying Bob) is NOT an invoice."""
import pytest

from bravo import chatfix, todochat as tc


def parse(q):
    return tc.parse(chatfix.tidy(q) or q)


@pytest.mark.parametrize("q,who,amt", [
    ("billed Rivera 4800 for the deck", "Rivera", 4800), ("billed Rivera for the deck 4800", "Rivera", 4800),
    ("sent the invoice to Rivera for $4,800 for the kitchen job", "Rivera", 4800),
    ("new invoice Rivera 4800 for the deck", "Rivera", 4800), ("new invoice for Ace 900", "Ace", 900),
    ("make an invoice for Bob Smith 1,200 for the roof", "Bob Smith", 1200), ("send Ace a bill for 900", "Ace", 900),
    ("charge Ace 900", "Ace", 900), ("bill the Riveras 2k for the kitchen", "Riveras", 2000),
    ("billed Ace Plumbing $4500", "Ace Plumbing", 4500), ("Mike owes me 300 for the fence", "Mike", 300)])
def test_customer_and_amount(q, who, amt):
    assert parse(q) == {"invoice": who, "amount": float(amt)}


@pytest.mark.parametrize("q", ["send Bob 500", "send Bob $500", "pay Bob 500", "charge the truck", "charge my phone",
                               "bill Ace", "send Bob the address", "send the photos"])
def test_not_invoices(q):
    c = parse(q)
    assert not (c and c.get("invoice"))


def test_paid_after_job_words(store):
    tc.run(parse("billed Rivera 4800 for the deck"), store)
    out = tc.run(parse("Rivera paid 1000"), store)
    assert "Which Rivera" not in out and "3,800" in out
