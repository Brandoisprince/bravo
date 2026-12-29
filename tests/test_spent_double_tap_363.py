"""Build 363: the 🛒 Spent card's Add had no busy guard and cleared its boxes only after the PC answered — a quick
double-tap saved the expense twice. Now the button is guarded on the phone, and the PC treats an identical expense
within 10 seconds as the same one (a retry on a bad connection)."""
import time

from bravo import web as webmod
from tests.test_web import web  # noqa: F401


def test_repeat_within_10s_saved_once(web, store):
    a = web("/api/expense/add", {"what": "lumber", "amount": "300"})
    b = web("/api/expense/add", {"what": "Lumber", "amount": "$300"})
    assert a["ok"] and b["ok"] and b.get("repeat") and b["message"] == "🧾 Already saved: $300 — Lumber."
    assert len(store.expenses()) == 1


def test_different_or_later_is_new(web, store):
    web("/api/expense/add", {"what": "lumber", "amount": "300"})
    web("/api/expense/add", {"what": "lumber", "amount": "310"})
    web("/api/expense/add", {"what": "gas", "amount": "300"})
    store.db.execute("UPDATE expenses SET created=created-60")
    web("/api/expense/add", {"what": "lumber", "amount": "300"})  # a minute later: a real second purchase
    assert len(store.expenses()) == 4


def test_page_guard():
    assert "let spentBusy=false" in webmod.PAGE and "if(spentBusy)return;spentBusy=true" in webmod.PAGE
