"""Build 298: "Bob replied" / "Bob signed" / "I quoted Bob 5000" with a lead called "Bob Smith" (or two Bobs) went to
the AI, which can't update leads. A first name alone still never changes a lead — BRAVO asks, with the exact words."""
import pytest

from bravo import leadchat as lc


def say(store, q):
    c = lc.parse(q, store.leads())
    return lc.run(c, store) if c else None


@pytest.fixture
def bobs(store):
    store.add_lead("Bob Smith")
    store.add_lead("Bob Jones")
    return store


@pytest.mark.parametrize("q,fixed", [("Bob replied", "Bob Jones replied"), ("Bob signed", "Bob Jones signed"),
                                     ("I quoted Bob 5000", "I quoted Bob Jones 5000"),
                                     ("mark Bob won", "mark Bob Jones won")])
def test_two_bobs_asks_which(bobs, q, fixed):
    out = say(bobs, q)
    assert out == f"📇 Which lead — Bob Jones or Bob Smith? Say “{fixed}” (or the other name)." or \
        out == f"📇 Which lead — Bob Smith or Bob Jones? Say “{fixed.replace('Jones', 'Smith')}” (or the other name)."
    assert all(d["status"] == "new" and not d.get("value") for d in bobs.leads())


def test_one_bob_asks_to_confirm_and_the_words_work(store):
    store.add_lead("Bob Smith")
    assert say(store, "Bob replied") == "📇 Did you mean Bob Smith? Say “Bob Smith replied” and I'll update it."
    assert store.leads()[0]["status"] == "new"
    assert "replied" in say(store, "Bob Smith replied") and store.leads()[0]["status"] == "replied"


@pytest.mark.parametrize("q", ["I replied", "it replied", "they signed", "Bob replied", "home replied", "ace signed"])
def test_no_lead_no_question(store, q):  # businesses: their first word is too often an ordinary word
    store.add_lead("Ace Plumbing")
    store.add_lead("Home Depot")
    assert say(store, q) is None


@pytest.mark.parametrize("q,fixed", [("Rivera signed", "Rivera Kitchens signed"),
                                     ("I quoted Rivera 18k", "I quoted Rivera Kitchens 18k")])
def test_business_when_typed_like_a_name(store, q, fixed):  # build 300 (health-check miss)
    store.add_lead("Rivera Kitchens")
    assert say(store, q) == f"📇 Did you mean Rivera Kitchens? Say “{fixed}” and I'll update it."
    assert store.leads()[0]["status"] == "new"


@pytest.mark.parametrize("q", ["rivera signed", "I emailed home", "I messaged ace"])
def test_business_lowercase_is_left_alone(store, q):
    for n in ("Rivera Kitchens", "Home Depot", "Ace Plumbing"):
        store.add_lead(n)
    assert say(store, q) is None
