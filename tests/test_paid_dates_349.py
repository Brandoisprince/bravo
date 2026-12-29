"""Build 349: "Ace paid 2000 on dec 20" / "Rivera paid 1500 on 12/22" / "…paid last friday" went to the AI, and
"Bob paid 6000 yesterday" was logged as today. Now the money is logged on the day you say."""
import time

import pytest

from bravo import chatfix, leadchat, todochat

TUE = time.mktime((2026, 12, 29, 10, 0, 0, 0, 0, -1))
JAN4 = time.mktime((2027, 1, 4, 10, 0, 0, 0, 0, -1))
FRI = time.mktime((2027, 1, 8, 10, 0, 0, 0, 0, -1))


def say(store, t):
    t2 = chatfix.tidy(t) or t
    c = leadchat.parse(t2) or todochat.parse(t2)
    return c, todochat.run(c, store)


def day(ts):
    return time.strftime("%m-%d", time.localtime(ts))


@pytest.fixture
def tue(monkeypatch):
    monkeypatch.setattr(time, "time", lambda: TUE)


def test_part_and_full_dated(store, tue):
    say(store, "billed Ace Plumbing 4500")
    c, r = say(store, "Ace Plumbing paid 2000 on dec 20")
    assert c["past"] == "dec 20" and "in from Ace Plumbing on Dec 20." in r
    _, r = say(store, "Ace Plumbing paid last friday")
    assert r.startswith("💵 Paid on Dec 25 — ticked off")
    part = [a for a in store.audit_log() if a["event"] == "money.part"][0]
    assert day(part["created"]) == "12-20"
    done = dict(store.db.execute("SELECT done_at FROM todos").fetchone())
    assert day(done["done_at"]) == "12-25"


def test_no_invoice_dated(store, tue):
    store.add_lead("Rivera", "")
    store.add_lead("Bob Smith", "")
    assert "$1,500 in from Rivera on Dec 22." in say(store, "Rivera paid 1500 on 12/22")[1]
    assert "$6,000 in from Bob Smith yesterday." in say(store, "Bob Smith paid 6000 yesterday")[1]
    got = sorted(day(a["created"]) for a in store.audit_log() if a["event"] == "money.in")
    assert got == ["12-22", "12-28"]


def test_december_money_logged_in_january(store, monkeypatch):
    monkeypatch.setattr(time, "time", lambda: JAN4)
    store.add_lead("Rivera", "")
    say(store, "Rivera paid 1500 on dec 30")
    a = [a for a in store.audit_log(since=0) if a["event"] == "money.in"][0]
    assert time.strftime("%Y-%m-%d", time.localtime(a["created"])) == "2026-12-30"
    from bravo import recap
    dec = time.mktime((2026, 12, 1, 0, 0, 0, 0, 0, -1))
    jan = time.mktime((2027, 1, 1, 0, 0, 0, 0, 0, -1))
    assert recap.collected(store, dec, jan) == 1500 and recap.collected(store, jan, JAN4 + 1) == 0


def test_last_friday_on_a_friday_is_a_week_ago(monkeypatch):
    from bravo.expenses import past_day
    assert time.strftime("%m-%d", time.localtime(past_day("last friday", FRI))) == "01-01"
    assert time.strftime("%m-%d", time.localtime(past_day("friday", FRI))) == "01-08"


def test_not_a_customer_still_left_alone(store, tue):
    assert todochat.parse("my wife paid the bill yesterday") is None
    assert say(store, "Kim paid")[1] == "" or "Kim" in say(store, "Kim paid")[1]
