"""Away from home over Tailscale: status, private links, never public."""
import json
import types

import pytest

from bravo import tailnet

STATUS = {"BackendState": "Running", "Self": {"DNSName": "dell.tail1234.ts.net.",
                                               "TailscaleIPs": ["100.101.102.103", "fd7a:115c::1"]}}


def fake(serving=False, serve_out="", code=0):
    calls = []

    def run(cmd, **kw):
        calls.append(cmd[1:])
        if cmd[1:3] == ["status", "--json"]:
            return types.SimpleNamespace(returncode=0, stdout=json.dumps(STATUS), stderr="")
        if cmd[1:4] == ["serve", "status", "--json"]:
            return types.SimpleNamespace(returncode=0, stdout=json.dumps({"Web": {"x": 1}} if serving else {}), stderr="")
        return types.SimpleNamespace(returncode=code, stdout=serve_out, stderr="")
    return run, calls


def test_status_and_links(monkeypatch):
    monkeypatch.setattr(tailnet, "exe", lambda: "tailscale")
    run, _ = fake(serving=True)
    st = tailnet.status(run)
    assert st == {"installed": True, "running": True, "ip": "100.101.102.103",
                  "dns": "dell.tail1234.ts.net", "serving": True}
    u = tailnet.urls(8765, "KEY", st)
    assert u["private"] == "http://100.101.102.103:8765/?k=KEY"
    assert u["secure"] == "https://dell.tail1234.ts.net/?k=KEY"


def test_not_installed(monkeypatch):
    monkeypatch.setattr(tailnet, "exe", lambda: "")
    assert tailnet.status()["installed"] is False
    assert tailnet.urls(1, "k", tailnet.status()) == {}


def test_secure_link_is_private_serve_never_funnel(monkeypatch):
    monkeypatch.setattr(tailnet, "exe", lambda: "tailscale")
    run, calls = fake()
    assert tailnet.secure_link_on(8765, run).startswith("✓")
    assert calls[-1] == ["serve", "--bg", "http://127.0.0.1:8765"]
    run, _ = fake(serve_out="Serve is not enabled on your tailnet. To enable, visit:\nhttps://login.tailscale.com/f/serve?node=x", code=1)
    assert "One-time step" in tailnet.secure_link_on(8765, run)
    assert tailnet.secure_link_off(fake()[0]) == "Secure link off."
    with pytest.raises(ValueError):
        tailnet._run(["funnel", "8765"])
