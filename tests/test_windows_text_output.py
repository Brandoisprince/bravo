"""Build 331: on Windows, reading a program's output as text uses the old cp1252 code page unless told otherwise.
Tailscale prints UTF-8, so an iPhone named “Boss’s iPhone” showed as “Bossâ€™s iPhone”; output with a byte cp1252
can't read made a check quietly come back empty."""
import pathlib
import re

from bravo import tailnet


def test_every_text_subprocess_says_how_to_decode():
    bad = []
    for f in pathlib.Path("bravo").rglob("*.py"):
        src = f.read_text(encoding="utf-8")
        for m in re.finditer(r"\b(?:subprocess\.)?(?:run|check_output|Popen)\((?:[^()]|\([^()]*\))*?text=True(?:[^()]|\([^()]*\))*\)", src):
            if "errors=" not in m.group(0):
                bad.append(f"{f}:{src[:m.start()].count(chr(10)) + 1}")
    assert not bad, bad


def test_tailscale_output_read_as_utf8(monkeypatch):
    seen = {}

    class R:
        returncode, stdout, stderr = 0, "{}", ""

    def fake(cmd, **kw):
        seen.update(kw)
        return R()
    monkeypatch.setattr(tailnet, "exe", lambda: "tailscale")
    tailnet._run(["status", "--json"], fake)
    assert seen["encoding"] == "utf-8" and seen["errors"] == "replace"
