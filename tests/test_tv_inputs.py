"""Build 279: "switch to hdmi 2" (no "the TV") opens that input like an app — the way "switch the tv to hdmi 2"
already did; "switch to the ps5" asks which HDMI (BRAVO switches the TV's input, never controls the console)."""
import pytest

from bravo import commands as c

TV = [{"id": 1, "name": "Living room TV", "protocol": "roku", "host": "192.168.1.20"}]


@pytest.mark.parametrize("t,app", [("switch to hdmi 1", "hdmi 1"), ("change input to hdmi 2", "hdmi 2"),
                                   ("input hdmi1", "hdmi 1"), ("hdmi 3", "hdmi 3"), ("switch the tv to hdmi 2", "hdmi 2")])
def test_parse(t, app):
    r = c.parse(t, TV)
    assert r["action"] == "launch" and r["app"] == app


@pytest.mark.parametrize("t", ["switch to the ps5", "put on the playstation", "change the input", "switch to hdmi"])
def test_asks_which_hdmi(t):
    assert "HDMI 1" in c.parse(t, TV)["ask"]


@pytest.mark.parametrize("t", ["what is hdmi 2", "my hdmi 2 port is broken", "switch the hdmi cable"])
def test_left_alone(t):
    assert c.parse(t, TV) is None


def test_bare_hdmi_opens_the_input():
    sent = []

    def http(m, u, b):
        sent.append(u)
        if u.endswith("/query/apps"):
            return 200, '<apps><app id="12">Netflix</app><app id="tvinput.hdmi2" type="tvin">PlayStation</app></apps>'
        return 200, ""
    c.run(c.parse("switch to hdmi 2", TV), _http=http)
    assert any(u.endswith("/launch/tvinput.hdmi2") for u in sent), sent
