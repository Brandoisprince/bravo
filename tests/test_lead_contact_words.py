"""Build 318: "texted Garcia" / "called Garcia" (and even "texted Garcia Remodeling") went to the AI — only "I called"
worked. "Garcia wants a quote" / "heard back from Garcia" too. Also "good night" went to the AI."""
import pytest

from bravo import chatfix, clock, leadchat


@pytest.fixture
def garcia(store):
    store.add_lead("Garcia Remodeling", "")
    return store


def go(store, q):
    c = leadchat.parse(chatfix.tidy(q) or q, store.leads())
    return leadchat.run(c, store) if c else None


@pytest.mark.parametrize("q,status", [("texted Garcia Remodeling", "contacted"), ("called Garcia Remodeling today", "contacted"),
                                      ("Garcia Remodeling wants a quote", "replied"),
                                      ("Garcia Remodeling needs an estimate", "replied"),
                                      ("heard back from Garcia Remodeling", "replied")])
def test_full_name_moves(garcia, q, status):
    assert go(garcia, q).startswith("📇 “Garcia Remodeling” →")
    assert garcia.leads()[0]["status"] == status


@pytest.mark.parametrize("q", ["texted Garcia", "called Garcia", "Garcia wants a quote", "heard back from Garcia"])
def test_first_word_asks(garcia, q):
    assert go(garcia, q).startswith("📇 Did you mean Garcia Remodeling?")
    assert garcia.leads()[0]["status"] == "new"


@pytest.mark.parametrize("q", ["texted mom", "called the bank", "I need a quote", "the customer wants a quote"])
def test_not_leads(garcia, q):
    assert go(garcia, q) is None


@pytest.mark.parametrize("q", ["good night", "goodnight bravo", "night", "gn", "thanks, good night"])
def test_good_night(q):
    assert clock.thanks_answer(q).startswith("🌙 Good night.")


@pytest.mark.parametrize("q", ["night shift starts at 6", "good night tv off", "what time is night"])
def test_not_good_night(q):
    assert clock.thanks_answer(q) == ""
