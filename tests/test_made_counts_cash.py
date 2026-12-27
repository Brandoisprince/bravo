"""Build 316: "how much did I make this week" said "No jobs marked won" when $1,000 had just come in (it only counted
won leads). Money collected now comes first. Also "Johnson paid the rest" / "is paid up" / "'s all paid" went to the AI."""
import pytest

from bravo import chatfix, leadchat, todochat as tc


def say(store, q):
    t = chatfix.tidy(q) or q
    c = tc.parse(t)
    if c:
        return tc.run(c, store)
    lc = leadchat.parse(t, store.leads())
    return leadchat.run(lc, store) if lc else None


@pytest.fixture
def johnson(store):
    say(store, "Johnson owes me 3200 for the bathroom")
    say(store, "Johnson sent 1000")
    return store


def test_part_payment_counts(johnson):
    assert say(johnson, "how much did I make this week").startswith("💵 $1,000 came in this week")


@pytest.mark.parametrize("q", ["Johnson paid the rest", "Johnson paid the balance", "Johnson paid it off",
                               "Johnson is paid up", "Johnson's all paid", "Johnson paid what he owed"])
def test_the_rest(johnson, q):
    assert say(johnson, q).startswith("💵 Paid — ticked off “Get paid: Johnson")
    assert say(johnson, "how much did I make this week").startswith("💵 $3,200 came in this week")


@pytest.mark.parametrize("q", ["Johnson is paid", "the crew is paid", "I paid the rest"])
def test_not_a_customer_paying(johnson, q):
    say(johnson, q)
    assert any(t["text"].startswith("Get paid: Johnson") for t in johnson.todos())


def test_cash_and_wins_together(johnson):
    say(johnson, "Johnson paid the rest")
    johnson.add_lead("Garcia Remodeling", "")
    say(johnson, "quoted Garcia Remodeling 15k")
    say(johnson, "Garcia Remodeling signed")
    out = say(johnson, "how much did I make this week")
    assert out.startswith("💵 $3,200 came in this week") and "🏆 1 job won" in out and "$15,000" in out
    assert "$3,200 collected" in say(johnson, "how much did I make this year")  # the year summary (build 291)
    assert " in in " not in out


def test_nothing(store):
    assert say(store, "how much did I make this week").startswith("💵 Nothing marked paid and no jobs marked won")
