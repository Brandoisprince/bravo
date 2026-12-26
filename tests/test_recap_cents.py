"""Build 284: the weekly recap, month summary, month wrap-up and the brief's unpaid total keep cents on exact
money (collected / billed / owed) — the same as invoices since build 282. Quotes stay whole dollars."""
import time

from bravo import morning, recap, todochat as tc


def say(store, t):
    return tc.run(tc.parse(t), store)


def test_month_and_week_keep_cents(store):
    store.add_lead("Bob Smith"); store.add_lead("Ace Plumbing")
    say(store, "billed Bob Smith 1,000.50"); say(store, "billed Ace Plumbing 250.25")
    say(store, "Bob Smith paid 400.25")
    out = recap.month_summary(store)
    assert "• 💵 Collected: $400.25" in out and "• 🧾 Billed: $1,250.75" in out
    assert "Still owed (all months): $850.50" in out
    week = recap.money_lines(store.todos(include_done=True), time.time(), recap.part_payments(store, time.time()))
    assert week[0].startswith("✅ $400.25 collected this week") and week[1].startswith("🧾 $850.50 still owed")


def test_brief_unpaid_total(store):
    now = time.time()
    rows = [{"id": 1, "who": "Bob", "amount": 100.5, "due": now - 86400 * 3, "text": ""},
            {"id": 2, "who": "Ace", "amount": 20.25, "due": now - 86400 * 3, "text": ""}]
    assert morning._unpaid_line(rows, now).startswith("Unpaid: $120.75 from 2 customers")


def test_whole_dollars_unchanged(store):
    store.add_lead("Bob Smith")
    say(store, "billed Bob Smith 4500")
    assert "• 🧾 Billed: $4,500 on 1 invoice" in recap.month_summary(store)
