"""Build 429: "income for December", "2026 revenue", "sales last year", "how much did I earn in December" went to the
AI — only "how much did I make …" worked. "Income tax" / "sales tax for 2026" stay with the AI."""
import pytest

from bravo import todochat
from tests.test_web import wait, web  # noqa: F401


@pytest.mark.parametrize("t,want", [("income for december", {"month_of": 12, "year": None}),
                                    ("december income", {"month_of": 12, "year": None}),
                                    ("what came in in december", {"month_of": 12, "year": None}),
                                    ("how much did i earn in december", {"month_of": 12, "year": None}),
                                    ("revenue 2026", {"year_of": 2026}), ("2026 revenue", {"year_of": 2026}),
                                    ("total income 2026", {"year_of": 2026}), ("gross for 2026", {"year_of": 2026}),
                                    ("sales last year", {"year_of": "last"}), ("my income this year", {"year_of": "this"}),
                                    ("what was my income last month", {"month": "last"})])
def test_parse(t, want):
    assert todochat.parse(t) == want


@pytest.mark.parametrize("t", ["income tax", "sales tax for 2026", "revenue canada"])
def test_not_income_question(t):
    assert todochat.parse(t) is None


def test_chat(web, store):
    r = web("/api/chat", {"text": "2026 revenue"})
    assert r.get("handled") and wait(web, r["job"])["result"].startswith("📊 2026")
