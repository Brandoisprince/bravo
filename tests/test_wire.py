"""Drives AnthropicLLM through the real SDK against a local fake API server, to
check the request we send and that responses (incl. tool use) parse."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from bravo import tools as toolbox
from bravo.agents import run_agent
from bravo.llm import AnthropicLLM
from bravo.orchestrator import queue_approver


def _msg(content, stop):
    return {"id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-5",
            "content": content, "stop_reason": stop, "stop_sequence": None,
            "usage": {"input_tokens": 100, "output_tokens": 20}}


@pytest.fixture
def fake_api(monkeypatch):
    seen = []

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["content-length"])))
            seen.append({"path": self.path, "headers": dict(self.headers), "body": body})
            if len(seen) == 1:
                out = _msg([{"type": "tool_use", "id": "tu_1", "name": "memory_write",
                             "input": {"title": "wire", "body": "works"}}], "tool_use")
            else:
                out = _msg([{"type": "text", "text": "stored"}], "end_turn")
            data = json.dumps(out).encode()
            self.send_response(200)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=lambda: srv.serve_forever(0.05), daemon=True).start()
    monkeypatch.setenv("ANTHROPIC_BASE_URL", f"http://127.0.0.1:{srv.server_port}")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    for v in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "ALL_PROXY", "all_proxy"):
        monkeypatch.delenv(v, raising=False)
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    yield seen
    srv.shutdown()


def test_real_sdk_request_shape(settings, store, fake_api):
    llm = AnthropicLLM(settings, store)
    ctx = toolbox.ToolContext(settings, store, None, "researcher", queue_approver(store, None))
    run = run_agent(llm, ctx, "researcher", "remember that the wire works")
    assert run.text == "stored" and run.tool_calls == ["memory_write"]
    assert store.recall("wire")
    first = fake_api[0]
    body = first["body"]
    assert body["model"] == "claude-opus-5-5"
    assert body["thinking"] == {"type": "adaptive"}
    assert body["output_config"]["effort"] == settings.effort
    assert body["fallbacks"] == "default"
    assert "server-side-fallback-2026-07-01" in first["headers"].get("anthropic-beta", "")
    names = [t["name"] for t in body["tools"]]
    assert "web_search" in names and "memory_write" in names
    # second request carries the tool_result for tu_1
    second = fake_api[1]["body"]["messages"]
    assert second[-1]["content"][0]["type"] == "tool_result"
    assert second[-1]["content"][0]["tool_use_id"] == "tu_1"
