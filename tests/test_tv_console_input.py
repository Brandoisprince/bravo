"""Build 280: tell BRAVO once which HDMI the PS5 is on — then "switch to the ps5" just works. It switches the TV's
input only; the console itself is never controlled."""
import pytest

from bravo import commands as c

TV = {"id": 1, "name": "Living room TV", "protocol": "roku", "host": "192.168.1.20"}
APPS = '<apps><app id="12">Netflix</app><app id="tvinput.hdmi2" type="tvin">HDMI 2</app></apps>'


def go(store, text, sent=None):
    sent = [] if sent is None else sent

    def http(m, u, b):
        sent.append(u)
        return (200, APPS) if u.endswith("/query/apps") else (200, "")
    return c.run(c.parse(text, [TV]), _http=http, store=store), sent


@pytest.mark.parametrize("t,box", [("switch to the ps5", "ps5"), ("put on the playstation", "ps5"),
                                   ("switch to the xbox", "xbox")])
def test_parse_console(t, box):
    r = c.parse(t, [TV])
    assert r["action"] == "console" and r["console"] == box


def test_ask_then_answer_remembers(store):
    out, sent = go(store, "switch to the ps5")
    assert out.startswith("Which HDMI is the PS5 plugged into?") and not any("/launch" in u for u in sent)
    out, sent = go(store, "hdmi 2")
    assert any(u.endswith("/launch/tvinput.hdmi2") for u in sent) and "I'll remember the PS5 is on HDMI 2." in out
    out, sent = go(store, "switch to the ps5")
    assert any(u.endswith("/launch/tvinput.hdmi2") for u in sent) and "(the PS5 is on HDMI 2" in out


def test_say_it_directly(store):
    out, sent = go(store, "the ps5 is on hdmi 2")
    assert out.startswith("📺 Got it — the PS5 is on HDMI 2.") and not sent  # remembering presses nothing
    _, sent = go(store, "put on the playstation")
    assert any(u.endswith("/launch/tvinput.hdmi2") for u in sent)


def test_hdmi_without_a_question_doesnt_remember(store):
    go(store, "hdmi 2")
    out, sent = go(store, "switch to the ps5")
    assert out.startswith("Which HDMI") and not any("/launch" in u for u in sent)
