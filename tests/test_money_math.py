"""Build 115: BRAVO re-adds estimate/invoice numbers itself and warns the owner (never the customer)."""
from bravo import docs

GOOD = """# Estimate
| Item | Qty | Price | Line total |
|---|---|---|---|
| Drywall sheets | 20 | $15 | $300 |
| Labor | 8 hrs | $65 | $520 |
**Subtotal: $820**
Tax (8%): $65.60
**Total: $885.60**
Deposit 50%: $442.80"""


def test_correct_document_passes():
    assert docs.check_math(GOOD) == ""


def test_wrong_total_is_caught():
    w = docs.check_math(GOOD.replace("$885.60**", "$895.60**"))
    assert w.startswith("⚠️ Check the math") and "$885.60" in w and "$895.60" in w


def test_wrong_subtotal_is_caught():
    assert "line items add up to $820.00 but the subtotal says $800.00" in docs.check_math(
        GOOD.replace("Subtotal: $820", "Subtotal: $800"))


def test_discount_without_subtotal():
    assert docs.check_math("- Paint: $200\n- Labor: $300\n- Discount: $50\nTotal: $450") == ""
    assert docs.check_math("- Paint: $200\n- Labor: $300\nSubtotal: $500\nDiscount: -$50\nTotal: $450") == ""
    assert "Check the math" in docs.check_math("- Paint: $200\n- Labor: $300\n- Discount: $50\nTotal: $500")


def test_rates_and_short_notes_are_not_guessed():
    assert docs.check_math("- Labor: 8 hours at $65/hour\n- Materials: $300\nSubtotal: $820\nTotal: $820") == ""
    assert docs.check_math("Thanks for the job. Total: $500") == ""
    assert docs.check_math("No prices yet: [your price]") == ""


def test_warning_goes_to_owner_not_into_saved_document(settings, tmp_path):
    from bravo.web import Jobs
    j = Jobs.__new__(Jobs)
    j.settings = settings
    job = {"save": "invoice", "status": "done", "result": GOOD.replace("$885.60**", "$895.60**"),
           "ready": "Invoice is ready."}
    Jobs._save_document(j, job)
    saved = (settings.documents / job["doc"]).read_text()
    assert "Check the math" not in saved and "$895.60" in saved
    assert job["result"].startswith("⚠️ Check the math") and "Check the math first" in job["ready"]


def test_no_false_alarms_build_116():
    assert docs.check_math("- A: $100\n- B: $100\nSubtotal: $200\nTax (8%)\nTotal: $216") == ""
    assert docs.check_math("- A: $100\n- B: $100\nSubtotal: $200\nOptional add-on: upgrade trim $150\n"
                           "Total: $200") == ""
    assert docs.check_math("- Demo: $500 – $800\n- Haul away: $250\nSubtotal: $700 – $1,000\n"
                           "Total: $700 – $1,000") == ""
    assert docs.check_math("- A: $100\n- B: $100\nSubtotal: $200\nLess deposit received: -$100\n"
                           "Amount due: $100") == ""


def test_real_mistakes_still_caught_build_116():
    assert "Check the math" in docs.check_math("- A: $100\n- B: $100\nSubtotal: $250\nTotal: $250")
    assert "Check the math" in docs.check_math("- A: $10.10\n- B: $20.20\nSubtotal: $30.30\nTax: $2.42\n"
                                               "Total: $33.72")
