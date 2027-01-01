"""Build 427: "business miles in December" went to the AI (spending by month already worked)."""
import time

import pytest

from bravo import mileage

JAN1 = time.mktime((2027, 1, 1, 9, 0, 0, 0, 0, -1))


@pytest.mark.parametrize("t", ["business miles in december", "how many miles did i drive in december",
                               "my mileage for dec 2026"])
def test_month(store, t):
    store.add_trip(45, "smith job", at=time.mktime((2026, 12, 10, 12, 0, 0, 0, 0, -1)))
    store.add_trip(10, "bank", at=time.mktime((2026, 11, 10, 12, 0, 0, 0, 0, -1)))
    out = mileage.run(mileage.parse(t), store, now=JAN1)
    assert out == "🚗 Business miles in December 2026: 45 mi on 1 trip. Your accountant applies the per-mile rate."


def test_empty_month(store):
    out = mileage.run(mileage.parse("business miles in march"), store, now=JAN1)
    assert out.startswith("🚗 No business miles logged in March 2026.")


def test_year_wording_unchanged(store):
    store.add_trip(5, "x", at=JAN1)
    assert "Business miles in 2027: 5 mi" in mileage.run(mileage.parse("how many business miles this year"), store, now=JAN1)
    assert "Business miles this week" in mileage.run(mileage.parse("mileage this week"), store, now=JAN1)
