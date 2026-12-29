"""Build 352: a year of money as a spreadsheet for the accountant — payments in, expenses (with their job), invoices
sent — from the same records as "how much did I make this year?", so the totals agree."""
import csv
import io
import time

import pytest

from bravo import chatfix, export, recap, todochat, web as webmod
from bravo import expenses as x
from tests.test_web import web  # noqa: F401

TUE = time.mktime((2026, 12, 29, 10, 0, 0, 0, 0, -1))


@pytest.fixture
def books(store, monkeypatch):
    monkeypatch.setattr(time, "time", lambda: TUE)
    store.add_lead("Bob Smith", "")
    store.add_lead("Rivera", "")
    for t in ["billed Ace Plumbing 4500 on dec 1", "Ace Plumbing paid 2000 on dec 20", "Ace Plumbing paid",
              "billed Kim 900", "Rivera paid 1500 on 12/22", "billed Old Co 100 on dec 30"]:
        todochat.run(todochat.parse(chatfix.tidy(t) or t), store)  # dec 30 → 2025: not in 2026
    for t in ["spent 300 on lumber for the Smith job", "spent 80 on gas", "spent 50 on tape on dec 30"]:
        x.run(x.parse(t), store)
    return store


def test_rows_and_totals(books):
    r = export.year_csv(books, 2026)
    rows = list(csv.reader(io.StringIO(r["csv"])))
    assert rows[0] == ["Date", "Type", "Customer / item", "Job", "Amount", "Note"]
    body = [row for row in rows[1:] if row and row[0]]
    assert ["2026-12-20", "Money in", "Ace Plumbing", "", "2000.00", "part payment"] in body
    assert ["2026-12-29", "Money in", "Ace Plumbing", "", "2500.00", "invoice paid"] in body
    assert ["2026-12-22", "Money in", "Rivera", "", "1500.00", "payment"] in body
    assert ["2026-12-29", "Expense", "lumber", "Bob Smith", "300.00", ""] in body
    assert ["2026-12-01", "Invoice sent", "Ace Plumbing", "", "4500.00", "paid"] in body
    assert not any("Old Co" in row[2] or row[2] == "tape" for row in body)  # last year's
    y0 = time.mktime((2026, 1, 1, 0, 0, 0, 0, 0, -1))
    assert r["money_in"] == recap.collected(books, y0, time.mktime((2027, 1, 1, 0, 0, 0, 0, 0, -1))) == 6000
    assert r["expenses"] == 380 and r["invoiced"] == 5400 and r["filename"] == "bravo-money-2026.csv"


def test_endpoint(web, books):
    r = web("/api/money/export", {"year": "2026"})
    assert r["rows"] == 7 and "Total money in" in r["csv"]
    nxt = time.localtime().tm_year + 1
    import urllib.error
    for bad in (str(nxt), "abc"):  # a year that hasn't happened / not a year → 400
        with pytest.raises(urllib.error.HTTPError) as e:
            web("/api/money/export", {"year": bad})
        assert e.value.code == 400


def test_page_button():
    assert "Year for my accountant" in webmod.PAGE and "navigator.canShare" in webmod.PAGE
