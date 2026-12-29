"""Build 293: everyday ways money comes in went to the AI — "has everyone paid?", "Ace sent 2000", "zelled me 800",
"Ace sent the deposit". Money YOU paid out ("I gave the supplier 500") and non-money ("sent me 3 photos") never count."""
import pytest

from bravo import chatfix, todochat as tc


def say(store, text):
    return tc.run(tc.parse(chatfix.tidy(text) or text), store)


@pytest.mark.parametrize("q", ["has everyone paid?", "has everyone paid me yet", "is anyone late paying",
                               "anybody owe me money", "does anyone owe me anything"])
def test_owed_questions(q):
    assert tc.parse(q) == {"owed": True}


@pytest.mark.parametrize("q,amt", [("Ace Plumbing sent 2000", 2000), ("Ace Plumbing sent me $2,000 today", 2000),
                                   ("Ace Plumbing gave me 500", 500), ("Ace Plumbing zelled me 800", 800),
                                   ("Ace Plumbing venmoed me 300", 300), ("Ace Plumbing wired me 5k for the kitchen", 5000),
                                   ("Ace Plumbing paid 2000 yesterday", 2000)])
def test_money_in(q, amt):
    want = {"paid": "Ace Plumbing", "part": float(amt)}
    if q.endswith("yesterday"):  # build 349: the day it came in is kept
        want["past"] = "yesterday"
    assert tc.parse(chatfix.tidy(q)) == want


@pytest.mark.parametrize("q", ["I gave the supplier 500", "I sent 500", "we sent 2000", "Bob sent me 3 photos",
                               "Ace sent the plans", "Bob wired me the panel", "Ace gave 2 weeks notice"])
def test_not_money_in(q):
    cmd = tc.parse(chatfix.tidy(q) or q)
    assert not (cmd and (cmd.get("paid") or cmd.get("deposit_q"))), cmd


def test_sent_lowers_what_they_owe(store):
    say(store, "billed Ace Plumbing 4500")
    out = say(store, "Ace Plumbing sent 2000")
    assert "$2,000" in out and "$2,500" in out, out


@pytest.mark.parametrize("q,who", [("Ace sent the deposit", "Ace"), ("Ace Plumbing sent their deposit today", "Ace Plumbing"),
                                   ("got the deposit from Ace Plumbing", "Ace Plumbing")])
def test_deposit_asks_how_much(store, q, who):
    out = say(store, q)
    assert out.startswith(f"💵 Nice — how much was {who}'s deposit?") and f"“{who} paid 2000”" in out
    assert not store.todos()
