"""Build 142: '$12k' is 12,000 in the invoice math check (no false alarm), and clearer wording."""
import pytest
from bravo import docs


@pytest.mark.parametrize("text", [
    "Roof $12k\nGutters $1,500\nTotal $13,500",
    "Roof $12K\nGutters $1.5k\nTotal $13.5k",
    "Addition $1.2 million\nPermits $5,000\nTotal $1,205,000",
    "Labor $500\nMaterials $300\nTotal $800",
])
def test_k_and_m_amounts_add_up(text):
    assert docs.check_math(text) == ""


def test_real_mistake_still_caught_with_k():
    w = docs.check_math("Roof $12k\nGutters $1,500\nTotal $15,000")
    assert "the items add up to $13,500.00, but the total says $15,000.00" in w


def test_words_after_dollar_not_scaled():
    assert docs._money("Labor $500 materials included") == 500
