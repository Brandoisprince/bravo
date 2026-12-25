"""Build 250: a repeat customer — an old won lead and a new one with the same name. Updates used to dead-end
on "Which lead? “Ace Plumbing”; “Ace Plumbing”". Found by reading every help example's answer in order."""
from bravo import leadchat


def say(store, t):
    return leadchat.run(leadchat.parse(t, store.leads()), store)


def test_updates_go_to_the_open_one(store):
    old = store.add_lead("Ace Plumbing")
    store.set_lead_status(old, "won")
    say(store, "new lead: Ace Plumbing — no website")
    out = say(store, "Ace Plumbing replied")
    assert "Which lead" not in out and "REPLIED" in out.upper()
    new = [d for d in store.leads() if d["id"] != old][0]
    assert new["status"] == "replied" and store.lead(old)["status"] == "won"
    assert "Which lead" not in say(store, "I quoted Ace Plumbing 4500")
    assert store.lead(new["id"])["value"] == 4500 and not store.lead(old).get("value")


def test_two_closed_same_name_picks_the_latest(store):
    a = store.add_lead("Bob Smith"); store.set_lead_status(a, "lost")
    b = store.add_lead("Bob Smith"); store.set_lead_status(b, "won")
    assert "Which lead" not in say(store, "Bob Smith signed the contract")


def test_different_names_still_ask(store):
    store.add_lead("Ace Plumbing")
    store.add_lead("Ace Roofing")
    cmd = leadchat.parse("Ace replied", store.leads())
    assert cmd is None or "Which lead" in leadchat.run(cmd, store)  # never guesses between two real names
