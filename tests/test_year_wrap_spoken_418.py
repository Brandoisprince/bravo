"""Build 418: the Jan 1 year line (417) was too long to be read aloud, so the spoken brief skipped it; and with no
payments logged it said "$12,300 more out than in" — alarming, when payments just weren't recorded."""
import time

from bravo import morning


def _brief(store):
    store.add_expense(12300, "materials", at=time.mktime((2026, 6, 10, 10, 0, 0, 0, 0, -1)))
    store.add_trip(1240, "jobs", at=time.mktime((2026, 12, 10, 10, 0, 0, 0, 0, -1)))
    store.add_todo("Call the inspector", time.mktime((2027, 1, 1, 10, 0, 0, 0, 0, -1)))
    return morning.compose(store, now=time.mktime((2027, 1, 1, 9, 0, 0, 0, 0, -1)))


def test_spoken_reads_the_year(store):
    said = morning.spoken(_brief(store))
    assert "2026, the whole year: no payments logged, $12,300 spent, 1,240 business miles." in said
    assert "Call the inspector" in said and len(said) <= 380


def test_no_more_out_than_in_without_payments(store):
    assert "more out than in" not in _brief(store)
