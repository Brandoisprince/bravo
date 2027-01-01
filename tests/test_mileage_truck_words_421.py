"""Build 421: saying the truck broke the mileage log — "drove the truck 45 miles to the Smith job" went to the AI and
"log 30 miles on my truck" answered with the odometer. Nothing was logged."""
import pytest

from bravo import automotive as au, carchat, mileage
from tests.test_web import wait, web  # noqa: F401

V = [{"id": 1, "name": "Truck"}]


@pytest.mark.parametrize("t,miles,note", [("drove the truck 45 miles to the smith job", 45, "the smith job"),
                                          ("drove 45 miles in the truck to the job", 45, "the job"),
                                          ("took the truck 20 miles to home depot", 20, "home depot"),
                                          ("log 30 miles on my truck", 30, "")])
def test_logs(t, miles, note):
    r = mileage.parse(t)
    assert r["log"] == miles and r["note"] == note
    assert carchat.parse(t, V) is None


@pytest.mark.parametrize("t", ["how many miles on the truck", "put air in the truck tires"])
def test_still_the_car(t):
    assert carchat.parse(t, V) and not (mileage.parse(t) or {}).get("log")


def test_chat(web, store):
    au.enroll(store, "Truck", "simulated")
    r = wait(web, web("/api/chat", {"text": "drove the truck 45 miles to the smith job"})["job"])["result"]
    assert r.startswith("🚗 Logged 45 mi — the smith job.") and store.trips()[0]["miles"] == 45
    assert "odometer" in wait(web, web("/api/chat", {"text": "how many miles on the truck"})["job"])["result"]
