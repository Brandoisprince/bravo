"""Build 146: a failed update download never cancels your jobs; old installers don't pile up."""
from bravo import BUILD, updater
from bravo.web import Updates
from tests.test_update import feed  # noqa: F401


class FakeJobs:
    def __init__(self):
        self.stopped = 0
        self.jobs = {}
        self.setup_running = False

    def stop(self, jid=None):
        self.stopped += 1
        return 0


def test_bad_download_keeps_jobs_running(settings, feed, monkeypatch):  # noqa: F811
    monkeypatch.setenv("BRAVO_UPDATE_URL", feed(BUILD + 1, sha="0" * 64))  # checksum will fail
    jobs = FakeJobs()
    u = Updates(settings, jobs, [])
    msg = u.apply(force=True)
    assert "failed" in msg.lower() and jobs.stopped == 0 and u.status == "idle"


def test_good_download_stops_jobs_then_launches(settings, feed, monkeypatch):  # noqa: F811
    monkeypatch.setenv("BRAVO_UPDATE_URL", feed(BUILD + 1))
    launched = []
    monkeypatch.setattr(updater, "launch_installer", lambda p, s: launched.append(p))
    jobs = FakeJobs()
    u = Updates(settings, jobs, [])
    assert "Updating to build" in u.apply(force=True)
    assert jobs.stopped == 1 and launched


def test_prune_keeps_only_newest_installer_and_trims_log(tmp_path):
    d = tmp_path / "updates"
    d.mkdir()
    for n in (100, 101, 102):
        (d / f"BRAVO-install-{n}.py").write_text("x")
    (d / "notes.txt").write_text("keep me")
    log = tmp_path / "update.log"
    log.write_bytes(b"line\n" * 300_000)  # 1.5 MB
    updater.prune(d, keep=d / "BRAVO-install-102.py")
    assert sorted(p.name for p in d.iterdir()) == ["BRAVO-install-102.py", "notes.txt"]
    assert log.stat().st_size < 600_000 and log.read_bytes().startswith(b"(older lines trimmed)")
