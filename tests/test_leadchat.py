"""Build 123: leads by chat with no AI — add a lead, ask who to follow up with."""
import time

import pytest

from bravo import leadchat
from tests.test_web import web  # noqa: F401


@pytest.mark.parametrize("text,name,note", [
    ("new lead: Ace Plumbing — no website", "Ace Plumbing", "no website"),
    ("add lead Bay Builders - old slow site", "Bay Builders", "old slow site"),
    ("Add Joe's Roofing to my leads", "Joe's Roofing", ""),
    ("lead: Smith Property Management (12 rentals, needs a handyman)", "Smith Property Management",
     "12 rentals, needs a handyman"),
    ("new lead: the car wash on Main — faded sign", "the car wash on Main", "faded sign"),
])
def test_add(text, name, note):
    assert leadchat.parse(text) == {"add": name, "note": note}


@pytest.mark.parametrize("text", ["who do I need to follow up with?", "show my leads", "my pipeline", "who replied"])
def test_show(text):
    assert leadchat.parse(text) == {"show": True}


@pytest.mark.parametrize("text", ["add a lead to my pipeline", "new lead", "I got a new lead today from Joe",
                                  "how do I get more leads", "add the drywall job to my list"])
def test_not_leads(text):
    assert leadchat.parse(text) is None


def test_follow_up_list(store):
    now = time.time()
    a = store.add_lead("Ace Plumbing")
    store.set_lead_status(a, "contacted")
    b = store.add_lead("Bay Builders")
    store.set_lead_status(b, "replied")
    store.add_lead("Cole Realty")
    out = leadchat.run({"show": True}, store, now=now + 4 * 86400)
    assert "Replied — follow up now: Bay Builders" in out
    assert "nudge: Ace Plumbing" in out and "Not pitched yet: Cole Realty" in out


def test_chat_round_trip_and_car_word_does_not_hijack(web, store):
    from bravo import automotive as au
    au.enroll(store, "My truck", "simulated")
    r = web("/api/chat", {"text": "new lead: the car wash on Main — faded sign"})
    assert r["handled"]
    web("/api/chat", {"text": "new lead: The Car Wash on Main"})
    names = [x["name"] for x in store.leads()]
    assert names == ["the car wash on Main"]                 # no duplicate, not read as a car question


L = [{"id": 1, "name": "Ace Plumbing", "status": "contacted"}, {"id": 2, "name": "Bay Builders", "status": "new"},
     {"id": 3, "name": "Bay Area Roofing", "status": "new"}]


@pytest.mark.parametrize("text,ids,status", [
    ("Ace Plumbing replied", [1], "replied"),
    ("ace plumbing got back to me", [1], "replied"),
    ("mark Bay Builders as contacted", [2], "contacted"),
    ("Bay Builders said no", [2], "lost"),
    ("we won the Ace Plumbing job", [1], "won"),
    ("I pitched Bay Builders", [2], "contacted"),
])
def test_stage_moves(text, ids, status):
    r = leadchat.parse(text, L)
    assert {k: r[k] for k in ("move", "status")} == {"move": ids, "status": status}


@pytest.mark.parametrize("text", ["my wife replied", "I emailed the supplier", "Joe replied"])
def test_no_matching_lead_goes_to_the_ai(text):
    assert leadchat.parse(text, L) is None
    assert leadchat.parse(text) is None


def test_move_by_chat(web, store):
    a = store.add_lead("Ace Plumbing")
    store.add_lead("Bay Builders East")
    store.add_lead("Bay Builders West")
    assert web("/api/chat", {"text": "I pitched Ace Plumbing"})["handled"]
    assert store.lead(a)["status"] == "contacted"
    web("/api/chat", {"text": "Ace Plumbing replied"})
    assert store.lead(a)["status"] == "replied"
    out = leadchat.run(leadchat.parse("bay builders replied", store.leads()), store)
    assert out.startswith("📇 Which lead?")
    assert all(x["status"] == "new" for x in store.leads() if x["name"].startswith("Bay"))


@pytest.mark.parametrize("text", ["I emailed home", "I contacted mom", "mom said no", "I messaged ace"])
def test_short_words_never_move_a_lead(text):
    leads = [{"id": 1, "name": "Home Depot", "status": "new"}, {"id": 2, "name": "Mom's Bakery", "status": "new"},
             {"id": 3, "name": "Ace Plumbing", "status": "new"}]
    assert leadchat.parse(text, leads) is None


def test_close_full_name_still_matches():
    leads = [{"id": 4, "name": "Ace Plumbing Co", "status": "new"}]
    assert leadchat.parse("Ace Plumbing replied", leads) == {"move": [4], "status": "replied"}
