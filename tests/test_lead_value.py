"""Build 144: what a job is worth — set it by chat, see it in the weekly recap."""
import time

import pytest
from bravo import leadchat, recap

L = [{"id": 1, "name": "Ace Plumbing"}, {"id": 2, "name": "Bob Smith"}]


@pytest.mark.parametrize("text,cmd", [
    ("we won Ace Plumbing for $4,500", {"move": [1], "status": "won", "value": 4500.0}),
    ("Ace Plumbing signed for $12k", {"move": [1], "status": "won", "value": 12000.0}),
    ("Ace Plumbing is worth $4,500", {"value": 4500.0, "for": [1]}),
    ("the Ace Plumbing job is $4.5k", {"value": 4500.0, "for": [1]}),
])
def test_value_phrases(text, cmd):
    assert leadchat.parse(text, L) == cmd


@pytest.mark.parametrize("text", ["we won the lottery for $5", "I paid Bob Smith $500", "lunch is $12"])
def test_not_values(text):
    assert leadchat.parse(text, L) is None


def test_value_saved_and_in_recap(store):
    a = store.add_lead("Ace Plumbing")
    b = store.add_lead("Bob Smith")
    out = leadchat.run(leadchat.parse("we won Ace Plumbing for $4,500", store.leads()), store)
    assert "WON" in out and "$4,500" in out and store.lead(a)["value"] == 4500
    leadchat.run(leadchat.parse("Bob Smith is worth $2k", store.leads()), store)
    r = recap.summarize(store.leads(), time.time())
    assert r["won_week_usd"] == 4500 and r["open_usd"] == 2000 and "($4,500)" in r["headline"]
    assert any("$4,500 in jobs won this week" in x for x in r["lines"])


def test_old_database_gets_value_column(tmp_path):
    import sqlite3
    from bravo.store import Store
    db = tmp_path / "old.db"
    c = sqlite3.connect(db)
    c.execute("CREATE TABLE leads (id INTEGER PRIMARY KEY, name TEXT NOT NULL, note TEXT NOT NULL DEFAULT '', "
              "status TEXT NOT NULL DEFAULT 'new', created REAL NOT NULL, updated REAL NOT NULL)")
    c.execute("INSERT INTO leads(name, created, updated) VALUES ('Old Co', 1, 1)")
    c.commit(); c.close()
    s = Store(db)
    assert s.leads()[0]["value"] == 0
    s.set_lead_value(1, 900)
    assert s.lead(1)["value"] == 900
