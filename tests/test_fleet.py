"""Fleet (several PCs, one phone), the shared brain, the morning brief and voice."""
import json
import threading
import time
import urllib.error
import urllib.request

import pytest

from bravo import fleet, local, morning
from bravo.agents import run_agent
from bravo.tools import ToolContext
from bravo.config import Settings
from bravo.store import Store
from bravo.web import get_brain_token, get_token, serve
from tests.test_local import ollama  # noqa: F401  (fixture: a stand-in Ollama)
from tests.test_web import no_proxy  # noqa: F401


def _pc(tmp_path, name, monkeypatch=None):
    s = Settings(home=tmp_path / name, sandbox="subprocess")
    s.ensure_dirs()
    s.env_path = tmp_path / name / ".env"
    httpd = serve(s, "127.0.0.1", 0)
    threading.Thread(target=lambda: httpd.serve_forever(0.05), daemon=True).start()
    base, key = f"http://127.0.0.1:{httpd.server_address[1]}", get_token(s)

    def call(path, body=None, k=key):
        req = urllib.request.Request(base + path, data=json.dumps(body).encode() if body is not None else None,
                                     headers={"X-Bravo-Key": k, "Content-Type": "application/json"})
        return json.loads(urllib.request.urlopen(req, timeout=15).read())
    return httpd, base, key, call, s


def test_fleet_code_round_trip_and_bad_codes():
    code = fleet.make_code("http://192.168.1.5:8765/", "secret-key")
    assert code.startswith("BRAVO-") and "secret" not in code
    assert fleet.read_code(" " + code[:20] + "\n" + code[20:]) == ("http://192.168.1.5:8765", "secret-key")
    for bad in ("hello", "BRAVO-!!!", fleet.make_code("file:///etc", "k")):
        with pytest.raises(ValueError):
            fleet.read_code(bad)


def test_two_pcs_pair_and_hub_controls_the_other(tmp_path, monkeypatch):
    hub, _, _, hub_call, _ = _pc(tmp_path, "hub")
    other, obase, okey, ocall, _ = _pc(tmp_path, "laptop")
    try:
        code = fleet.make_code(obase, okey)
        bad = fleet.make_code(obase, "wrong-key")
        assert "said no" in hub_call("/api/fleet/add", {"code": bad})["message"]
        assert hub_call("/api/fleet/add", {"code": code})["message"].startswith("✓ Added")
        f = hub_call("/api/fleet")
        assert f["me"]["code"].startswith("BRAVO-") and len(f["nodes"]) == 1
        node = f["nodes"][0]
        assert node["online"] and "cpu" in node["pc"]
        # an action goes to the other PC (an unknown action is refused there, harmlessly)
        msg = hub_call("/api/fleet/act", {"url": node["url"], "action": "nope"})["message"]
        assert node["name"] in msg
        hub_call("/api/fleet/remove", {"url": node["url"]})
        assert hub_call("/api/fleet")["nodes"] == []
        assert "isn't in your fleet" in hub_call("/api/fleet/act", {"url": node["url"], "action": "lock"})["message"]
    finally:
        hub.shutdown()
        other.shutdown()


def test_offline_pc_shows_offline(tmp_path):
    s = Settings(home=tmp_path / "d", sandbox="subprocess")
    s.ensure_dirs()
    (s.home / "fleet.json").write_text(json.dumps([{"name": "gone", "url": "http://127.0.0.1:9", "key": "k"}]))
    assert fleet.overview(s) == [{"name": "gone", "url": "http://127.0.0.1:9", "online": False, "last_seen": 0}]


def test_shared_brain_door_needs_the_key_and_streams(ollama, tmp_path, monkeypatch):  # noqa: F811
    seen, _ = ollama
    monkeypatch.setenv("BRAVO_OLLAMA_LOCAL", local.ollama_url())  # the strong PC's own engine
    strong, sbase, skey, scall, _ = _pc(tmp_path, "strong")
    weak, _, _, wcall, ws = _pc(tmp_path, "weak")
    try:
        with pytest.raises(urllib.error.HTTPError) as e:  # no key, no brain
            urllib.request.urlopen(sbase + "/ollama/api/tags", timeout=5)
        assert e.value.code == 401
        assert wcall("/api/brain/remote", {"code": fleet.make_code(sbase, skey)})["message"].startswith("✓")
        env = (ws.env_path).read_text()
        assert f"BRAVO_OLLAMA_URL={sbase}/ollama" in env and f"BRAVO_OLLAMA_KEY={skey}" in env
        assert local.remote_brain() and wcall("/api/state")["brain"]["remote"]
        # the weak PC now thinks through the strong PC's door, streaming included
        st = Store(ws.db_path)
        llm = local.OllamaLLM(ws, st)
        words: list[str] = []
        llm.on_text = words.append
        run = run_agent(llm, ToolContext(ws, st, None, "director", lambda *a: True), "director", "hello")
        assert run.text == "Hi Brando, local brain online." and "Hi Brando, " in words
        assert any(m.get("stream") for m in seen)
        assert local.local_model() == "qwen3:8b"  # the model the strong PC actually has
        wcall("/api/brain/remote", {"off": True})
        assert not local.remote_brain()
    finally:
        strong.shutdown()
        weak.shutdown()


