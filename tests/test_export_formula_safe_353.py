"""Build 353: the year spreadsheet (352) wrote names as-is — a cell starting with = + - @ runs as a formula in
Excel/Sheets. Customer names can come from public Google listings, so they're now written as plain text."""
import csv
import io

import pytest

from bravo import export


@pytest.mark.parametrize("bad", ['=HYPERLINK("http://example.invalid","x")', "+1 bolts", "-tape", "@sum",
                                 "\tcmd", "=1+1"])
def test_formula_text_is_neutralised(store, bad):
    store.add_expense(10, bad)
    lid = store.add_lead(bad, "")
    store.add_expense(5, "lumber", lead_id=lid)
    rows = list(csv.reader(io.StringIO(export.year_csv(store, __import__("time").localtime().tm_year)["csv"])))
    cells = [c for row in rows[1:] for c in row[2:4] + row[5:6] if c]
    assert cells and all(c[:1] not in "=+-@\t\r" for c in cells), cells


def test_normal_text_and_numbers_untouched(store):
    store.add_expense(30, "Lumber 2x4")
    out = export.year_csv(store, __import__("time").localtime().tm_year)["csv"]
    assert ",Lumber 2x4,," in out and ",30.00," in out
    assert export._cell("Ace Plumbing") == "Ace Plumbing" and export._cell("=x") == "'=x"
