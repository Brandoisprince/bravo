"""Build 246: everyday sentences through the real /api/chat — which part of BRAVO answers each one.
Guards the glue in web.py (build 245's regression lived there, not in any one parser)."""
import pytest

from bravo import automotive as au
from tests.test_web import no_proxy, wait, web  # noqa: F401

# (sentence, where it must go): todo / lead / car / home / money / ai
CASES = [
    ("remind me to call the supplier tomorrow", "todo"),
    ("what's on my list", "todo"),
    ("I ordered the drywall", "todo"),
    ("mark all done", "todo"),
    ("new lead: Deck Co — wants a deck", "lead"),
    ("I called Bob Smith", "lead"),
    ("Ace Plumbing is ghosting me", "lead"),
    ("who should I call today", "lead"),
    ("billed Ace Plumbing 4500", "money"),
    ("who owes me money?", "money"),
    ("did Ace Plumbing pay?", "money"),
    ("how am I doing this month", "money"),
    ("is my truck locked?", "car"),
    ("do I need gas", "car"),
    ("unlock the truck", "car"),
    ("is the porch light on?", "home"),
    ("turn off the kitchen lights", "home"),
    # builds 260–264
    ("remind me in 2 hours to order drywall", "todo"),
    ("what do I have tomorrow?", "day"),
    ("what's on for friday", "day"),
    ("what's happening this week", "day"),
    ("cancel the drywall order", "todo"),
    ("invoice Bob Smith 5500", "money"),
    ("got a check from Ace Plumbing for 1200", "money"),
    ("Ace Plumbing accepted the quote", "lead"),
    ("met with Bob Smith today", "lead"),
    ("Bob Smith went with another contractor", "lead"),
    ("invoice the client", "ai"),
    ("talked to my wife", "ai"),
    ("what's the weather tomorrow", "weather"),  # build 374: real forecast (or "tell me your town"), never a guess
    ("how do I get more clients", "ai"),
    ("write a quote for a 12x16 deck", "ai"),
    ("I called my mom", "ai"),
]
SIGN = {"todo": ("to-do", "list", "Ticked off", "one to-do at a time"), "lead": ("📇", "lead"),
        "car": ("🚗", "car", "Car tab"), "home": ("home devices", "Home Assistant"),
        "money": ("💵", "🧾", "📊", "invoice", "paid"), "day": ("📅",), "weather": ("🌤",)}


@pytest.fixture
def seeded(web, store):  # noqa: F811
    store.add_lead("Bob Smith", "")
    store.add_lead("Ace Plumbing", "")
    store.set_lead_status(store.find_open_lead("Ace Plumbing")["id"], "contacted")
    store.add_todo("Order drywall")
    au.enroll(store, "Truck", "simulated")
    return web


@pytest.mark.parametrize("text,where", CASES)
def test_route(seeded, text, where):
    r = seeded("/api/chat", {"text": text})
    if where == "ai":
        assert not r.get("handled"), f"{text!r} was answered by a shortcut, not the AI"
        return
    assert r.get("handled"), f"{text!r} went to the AI; expected {where}"
    out = wait(seeded, r["job"])["result"]
    assert any(s.lower() in out.lower() for s in SIGN[where]), f"{text!r} → {out[:120]!r} (expected {where})"


# ---- build 247: the TV, with a fake Roku (records presses, never touches a real network) ----
from bravo import smarthome  # noqa: E402

INFO = "<device-info><power-mode>PowerOn</power-mode><friendly-device-name>TV</friendly-device-name></device-info>"

TV_CASES = [  # (sentence, the Roku key presses it must send — [] means it must send nothing)
    ("pause the tv", ["Play"]),
    ("tv volume up 2", ["VolumeUp", "VolumeUp"]),
    ("it's too loud", ["VolumeDown"] * 3),
    ("mute", ["VolumeMute"]),
    ("stop the tv", []),                 # asks pause-or-off
    ("turn the tv to 50", []),           # Roku can't jump to a volume: says so
    ("my tv won't turn on", []),         # a complaint, not a command
    ("the neighbors are too loud", []),  # not about the TV at all
]


@pytest.fixture
def tv(web, monkeypatch):  # noqa: F811
    web("/api/smart/add", {"name": "Living room TV", "protocol": "roku", "host": "192.168.1.20"})
    presses = []

    def fake(method, url, timeout):
        if method == "POST":
            presses.append(url.rsplit("/", 1)[1])
        return (200, INFO) if url.endswith("device-info") else (200, "")
    monkeypatch.setattr(smarthome, "_default_http", fake)
    return web, presses


@pytest.mark.parametrize("text,keys", TV_CASES)
def test_tv_route(tv, text, keys):
    call, presses = tv
    r = call("/api/chat", {"text": text})
    if r.get("job"):
        wait(call, r["job"])
    assert presses == keys, f"{text!r} pressed {presses}, expected {keys}"


def test_cancel_then_undo_through_chat(seeded, store):  # build 265
    due = store.add_todo("Call the supplier", 1_900_000_000.0)
    out = wait(seeded, seeded("/api/chat", {"text": "cancel the supplier call"})["job"])["result"]
    assert "Removed “Call the supplier”" in out and store.todo(due) is None
    out = wait(seeded, seeded("/api/chat", {"text": "undo"})["job"])["result"]
    assert "Put “Call the supplier” back" in out and store.todo(due)["due"] == 1_900_000_000.0
    r = seeded("/api/chat", {"text": "undo"})  # nothing left to undo → says so, undoes nothing twice (292)
    assert wait(seeded, r["job"])["result"].startswith("↩️ Nothing for me to undo")
    assert store.todo(due)["due"] == 1_900_000_000.0
