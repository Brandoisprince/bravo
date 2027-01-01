"""Build 426: "drove 30 miles to the job on dec 29" was logged TODAY (Jan 1 — the wrong tax year) with "on dec 29"
left in the note. Past days now date the trip, like expenses do."""
import time

import pytest

from bravo import export, mileage

JAN1 = time.mktime((2027, 1, 1, 9, 0, 0, 0, 0, -1))


@pytest.mark.parametrize("t,note,day", [("drove 30 miles to the job on dec 29", "the job", "2026-12-29"),
                                        ("drove 30 miles on dec 29 to the job", "the job", "2026-12-29"),
                                        ("drove 40 miles to the supplier on 12/30", "the supplier", "2026-12-30"),
                                        ("drove 12 miles to home depot 2 days ago", "home depot", "2026-12-30"),
                                        ("drove 45 miles last friday", "", "2026-12-25")])
def test_dated(store, t, note, day):
    out = mileage.run(mileage.parse(t), store, now=JAN1)
    tr = store.trips()[0]
    assert tr["note"] == note and time.strftime("%Y-%m-%d", time.localtime(tr["created"])) == day
    assert "Business miles in 2026:" in out


def test_in_last_years_spreadsheet(store):
    mileage.run(mileage.parse("drove 30 miles to the job on dec 29"), store, now=JAN1)
    assert export.year_csv(store, 2026)["miles"] == 30
    assert export.year_csv(store, 2027)["miles"] == 0


def test_today_unchanged(store):
    out = mileage.run(mileage.parse("drove 45 miles to the smith job"), store, now=JAN1)
    assert out.startswith("🚗 Logged 45 mi — the smith job. Business miles this year: 45 mi.")
