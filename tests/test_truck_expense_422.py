"""Build 422: with a truck added, "spent 80 on gas for the truck", "paid 450 for new tires on the truck", "bought
tires for the truck for 600" and "oil change on the truck cost 90" answered with a truck reading — no expense saved."""
import pytest

from bravo import automotive as au, carchat
from tests.test_web import wait, web  # noqa: F401

V = [{"id": 1, "name": "Truck"}]


@pytest.mark.parametrize("t", ["spent 80 on gas for the truck", "paid 450 for new tires on the truck",
                               "bought tires for the truck for 600", "oil change on the truck cost 90"])
def test_not_a_reading(t):
    assert carchat.parse(t, V) is None


@pytest.mark.parametrize("t", ["how much gas is in the truck", "how are the tires", "is the truck locked"])
def test_readings_still(t):
    assert carchat.parse(t, V)


def test_chat(web, store):
    au.enroll(store, "Truck", "simulated")
    say = lambda t: wait(web, web("/api/chat", {"text": t})["job"])["result"]  # noqa: E731
    assert say("spent 80 on gas for the truck").startswith("🧾 Saved: $80")
    assert say("paid 450 for new tires on the truck").startswith("🧾 Saved: $450")
    assert "$530 spent on the truck" in say("how much have i spent on the truck")
