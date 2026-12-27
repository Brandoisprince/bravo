"""Build 296 (workday sweep leftover): "change order 1200 for Rivera Kitchens" — amount BEFORE the name — went
to the AI. Also "add a change order of $800 to X", "log a change order for 2k for X"."""
import pytest

from bravo import leadchat as lc, todochat as tc


@pytest.mark.parametrize("q,amt", [("change order 1200 for Rivera Kitchens", 1200),
                                   ("add a change order of $800 to Rivera Kitchens", 800),
                                   ("log a change order for 2k for Rivera Kitchens", 2000),
                                   ("change order for Rivera Kitchens 500", 500),
                                   ("Rivera Kitchens approved a change order of 300", 300)])
def test_forms(q, amt):
    assert tc.parse(q) == {"change_order": "Rivera Kitchens", "amount": float(amt)}


def test_raises_the_job(store):
    store.add_lead("Rivera Kitchens")
    lc.run(lc.parse("I quoted Rivera Kitchens 18k", store.leads()), store)
    out = tc.run(tc.parse("change order 1200 for Rivera Kitchens"), store)
    assert "job value now $19,200 (was $18,000)" in out


@pytest.mark.parametrize("q", ["change order form", "print the change order for Bob", "what's a change order"])
def test_no_amount_no_change(q):
    c = tc.parse(q)
    assert not (c and c.get("change_order")), c


def test_spoken_done(store):
    store.add_todo("Call the inspector about the permit")
    assert tc.run(tc.parse("the inspector call is done"), store).startswith("✅ Ticked off")