def test_door_says_when_engine_is_down(tmp_path, monkeypatch):
    monkeypatch.setenv("BRAVO_OLLAMA_LOCAL", "http://127.0.0.1:9")
    srv, base, key, _, _ = _pc(tmp_path, "x")
    try:
        req = urllib.request.Request(base + "/ollama/api/tags", headers={"X-Bravo-Key": key})
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(req, timeout=5)
        assert e.value.code == 502
    finally:
        srv.shutdown()


def test_morning_brief_compose_and_schedule(settings, store, monkeypatch):
    quiet = morning.compose(store, now=time.time())
    assert "Quiet night" in quiet and "Question for you" in quiet
    store.remember("thought", "Batteries are the real bottleneck", "…")
    store.remember("finding", "Solid-state pilots in 2027", "…")
    oid = store.create_objective("Build a duplicate finder")
    store.update_objective(oid, status="done")
    store.request_approval(None, "builder", "run a script", "{}")
    text = morning.compose(store, "Your PC: 120 gigabytes free on the disk.")
    for bit in ("1 thought", "Batteries", "Solid-state", "Finished: Build a duplicate", "1 thing waiting",
                "120 gigabytes"):
        assert bit in text
    # due once a day, after the chosen time
    monkeypatch.setenv("BRAVO_MORNING_AT", "07:30")
    day = time.mktime((2026, 12, 18, 7, 0, 0, 0, 0, -1))
    assert not morning.due(store, day)
    assert morning.due(store, day + 3600)
    morning.make(store, now=day + 3600)
    assert not morning.due(store, day + 7200)
    assert morning.due(store, day + 86400 + 3600)
    monkeypatch.setenv("BRAVO_MORNING_AT", "off")
    assert not morning.due(store, day + 86400 + 3600)


def test_morning_and_voice_on_the_phone(tmp_path, monkeypatch):
    srv, base, _, call, s = _pc(tmp_path, "m")
    try:
        page = urllib.request.urlopen(base + "/", timeout=5).read().decode()
        for bit in ("Morning brief", "Read to me", 'id="micbtn"', 'id="voicebtn"', "speechSynthesis",
                    "Fleet: all your PCs", "Borrow another PC's brain"):
            assert bit in page
        assert call("/api/morning", {})["text"].startswith(("Good", "You're up late"))
        assert call("/api/state")["morning"]["text"].startswith(("Good", "You're up late"))
        call("/api/morning/set", {"at": "06:30", "speak": True})
        env = s.env_path.read_text()
        assert "BRAVO_MORNING_AT=06:30" in env and "BRAVO_MORNING_SPEAK=on" in env
        with pytest.raises(urllib.error.HTTPError):
            call("/api/morning/set", {"at": "rm -rf"})
    finally:
        srv.shutdown()


def test_brain_only_code_can_think_but_not_control(ollama, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.setenv("BRAVO_OLLAMA_LOCAL", local.ollama_url())
    strong, sbase, skey, scall, ss = _pc(tmp_path, "strong2")
    shared, _, _, shcall, _ = _pc(tmp_path, "shared")
    try:
        me = scall("/api/fleet")["me"]
        assert fleet.read_code(me["brain_code"])[1] == get_brain_token(ss) != skey
        bkey = get_brain_token(ss)
        brain_code = fleet.make_code(sbase, bkey)
        # the brain-only key works for the brain...
        assert shcall("/api/brain/remote", {"code": brain_code})["message"].startswith("✓")
        # ...but can't read or control the PC
        for path in ("/api/state", "/api/pc", "/api/fleet", "/api/inventory"):
            with pytest.raises(urllib.error.HTTPError) as e:
                scall(path, k=bkey)
            assert e.value.code == 401
        with pytest.raises(urllib.error.HTTPError):
            scall("/api/pc/act", {"action": "lock"}, k=bkey)
        assert "said no" in shcall("/api/fleet/add", {"code": brain_code})["message"]
        shcall("/api/brain/remote", {"off": True})
    finally:
        strong.shutdown()
        shared.shutdown()


def test_tailscale_address_is_tried_first_then_home_wifi(tmp_path):
    hub, _, _, hub_call, hs = _pc(tmp_path, "hub2")
    other, obase, okey, _, _ = _pc(tmp_path, "lap2")
    try:
        code = fleet.make_code(obase, okey, alt="http://127.0.0.1:9")  # Tailscale off right now
        assert fleet.candidates(code) == (["http://127.0.0.1:9", obase], okey)
        assert hub_call("/api/fleet/add", {"code": code})["message"].startswith("✓")
        node = fleet.nodes(hs)[0]
        assert node["alt"] == "http://127.0.0.1:9" and node["last_seen"] > 0
        assert "cpu" in fleet.call_node(node, "/api/pc")  # falls back to the home address
        assert hub_call("/api/fleet")["nodes"][0]["online"]
    finally:
        hub.shutdown()
        other.shutdown()


def test_fleet_stats_never_show_nan_for_an_older_build():
    """A fleet PC on an older build may omit cpu/ram/gpu; the phone must show '—', not 'NaN%'.
    Regression: the render used Math.round(p.cpu) which prints NaN when the field is missing."""
    from bravo import web
    assert "function num(" in web.PAGE
    # the fleet stat line goes through the num() guard, not a bare Math.round on remote stats
    assert "num(p.cpu" in web.PAGE and "num(p.ram_pct" in web.PAGE
    assert "Math.round(p.cpu)" not in web.PAGE
