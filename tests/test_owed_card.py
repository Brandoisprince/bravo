"""Build 191: Money tab "💵 Owed to you" — list open invoices, add one, mark paid."""
import time

from bravo import web as webmod
from tests.test_web import web  # noqa: F401


def test_add_list_and_pay(web, store):  # noqa: F811
    r = web("/api/owed/add", {"who": "Bob Smith", "amount": "4,500"})
    assert r["ok"] and r["message"].startswith("🧾")
    web("/api/owed/add", {"who": "Ace Plumbing", "amount": ""})
    old = next(x for x in store.todos() if "Bob" in x["text"])
    store.set_todo_due(old["id"], time.time() - 2 * 86400)
    o = web("/api/owed")
    assert o["total"] == 4500
    assert [(x["who"], x["amount"], x["late_days"]) for x in o["invoices"]] == [
        ("Bob Smith", 4500, 2), ("Ace Plumbing", 0, 0)]
    web("/api/todo/done", {"id": o["invoices"][0]["id"], "done": True})
    assert [x["who"] for x in web("/api/owed")["invoices"]] == ["Ace Plumbing"]


def test_bad_input(web):  # noqa: F811
    assert not web("/api/owed/add", {"who": "", "amount": "5"})["ok"]
    assert "number" in web("/api/owed/add", {"who": "Bob", "amount": "lots"})["message"]
    assert web("/api/owed/add", {"who": "Bob", "amount": "4.5k"})["ok"]


def test_page_has_the_card():
    p = webmod.PAGE
    assert 'id="owedlist"' in p and "loadOwed();" in p and 'el("button","btn","💵 Paid")' in p
