"""Build 121: add/read to-dos from Chat with no AI (works with no brain set up)."""
import time
import pytest

from bravo import todochat
from tests.test_web import web  # noqa: F401


@pytest.mark.parametrize("text,item", [
    ("add call the supplier to my to-do list", "Call the supplier"),
    ("Add Call Joe about the Elm St roof to my todo list", "Call Joe about the Elm St roof"),
    ("remind me to order drywall", "Order drywall"),
    ("todo: pick up permits", "Pick up permits"),
    ("put buy screws on my list", "Buy screws"),
    ("add to my list: get gas", "Get gas"),
    ("don't let me forget to invoice Ace", "Invoice Ace"),
])
def test_add_phrases(text, item):
    assert todochat.parse(text) == {"add": item}


@pytest.mark.parametrize("text", ["what's on my to-do list?", "what do I have to do today", "show my tasks", "my todos"])
def test_show_phrases(text):
    assert todochat.parse(text) == {"show": True}


@pytest.mark.parametrize("text", ["remind me", "what's the best way to add drywall to a list of materials",
                                  "add a lead to my pipeline", "I need to add insulation to the attic",
                                  "write me an estimate"])
def test_everything_else_goes_to_the_ai(text):
    assert todochat.parse(text) is None


def test_chat_round_trip_no_duplicates_and_timed_note(web, store):
    r = web("/api/chat", {"text": "add call the supplier to my to-do list"})
    assert r["handled"]
    web("/api/chat", {"text": "add call the supplier to my to-do list"})
    assert [t["text"] for t in store.todos()].count("Call the supplier") == 1
    out = todochat.run(todochat.parse("remind me to order drywall tomorrow"), store)
    from bravo.when import LATE_NIGHT_END
    word = "today" if time.localtime().tm_hour < LATE_NIGHT_END else "tomorrow"  # 12–4 AM: "tomorrow" = today
    assert f"⏰ Due {word} at 9:00 AM" in out and "won't buzz" in out  # build 156: real due time, honest about alerts
    listing = todochat.run({"show": True}, store)
    assert "2 on your list" in listing and "• Call the supplier" in listing


@pytest.mark.parametrize("text,item", [
    ("remind me to check the tire pressure on my truck", "Check the tire pressure on my truck"),
    ("add lock my car to my list", "Lock my car"),
    ("remind me to turn off the tv", "Turn off the tv"),
    ("add pause the tv to my list", "Pause the tv"),
])
def test_todo_wins_over_car_and_tv(web, store, monkeypatch, text, item):
    from bravo import automotive as au, smarthome
    au.enroll(store, "My truck", "simulated")
    sent = []
    monkeypatch.setattr(smarthome, "control", lambda *a, **k: sent.append(a) or {"ok": True, "message": ""})
    web("/api/smart/add", {"name": "Living Room TV", "protocol": "roku", "host": "192.168.1.20"})
    r = web("/api/chat", {"text": text})
    assert r["handled"] and item in [t["text"] for t in store.todos()]
    assert sent == []                                # the TV was NOT touched


@pytest.mark.parametrize("text,q", [
    ("done: call the supplier", "call the supplier"),
    ("mark call the supplier as done", "call the supplier"),
    ("tick off order drywall", "order drywall"),
    ("cross off permits from my list", "permits"),
    ("remove buy screws from my to-do list", "buy screws"),
])
def test_done_phrases(text, q):
    assert todochat.parse(text)["done"] == q


@pytest.mark.parametrize("text", ["I'm done for today", "done", "the job is done"])
def test_done_chatter_is_not_a_command(text):
    assert todochat.parse(text) is None


def test_tick_off_by_chat(web, store):
    store.add_todo("Call the supplier about drywall")
    store.add_todo("Pick up permits")
    store.add_todo("Pick up screws")
    r = web("/api/chat", {"text": "done: call the supplier"})
    assert r["handled"]
    assert [t["text"] for t in store.todos()] == ["Pick up screws", "Pick up permits"]
    out = todochat.run({"done": "pick up"}, store)
    assert out.startswith("✅ Which one?") and len(store.todos()) == 2      # ambiguous → nothing ticked
    assert "couldn't find" in todochat.run({"done": "walk the dog"}, store)
    assert "Ticked off" in todochat.run({"done": "permits"}, store)
    assert [t["text"] for t in store.todos()] == ["Pick up screws"]


def test_build_128_misfires_go_to_the_ai(store):
    from bravo import carchat, leadchat
    v = [{"id": 1, "name": "Truck"}]
    assert carchat.parse("my truck needs new tires what brand should I get", v) is None
    assert carchat.parse("is it worth buying a new truck", v) is None
    assert carchat.parse("what's my truck's tire pressure", v)["readings"] == ["tire_pressure_kpa"]
    assert leadchat.parse("new lead ideas for my business") is None
    assert leadchat.parse("new lead: Ace Plumbing")["add"] == "Ace Plumbing"
    assert todochat.parse("remind me to remind you") is None
    loose = todochat.parse("tick off the boxes in this checklist")
    assert loose["loose"] and todochat.run(loose, store) == ""          # nothing matches → AI
    assert "couldn't find" in todochat.run(todochat.parse("done: walk the dog"), store)
    store.add_todo("Order drywall")
    assert "Ticked off" in todochat.run(todochat.parse("tick off order drywall"), store)
