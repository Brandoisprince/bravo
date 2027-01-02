"""Build 460: "send the customer an invoice for 900" saved an invoice to a payer named "the customer"; "the customer
paid" / "got paid" went to the AI. Now BRAVO asks which customer — and saves nothing until it has a name."""
import pytest

from bravo import todochat
from tests.test_web import wait, web  # noqa: F401


def _say(web, t):
    r = web("/api/chat", {"text": t})
    return wait(web, r["job"])["result"] if r.get("handled") else "→AI"


@pytest.mark.parametrize("t", ["send the customer an invoice for 900", "billed the homeowner 2500", "bill the client 400"])
def test_invoice_asks(t):
    assert todochat.parse(t)["who_ask"] == "invoice"


@pytest.mark.parametrize("t", ["the customer paid", "the client paid me", "got paid", "just got paid", "i got paid today",
                               "got paid 500"])
def test_paid_asks(t):
    assert todochat.parse(t) == {"who_ask": "paid"}


@pytest.mark.parametrize("t,who", [("ace plumbing paid", "ace plumbing"), ("billed the riveras 2000", "the riveras")])
def test_names_still_work(t, who):
    r = todochat.parse(t)
    assert (r.get("paid") or r.get("invoice")) == who


def test_chat(web, store):
    assert _say(web, "send the customer an invoice for 900").startswith("🧾 Which customer?")
    assert store.todos() == []
    _say(web, "billed ace plumbing 1200 on dec 1")
    out = _say(web, "got paid")
    assert out.startswith("💵 Which customer paid? Open: ace plumbing $1,200.")
    assert len(store.todos()) == 1 and not store.todos()[0]["done"]
    assert _say(web, "undo").startswith("↩️ Took back the invoice")  # the question didn't end the undo


def test_my_customer_asks():  # was an invoice to "my customer" (test_invoice_amounts) — build 460 asks which one
    assert todochat.parse("my customer owes me 900") == {"who_ask": "invoice", "amount": 900.0}
