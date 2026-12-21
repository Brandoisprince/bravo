"""Build 166: 'running hot' is about the ENGINE — never answered with the cabin thermometer."""
import pytest

from bravo import carchat

V = [{"id": 1, "name": "Truck"}]


@pytest.mark.parametrize("text", ["is the truck running hot", "my truck is overheating", "what's the engine temp",
                                  "is the engine running hot", "is my car smoking", "truck coolant"])
def test_engine_heat_gets_the_safety_answer(text):
    c = carchat.parse(text, V)
    assert c == {"engine_hot": True}
    out = carchat.run(c, store=None)
    assert "can't see engine temperature" in out and "pull over" in out and "radiator cap" in out
    assert "away from the car" in out


@pytest.mark.parametrize("text", ["is my truck warm inside", "is it hot in the truck"])
def test_cabin_questions_still_read_the_cabin(text):
    assert "cabin_temp_c" in carchat.parse(text, V)["readings"]


@pytest.mark.parametrize("text", ["what's wrong with my truck", "any codes on the truck",
                                  "my check engine light is on what do I do"])
def test_whats_wrong_reads_alerts_and_points_to_the_reader(text):
    c = carchat.parse(text, V)
    assert c["readings"] == ["maintenance_alerts"] and c["codes_tip"]


def test_codes_tip_is_added_to_the_answer(monkeypatch):
    monkeypatch.setattr(carchat.au, "status", lambda store, vid, now=None: {
        "ok": True, "vehicle": "Truck", "readings": {"maintenance_alerts": {
            "supported": True, "permitted": True, "value": []}}})
    out = carchat.run(carchat.parse("any codes on the truck", V), store=None)
    assert "service alerts" in out and "Engine check" in out and "can't clear" in out


@pytest.mark.parametrize("text", ["what does p0420 mean", "engine temp sensor replacement cost"])
def test_general_questions_still_go_to_the_ai(text):
    assert carchat.parse(text, V) is None
