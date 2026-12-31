"""Build 407: business mileage log — typed by the owner, never from GPS; in the year spreadsheet without a rate."""
import time

import pytest

from bravo import export, mileage
from tests.test_web import wait, web  # noqa: F401


@pytest.mark.parametrize("t,miles,note", [("drove 45 miles to the Smith job", 45, "the smith job"),
                                          ("log 30 miles", 30, ""), ("drove 12.5 mi to home depot", 12.5, "home depot"),
                                          ("I drove 100 km for the Ace job", 62.1, "the ace job"),
                                          ("logged 20 business miles today", 20, "")])
def test_parse_log(t, miles, note):
    r = mileage.parse(t)
    assert r["log"] == miles and r["note"] == note


@pytest.mark.parametrize("t", ["how many miles on the truck", "drove 5000 miles", "drove to the store",
                               "how many miles is it to toronto", "log the lumber", "miles davis"])
def test_not_mileage(t):
    assert mileage.parse(t) is None


def test_totals_parse():
    assert mileage.parse("how many business miles this year") == {"total": "year", "last": False}
    assert mileage.parse("mileage last month") == {"total": "month", "last": True}
    assert mileage.parse("how many miles did I drive this week")["total"] == "week"


def test_chat_undo_and_export(web, store):
    say = lambda t: wait(web, web("/api/chat", {"text": t})["job"])["result"]  # noqa: E731
    assert "No business miles" in say("my mileage")
    r = say("drove 45 miles to the Smith job")
    assert r.startswith("🚗 Logged 45 mi — the smith job. Business miles this year: 45 mi.")
    say("log 30 miles")
    assert say("undo").startswith("↩️ Took back those miles")
    say("drove 10 miles to home depot")
    assert "55 mi on 2 trips" in say("how many business miles this year")
    d = export.year_csv(store, time.localtime().tm_year)
    assert d["miles"] == 55 and "Business miles,the smith job,,,45 mi" in d["csv"]
    assert "Total business miles,,,,55 mi" in d["csv"] and d["money_in"] == 0


def test_car_odometer_still_car(web, store):
    from bravo import automotive as au
    au.enroll(store, "Truck", "simulated")
    r = wait(web, web("/api/chat", {"text": "how many miles on the truck"})["job"])["result"]
    assert "odometer" in r
