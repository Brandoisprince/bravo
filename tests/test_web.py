import json
import threading
import time
import urllib.error
import urllib.request

import pytest

from bravo import tools as toolbox
from bravo.llm import ScriptedLLM
from bravo.orchestrator import queue_approver
from bravo.web import get_token, serve


BASE: list = []


@pytest.fixture
def web(settings, store, team):
    httpd = serve(settings, "127.0.0.1", 0,
                  llm_factory=lambda s, st: ScriptedLLM(settings=s, store=st, handler=team))
    threading.Thread(target=lambda: httpd.serve_forever(0.05), daemon=True).start()
    base = f"http://127.0.0.1:{httpd.server_address[1]}"
    BASE[:] = [base]
    key = get_token(settings)

    def call(path, body=None, k=key):
        req = urllib.request.Request(base + path, data=json.dumps(body).encode() if body else None,
                                     headers={"X-Bravo-Key": k, "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=10) as r:
            ctype = r.headers["Content-Type"]
            raw = r.read()
            return json.loads(raw) if "json" in ctype else raw.decode()

    yield call
    httpd.shutdown()


def wait(call, jid):
    for _ in range(400):  # up to 20 s: a busy test machine can be slow
        job = call(f"/api/job/{jid}")
        if job["status"] in ("done", "error"):
            return job
        time.sleep(0.05)
    raise AssertionError("job did not finish")


@pytest.fixture(autouse=True)
def no_proxy(monkeypatch):
    for v in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "ALL_PROXY", "all_proxy"):
        monkeypatch.delenv(v, raising=False)


def test_page_is_served_and_api_needs_key(web):
    assert "<title>BRAVO</title>" in web("/")
    with pytest.raises(urllib.error.HTTPError) as e:
        web("/api/state", k="wrong")
    assert e.value.code == 401


def test_chat_and_team_jobs_from_phone(web, settings):
    job = wait(web, web("/api/chat", {"text": "hello"})["job"])
    assert job["status"] == "done", job
    state = web("/api/state")
    assert [m["role"] for m in state["chat"]] == ["user", "assistant"]
    from bravo import BUILD
    assert state["build"] == BUILD

    job = wait(web, web("/api/do", {"text": "Build slugify"})["job"])
    assert job["status"] == "done", job
    assert "slugify" in job["result"] and any("architect" in l for l in job["log"])
    oid = web("/api/state")["objectives"][0]["id"]
    assert "Task log" in web(f"/api/report/{oid}")["report"]


def test_approve_from_phone(web, settings, store):
    ctx = toolbox.ToolContext(settings, store, None, "operator", queue_approver(store, None))
    toolbox.execute(ctx, "shell", {"command": "echo approved-on-phone", "reason": "demo"})
    [a] = web("/api/state")["approvals"]
    msg = web("/api/decide", {"id": a["id"], "approve": True})["message"]
    assert "approved-on-phone" in msg
    assert web("/api/state")["approvals"] == []


def test_connect_page_has_qr_for_this_computer(web):
    page = web("/connect")
    assert "<svg" in page and "#key=" in page and "Add to Home Screen" in page


def test_terminal_qr():
    from bravo.web import qr_ascii
    assert "█" in qr_ascii("http://192.168.1.5:8765/#key=abc")


def test_api_key_setup_from_computer_page(web, settings, tmp_path, monkeypatch):
    import urllib.parse
    from bravo import web as webmod
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    monkeypatch.setattr(webmod, "check_key", lambda key, model: "" if key.endswith("good") else "bad key")
    settings.env_path = tmp_path / ".env"
    settings.env_path.write_text("# settings\nANTHROPIC_API_KEY=\nBRAVO_EFFORT=high\n", encoding="utf-8")
    assert "give BRAVO its API key" in web("/connect")
    assert web("/api/state")["has_key"] is False
    token = get_token(settings)

    def post(key, k=token):
        data = urllib.parse.urlencode({"k": k, "api_key": key}).encode()
        req = urllib.request.Request(BASE[0] + "/setkey", data=data)
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.read().decode()

    with pytest.raises(urllib.error.HTTPError):
        post("sk-ant-good", k="wrong")
    assert "start with sk-ant-" in post("hello")
    assert "bad key" in post("sk-ant-nope")
    assert "Key saved and working" in post("  sk-ant-good \n")
    text = settings.env_path.read_text(encoding="utf-8")
    assert "ANTHROPIC_API_KEY=sk-ant-good" in text and "BRAVO_EFFORT=high" in text
    assert web("/api/state")["has_key"] is True
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


def test_scheduler_runs_due_objectives_and_stop(settings, store, team, monkeypatch):
    from bravo.web import serve, stop_web
    store.add_schedule("nightly", "Build slugify", 60)
    httpd = serve(settings, "127.0.0.1", 0,
                  llm_factory=lambda s, st: ScriptedLLM(settings=s, store=st, handler=team))
    jobs = httpd.RequestHandlerClass.jobs
    jobs.start_scheduler(every_seconds=1)
    t = threading.Thread(target=lambda: httpd.serve_forever(0.05), daemon=True)
    t.start()
    for _ in range(400):
        if any(j["status"] == "done" for j in jobs.jobs.values()):
            break
        time.sleep(0.05)
    assert [j["kind"] for j in jobs.jobs.values()] == ["do"]
    assert store.due_schedules() == []  # bumped to the next run
    assert "stopping" in stop_web(settings, httpd.server_address[1])
    t.join(5)
    assert not t.is_alive()


def test_check_for_updates_button(web, monkeypatch):
    from bravo import BUILD, updater
    calls = []
    monkeypatch.setattr(updater, "check", lambda: calls.append(1) or {"build": BUILD + 1, "url": "u", "sha256": "s", "notes": ""})
    assert "Check for updates" in web("/")
    web("/api/update")
    web("/api/update")  # cached: no second network check
    r = web("/api/update?force=1")  # the button forces a fresh check
    assert len(calls) == 2 and r["available"]["build"] == BUILD + 1


def test_fix_api_key_from_phone(web, settings, monkeypatch, tmp_path):
    import bravo.web as w
    monkeypatch.setattr(settings, "env_path", tmp_path / ".env")
    assert web("/api/key", {"key": "hello"})["ok"] is False
    monkeypatch.setattr(w, "check_key", lambda k, m: "Anthropic says this key isn't valid.")
    assert "isn't valid" in web("/api/key", {"key": "sk-ant-bad"})["message"]
    monkeypatch.setattr(w, "check_key", lambda k, m: "")
    r = web("/api/key", {"key": " sk-ant-good\n"})
    assert r["ok"] and "ANTHROPIC_API_KEY=sk-ant-good" in (tmp_path / ".env").read_text()
    assert web("/api/state")["has_key"] is True


def test_page_knows_its_build_and_reloads_after_update(web):
    from bravo import BUILD
    page = web("/")
    assert f'const PAGE_BUILD=+"{BUILD}"' in page and "location.reload()" in page


def test_home_screen_icon(web):
    import urllib.request
    with urllib.request.urlopen(BASE[0] + "/icon.png", timeout=5) as r:
        data = r.read()
        assert r.headers["Content-Type"] == "image/png" and data.startswith(b"\x89PNG")
    assert 'rel="apple-touch-icon"' in web("/")


def test_home_screen_icon_keeps_the_key(web):
    page = web("/?k=whatever")  # the address a home-screen icon is saved with
    assert 'get("k")' in page and "history.replaceState" in page and "Add to Home Screen" in page
