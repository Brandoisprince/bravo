"""Build 330: expenses by chat — "spent 300 on lumber", "how much did I spend this month?". Plus the Windows
"%-d" crash that broke lead notes and "did Ace pay?" on the owner's PC."""
import pathlib
import re
import time

import pytest

from bravo import expenses
from tests.test_web import wait, web  # noqa: F401


@pytest.mark.parametrize("t,amt,what", [
    ("spent 300 on lumber", 300, "lumber"), ("I spent $1,250.50 at Home Depot", 1250.5, "Home Depot"),
    ("spent 2k on drywall", 2000, "drywall"), ("paid 80 for gas", 80, "gas"), ("bought lumber for 300", 300, "lumber"),
    ("bought $300 of lumber", 300, "lumber"), ("expense 300 lumber", 300, "lumber"), ("expense: gas 80", 80, "gas"),
    ("the permit cost me $450", 450, "the permit")])
def test_log_forms(t, amt, what):
    c = expenses.parse(t)
    assert c["log"] == amt and c["what"] == what


@pytest.mark.parametrize("t", ["spent the day at the site", "spent 3 hours on the deck", "I paid it",
                               "Ace Plumbing paid 2000", "paid Ace Plumbing 500", "how much did I make this month",
                               "billed Ace 500", "bought it for 20"])
def test_not_expenses(t):
    assert expenses.parse(t) is None


@pytest.mark.parametrize("t,p,on", [("how much did I spend this month", "this month", ""),
                                    ("how much did I spend on lumber", "this year", "lumber"),
                                    ("how much did we spend in november", "in november", ""),
                                    ("what are my expenses", "this month", ""), ("expenses this week", "this week", ""),
                                    ("show my expenses last month", "last month", "")])
def test_ask_forms(t, p, on):
    assert expenses.parse(t) == {"ask": p, "on": on}


def test_chat_flow(web, store):
    r = wait(web, web("/api/chat", {"text": "spent 300 on lumber"})["job"])["result"]
    assert r.startswith("🧾 Saved: $300 — lumber.") and "$300 spent this month" in r
    wait(web, web("/api/chat", {"text": "paid 80 for gas"})["job"])
    wait(web, web("/api/chat", {"text": "bought more lumber for 120.50"})["job"])
    r = wait(web, web("/api/chat", {"text": "how much did I spend this month?"})["job"])["result"]
    assert r.startswith("🧾 $500.50 spent this month (3 expenses).") and "gas: $80" in r
    r = wait(web, web("/api/chat", {"text": "how much did I spend on lumber"})["job"])["result"]
    assert r.startswith("🧾 $420.50 spent on lumber this year (2 expenses).")
    r = wait(web, web("/api/chat", {"text": "delete the last expense"})["job"])["result"]
    assert "Removed the last expense: $120.50" in r and len(store.expenses()) == 2
    assert not store.todos()  # none of it became a to-do


def test_bought_also_ticks_matching_todo(web, store):
    store.add_todo("Buy lumber")
    r = wait(web, web("/api/chat", {"text": "bought the lumber for 300"})["job"])["result"]
    assert "Saved: $300" in r and "Ticked off" in r and not store.todos()


def test_no_expenses_yet(store):
    assert "No expenses saved this month" in expenses.run({"ask": "this month", "on": ""}, store)


def test_yesterday(store):
    now = time.time()
    expenses.run(expenses.parse("paid $45 for parking yesterday"), store, now=now)
    assert abs(store.expenses()[0]["created"] - (now - 86400)) < 5


def test_no_unix_only_date_formats_anywhere():
    """'%-d' works on Linux/Mac but Windows' strftime raises ValueError — BRAVO runs on Windows."""
    bad = []
    for f in pathlib.Path("bravo").rglob("*.py"):
        for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            code = line.split("#", 1)[0]
            if re.search(r"strftime\([^)]*%-[a-zA-Z]", code) or re.search(r"[\"'][^\"']*%-[dmHIMjy][^\"']*[\"']", code):
                bad.append(f"{f}:{i}")
    assert not bad, bad


def test_lead_note_date_without_unix_format(store):
    lid = store.add_lead("Ace Plumbing", "")
    store.add_lead_note(lid, "wants the deck done by Friday")
    lt = time.localtime()
    assert store.lead(lid)["note"] == f"{time.strftime('%b', lt)} {lt.tm_mday}: wants the deck done by Friday"
