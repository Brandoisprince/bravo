"""Security watch: read-only checks, judged from fake Windows command output."""
import json
import types
import urllib.request

from bravo import morning, security
from tests.test_fleet import _pc
from tests.test_web import no_proxy  # noqa: F401


def fake(outputs):
    """A stand-in subprocess.run: answers by the first word(s) of the command."""
    def run(cmd, **kw):
        joined = " ".join(cmd)
        for k, v in outputs.items():
            if k in joined:
                return types.SimpleNamespace(stdout=v)
        return types.SimpleNamespace(stdout="")
    return run


def test_gpu_judgement():
    assert security.judge_gpu([])["level"] == "ok"
    brain = [{"pid": 1, "name": "ollama.exe", "user": "PC\\me", "mem_mb": 9000}]
    assert security.judge_gpu(brain)["level"] == "ok"
    game = brain + [{"pid": 2, "name": "Game.exe", "user": "PC\\me", "mem_mb": None}]
    assert security.judge_gpu(game)["level"] == "warn"
    miner = [{"pid": 3, "name": "xmrig.exe", "user": "SYSTEM", "mem_mb": 2000}]
    r = security.judge_gpu(miner)
    assert r["level"] == "bad" and "Defender" in r["fix"] and "SYSTEM" in r["detail"]


def test_gpu_processes_parsed(monkeypatch):
    monkeypatch.setattr(security.shutil, "which", lambda x: "nvidia-smi")
    run = fake({"compute-apps": "4321, C:\\Program Files\\Ollama\\ollama.exe, [N/A]\n77, xmrig.exe, 1500\n"})
    ps = security.gpu_processes(run)
    assert [p["name"] for p in ps] == ["ollama.exe", "xmrig.exe"]
    assert ps[0]["mem_mb"] is None and ps[1]["mem_mb"] == 1500


def test_ports_judgement():
    assert security.judge_ports([])["level"] == "ok"
    rdp = [{"port": 3389, "what": "Remote Desktop", "ip": "0.0.0.0", "pid": 9}]
    assert security.judge_ports(rdp)["level"] == "warn"
    ollama = [{"port": 11434, "what": "Ollama brain (no password)", "ip": "0.0.0.0", "pid": 9}]
    r = security.judge_ports(ollama)
    assert r["level"] == "bad" and "OLLAMA_HOST" in r["fix"] and "Borrow" in r["fix"]


def test_windows_checks():
    on = "Domain Profile Settings:\n----\nState                                 ON\nPrivate\nState  ON\nPublic\nState ON\n"
    assert security.firewall(fake({"advfirewall": on}))["level"] == "ok"
    assert security.firewall(fake({"advfirewall": on.replace("State ON", "State OFF")}))["level"] == "bad"
    assert security.firewall(fake({}))["level"] == "info"
    assert security.defender(fake({"Get-MpComputerStatus": "True\n"}))["level"] == "ok"
    assert security.defender(fake({"Get-MpComputerStatus": "False"}))["level"] == "bad"
    assert security.disk_encryption(fake({"BitLocker": "1"}))["level"] == "ok"
    assert security.disk_encryption(fake({"BitLocker": "2"}))["level"] == "warn"
    assert security.disk_encryption(fake({"BitLocker": ""}))["level"] == "info"


def test_new_admin_is_noticed(tmp_path):
    out = ("Alias name     administrators\nComment\n\nMembers\n\n-------------------------------\n"
           "Administrator\nme\nThe command completed successfully.\n")
    base = tmp_path / "security_baseline.json"
    names = security.admins(fake({"localgroup": out}))
    assert names == ["Administrator", "me"]
    assert security.judge_admins(names, base)["level"] == "ok"  # first time: remembered
    assert security.judge_admins(names, base)["level"] == "ok"
    r = security.judge_admins(names + ["sneaky"], base)
    assert r["level"] == "bad" and "sneaky" in r["detail"]
    security.accept_baseline(tmp_path, fake({"localgroup": out.replace("me\n", "me\nsneaky\n")}))
    assert json.loads(base.read_text())["admins"] == ["Administrator", "me", "sneaky"]


def test_checks_run_here_and_alerts_reach_the_morning_brief(settings, store):
    checks = security.run_checks(settings.home)
    assert checks and all(c["level"] in ("ok", "warn", "bad", "info") for c in checks)
    assert security.text(checks)
    store.remember("alert", "Open doors: Remote Desktop on port 3389", "…", tags="security")
    assert "Security: Open doors" in morning.compose(store)


def test_inventory_and_phone(tmp_path):
    inv = security.inventory()
    assert inv["ram_gb"] >= 0 and inv["volumes"] and "bravo_build" in inv
    text = security.inventory_text([inv, {"name": "laptop", "offline": True}])
    assert "# Hardware inventory" in text and "laptop: offline" in text and "RAM:" in text
    srv, base, key, call, _ = _pc(tmp_path, "s")
    try:
        page = urllib.request.urlopen(base + "/", timeout=5).read().decode()
        assert "Security watch" in page and "Hardware inventory" in page
        r = call("/api/security")
        assert r["checks"] and r["text"]
        assert call("/api/inventory")["name"]
        assert "# Hardware inventory" in call("/api/inventory/all")["text"]
        assert call("/api/security/accept", {})["message"].startswith("✓")
    finally:
        srv.shutdown()
