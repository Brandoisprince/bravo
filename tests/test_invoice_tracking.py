"""Build 189: "sent the invoice to Bob Smith" → a 'Get paid' to-do due in 14 days (in the brief if late);
"Bob Smith paid" ticks it off."""
import time

import pytest

from bravo import todochat as tc
from tests.test_web import wait, web  # noqa: F401


@pytest.mark.parametrize("text,who,amt", [
    ("sent the invoice to Bob Smith", "Bob Smith", None), ("sent the invoice to Bob Smith for $4,500", "Bob Smith", 4500),
    ("I emailed Ace Plumbing the invoice", "Ace Plumbing", None), ("invoiced Bob Smith for $3k", "Bob Smith", 3000),
])
def test_invoice_parse(text, who, amt):
    assert tc.parse(text) == {"invoice": who, "amount": amt}


@pytest.mark.parametrize("text,who", [("Bob Smith paid", "Bob Smith"), ("Bob Smith paid me", "Bob Smith"),
                                      ("got paid by Ace Plumbing", "Ace Plumbing"),
                                      ("received the check from Bob Smith", "Bob Smith"), ("Bob's check cleared", "Bob")])
def test_paid_parse(text, who):
    assert tc.parse(text) == {"paid": who}


@pytest.mark.parametrize("text", ["I paid the supplier", "have I paid the rent", "who paid", "how much did I get paid",
                                  "I paid", "we paid the guys", "sent the invoice", "did Bob Smith pay?"])
def test_not_invoice_talk(text):
    p = tc.parse(text)
    assert not (p and (p.get("invoice") or p.get("paid")))


def test_round_trip(store):
    lid = store.add_lead("Bob Smith")
    store.set_lead_status(lid, "replied")
    out = tc.run(tc.parse("sent the invoice to bob smith for $4,500"), store)
    assert "Bob Smith's payment" in out and "WON" in out
    lead = store.lead(lid)
    assert lead["status"] == "won" and lead["value"] == 4500
    todo = store.todos()[0]
    assert todo["text"].startswith("Get paid: Bob Smith $4,500 (invoiced ")
    assert 13 * 86400 < todo["due"] - time.time() < 15 * 86400
    assert "ticked off" in tc.run(tc.parse("Bob Smith paid"), store)
    assert store.todos() == []
    assert tc.run(tc.parse("Ace Plumbing paid"), store) == ""  # not a lead, no invoice → the AI (build 193)


def test_late_invoice_shows_in_the_brief(store):
    from bravo import morning
    tc.run({"invoice": "Bob Smith", "amount": None}, store)
    later = time.time() + 15 * 86400
    assert "Unpaid: Bob Smith (1 day late)" in morning.compose(store, now=later)


def test_through_chat(web, store):  # noqa: F811
    out = wait(web, web("/api/chat", {"text": "sent the invoice to Ace Plumbing"})["job"])["result"]
    assert out.startswith("🧾")
