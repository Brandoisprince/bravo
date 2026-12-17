"""PC tab: stats, safe actions, protections."""
import os
import time

from bravo import pc
from tests.test_web import web, no_proxy  # noqa: F401  (fixtures)


def test_status_has_the_basics():
    s = pc.status()
    for k in ("cpu", "ram_pct", "disk_free_gb", "uptime_h", "top", "temp_mb"):
        assert k in s
    assert any(p["protected"] for p in s["top"]) or all(p["pid"] != os.getpid() for p in s["top"])
    assert "CPU" in pc.summary()


def test_clean_temp_only_removes_old_files(tmp_path):
    old, new = tmp_path / "old.tmp", tmp_path / "new.tmp"
    old.write_bytes(b"x" * 2_000_000)
    new.write_bytes(b"y")
    os.utime(old, (time.time() - 3 * 86400,) * 2)
    msg = pc.clean_temp([tmp_path])
    assert not old.exists() and new.exists() and "freed 2 MB" in msg


def test_protected_programs_cannot_be_closed():
    assert "protected" in pc.end_process(os.getpid())  # BRAVO itself


def test_actions_are_checked(monkeypatch):
    calls = []
    runner = lambda cmd, **kw: calls.append(cmd) or type("R", (), {"stdout": "", "stderr": ""})()  # noqa: E731
    assert "https://" in pc.act("open", "file:///C:/secret", run=runner)
    assert "Unknown" in pc.act("format_disk", run=runner)
    monkeypatch.setattr(pc.os, "name", "nt")
    assert "high" in pc.act("power", "high", run=runner) and calls[-1][:2] == ["powercfg", "/setactive"]
    assert "Pick" in pc.act("power", "turbo9000", run=runner)
    pc.act("speak", "hi it's BRAVO", run=runner)
    assert "it''s BRAVO" in calls[-1][-1]  # quote escaped for PowerShell


def test_pc_tab_and_agents_tool(web):
    assert 'data-t="pc"' in web("/")
    assert "cpu" in web("/api/pc")
    from bravo.tools import TOOLS
    assert "pc_status" in TOOLS and not TOOLS["pc_status"].gated


def test_pc_action_endpoint(web):
    # regression: the endpoint used to crash before running anything
    assert "Unknown action" in web("/api/pc/act", {"action": "nope"})["message"]
