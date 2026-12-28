"""Build 340: "spent 300 on lumber for the Smith job" was saved as one item "lumber for the Smith job". Now the cost
is tied to the job (the lead), so you can ask what a job cost and what's left of its price."""
import time

import pytest

from bravo import expenses, leadchat
from tests.test_web import wait, web  # noqa: F401


@pytest.fixture
def leads(store):
    a = store.add_lead("Bob Smith", "")
    store.set_lead_value(a, 8000)
    store.add_lead("Sun Valley Pools", "")
    store.add_lead("Lumber Co", "")
    return a


def run(store, t):
    return expenses.run(expenses.parse(t), store)


def test_job_cost_flow(store, leads):
    r = run(store, "spent 300 on lumber for the Smith job")
    assert r.startswith("🧾 Saved: $300 — lumber, on the Bob Smith job.") and "$7,700 is left after costs" in r
    assert "on the Sun Valley Pools job" in run(store, "spent 120 on tile for Sun Valley")
    assert "gas for the truck" in run(store, "spent 50 on gas for the truck")  # not a job
    assert "spent this month" in run(store, "spent 70 on lumber")
    r = run(store, "how much did I spend on the Smith job")
    assert r.startswith("🧾 $300 spent on the Bob Smith job (1 expense).")
    r = run(store, "how much did I spend on lumber")
    assert r.startswith("🧾 $370 spent on lumber")  # items first — the "Lumber Co" lead doesn't take over
    info = leadchat.lead_info(store, leads, time.time())
    assert "💵 Worth $8,000. 🛒 $300 spent on it — $7,700 left." in info


def test_over_budget(store, leads):
    run(store, "spent 9000 on materials for the Smith job")
    assert "costs are $1,000 over that" in run(store, "how much did I spend on the Smith job")


def test_unknown_job_stays_plain(store, leads):
    assert "paint for the Jones job." in run(store, "spent 200 on paint for the Jones job")


def test_old_database_gets_the_column(tmp_path):
    import sqlite3
    from bravo.store import Store
    p = tmp_path / "old.db"
    db = sqlite3.connect(p)
    db.execute("CREATE TABLE expenses (id INTEGER PRIMARY KEY, amount REAL NOT NULL, what TEXT NOT NULL DEFAULT '', "
               "created REAL NOT NULL)")
    db.execute("INSERT INTO expenses(amount, what, created) VALUES (10, 'gas', 1)")
    db.commit()
    db.close()
    s = Store(p)
    assert s.expenses()[0]["lead_id"] is None and s.add_expense(5, "x", lead_id=1)
