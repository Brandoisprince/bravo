import hashlib
import json
import sys

from bravo import BUILD


def test_release_builds_installer_and_feed(tmp_path):
    sys.path.insert(0, str(tmp_path.parent))
    import importlib.util
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location("release_build", root / "release" / "build.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    files = [p.as_posix() for p in mod.project_files()]
    assert "bravo/__init__.py" in files and "release/installer_template.py" in files
    assert not any(f == ".env" or f.startswith(("data/", ".venv/", ".git/", "dist/")) for f in files)

    assert mod.main(["--out", str(tmp_path), "--feed-dir", str(tmp_path / "feed"), "--notes", "test"]) == 0
    inst = tmp_path / f"BRAVO-install-{BUILD}.py"
    feed = json.loads((tmp_path / "updates" / "latest.json").read_text())
    assert feed["build"] == BUILD and feed["installer"] == inst.name
    assert feed["sha256"] == hashlib.sha256((tmp_path / "updates" / inst.name).read_bytes()).hexdigest()
    body = inst.read_text(encoding="utf-8")
    assert f"BUILD = {BUILD}" in body
    # the installer pops a tray balloon on the PC when the install lands
    assert "def pop(" in body and "ShowBalloonTip" in body
    assert f"BRAVO is now build {{BUILD}}" in body
    assert (tmp_path / "feed" / "latest.json").read_text() == (tmp_path / "updates" / "latest.json").read_text()
    # one-click Windows updater lands in the feed with the raw-download URL baked in
    bat = (tmp_path / "feed" / "BRAVO-Update.bat").read_text()
    assert "BRAVO-install-latest.py" in bat and "curl" in bat
    assert not any(f.startswith("updates/") for f in files)  # never embed old installers
