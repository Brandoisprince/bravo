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


@pytest.fixture
def web(settings, store, team):
    httpd = serve(settings, "127.0.0.1", 0,
                  llm_factory=lambda s, st: ScriptedLLM(settings=s, store=st, handler=team))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{httpd.server_address[1]}"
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
    for _ in range(100):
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
