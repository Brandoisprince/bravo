"""Build 408: more ways to say a work drive; a personal drive isn't logged; "business mileage" with a truck added
is the log, not the odometer; a bare "5 miles" isn't a log."""
import pytest

from bravo import carchat, mileage
from tests.test_web import wait, web  # noqa: F401


@pytest.mark.parametrize("t,miles,note", [
    ("45 miles to the smith job", 45, "the smith job"),
    ("i drove 30 miles today to the ace job", 30, "the ace job"),
    ("just drove 60 miles to toronto for the job", 60, "toronto for the job"),
    ("drove 30 miles round trip", 30, "(round trip)"),
    ("went 40 miles to the supplier", 40, "the supplier"),
    ("drove 30-mile round trip to home depot", 30, "home depot (round trip)"),
    ("drove 300 miles to the cottage for a client", 300, "the cottage for a client")])
def test_more_logs(t, miles, note):
    r = mileage.parse(t)
    assert r["log"] == miles and r["note"] == note


def test_yesterday_flag():
    assert mileage.parse("log 40 miles yesterday")["yesterday"]


@pytest.mark.parametrize("t", ["5 miles", "45 minutes to the job", "30 mile drive", "the truck has 45 miles left"])
def test_not_logs(t):
    assert mileage.parse(t) is None


def test_personal_not_logged(web, store):
    r = wait(web, web("/api/chat", {"text": "drove 300 miles on vacation"})["job"])["result"]
    assert "personal drive" in r and store.trips() == []


def test_totals_with_a_truck():
    V = [{"id": 1, "name": "Truck"}]
    for t in ["what's my business mileage", "mileage this year", "how many miles have i logged"]:
        assert carchat.parse(t, V) is None and mileage.parse(t)["total"] == "year"
    assert mileage.parse("miles this year")["total"] == "year"
