"""Run the whole test suite as if it were other days — holidays, a DST night, New Year's Eve.

    .venv/bin/python release/date_sweep.py                 # the default dates
    .venv/bin/python release/date_sweep.py "2027-02-14 08:00"

Shifts Python's clock (time.time / localtime / strftime / ctime) with release/dateshift/sitecustomize.py;
everything in BRAVO tells time through the `time` module, so that's the whole clock. File timestamps on disk
are NOT shifted, so the two tests that age real files are skipped here (they're covered by the normal run).
Found by build 248: two tests failed only on Dec 25 because they read the real date.
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATES = ["2027-01-01 09:00", "2027-07-04 10:00", "2027-03-14 02:30", "2027-12-31 23:50", "2027-11-25 07:00"]
DISK_CLOCK = ["tests/test_pc.py::test_clean_temp_only_removes_old_files", "tests/test_vault.py::test_phone_flow"]


def run(date: str) -> tuple[str, int, str]:
    target = time.mktime(time.strptime(date, "%Y-%m-%d %H:%M"))
    env = dict(os.environ, BRAVO_SHIFT=str(int(target - time.time())),
               PYTHONPATH=str(ROOT / "release" / "dateshift") + os.pathsep + os.environ.get("PYTHONPATH", ""))
    cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"] + [f"--deselect={t}" for t in DISK_CLOCK]
    p = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True, timeout=900)
    tail = [ln for ln in p.stdout.splitlines() if "FAILED" in ln or " passed" in ln or " failed" in ln]
    return date, p.returncode, "\n    ".join(tail[-12:])


if __name__ == "__main__":
    dates = sys.argv[1:] or DATES
    bad = 0
    for d, rc, tail in map(run, dates):
        print(("✓" if rc == 0 else "✗"), d, "\n   ", tail)
        bad += rc != 0
    sys.exit(1 if bad else 0)
