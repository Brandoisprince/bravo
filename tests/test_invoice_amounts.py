"""Build 208: an amount without a "$" was glued onto the customer's name ("Ace Plumbing 4500", no amount)."""
import pytest

from bravo import todochat as tc


@pytest.mark.parametrize("s,who,amt", [
    ("I invoiced Ace Plumbing 4500", "Ace Plumbing", 4500), ("billed Home Depot 1200", "Home Depot", 1200),
    ("billed Home Depot $1,200", "Home Depot", 1200), ("sent the invoice to Bob for 2000", "Bob", 2000),
    ("invoiced Bob 12k", "Bob", 12000), ("invoiced Ace Plumbing 4500.50", "Ace Plumbing", 4500.5),
    ("Mike owes me 300", "Mike", 300), ("Mike owes me $300 for the fence", "Mike", 300),
    ("Mike still owes us 1,250 for the deck", "Mike", 1250), ("my customer owes me 900", "my customer", 900),
    ("billed Unit 4", "Unit 4", None), ("invoiced Bob Smith", "Bob Smith", None)])
def test_amounts(s, who, amt):
    assert tc.parse(s) == {"invoice": who, "amount": amt}


@pytest.mark.parametrize("s", ["my wife owes me 20", "my brother owes me 500", "he owes me 300",
                               "Mike owes me a favor", "billed hours this week 40", "who owes me"])
def test_not_invoices(s):
    assert "invoice" not in (tc.parse(s) or {})


def test_saved_with_amount(store):
    tc.run(tc.parse("billed Home Depot 1200"), store)
    assert store.todos()[0]["text"].startswith("Get paid: Home Depot $1,200")
