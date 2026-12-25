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


def test_welcome_back_on_a_returning_customer(store):  # build 251
    old = store.add_lead("Ace Plumbing")
    store.set_lead_value(old, 4500)
    store.set_lead_status(old, "won")
    out = say(store, "new lead: ace plumbing — kitchen remodel")
    assert "🔁 Repeat customer: you won a job with them in" in out and "($4,500)" in out
    assert "jobs with them" not in out


def test_no_welcome_for_lost_or_new_names(store):
    lost = store.add_lead("Bob Smith"); store.set_lead_status(lost, "lost")
    assert "Repeat customer" not in say(store, "new lead: Bob Smith")
    assert "Repeat customer" not in say(store, "new lead: Deck Co")


def test_leads_list_badge_bits():  # build 252 — checked on a 320px phone screen in Playwright
    from bravo import web as webmod
    p = webmod.PAGE
    assert 'if(x.status=="won")WON[nkey(x.name)]' in p
    assert "if(!done&&wonB)" in p and "🔁 Repeat customer — " in p and "??" not in p
