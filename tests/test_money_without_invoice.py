"""Build 273: "Bob Smith paid 6000" with no invoice on file used to vanish — "how much did I make this month?"
still said $0. Now it's logged and counted (month and week)."""
import time

from bravo import recap, todochat as tc


def say(store, t):
    return tc.run(tc.parse(t), store)


def test_logged_and_counted(store):
    store.add_lead("Bob Smith")
    assert "Logged" in say(store, "Bob Smith paid 6000")
    assert "Logged" in say(store, "got 3k deposit from Bob Smith")
    out = recap.month_summary(store)
    assert "💵 Collected: $9,000 (2 other payments)" in out, out
    week = recap.money_lines(store.todos(include_done=True), time.time(), recap.part_payments(store, time.time()))
    assert week[0] == "✅ $9,000 collected this week (2 other payments)."


def test_mixed_with_an_invoice(store):
    store.add_lead("Bob Smith"); store.add_lead("Ace Plumbing")
    say(store, "billed Ace Plumbing 1000"); say(store, "Ace Plumbing paid")
    say(store, "Bob Smith paid 500")
    assert "💵 Collected: $1,500 (1 invoice paid, 1 other payment)" in recap.month_summary(store)


def test_no_amount_says_it_wasnt_counted(store):
    store.add_lead("Bob Smith")
    out = say(store, "Bob Smith paid")
    assert "isn't in your totals yet" in out and "Bob Smith paid 4500" in out
    assert "nothing marked paid yet" in recap.month_summary(store)
