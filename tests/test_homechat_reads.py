"""Build 244: with Home Assistant connected, "is the porch light on?" reads the real state (read-only)."""
from bravo import homechat as h

S = [{"entity_id": "light.porch", "state": "on", "attributes": {"friendly_name": "Porch Light"}},
     {"entity_id": "light.kitchen", "state": "off", "attributes": {"friendly_name": "Kitchen Light"}},
     {"entity_id": "lock.front_door", "state": "unlocked", "attributes": {"friendly_name": "Front Door"}},
     {"entity_id": "cover.garage", "state": "open", "attributes": {"friendly_name": "Garage Door"}}]


class Hub:
    def __init__(self, fail=False):
        self.fail, self.calls = fail, []

    def states(self):
        self.calls.append("states")
        if self.fail:
            raise RuntimeError("down")
        return S

    def run(self, *a, **k):  # must never be called from chat
        raise AssertionError("chat must not change devices")


def ask(q, hub=None):
    return h.reply(h.parse(q), True, q, hub or Hub())


def test_reads():
    assert ask("is the porch light on?") == "🏠 Porch Light is on (Home Assistant, just now)."
    assert ask("did I lock the front door") == "🏠 Front Door is UNLOCKED (Home Assistant, just now)."
    assert ask("is the garage door open") == "🏠 Garage Door is OPEN (Home Assistant, just now)."
    assert ask("are the lights on") == "🏠 Kitchen Light is off; Porch Light is on (Home Assistant, just now)."


def test_no_match_and_down():
    assert "none of the names in Home Assistant match" in ask("is the bedroom light on")
    assert "couldn't reach Home Assistant" in ask("is the porch light on", Hub(fail=True))


def test_changes_still_never_sent():
    hub = Hub()
    out = ask("turn off the porch light", hub)
    assert "nothing was sent" in out and hub.calls == []


def test_not_connected_unchanged():
    assert "aren't connected to BRAVO yet" in h.reply(h.parse("is the porch light on"), False, "is the porch light on")
