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
    ("how do I get more clients", "ai"),
    ("write a quote for a 12x16 deck", "ai"),
    ("I called my mom", "ai"),
]
SIGN = {"todo": ("to-do", "list", "Ticked off", "one to-do at a time"), "lead": ("📇", "lead"),
        "car": ("🚗", "car", "Car tab"), "home": ("home devices", "Home Assistant"),
        "money": ("💵", "🧾", "📊", "invoice", "paid")}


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
