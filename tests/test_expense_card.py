"""Build 333: 🛒 Spent this month card in 💰 Money (list, add, delete) and spending in the brief's month wrap-up."""
import time

from bravo import morning
from tests.test_web import wait, web  # noqa: F401


def test_card_endpoints(web, store):
    assert web("/api/expenses") == {"items": [], "total": 0, "count": 0, "collected": 0.0, "miles": 0, "trips": 0}  # build 423: + miles
    bad = web("/api/expense/add", {"what": "lumber", "amount": "lots"})
    assert not bad["ok"] and "number" in bad["message"]
    assert "What was it for" in web("/api/expense/add", {"what": "", "amount": "5"})["message"]
    ok = web("/api/expense/add", {"what": "Lumber", "amount": "$1,200"})
    assert ok["ok"] and "Saved: $1,200 — Lumber" in ok["message"]
    web("/api/expense/add", {"what": "gas", "amount": "1.5k"})
    r = web("/api/expenses")
    assert r["total"] == 2700 and r["count"] == 2 and r["items"][0]["what"] == "gas"
    web("/api/expense/delete", {"id": r["items"][0]["id"]})
    assert web("/api/expenses")["total"] == 1200


def test_page_has_card():
    from bravo import web as w
    assert 'id="spentcard"' in w.PAGE and "async function loadSpent(" in w.PAGE and "loadSpent();}" in w.PAGE


def test_month_wrap_includes_spent(store):
    lt = time.localtime()
    first = time.mktime((lt.tm_year, lt.tm_mon, 1, 12, 0, 0, 0, 0, -1))
    store.add_expense(400, "lumber", first - 5 * 86400)  # last month
    out = morning.month_wrap(store, time.time())
    assert "no payments logged" in out and "$400 spent" in out and "more out than in" not in out  # build 418
