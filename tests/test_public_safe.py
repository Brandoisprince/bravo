"""The repo is public: make sure nothing secret or personal ever gets committed."""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SECRET = re.compile(r"sk-ant-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY")


def tracked() -> list[str]:
    try:
        out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return []  # installed copy without git: nothing to publish
    return out.stdout.split()


def test_no_private_files_tracked():
    bad = [f for f in tracked() if f == ".env" or f.startswith(("data/", ".venv/", "dist/"))]
    assert not bad, f"never commit these: {bad}"


def test_no_secrets_in_tracked_files():
    for f in tracked():
        p = ROOT / f
        if p.suffix in {".png", ".jpg"} or not p.is_file():
            continue
        assert not SECRET.search(p.read_text(encoding="utf-8", errors="ignore")), f"secret-looking text in {f}"
