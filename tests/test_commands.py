"""TV commands typed in chat: a fixed parser (no AI) — fires only on short, clear commands."""
import pytest

from bravo import commands, smarthome
from tests.test_web import web  # noqa: F401  (reuse the live-server fixture)

TV = {"id": 1, "name": "Living room TV", "protocol": "roku", "host": "192.168.1.20"}
BED = {"id": 2, "name": "Bedroom", "protocol": "roku", "host": "192.168.1.21"}
INFO_ON = ("<device-info><friendly-device-name>Living Room</friendly-device-name>"
           "<power-mode>PowerOn</power-mode></device-info>")


@pytest.mark.parametrize("msg,action,rep", [
    ("pause the TV", "play", 1), ("TV volume up 3", "volume_up", 3),
    ("turn the tv off", "power_off", 1), ("turn off the tv", "power_off", 1),
    ("switch the roku on", "power_on", 1), ("what's on the tv?", "status", 1),
    ("is the tv on", "status", 1), ("tv home", "home", 1), ("go back on the tv", "back", 1),
    ("Bravo, mute the TV please", "mute", 1), ("turn up the tv two", "volume_up", 2),
    ("living room tv off", "power_off", 1), ("TV volume down 50", "volume_down", 10),  # capped
])
def test_clear_commands(msg, action, rep):
    r = commands.parse(msg, [TV])
    assert r["action"] == action and r["repeat"] == rep and r["device"]["id"] == 1


@pytest.mark.parametrize("msg", [
    "what tv should I buy for my living room under 500 dollars",   # long question
    "i was watching tv yesterday and it was great fun",             # chit-chat
    "play", "turn on the lights", "tv", "",                         # no TV / no action
])
def test_everything_else_goes_to_the_ai(msg):
    assert commands.parse(msg, [TV]) is None


def test_two_tvs_name_wins_or_ask():
    assert commands.parse("bedroom volume up", [TV, BED])["device"]["id"] == 2
    assert "Which TV" in commands.parse("pause the tv", [TV, BED])["ask"]


def test_no_tv_added_yet():
    assert "Find my Roku" in commands.parse("pause the tv", [])["ask"]


def _http(calls, power="PowerOn"):
    def h(method, url, timeout):
        calls.append((method, url.rsplit("/", 1)[1]))
        if url.endswith("device-info"):
            return 200, INFO_ON.replace("PowerOn", power)
        if url.endswith("active-app"):
            return 200, '<active-app><app id="12">Netflix</app></active-app>'
        return 200, ""
    return h


def test_run_repeats_and_reports():
    calls = []
    out = commands.run({"device": TV, "action": "volume_up", "repeat": 3}, _http=_http(calls))
    assert out.endswith("volume up ×3. ✓") and calls == [("POST", "VolumeUp")] * 3


def test_run_status_is_read_only():
    calls = []
    assert "showing Netflix" in commands.run({"device": TV, "action": "status"}, _http=_http(calls))
    assert all(m == "GET" for m, _ in calls)
    assert "standby" in commands.run({"device": TV, "action": "status"},
                                     _http=_http([], power="PowerStandby"))


def test_run_stops_and_says_so_when_the_tv_fails():
    n = [0]

    def flaky(method, url, timeout):
        n[0] += 1
        if n[0] > 2:
            raise OSError("gone")
        return 200, ""
    out = commands.run({"device": TV, "action": "volume_up", "repeat": 5}, _http=flaky)
    assert "same Wi-Fi" in out and "2 sent before that" in out


def test_chat_route_runs_tv_command_without_the_ai(web, store, monkeypatch):
    web("/api/smart/add", {"name": "Living room TV", "protocol": "roku", "host": "192.168.1.20"})
    calls = []
    monkeypatch.setattr(smarthome, "_default_http", _http(calls))
    r = web("/api/chat", {"text": "TV volume up 2"})
    assert r["handled"] and [c for c in calls if c[0] == "POST"] == [("POST", "VolumeUp")] * 2
    assert all(c[0] == "GET" for c in calls if c[0] != "POST")  # only a read-only "are you there?" first
    job = web(f"/api/job/{r['job']}")
    assert job["status"] == "done" and "volume up ×2" in job["result"]
    hist = store.chat_history(5)
    assert hist[-2]["content"] == "TV volume up 2" and "volume up ×2" in hist[-1]["content"]
    assert any(a["event"] == "chat.device" for a in store.audit_log())


