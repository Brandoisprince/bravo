"""Build 455: "how much did I spend on the truck?" said "Nothing spent on the truck" with gas, an oil change and a truck
repair logged — it only matched the word "truck". Plus "what has the truck cost me", "how much on lumber",
"gas this month", "total gas"."""
import pytest

from bravo import expenses
from tests.test_web import wait, web  # noqa: F401


@pytest.mark.parametrize("t,on", [("gas this month", "gas"), ("how much on lumber", "lumber"),
                                  ("what has the truck cost me", "the truck"), ("total gas", "gas")])
def test_parse(t, on):
    assert expenses.parse(t)["on"] == on


@pytest.mark.parametrize("t", ["total income", "income this month", "channel this month"])
def test_left_alone(t):
    assert expenses.parse(t) is None


def test_fits():
    assert expenses.fits("the truck", "oil change") and expenses.fits("truck", "gas")
    assert not expenses.fits("the truck", "lumber")
    assert expenses.fits("lumber", "Lumber for the deck")


def _say(web, t):
    r = web("/api/chat", {"text": t})
    return wait(web, r["job"])["result"] if r.get("handled") else "→AI"


def test_chat(web, store):
    for t in ["gas 60", "lumber 300", "got an oil change for 80", "truck repair 1200"]:
        _say(web, t)
    out = _say(web, "how much did i spend on the truck?")
    assert out.startswith("🧾 $1,340 spent on the truck this year (3 expenses).")
    assert "lumber" not in out
    assert _say(web, "what has the truck cost me").startswith("🧾 $1,340 spent on the truck")
    assert _say(web, "gas this month").startswith("🧾 $60 spent on gas this month")
