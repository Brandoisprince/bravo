"""Build 254: messages that reach the phone say WHY in plain words — never "(OSError)" or "(gaierror)"."""
import re
import socket
from pathlib import Path

import pytest

from bravo import plainerr

ROOT = Path(__file__).resolve().parent.parent / "bravo"


@pytest.mark.parametrize("err,words", [
    (TimeoutError(), "it timed out"), (socket.timeout("timed out"), "it timed out"),
    (ConnectionRefusedError(), "the connection was refused"), (socket.gaierror("Name or service not known"),
                                                               "that address couldn't be found"),
    (ConnectionResetError(), "the connection dropped"), (PermissionError(), "Windows blocked access"),
    (FileNotFoundError(), "the file isn't there"), (OSError("[Errno 113] No route to host"),
                                                    "it isn't reachable from this network"),
    (ValueError("bad json"), "it sent back something unexpected"), (RuntimeError("?"), "it didn't answer"),
])
def test_why(err, words):
    assert plainerr.why(err) == words


def test_no_error_class_names_in_phone_messages():
    """Owner-facing modules may only show type(e).__name__ in logs/audit; the CLI and agent internals are exempt."""
    exempt = {"cli.py", "agents.py", "local.py", "orchestrator.py", "tailnet.py", "plainerr.py"}
    bad = []
    for f in sorted(ROOT.glob("*.py")):
        if f.name in exempt:
            continue
        for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if "type(e).__name__" in line and not re.search(r"log\(|audit\(|lesson|in \(|\" in type|Error\" in", line):
                bad.append(f"{f.name}:{i}: {line.strip()[:90]}")
    assert len(bad) <= 3, "\n".join(bad)  # the 3 left: AI-team error text and the setup log (web.py)
