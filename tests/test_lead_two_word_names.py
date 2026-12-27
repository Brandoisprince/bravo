"""Build 313: "sun valley replied" (lead “Sun Valley Roofing”) went to the AI — "sun valley" is just under 60% of
the name. Two or more WHOLE words from the start now count. With “Sun Valley Pools” too, it asks — before this,
the 60% rule silently picked the shorter name."""
import pytest

from bravo import leadchat


def go(store, q):
    c = leadchat.parse(q, store.leads())
    return leadchat.run(c, store) if c else None


@pytest.fixture
def leads(store):
    for n in ["Sun Valley Roofing", "Rivera Kitchen and Bath", "Home Depot"]:
        store.add_lead(n, "")
    return store


@pytest.mark.parametrize("q,name,status", [("sun valley replied", "Sun Valley Roofing", "replied"),
                                           ("rivera kitchen signed", "Rivera Kitchen and Bath", "won"),
                                           ("lost sun valley", "Sun Valley Roofing", "lost")])
def test_two_whole_words(leads, q, name, status):
    assert go(leads, q).startswith(f"📇 “{name}” →")
    assert {d["name"]: d["status"] for d in leads.leads()}[name] == status


def test_two_leads_share_the_words_asks(leads):
    leads.add_lead("Sun Valley Pools", "")
    out = go(leads, "sun valley replied")
    assert out.startswith("📇 Which lead?") and "Sun Valley Pools" in out and "Sun Valley Roofing" in out
    assert all(d["status"] == "new" for d in leads.leads())


@pytest.mark.parametrize("q", ["sun replied", "valley roofing replied", "i emailed home", "sun valle replied"])
def test_not_enough(leads, q):
    out = go(leads, q) or ""
    assert "→" not in out
    assert all(d["status"] == "new" for d in leads.leads())
