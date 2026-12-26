"""Build 278: "open netflix" (no "on the TV") used to go to the AI. Well-known streaming apps now open on the
owner's one TV; "amazon prime" / "hbo max" find Prime Video / Max; "press ok", "next channel", "skip ahead" work."""
import pytest

from bravo import commands as c

TV = [{"id": 1, "name": "Living room TV", "protocol": "roku", "host": "192.168.1.20"}]
APPS = ('<apps><app id="12">Netflix</app><app id="13">Prime Video</app><app id="61322">Max</app>'
        '<app id="291097">Disney Plus</app></apps>')


@pytest.mark.parametrize("t,app", [("open netflix", "netflix"), ("put on netflix", "netflix"), ("watch netflix", "netflix"),
                                   ("launch hulu", "hulu"), ("open disney+", "disney"), ("start max", "max"),
                                   ("open amazon prime", "amazon prime")])
def test_bare_app(t, app):
    r = c.parse(t, TV)
    assert r and r["action"] == "launch" and r["app"] == app


@pytest.mark.parametrize("t", ["open spotify", "open the garage", "open the max file", "open netflix", "start chrome"])
def test_not_without_one_tv(t):
    if t == "open netflix":
        two = TV + [{"id": 2, "name": "Bedroom TV", "protocol": "roku", "host": "192.168.1.21"}]
        assert c.parse(t, []) is None and c.parse(t, two) is None  # no TV, or which TV? → AI / ask with the TV named
    else:
        assert c.parse(t, TV) is None


@pytest.mark.parametrize("t,action", [("press ok", "select"), ("ok button", "select"), ("next channel", "channel_up"),
                                      ("channel down", "channel_down"), ("skip ahead", "fast_forward")])
def test_bare_buttons(t, action):
    assert c.parse(t, TV)["action"] == action


@pytest.mark.parametrize("said,launched", [("amazon prime", "/launch/13"), ("hbo max", "/launch/61322"),
                                           ("disney", "/launch/291097")])
def test_alias_launch(said, launched):
    sent = []

    def http(m, u, t):
        sent.append(u)
        return (200, APPS) if u.endswith("/query/apps") else (200, "")
    c.run({"device": TV[0], "action": "launch", "app": said, "repeat": 1}, _http=http)
    assert any(u.endswith(launched) for u in sent), sent
