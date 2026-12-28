"""Build 327: "find roofers in Mississauga" in Chat runs the Google Maps business search; "add 1" / "add Joe's
Roofing as a lead" saves one with its listing facts. Nothing is sent to any business."""
import json

import pytest

from bravo import prospect
from tests.test_prospect import RAW
from tests.test_web import wait, web  # noqa: F401


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    prospect._LAST.clear()
    monkeypatch.setenv(prospect.KEY_NAME, "AIza" + "x" * 35)
    monkeypatch.setattr(prospect, "_default_http", lambda u, h, b: (200, json.dumps(RAW)))
    yield
    prospect._LAST.clear()


@pytest.mark.parametrize("t,what,where", [
    ("find roofers in Mississauga", "roofers", "Mississauga"),
    ("find me plumbers near Brampton", "plumbers", "Brampton"),
    ("search for hair salons in Toronto", "hair salons", "Toronto"),
    ("look up landscapers around Oakville", "landscapers", "Oakville"),
    ("any restaurants near Milton?", "restaurants", "Milton"),
    ("can you find some local painters near Hamilton, ON", "painters", "Hamilton, ON"),
    ("find roofers near Mayfield", "roofers", "Mayfield"),
    ("find plumbers near 90210", "plumbers", "90210"),
])
def test_finds(t, what, where):
    assert prospect.chat_parse(t) == {"find": what, "where": where}


@pytest.mark.parametrize("t", ["find my keys", "look for the invoice", "find Bob in my leads", "any messages in my inbox",
                               "look up invoices in November", "find roofers in may", "find the jobs in march",
                               "find receipts in 2025", "find stuff in my car", "any jobs in progress", "add milk"])
def test_not_a_search(t):
    assert prospect.chat_parse(t) is None


def test_add_number_before_any_search(store):
    assert "Search first" in prospect.chat_run(prospect.chat_parse("add 2"), store)


def test_chat_search_then_add(web, store):
    r = wait(web, web("/api/chat", {"text": "find roofers in Mississauga"})["job"])["result"]
    assert r.startswith("🔎 3 open businesses") and "1. Joe's Roofing" in r and "no website" in r
    assert "Say “add 1”" in r and "nothing is sent" in r
    r2 = wait(web, web("/api/chat", {"text": "add 1"})["job"])["result"]
    assert "Added Joe's Roofing as a lead" in r2 and "Nothing was sent" in r2
    lead = [d for d in store.leads() if d["name"] == "Joe's Roofing"][0]
    assert "(555) 111-2222" in lead["note"] and "maps.google.com" in lead["note"]
    r3 = wait(web, web("/api/chat", {"text": "add Joe's Roofing as a lead"})["job"])["result"]
    assert "already in your leads" in r3
    r4 = wait(web, web("/api/chat", {"text": "add the second one"})["job"])["result"]
    assert "Added Meh Roofing" in r4
    assert "Pick a number from 1 to 3" in wait(web, web("/api/chat", {"text": "add 9"})["job"])["result"]
    assert not store.todos()  # none of that became a to-do


def test_chat_without_key(web, monkeypatch):
    monkeypatch.delenv(prospect.KEY_NAME)
    r = wait(web, web("/api/chat", {"text": "find roofers in Mississauga"})["job"])["result"]
    assert "isn't linked yet" in r and "🔎 Find businesses" in r
