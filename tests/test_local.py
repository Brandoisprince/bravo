"""The free local brain (Ollama), against a fake Ollama server."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from bravo import local
from bravo.agents import run_agent
from bravo.tools import ToolContext


@pytest.fixture
def ollama(monkeypatch):
    seen: list[dict] = []
    state = {"models": [{"name": "qwen3:8b"}]}

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, obj):
            raw = json.dumps(obj).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            self._send({"models": state["models"]})

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            seen.append(body)
            if self.path == "/api/generate":
                return self._send({"model": body["model"], "done": True})
            if self.path == "/api/pull":
                self.send_response(200)
                self.end_headers()
                for done in (0, 50, 100):
                    self.wfile.write((json.dumps({"status": "pulling", "total": 100, "completed": done}) + "\n").encode())
                state["models"] = [{"name": "qwen3:8b"}]
                return
            if body.get("tools") and not any(m["role"] == "tool" for m in body["messages"]):
                return self._send({"model": "qwen3:8b", "done_reason": "stop", "prompt_eval_count": 50, "eval_count": 5,
                                   "message": {"role": "assistant", "content": "",
                                               "tool_calls": [{"function": {"name": "memory_search",
                                                                            "arguments": {"query": "owner"}}}]}})
            if body.get("stream"):
                self.send_response(200)
                self.end_headers()
                for piece in ({"thinking": "hmm"}, {"content": "Hi Brando, "}, {"content": "local brain online."}):
                    self.wfile.write((json.dumps({"message": {"role": "assistant", **piece}, "done": False}) + "\n").encode())
                self.wfile.write((json.dumps({"message": {"role": "assistant", "content": ""}, "done": True,
                                              "done_reason": "stop", "prompt_eval_count": 80, "eval_count": 9}) + "\n").encode())
                return
            self._send({"model": "qwen3:8b", "done_reason": "stop", "prompt_eval_count": 80, "eval_count": 9,
                        "message": {"role": "assistant", "content": "Hi Brando, local brain online."}})

    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=lambda: srv.serve_forever(0.05), daemon=True).start()
    monkeypatch.setenv("BRAVO_OLLAMA_URL", f"http://127.0.0.1:{srv.server_address[1]}")
    yield seen, state
    srv.shutdown()


def test_local_brain_runs_agents_with_tools(ollama, settings, store):
    seen, _ = ollama
    assert local.ollama_up() and local.local_ready()
    llm = local.OllamaLLM(settings, store)
    run = run_agent(llm, ToolContext(settings, store, None, "director", lambda *a: True), "director", "hello")
    assert run.text == "Hi Brando, local brain online." and run.tool_calls == ["memory_search"]
    second = seen[-1]
    assert second["messages"][0]["role"] == "system"
    assert any(m["role"] == "tool" and m["tool_name"] == "memory_search" for m in second["messages"])
    assert all("input_schema" not in t["function"] for t in second["tools"])
    assert not any(t["function"]["name"] == "web_search" for t in second["tools"])
    assert store.spend(None) == 0  # free


def test_pick_uses_local_when_claude_is_unavailable(ollama, settings, store, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-x")
    monkeypatch.delenv("BRAVO_BRAIN", raising=False)
    assert isinstance(local.pick(settings, store, claude_ok=False), local.OllamaLLM)
    assert not isinstance(local.pick(settings, store, claude_ok=True), local.OllamaLLM)
    monkeypatch.setenv("BRAVO_BRAIN", "local")
    assert isinstance(local.pick(settings, store), local.OllamaLLM)


def test_setup_downloads_model(ollama):
    seen, state = ollama
    state["models"] = []
    logs: list[str] = []
    assert local.setup(logs.append) is True
    assert seen[-1] == {"model": "qwen3:8b", "stream": True}
    assert any("100%" in x for x in logs) and "ready" in logs[-1]


def test_account_problems_detected():
    class AuthenticationError(Exception):
        pass
    assert local.is_claude_account_problem(AuthenticationError("401"))
    assert local.is_claude_account_problem(RuntimeError("Your credit balance is too low"))
    assert not local.is_claude_account_problem(RuntimeError("timeout"))


def test_phone_chat_falls_back_to_local_brain(ollama, settings, monkeypatch):
    import time
    import urllib.request
    from bravo import web
    from bravo.llm import LLM

    class AuthenticationError(Exception):
        pass

    class BadClaude(LLM):  # what a wrong key / no credit looks like
        def _call(self, **kw):
            raise AuthenticationError("401 Invalid bearer token")

    monkeypatch.setattr(web, "AnthropicLLM", BadClaude)
    monkeypatch.setattr(local, "AnthropicLLM", BadClaude)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-wrong")
    for v in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
        monkeypatch.delenv(v, raising=False)
    httpd = web.serve(settings, "127.0.0.1", 0)
    threading.Thread(target=lambda: httpd.serve_forever(0.05), daemon=True).start()
    base, key = f"http://127.0.0.1:{httpd.server_address[1]}", web.get_token(settings)

    def call(path, body=None):
        req = urllib.request.Request(base + path, data=json.dumps(body).encode() if body else None,
                                     headers={"X-Bravo-Key": key, "Content-Type": "application/json"})
        return json.loads(urllib.request.urlopen(req, timeout=10).read())

    jid = call("/api/chat", {"text": "hello"})["job"]
    for _ in range(400):
        job = call(f"/api/job/{jid}")
        if job["status"] in ("done", "error"):
            break
        time.sleep(0.05)
    assert job["status"] == "done" and "local brain online" in job["result"]
    st = call("/api/state")
    assert st["brain"]["using"] == "local" and st["brain"]["local_ready"]
    httpd.shutdown()


def test_brain_tab_controls(ollama, settings, monkeypatch, tmp_path):
    import urllib.request
    from bravo import web
    for v in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "ANTHROPIC_API_KEY", "BRAVO_BRAIN"):
        monkeypatch.delenv(v, raising=False)
    monkeypatch.setattr(settings, "env_path", tmp_path / ".env")
    httpd = web.serve(settings, "127.0.0.1", 0)
    threading.Thread(target=lambda: httpd.serve_forever(0.05), daemon=True).start()
    base, key = f"http://127.0.0.1:{httpd.server_address[1]}", web.get_token(settings)

    def call(path, body=None):
        req = urllib.request.Request(base + path, data=json.dumps(body).encode() if body else None,
                                     headers={"X-Bravo-Key": key, "Content-Type": "application/json"})
        return json.loads(urllib.request.urlopen(req, timeout=10).read())

    page = urllib.request.urlopen(base + "/", timeout=5).read().decode()
    assert 'data-t="brain"' in page and "Set up free local brain" in page
    b = call("/api/state")["brain"]
    assert b["using"] == "local" and b["claude"] == "none" and b["local_ready"]  # no key: auto -> local
    assert "local brain answered" in call("/api/brain/test", {"x": 1})["message"]
    call("/api/brain/choice", {"choice": "claude"})
    assert "BRAVO_BRAIN=claude" in (tmp_path / ".env").read_text()
    assert call("/api/state")["brain"]["using"] == "none"  # Claude chosen but no key: say so
    call("/api/brain/choice", {"choice": "auto"})
    httpd.shutdown()


def test_strongest_model_that_fits_the_card(monkeypatch):
    assert local.model_for_gpu(6144) == "qwen3:8b"
    assert local.model_for_gpu(8188) == "qwen3:8b"
    assert local.model_for_gpu(12282) == "qwen3:14b"
    assert local.model_for_gpu(24564) == "qwen3:30b"
    monkeypatch.setenv("BRAVO_LOCAL_MODEL", "llama3.1:8b")
    assert local.local_model() == "llama3.1:8b"  # owner override wins


def test_local_brain_gets_its_own_web_tools(ollama, settings, store):
    seen, _ = ollama
    run_agent(local.OllamaLLM(settings, store), ToolContext(settings, store, None, "researcher", lambda *a: True),
              "researcher", "look something up")
    names = [t["function"]["name"] for t in seen[0]["tools"]]
    assert "search_web" in names and "fetch_page" in names and "web_search" not in names


def test_web_tools_parse_and_stay_off_the_home_network():
    from bravo.tools import web
    html = ('<a rel="nofollow" class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Follama.com%2F&rut=x">'
            '<b>Ollama</b> home</a><a class="result__snippet" href="#">Run <b>models</b> locally.</a>'
            '<a rel="nofollow" class="result__a" href="https://example.org/">Second</a>')
    hits = web.parse_ddg(html)
    assert hits[0] == {"title": "Ollama home", "url": "https://ollama.com/", "snippet": "Run models locally."}
    assert hits[1]["url"] == "https://example.org/"
    text = web.page_text("<html><head><title>T</title><script>x()</script></head><body><p>Hello</p><p>World</p></body></html>")
    assert text.startswith("# T") and "Hello" in text and "x()" not in text
    for bad in ("http://127.0.0.1:8765/api/state", "http://192.168.0.1/", "file:///C:/Windows/win.ini"):
        with pytest.raises((PermissionError, ValueError)):
            web.fetch_page(None, {"url": bad})


def test_setup_refuses_when_disk_is_full(ollama, monkeypatch):
    _, state = ollama
    state["models"] = []
    monkeypatch.setattr(local, "free_gb", lambda: 3)
    logs: list[str] = []
    assert local.setup(logs.append) is False and "disk space" in logs[-1]


def test_no_update_restart_during_brain_download(settings, store):
    from bravo.web import Jobs, Updates
    jobs = Jobs(settings, lambda s, st: None)
    up = Updates(settings, jobs, [])
    assert not up.busy()
    jobs.setup_running = True
    assert up.busy()


def test_health_check(ollama, monkeypatch):
    from bravo import health
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr(health, "internet", lambda: False)
    checks = {c["name"]: c for c in health.run("unknown", {"available": None})}
    assert checks["Internet"]["ok"] is False and "Wi-Fi" in checks["Internet"]["fix"]
    assert checks["Free brain model"]["ok"] and checks["BRAVO can think"]["ok"]
    assert checks["Claude"]["ok"] is None  # optional
    assert "✗ Internet" in health.text(list(checks.values()))


def test_switch_to_ollama_cloud_and_back(ollama, settings, monkeypatch, tmp_path):
    seen, state = ollama
    monkeypatch.setattr(settings, "env_path", tmp_path / ".env")
    from bravo.web import Jobs
    from bravo.config import set_env_value
    jobs = Jobs(settings, None)
    set_env_value(settings.env_path, "BRAVO_LOCAL_MODEL", local.cloud_model())
    assert local.is_cloud(local.local_model())
    state["models"] = []
    logs: list[str] = []
    monkeypatch.setattr(local, "free_gb", lambda: 1)  # no disk needed for a cloud model
    local.setup(logs.append)
    assert any("Ollama Cloud" in x for x in logs) and not any("disk space" in x for x in logs)
    assert seen[-1]["model"] == "gpt-oss:120b-cloud"
    set_env_value(settings.env_path, "BRAVO_LOCAL_MODEL", "")
    assert local.local_model() == "qwen3:8b"
    monkeypatch.delenv("BRAVO_LOCAL_MODEL")


def test_warm_up_and_keep_alive(ollama, settings, store):
    seen, _ = ollama
    assert local.warm_up() is True
    assert seen[-1] == {"model": "qwen3:8b", "keep_alive": "30m"}
    local.OllamaLLM(settings, store).respond(agent="director", oid=None, system="s",
                                            messages=[{"role": "user", "content": "hi"}])
    assert seen[-1]["keep_alive"] == "30m"


def test_streaming_reply_shows_words_as_they_come(ollama, settings, store):
    seen, _ = ollama
    llm = local.OllamaLLM(settings, store)
    shown: list[str] = []
    llm.on_text = shown.append
    run = run_agent(llm, ToolContext(settings, store, None, "director", lambda *a: True), "director", "hello")
    assert run.text == "Hi Brando, local brain online." and run.tool_calls == ["memory_search"]
    assert shown[0].startswith("💭") and shown[-1] == "Hi Brando, local brain online."
    assert "Hi Brando, " in shown


def test_free_thinking_mind(ollama, settings, monkeypatch, tmp_path):
    import time
    import urllib.request
    from bravo import mind, web
    for v in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "ANTHROPIC_API_KEY"):
        monkeypatch.delenv(v, raising=False)
    monkeypatch.setenv("BRAVO_BRAIN", "auto")
    monkeypatch.setattr(settings, "env_path", tmp_path / ".env")
    httpd = web.serve(settings, "127.0.0.1", 0)
    threading.Thread(target=lambda: httpd.serve_forever(0.05), daemon=True).start()
    base, key = f"http://127.0.0.1:{httpd.server_address[1]}", web.get_token(settings)

    def call(path, body=None):
        req = urllib.request.Request(base + path, data=json.dumps(body).encode() if body else None,
                                     headers={"X-Bravo-Key": key, "Content-Type": "application/json"})
        return json.loads(urllib.request.urlopen(req, timeout=10).read())

    assert 'data-t="mind"' in urllib.request.urlopen(base + "/", timeout=5).read().decode()
    jid = call("/api/mind/think", {"about": "what makes a good lab assistant"})["job"]
    for _ in range(400):
        if call(f"/api/job/{jid}")["status"] in ("done", "error"):
            break
        time.sleep(0.05)
    job = call(f"/api/job/{jid}")
    assert job["status"] == "done", job
    assert job["thinking"] == "hmm"  # the raw thinking streamed for the Mind tab
    m = call("/api/state")["mind"]
    assert m["thoughts"][0]["title"] == "Hi Brando, local brain online."
    assert "prompted" in m["thoughts"][0]["tags"]
    call("/api/mind/set", {"enabled": True, "every": 10})
    assert mind.enabled() and mind.every_minutes() == 10
    assert "BRAVO_FREE_THINK=on" in (tmp_path / ".env").read_text()

    # the background loop thinks on its own when on, idle and the last thought is old enough
    jobs = httpd.RequestHandlerClass.jobs
    monkeypatch.setattr(mind, "last_thought_at", lambda store: 0)
    before = len(jobs.jobs)
    jobs.start_mind(every_seconds=0.05)
    for _ in range(400):
        if len(jobs.jobs) > before:
            break
        time.sleep(0.05)
    assert any(j["kind"] == "think" and j["input"] == "" for j in jobs.jobs.values())
    jobs.mind_stop = True  # don't leave a thinking loop running into other tests
    call("/api/mind/set", {"enabled": False})
    httpd.shutdown()


def test_mind_prompt_sees_memory(settings, store):
    from bravo import mind
    store.remember("owner", "o", "Owner is Brando, building BRAVO on a Dell")
    store.remember("thought", "On curiosity", "I keep wondering...")
    ctx = mind.context(store)
    assert "Brando" in ctx and "On curiosity" in ctx
