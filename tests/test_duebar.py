"""Build 204: the due bar says how overdue (same words as the brief), has thumb-sized buttons, and invoice
reminders get "💵 Paid" + a 3-day snooze instead of "✓ Done / Snooze 1 hr"."""
import time

from bravo import todochat as tc
from bravo import web as webmod
from tests.test_web import web  # noqa: F401


def at(y, m, d, h, mi=0):
    return time.mktime((y, m, d, h, mi, 0, 0, 0, -1))


def test_todo_view_overdue_words():
    now = at(2026, 12, 23, 20)
    v = webmod._todo_view({"id": 1, "text": "Order lumber", "due": at(2026, 12, 22, 15)}, now)
    assert v["due_now"] and v["overdue"] == "a day overdue"
    v = webmod._todo_view({"id": 2, "text": "Call", "due": now - 600}, now)
    assert v["due_now"] and "overdue" not in v          # just due: no "overdue" yet
    v = webmod._todo_view({"id": 3, "text": "Later", "due": now + 600}, now)
    assert not v["due_now"] and "overdue" not in v


def test_snoozing_an_invoice_keeps_it_an_invoice(web, store):  # noqa: F811
    tc.run({"invoice": "Bob Smith", "amount": 4500}, store)
    t = store.todos()[0]
    r = web("/api/todo/due", {"id": t["id"], "when": "in 3 days"})
    assert r["ok"]
    t2 = store.todo(t["id"])
    assert t2["text"] == t["text"] and t2["due"] > time.time() + 2.9 * 86400


def test_page():
    p = webmod.PAGE
    assert 'el("button","btn alt",inv?"💵 Paid":"✓ Done")' in p and 'inv?"in 3 days":"in 1 hour"' in p
    assert 'ok.style.cssText="padding:6px 10px;font-size:13px;min-height:44px' in p


def test_todo_tab_says_how_overdue():
    assert 't.overdue?"⏰ "+t.overdue[0].toUpperCase()+t.overdue.slice(1)+" — was due "+t.due_label' in webmod.PAGE
