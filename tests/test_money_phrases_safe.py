"""Build 193: everyday sentences must not trigger the invoice / paid / to-do helpers."""
import pytest

from bravo import todochat as tc


@pytest.mark.parametrize("text", ["billed hours this week", "my wife paid the bill", "my brother paid for lunch",
                                  "email me the estimate tomorrow", "call me tomorrow at 9", "the check is in the mail",
                                  "I paid the electric bill", "nobody paid attention", "who owes me a favor",
                                  "the invoice is wrong", "sent an email to Bob Smith"])
def test_not_grabbed(text):
    p = tc.parse(text)
    assert not (p and (p.get("invoice") or p.get("paid") or p.get("add") or p.get("owed"))), p


def test_paid_by_a_stranger_goes_to_the_ai(store):
    assert tc.run({"paid": "the neighbor"}, store) == ""


def test_paid_by_a_known_lead_without_invoice_still_answers(store):
    store.add_lead("Bob Smith")
    assert "no open invoice" in tc.run({"paid": "Bob Smith"}, store)
