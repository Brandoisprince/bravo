"""Build 402: "export my numbers for taxes" / "I need my 2026 numbers for my accountant" went to the AI. BRAVO now
points at the 📤 button, says which year and how many lines it holds — and never emails or uploads it."""
import time

import pytest

from bravo import export
from tests.test_web import wait, web  # noqa: F401


@pytest.mark.parametrize("t", ["export my numbers for taxes", "i need my 2026 numbers for my accountant",
                               "download my expenses", "export to excel", "give me a spreadsheet of my money",
                               "tax report", "send my books to my accountant", "how do i get a csv of my expenses",
                               "download my 2026 numbers", "print my tax report"])
def test_asks(t):
    assert export._ASK.match(t)


@pytest.mark.parametrize("t", ["export the photos", "send me the estimate", "get my report card", "give me a report",
                               "give me money", "need money", "make a spreadsheet for the job"])
def test_not_asks(t):
    assert not export._ASK.match(t)


def test_answer_year_and_count(store):
    jan = time.mktime((2027, 1, 2, 10, 0, 0, 0, 0, -1))
    store.add_expense(300, "lumber", time.mktime((2026, 6, 15, 10, 0, 0, 0, 0, -1)), None)
    r = export.chat_answer("export my numbers for taxes", store, jan)  # January → last year
    assert r.startswith("📤 Your 2026 spreadsheet (1 line): 💰 Money tab → “📤 Year for my accountant”.")
    assert "never email or upload" in r
    r = export.chat_answer("download my 2027 numbers", store, jan)
    assert "Your 2027 spreadsheet (nothing logged yet)" in r


def test_chat(web, store):
    r = web("/api/chat", {"text": "I need my numbers for my accountant"})
    assert r.get("handled") and "📤 Year for my accountant" in wait(web, r["job"])["result"]
