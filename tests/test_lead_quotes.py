"""Build 214: "I quoted Bob Smith 6500" (pitched + value) and "what's my pipeline worth?"."""
import pytest

from bravo import leadchat as lc


@pytest.fixture
def leads(store):
    for n in ["Ace Plumbing", "Bob Smith", "Home Depot"]:
        store.add_lead(n, "")
    return store


def say(store, s):
    c = lc.parse(s, store.leads())
    return lc.run(c, store) if c else None


@pytest.mark.parametrize("s,v", [("I quoted Bob Smith 6500", 6500), ("quoted Bob Smith $6,500", 6500),
                                 ("I bid Bob Smith 6.5k", 6500), ("gave Bob Smith a quote of $6500", 6500),
                                 ("sent Bob Smith an estimate for 6500", 6500), ("priced Bob Smith at 6500", 6500)])
def test_quoted(leads, s, v):
    out = say(leads, s)
    ld = next(d for d in leads.leads() if d["name"] == "Bob Smith")
    assert ld["status"] == "contacted" and ld["value"] == v and f"${v:,.0f}" in out


def test_quote_after_reply_keeps_replied_but_sets_value(leads):
    say(leads, "Bob Smith replied")
    out = say(leads, "I quoted Bob Smith 6500")
    ld = next(d for d in leads.leads() if d["name"] == "Bob Smith")
    assert ld["status"] == "replied" and ld["value"] == 6500 and "stays at replied" in out


@pytest.mark.parametrize("s", ["I quoted my wife 50", "quoted Zed 4000", "estimated the job at 5000"])
def test_not_a_lead(leads, s):
    assert lc.parse(s, leads.leads()) is None


@pytest.mark.parametrize("s", ["what's my pipeline worth", "how much is in my pipeline", "how big is my pipeline?",
                               "what are my leads worth", "pipeline value"])
def test_pipeline_phrases(s):
    assert lc.parse(s, []) == {"pipeline": True}


def test_pipeline_answer(leads, store):
    assert "3 open leads." in say(store, "what's my pipeline worth") and "\n3 have no price yet" in say(leads, "what's my pipeline worth")
    say(leads, "I quoted Bob Smith 6500")
    say(leads, "gave Ace Plumbing a quote of $12k")
    say(leads, "Ace Plumbing replied")
    out = say(leads, "what's my pipeline worth")
    assert out.startswith("📇 3 open leads worth $18,500 — $12,000 of it has replied 🔥")
    assert "1 has no price yet" in out and "Home Depot" in out
    say(leads, "mark Ace Plumbing won")
    assert say(leads, "pipeline value").startswith("📇 2 open leads worth $6,500.")


def test_pipeline_empty(store):
    assert "No open leads" in lc.run({"pipeline": True}, store)
