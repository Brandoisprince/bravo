"""Build 392: "Ace Plumbing won't pay" and "write off the Ace invoice" went to the AI, which can't see invoices.
Now: "won't pay" gives the facts + options (chase, or write off) — nothing is sent; "write off X" takes it off
"who owes me" without counting it as money in, keeps the record, and "undo" puts it back."""
import pytest

from bravo import recap, todochat
from tests.test_web import wait, web  # noqa: F401


def say(web, t):
    r = web("/api/chat", {"text": t})
    return wait(web, r["job"])["result"] if r.get("handled") else "→AI"


@pytest.mark.parametrize("t,key,who", [
    ("write off the ace plumbing invoice", "write_off", "ace plumbing"), ("write off ace plumbing", "write_off", "ace plumbing"),
    ("mark bob's invoice as bad debt", "write_off", "bob"), ("write off the invoice for bob", "write_off", "bob"),
    ("ace plumbing won't pay", "nonpay", "ace plumbing"), ("bob refuses to pay me", "nonpay", "bob"),
    ("bob still hasn't paid", "nonpay", "bob")])
def test_parse(t, key, who):
    assert todochat.parse(t)[key] == who


@pytest.mark.parametrize("t", ["they won't pay", "write off it", "nobody pays"])
def test_parse_none(t):
    r = todochat.parse(t) or {}
    assert "write_off" not in r and "nonpay" not in r


def test_flow(web, store):
    say(web, "invoice ace plumbing 1200")
    say(web, "invoice bob 500")
    r = say(web, "ace plumbing won't pay")
    assert r.startswith("😕 ace plumbing $1,200 — invoiced 0 days ago.") and "write off ace plumbing" in r
    assert "$1,700 owed" in say(web, "who owes me")  # asking changed nothing
    r = say(web, "write off ace plumbing")
    assert r.startswith("🧾 Written off: ace plumbing $1,200.")
    assert recap.collected(store, 0, 9e12) == 0  # a write-off isn't money in
    assert any(t["text"].startswith("Written off: ace plumbing") and t["done"] for t in store.todos(include_done=True))
    assert "open again" in say(web, "undo")  # straight after (any other message ends the undo chance, build 295)
    assert "$1,700 owed" in say(web, "who owes me")
    say(web, "write off ace plumbing")
    assert "$500 owed" in say(web, "who owes me")


def test_unknown_names_go_to_the_ai(web, store):
    assert say(web, "my brother won't pay me back") == "→AI"
    assert say(web, "write off the truck") == "→AI"