def test_normal_messages_still_go_to_the_ai(web, monkeypatch):
    web("/api/smart/add", {"name": "Living room TV", "protocol": "roku", "host": "192.168.1.20"})
    monkeypatch.setattr(smarthome, "_default_http", lambda *a: (_ for _ in ()).throw(AssertionError))
    assert "handled" not in web("/api/chat", {"text": "write me a pitch for a roofing company"})
    assert web("/api/command", {"text": "hello there"}) == {"handled": False}
    assert "handled" not in web("/api/do", {"text": "turn off the tv"})   # 'do' is never intercepted


# ---- opening apps on the TV (documented ECP /query/apps + /launch/<id>), verified ----
APPS = ('<apps><app id="12" type="appl">Netflix</app><app id="837" type="appl">YouTube</app>'
        '<app id="13" type="appl">Prime Video</app><app id="195316" type="appl">YouTube TV</app>'
        '<app id="tvinput.hdmi1" type="tvin">HDMI 1</app></apps>')


class FakeRoku:
    """Shows whatever app was last launched (or never changes, if stuck)."""

    def __init__(self, stuck=False):
        self.showing, self.stuck, self.calls = "Home", stuck, []

    def __call__(self, method, url, timeout):
        tail = url.split(":8060", 1)[1]
        self.calls.append((method, tail))
        if tail == "/query/apps":
            return 200, APPS
        if tail == "/query/active-app":
            return 200, f"<active-app><app>{self.showing}</app></active-app>"
        if tail.startswith("/launch/") and not self.stuck:
            ids = {"12": "Netflix", "837": "YouTube", "13": "Prime Video", "195316": "YouTube TV",
                   "tvinput.hdmi1": "HDMI 1"}
            self.showing = ids[tail.rsplit("/", 1)[1]]
        return 200, ""


@pytest.mark.parametrize("msg,app", [
    ("open netflix on the tv", "netflix"), ("watch youtube on the tv", "youtube"),
    ("switch the tv to hdmi 1", "hdmi 1"), ("put the tv on hulu", "hulu"),
    ("launch prime video on living room tv", "prime video"),
])
def test_parse_open_app(msg, app):
    r = commands.parse(msg, [TV])
    assert r["action"] == "launch" and r["app"] == app


@pytest.mark.parametrize("msg", ["open notepad", "start the tv",
                                 "open the big quarterly report on my tv screen"])
def test_not_app_commands(msg):
    r = commands.parse(msg, [TV])
    assert r is None or r.get("action") != "launch"


def test_odd_open_request_never_launches_anything():
    roku = FakeRoku()
    r = commands.parse("open the document on my tv screen please now", [TV])
    out = commands.run(r, _http=roku)
    assert "Couldn't find" in out and not any(m == "POST" for m, _ in roku.calls)


def test_go_home_is_still_home():
    assert commands.parse("go to home on the tv", [TV])["action"] == "home"


def test_match_app():
    apps = smarthome.roku_apps("192.168.1.20", _http=FakeRoku())
    assert smarthome.match_app("youtube", apps)["id"] == "837"          # exact beats "YouTube TV"
    assert smarthome.match_app("prime", apps)["name"] == "Prime Video"
    assert smarthome.match_app("hdmi1", apps)["id"] == "tvinput.hdmi1"
    assert smarthome.match_app("disney", apps) is None


def test_launch_is_verified():
    roku = FakeRoku()
    out = commands.run({"device": TV, "action": "launch", "app": "netflix"}, _http=roku)
    assert out == "📺 ✓ Living room TV is showing Netflix." and ("POST", "/launch/12") in roku.calls


def test_launch_that_never_opens_is_not_claimed():
    r = smarthome.roku_launch(TV, {"id": "12", "name": "Netflix"}, _http=FakeRoku(stuck=True),
                              _sleep=lambda s: None)
    assert r["ok"] and not r["verified"] and "still shows Home" in r["message"]


