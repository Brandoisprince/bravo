"""Build 350: build 349 dated "…paid … on dec 20"; the other ways to say money came in still lost the day —
"got a check from Ace for 900 on monday" was taken as ticking off a to-do, and "got the deposit from Ace on monday"
put "on monday" into the customer's name."""
import time

import pytest

from bravo import chatfix, todochat

TUE = time.mktime((2026, 12, 29, 10, 0, 0, 0, 0, -1))


def parse(t):
    return todochat.parse(chatfix.tidy(t) or t)


@pytest.mark.parametrize("t,past", [
    ("got a check from Ace Plumbing for 900 on monday", "monday"), ("received 900 from Ace Plumbing yesterday", "yesterday"),
    ("got 900 from Ace Plumbing on dec 20", "dec 20"), ("Ace Plumbing zelled me 800 on monday", "monday"),
    ("Ace Plumbing sent me 2000 yesterday", "yesterday")])
def test_money_in_keeps_the_day(t, past):
    c = parse(t)
    assert c["paid"] == "Ace Plumbing" and c["past"] == past


def test_deposit_keeps_name_and_day(store, monkeypatch):
    monkeypatch.setattr(time, "time", lambda: TUE)
    c = parse("got the deposit from Ace Plumbing on monday")
    assert c == {"deposit_q": "Ace Plumbing", "past": "monday"}
    assert "Say “Ace Plumbing paid 2000 monday”" in todochat.run(c, store)


def test_logged_on_that_day(store, monkeypatch):
    monkeypatch.setattr(time, "time", lambda: TUE)
    todochat.run(parse("billed Ace Plumbing 4500"), store)
    r = todochat.run(parse("got a check from Ace Plumbing for 900 on monday"), store)
    assert "on Dec 28" in r
    a = [a for a in store.audit_log() if a["event"] == "money.part"][0]
    assert time.strftime("%m-%d", time.localtime(a["created"])) == "12-28"


@pytest.mark.parametrize("t", ["got the truck back on monday", "sent the invoice yesterday", "got home yesterday",
                               "gave the crew the day off on friday", "my check bounced last friday"])
def test_not_money_unchanged(t):
    c = parse(t) or {}
    assert not c.get("paid") and not c.get("deposit_q") and "past" not in c
