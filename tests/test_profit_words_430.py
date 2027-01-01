"""Build 430: profit questions with a period ("profit last year", "net income 2026", "what did I clear in December",
"was I profitable last year") went to the AI — only "what's my profit" worked."""
import pytest

from bravo import todochat


@pytest.mark.parametrize("t,want", [("what was my profit in 2026", {"year_of": 2026}),
                                    ("profit last year", {"year_of": "last"}), ("net income 2026", {"year_of": 2026}),
                                    ("what did i clear in december", {"month_of": 12, "year": None}),
                                    ("how much did i keep last year", {"year_of": "last"}),
                                    ("profit for december", {"month_of": 12, "year": None}),
                                    ("my profit this year", {"year_of": "this"}),
                                    ("was i profitable last year", {"year_of": "last"}),
                                    ("am i profitable", {"month": "this"})])
def test_parse(t, want):
    assert todochat.parse(t) == want


@pytest.mark.parametrize("t", ["net 30 terms", "profit margin on drywall"])
def test_left_alone(t):
    assert todochat.parse(t) is None
