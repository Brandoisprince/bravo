"""Build 351: "billed Ace Plumbing 4500 on dec 1" made a customer called "Ace Plumbing 4500" with no amount, dated
today; "invoiced Rivera 2000 last friday" / "billed Kim 900 yesterday" went to the AI. Now the invoice is dated the
day you say — so it's late on time, and it counts in the month it was billed."""
import time

import pytest

from bravo import chatfix, recap, todochat

TUE = time.mktime((2026, 12, 29, 10, 0, 0, 0, 0, -1))
JAN4 = time.mktime((2027, 1, 4, 10, 0, 0, 0, 0, -1))


def say(store, t):
    c = todochat.parse(chatfix.tidy(t) or t)
    return c, (todochat.run(c, store) if c else "")


@pytest.fixture
def tue(monkeypatch):
    monkeypatch.setattr(time, "time", lambda: TUE)


def test_old_invoice_is_late(store, tue):
    c, r = say(store, "billed Ace Plumbing 4500 on dec 1")
    assert c == {"invoice": "Ace Plumbing", "amount": 4500.0, "past": "dec 1"}
    assert "invoiced Dec 1. It was due by Dec 15, so it's already 14 days late" in r
    assert store.todos()[0]["text"] == "Get paid: Ace Plumbing $4,500 (invoiced Dec 1)"
    assert "(14 days late)" in todochat.run({"owed": True}, store)


@pytest.mark.parametrize("t,who,inv", [("invoiced Rivera 2000 last friday", "Rivera", "Dec 25"),
                                       ("billed Kim 900 yesterday", "Kim", "Dec 28"),
                                       ("sent Bob Smith an invoice for 1200 on 12/10", "Bob Smith", "Dec 10")])
def test_dated(store, tue, t, who, inv):
    c, _ = say(store, t)
    assert c["invoice"] == who
    assert store.todos()[0]["text"].endswith(f"(invoiced {inv})")


def test_no_amount_still_ai(store, tue):
    assert todochat.parse("bill Johnson on monday") is None
    assert todochat.parse("invoice the client") is None


def test_december_invoice_entered_in_january(store, monkeypatch):
    monkeypatch.setattr(time, "time", lambda: JAN4)
    say(store, "billed Ace Plumbing 4500 on dec 20")
    dec = recap.month_summary(store, now=JAN4, last=True)
    jan = recap.month_summary(store, now=JAN4)
    assert "Billed: $4,500" in dec and "Billed" not in jan
