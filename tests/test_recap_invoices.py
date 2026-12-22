"""Build 192: the weekly recap shows money collected this week and still owed."""
import time

from bravo import recap, todochat as tc

DAY = 86400


def test_lines(store):
    tc.run({"invoice": "Bob Smith", "amount": 4500}, store)
    tc.run({"invoice": "Ace Plumbing", "amount": 1200}, store)
    tc.run({"invoice": "Cole Roofing", "amount": None}, store)
    ace = next(t for t in store.todos() if "Ace" in t["text"])
    store.set_todo_due(ace["id"], time.time() - 3 * DAY)
    r = recap.weekly_pipeline(store)
    assert "🧾 $5,700 still owed on 3 invoices — 1 late, chase today." in r["lines"]
    tc.run(tc.parse("Bob Smith paid"), store)
    r = recap.weekly_pipeline(store)
    assert "✅ $4,500 collected this week (1 invoice)." in r["lines"]
    assert "🧾 $1,200 still owed on 2 invoices — 1 late, chase today." in r["lines"]


def test_old_payments_not_this_week(store):
    tc.run({"invoice": "Bob Smith", "amount": 4500}, store)
    t = store.todos()[0]
    store.complete_todo(t["id"])
    store.db.execute("UPDATE todos SET done_at=? WHERE id=?", (time.time() - 10 * DAY, t["id"]))
    assert not any("collected" in l for l in recap.weekly_pipeline(store)["lines"])


def test_no_invoices_no_lines(store):
    assert recap.money_lines([], time.time()) == []
