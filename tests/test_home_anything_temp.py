"""Build 285: "is anything left on?", "what's the temperature inside?", "turn everything off" reach the home-device
answer (read-only from Home Assistant, never sending anything); "set the doors on the second floor" and
"switch the outlets to GFCI" are construction talk, not home commands."""
import pytest

from bravo import homechat as h

STATES = [{"entity_id": "light.porch", "state": "on", "attributes": {"friendly_name": "Porch Light"}},
          {"entity_id": "lock.front", "state": "unlocked", "attributes": {"friendly_name": "Front Door"}},
          {"entity_id": "light.kitchen", "state": "off", "attributes": {"friendly_name": "Kitchen"}},
          {"entity_id": "climate.home", "state": "heat",
           "attributes": {"friendly_name": "Thermostat", "current_temperature": 68.5, "temperature": 70}}]


class HA:
    def __init__(self, states):
        self.s, self.sent = states, []

    def states(self):
        return self.s

    def call(self, *a, **k):  # pragma: no cover — must never be used from chat
        self.sent.append(a)


@pytest.mark.parametrize("t,mode", [("is anything left on", "anything"), ("did I leave anything on", "anything"),
                                    ("what's the temperature inside", "temp"), ("how warm is it in the house", "temp")])
def test_reads(t, mode):
    msg = h.parse(t)
    assert msg == {"ask": "check", "mode": mode}
    ha = HA(STATES)
    out = h.reply(msg, True, t, ha)
    assert not ha.sent
    assert (out == "🏠 Still on: Front Door is UNLOCKED; Porch Light is on (Home Assistant, just now). "
                   "To change them: 💻 PC tab → 🏠 Home Assistant.") if mode == "anything" else \
        (out == "🌡️ Thermostat: 68.5° now, set to 70° (heat) (Home Assistant, just now).")


def test_nothing_on():
    assert h.reply(h.parse("is anything left on"), True, "", HA([STATES[2]])).startswith("🏠 Nothing's left on")


@pytest.mark.parametrize("t", ["turn everything off", "turn off all the lights", "set the thermostat to 70",
                               "set the heat to 68"])
def test_changes_are_honest(t):
    assert h.parse(t) == {"ask": "change"}


@pytest.mark.parametrize("t", ["set the doors on the second floor", "switch the outlets in the kitchen to GFCI",
                               "what's the temperature in Chicago", "is anything on sale at home depot"])
def test_work_talk_left_alone(t):
    assert h.parse(t) is None
