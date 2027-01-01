"""Build 417: the Jan 1 brief had December's wrap-up but nothing about the whole year."""
import time

from bravo import morning

DEC = time.mktime((2026, 12, 10, 10, 0, 0, 0, 0, -1))
JUN = time.mktime((2026, 6, 10, 10, 0, 0, 0, 0, -1))


def test_year_wrap_line(store):
    store.add_expense(300, "lumber", at=JUN)
    store.add_trip(45, "smith job", at=DEC)
    line = morning.year_wrap(store, 2026)
    assert line.startswith("🎉 2026 in one line: $0 collected, $300 spent ($300 more out than in), 45 business miles.")
    assert "how was 2026?" in line


def test_empty_year_no_line(store):
    assert morning.year_wrap(store, 2026) == ""


def test_in_the_jan1_brief_only(store):
    store.add_expense(300, "lumber", at=JUN)
    jan1 = time.mktime((2027, 1, 1, 9, 0, 0, 0, 0, -1))
    feb1 = time.mktime((2027, 2, 1, 9, 0, 0, 0, 0, -1))
    assert "🎉 2026 in one line" in morning.compose(store, now=jan1)
    assert "in one line" not in morning.compose(store, now=feb1)
