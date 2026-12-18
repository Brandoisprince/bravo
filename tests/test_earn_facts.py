"""Money documents get real facts: today's date, a counting invoice number, contractor wording."""
import time

from bravo import docs, earn


def test_date_is_given_not_invented():
    now = time.mktime((2026, 12, 8, 10, 0, 0, 0, 0, -1))
    p = earn.build_prompt("estimate", "deck repair", now=now)
    assert "Today's date is December 8, 2026" in p


def test_invoice_number_counts_up(settings):
    assert docs.next_invoice_number(settings) == 1
    docs.save_document(settings, "invoice", "Amount due $500")
    docs.save_document(settings, "estimate", "x")
    assert docs.next_invoice_number(settings) == 2
    p = earn.build_prompt("invoice", "gutters $800", invoice_no=2)
    assert "Invoice number: INV-002." in p and "INV-001" not in p


def test_outreach_fits_contracting():
    p = earn.build_prompt("outreach", "Joe's rental, peeling paint")
    assert "website" not in p and "property manager" in p