def test_launch_refuses_odd_ids_and_public_hosts():
    assert not smarthome.roku_launch(TV, {"id": "12/../x", "name": "x"}, _http=FakeRoku())["ok"]
    assert not smarthome.roku_launch(dict(TV, host="8.8.8.8"), {"id": "12", "name": "Netflix"},
                                     _http=FakeRoku())["ok"]


def test_unknown_app_lists_whats_installed():
    out = commands.run({"device": TV, "action": "launch", "app": "disney"}, _http=FakeRoku())
    assert "Couldn't find “disney”" in out and "Netflix" in out


def test_apps_routes(web, monkeypatch):
    did = web("/api/smart/add", {"name": "Living room TV", "protocol": "roku",
                                 "host": "192.168.1.20"})["device"]["id"]
    roku = FakeRoku()
    monkeypatch.setattr(smarthome, "_default_http", roku)
    monkeypatch.setattr("time.sleep", lambda s: None)
    apps = web("/api/smart/apps", {"id": did})["apps"]
    assert [a["name"] for a in apps][:2] == ["Netflix", "YouTube"]
    r = web("/api/smart/launch", {"id": did, "app": "837"})
    assert r["verified"] and roku.showing == "YouTube"
    assert web("/api/smart/launch", {"id": did, "app": "999"})["ok"] is False
    r = web("/api/chat", {"text": "open netflix on the tv"})
    assert r["handled"] and roku.showing == "Netflix"


# Build 76: questions and stories must NEVER switch the TV (they used to: "is the TV off?" → off)
TV1 = [{"id": 1, "name": "Living Room", "protocol": "roku", "host": "192.168.0.5"}]


def _act(text):
    r = commands.parse(text, TV1)
    return None if r is None else (r.get("action"), r.get("app"), r.get("repeat"))


@pytest.mark.parametrize("text", [
    "how do i turn off the tv?", "did you turn the tv off?", "what happens if i turn the tv off",
    "i watched the tv yesterday and it was off",
    "why does the tv turn on by itself",
])
def test_questions_and_sentences_never_switch(text):
    a = _act(text)
    assert a is None or a[0] == "status"


@pytest.mark.parametrize("text,want", [
    ("is the tv off?", ("status", None, 1)),
    ("is the tv on", ("status", None, 1)),
    ("what is on the tv", ("status", None, 1)),
    ("tv off", ("power_off", None, 1)),
    ("living room tv on", ("power_on", None, 1)),
    ("turn the tv off", ("power_off", None, 1)),
    ("turn the living room tv off", ("power_off", None, 1)),
    ("can you turn on the tv?", ("power_on", None, 1)),
    ("turn the volume on the tv up", ("volume_up", None, 1)),
    ("turn the tv up", ("volume_up", None, 1)),
    ("turn the tv down 3", ("volume_down", None, 3)),
    ("put the tv on mute", ("mute", None, 1)),
    ("turn on netflix on the tv", ("launch", "netflix", 1)),
])
def test_commands_still_work(text, want):
    assert _act(text) == want


# Build 77: timed commands must not run now; "back on" is power; "put X on the TV" opens X
@pytest.mark.parametrize("text", ["turn off the tv in 5 minutes", "turn the tv off at 10",
                                  "turn off the tv later", "pause the tv in a minute",
                                  "tv off tonight", "turn the tv off for an hour"])
def test_timed_commands_do_nothing_now(text):
    r = commands.parse(text, TV1)
    assert r and "ask" in r and "didn't do anything" in r["ask"]


@pytest.mark.parametrize("text,want", [
    ("turn the tv back on", ("power_on", None, 1)),
    ("turn the tv back off", ("power_off", None, 1)),
    ("go back on the tv", ("back", None, 1)),
    ("put netflix on the tv", ("launch", "netflix", 1)),
    ("put the tv on mute", ("mute", None, 1)),
])
def test_round_two(text, want):
    assert _act(text) == want


def test_build_389_two_tv_commands_run_in_order():
    """Was sent to the AI as "ambiguous" — build 389 runs both halves when each is a clear command for the same TV."""
    assert [x["action"] for x in commands.parse("turn the tv on and the volume up", [TV])["steps"]] == ["power_on", "volume_up"]
    assert [x["action"] for x in commands.parse("turn on the tv and open netflix", [TV])["steps"]] == ["power_on", "launch"]
