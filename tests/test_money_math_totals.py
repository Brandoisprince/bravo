"""Build 172: 'Total labor' is a line item, not THE total; a deposit already paid comes off the balance."""
import pytest

from bravo.docs import check_math, _is_grand_total


@pytest.mark.parametrize("label,yes", [
    ("total: $1", True), ("grand total: $1", True), ("total due: $1", True), ("balance due: $1", True),
    ("estimated total: $1", True), ("total (usd): $1", True), ("  total     $1", True),
    ("total labor: $1", False), ("labor total: $1", False), ("materials total: $1", False),
])
def test_grand_total_label(label, yes):
    assert _is_grand_total(label) is yes


@pytest.mark.parametrize("text", [
    "Total labor: $1,000\nMaterials: $500\nTotal: $1,600",
    "Labor total: $1,000\nMaterials total: $500\nGrand total: $1,600",
    "Labor: $1,200\nMaterials: $800\nDeposit paid: $500\nBalance due: $1,700",
    "| Labor | $1,200 |\n| Materials | $800 |\n| **Total** | **$2,100** |",
])
def test_wrong_totals_are_caught(text):
    assert check_math(text).startswith("⚠️")


@pytest.mark.parametrize("text", [
    "Total labor: $1,000\nMaterials: $500\nTotal: $1,500",
    "Labor: $1,200\nMaterials: $800\nDeposit paid: $500\nBalance due: $1,500",
    "Labor: $1,200\nMaterials: $800\nDeposit paid: -$500\nBalance due: $1,500",
    "Labor: $1,200\nMaterials: $800\nDeposit required: $500\nTotal: $2,000",
    "Labor: $1,000\nTotal: $1,000\nDeposit due today (50%): $500",
])
def test_right_totals_pass(text):
    assert check_math(text) == ""


def test_payment_wording_is_plain():
    out = check_math("Labor: $1,200\nMaterials: $800\nDeposit paid: $500\nBalance due: $1,700")
    assert "minus payments/discounts $500.00" in out and "$-" not in out
