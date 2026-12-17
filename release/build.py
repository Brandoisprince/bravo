"""Build a BRAVO release: the one-file installer plus the self-update feed.

    python release/build.py [--notes "what changed"]

Writes:
    dist/BRAVO-install-<BUILD>.py      (also a .txt copy, for email)
    dist/updates/latest.json           (build, installer, sha256, notes)
    dist/updates/BRAVO-install-<BUILD>.py

The build number comes from bravo/__init__.py. Code, docs and tests are
embedded; .env, data/, .venv, .git and dist/ never are.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {"updates", "img", ".git", ".venv", "data", "dist", "__pycache__", ".pytest_cache"}
SKIP_FILES = {".env"}


def project_files(root: Path = ROOT) -> list[Path]:
    out = []
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if any(part in SKIP_DIRS or part.endswith(".egg-info") for part in rel.parts):
            continue
        if p.is_file() and p.name not in SKIP_FILES and not p.name.endswith(".pyc"):
            out.append(rel)
    return out


def current_build(root: Path = ROOT) -> int:
    text = (root / "bravo" / "__init__.py").read_text(encoding="utf-8")
    return int(re.search(r"^BUILD = (\d+)", text, re.M).group(1))


def build_installer(root: Path = ROOT) -> str:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in project_files(root):
            z.write(root / rel, rel.as_posix())
    blob = base64.b64encode(buf.getvalue()).decode()
    payload = "\n".join(blob[i:i + 100] for i in range(0, len(blob), 100))
    template = (root / "release" / "installer_template.py").read_text(encoding="utf-8")
    return template.replace("@@PAYLOAD@@", payload).replace("@@BUILD@@", str(current_build(root)))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--notes", default="")
    ap.add_argument("--out", default=str(ROOT / "dist"))
    ap.add_argument("--feed-dir", default=str(ROOT / "updates"),
                    help="committed folder GitHub serves as the update feed ('' to skip)")
    a = ap.parse_args(argv)
    build = current_build()
    dist = Path(a.out)
    (dist / "updates").mkdir(parents=True, exist_ok=True)
    for old in dist.glob("BRAVO-install-*"):
        old.unlink()
    name = f"BRAVO-install-{build}.py"
    text = build_installer()
    compile(text, name, "exec")  # never ship an installer that doesn't parse
    data = text.encode("utf-8")
    (dist / name).write_bytes(data)
    (dist / name.replace(".py", ".txt")).write_bytes(data)
    for old in (dist / "updates").glob("BRAVO-install-*"):
        old.unlink()
    (dist / "updates" / name).write_bytes(data)
    (dist / "updates" / "latest.json").write_text(json.dumps({
        "build": build, "installer": name,
        "sha256": hashlib.sha256(data).hexdigest(), "notes": a.notes}, indent=2) + "\n",
        encoding="utf-8")
    if a.feed_dir:  # the folder pushed to GitHub: every BRAVO checks it every 6 h
        feed = Path(a.feed_dir)
        feed.mkdir(parents=True, exist_ok=True)
        for old in feed.glob("BRAVO-install-*"):
            old.unlink()
        for f in (dist / "updates").iterdir():
            (feed / f.name).write_bytes(f.read_bytes())
        # stable name for the one-line installers (install.ps1 / install.sh) and for sharing
        (feed / "BRAVO-install-latest.py").write_bytes(data)
        # one-click Windows updater: double-click can't open a .bat in an editor, it just runs
        bat = ROOT / "windows" / "BRAVO-Update.bat"
        if bat.exists():
            (feed / "BRAVO-Update.bat").write_bytes(bat.read_bytes())
    print(f"release build {build}: {dist / name} ({len(data) // 1024} KB) + updates/latest.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
