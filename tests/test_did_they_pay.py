"""Build 227: "did Bob pay?" answered from the invoices, no brain needed."""
import pytest

from bravo import todochat as tc
from tests.test_web import no_proxy, wait, web  # noqa: F401


def say(store, s):
    return tc.run(tc.parse(s), store)


def test_answers(store):
    for x in ("billed Bob Smith 4500", "billed Ace Plumbing 2000", "Ace Plumbing paid"):
        say(store, x)
    assert say(store, "did Bob pay?").startswith("💵 Not yet — Bob Smith $4,500")
    assert say(store, "is Bob Smith paid up?").startswith("💵 Not yet")
    assert say(store, "has Ace Plumbing paid yet").startswith("✅ Yes — you marked Ace Plumbing's invoice paid on ")
    assert "I don't have an invoice for Joe" in say(store, "did Joe pay me")


@pytest.mark.parametrize("s", ["did I pay the supplier", "did it pay off", "Did you pay attention"])
def test_not_questions_about_a_customer(s):
    assert tc.parse(s) is None


def test_has_everyone_paid_is_the_owed_list():  # build 293: answered with who still owes you, not the AI
    assert tc.parse("has everyone paid") == {"owed": True}


def test_via_chat(web):  # noqa: F811
    wait(web, web("/api/chat", {"text": "billed Bob Smith 4500"})["job"])
    r = web("/api/chat", {"text": "did Bob pay?"})
    assert "Not yet — Bob Smith $4,500" in wait(web, r["job"])["result"]
