"""Build 348: "spent 300 on lumber on dec 20" was saved TODAY as an item called "lumber on dec 20" — wrong month in the
totals (and the year, at New Year). "bought tile for 200 on 12/22" wasn't understood at all. Now past dates date it."""
import time

import pytest

from bravo import expenses as x

TUE = time.mktime((2026, 12, 29, 10, 0, 0, 0, 0, -1))  # Tuesday
JAN4 = time.mktime((2027, 1, 4, 10, 0, 0, 0, 0, -1))  # Monday


def day(ts):
    return time.strftime("%Y-%m-%d", time.localtime(ts))


@pytest.mark.parametrize("w,want", [
    ("dec 20", "2026-12-20"), ("12/22", "2026-12-22"), ("monday", "2026-12-28"), ("last friday", "2026-12-25"),
    ("tuesday", "2026-12-29"), ("last tuesday", "2026-12-22"), ("2 days ago", "2026-12-27"),
    ("a day ago", "2026-12-28"), ("last week", "2026-12-22"), ("dec 30", "2025-12-30")])
def test_past_day(w, want):
    assert day(x.past_day(w, TUE)) == want


def test_log_dates_it(store, monkeypatch):
    monkeypatch.setattr(time, "time", lambda: TUE)
    assert x.parse("bought tile for 200 on 12/22") == {"log": 200.0, "what": "tile", "yesterday": False, "past": "12/22"}
    r = x.run(x.parse("spent 300 on lumber on dec 20"), store)
    assert r.startswith("🧾 Saved: $300 — lumber (Dec 20).")
    assert x.run(x.parse("spent 25 on coffee"), store).startswith("🧾 Saved: $25 — coffee. ")
    assert x.run(x.parse("spent 10 on a sunday paper"), store).startswith("🧾 Saved: $10 — sunday paper. ")
    got = {e["what"]: day(e["created"]) for e in store.expenses()}
    assert got == {"lumber": "2026-12-20", "coffee": "2026-12-29", "sunday paper": "2026-12-29"}


def test_january_logs_into_december(store, monkeypatch):
    monkeypatch.setattr(time, "time", lambda: JAN4)
    r = x.run(x.parse("spent 300 on lumber dec 20"), store)
    assert "(Dec 20). $300 spent in December 2026." in r
    assert day(store.expenses()[0]["created"]) == "2026-12-20"


def test_job_and_date_together(store, monkeypatch):
    monkeypatch.setattr(time, "time", lambda: TUE)
    store.add_lead("Bob Smith", "")
    r = x.run(x.parse("spent 90 on paint for the Smith job on dec 27"), store)
    assert r.startswith("🧾 Saved: $90 — paint, on the Bob Smith job (Dec 27).")
