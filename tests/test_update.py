import hashlib
import json
import threading
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from bravo import BUILD, updater


@pytest.fixture
def feed(monkeypatch):
    for v in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "ALL_PROXY", "all_proxy"):
        monkeypatch.delenv(v, raising=False)
    files = {}

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            body = files.get(self.path.split("?")[0])
            self.send_response(200 if body is not None else 404)
            self.end_headers()
            self.wfile.write(body or b"")

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=lambda: srv.serve_forever(0.05), daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"

    def publish(build, payload=b"print('installer')", sha=None):
        files["/updates/BRAVO-install.py"] = payload
        files["/updates/latest.json"] = json.dumps({
            "build": build, "installer": "BRAVO-install.py",
            "sha256": sha or hashlib.sha256(payload).hexdigest()}).encode()
        return base + "/updates/latest.json"

    yield publish
    srv.shutdown()


def test_no_feed_means_no_update(monkeypatch):
    monkeypatch.setenv("BRAVO_UPDATE_URL", "")  # owner can switch the feed off
    assert updater.check() is None


def test_default_feed_is_the_github_repo(monkeypatch):
    monkeypatch.delenv("BRAVO_UPDATE_URL", raising=False)
    assert updater.feed_url().startswith("https://api.github.com/repos/")
    assert updater.feed_url().endswith("/updates/latest.json")


def test_check_offers_only_newer_builds(feed):
    assert updater.check(feed(BUILD)) is None
    info = updater.check(feed(BUILD + 1))
    assert info["build"] == BUILD + 1 and info["url"].endswith("/updates/BRAVO-install.py")


def test_download_verifies_checksum(feed, settings):
    info = updater.check(feed(BUILD + 1))
    path = updater.download(info, settings)
    assert path.read_bytes() == b"print('installer')"
    bad = updater.check(feed(BUILD + 1, sha="0" * 64))
    with pytest.raises(ValueError, match="checksum"):
        updater.download(bad, settings)


def test_installer_runs_unattended_outside_the_venv(settings, tmp_path):
    seen = {}
    updater.launch_installer(tmp_path / "x.py", settings,
                             popen=lambda cmd, **kw: seen.update(cmd=cmd, kw=kw))
    assert seen["cmd"][-1] == "--yes" and seen["cmd"][-2] == str(updater.PROJECT_ROOT)
    assert ".venv" not in seen["cmd"][0]


def test_update_from_phone_endpoint(settings, store, team, feed, monkeypatch):
    from bravo.llm import ScriptedLLM
    from bravo.web import serve
    monkeypatch.setenv("BRAVO_UPDATE_URL", feed(BUILD + 1))
    launched = []
    monkeypatch.setattr(updater, "launch_installer", lambda path, s: launched.append(path))
    httpd = serve(settings, "127.0.0.1", 0,
                  llm_factory=lambda s, st: ScriptedLLM(settings=s, store=st, handler=team))
    t = threading.Thread(target=lambda: httpd.serve_forever(0.05), daemon=True)
    t.start()
    state = httpd.updates.state(force=True)
    assert state["available"]["build"] == BUILD + 1
    assert "Updating to build" in httpd.updates.apply()
    assert launched and launched[0].name == f"BRAVO-install-{BUILD + 1}.py"
    t.join(5)
    assert not t.is_alive()  # BRAVO stepped aside for the installer


def test_update_now_command(settings, capsys):
    from bravo.cli import update_now
    assert update_now(settings, check=lambda: None) == 0
    assert "up to date" in capsys.readouterr().out
    order = []
    info = {"build": BUILD + 1, "url": "x", "sha256": "y", "notes": ""}
    assert update_now(settings, check=lambda: info, download=lambda i, s: Path("inst.py"),
                      launch=lambda p, s: order.append(("launch", p)),
                      stop=lambda: order.append("stop") or "stopped") == 0
    # the stuck BRAVO is stopped BEFORE the installer runs, so file locks can't fail the update
    assert order == ["stop", ("launch", Path("inst.py"))] and "installing" in capsys.readouterr().out

    def offline():
        raise OSError("no internet")
    assert update_now(settings, check=offline) == 1
