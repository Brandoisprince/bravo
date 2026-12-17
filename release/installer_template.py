#!/usr/bin/env python3
"""BRAVO installer: Windows, Mac and Linux. One file, no other downloads except Python packages.

    Windows:   py install_bravo.py         (or double-click it)
    Mac/Linux: python3 install_bravo.py

It creates a "bravo" folder in your home folder (or the folder you name after
the file), sets everything up, asks for your Anthropic API key, runs the tests,
and makes double-click launchers. Running it again UPDATES the code and keeps
your memory, reports and .env.
"""
import base64
import getpass
import io
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

BUILD = @@BUILD@@

PAYLOAD = """
@@PAYLOAD@@
"""

WIN = os.name == "nt"
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
YES = "--yes" in sys.argv[1:]  # unattended: used by BRAVO's self-update (no questions, no windows)


def ask(prompt, default=""):
    if YES:
        return default
    try:
        return input(prompt)
    except (EOFError, KeyboardInterrupt):
        return default


def say(msg=""):
    try:
        print(msg, flush=True)
    except UnicodeEncodeError:
        print(msg.encode("ascii", "replace").decode(), flush=True)


def fail(msg):
    say("\n[X] " + msg)
    if WIN and not YES:
        ask("\nPress Enter to close...")
    sys.exit(1)


def pop(text):
    """Pop a tray balloon on the Windows screen (no extra packages). No-op elsewhere."""
    if not WIN:
        return
    safe = text.replace("'", "''")
    ps = ("Add-Type -AssemblyName System.Windows.Forms;"
          "Add-Type -AssemblyName System.Drawing;"
          "$n=New-Object System.Windows.Forms.NotifyIcon;"
          "$n.Icon=[System.Drawing.SystemIcons]::Information;$n.Visible=$true;"
          f"$n.ShowBalloonTip(10000,'BRAVO','{safe}',"
          "[System.Windows.Forms.ToolTipIcon]::Info);Start-Sleep -Seconds 8;$n.Dispose()")
    try:
        subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps],
                         creationflags=0x08000000)  # CREATE_NO_WINDOW
    except Exception:
        pass


def shortcut(lnk, exe, args, workdir, desc):
    """Create a Windows .lnk via PowerShell (no extra packages). Returns True on success."""
    q = lambda v: str(v).replace("'", "''")  # noqa: E731
    ps = (f"$s=(New-Object -ComObject WScript.Shell).CreateShortcut('{q(lnk)}');"
          f"$s.TargetPath='{q(exe)}';$s.Arguments='{q(args)}';$s.WorkingDirectory='{q(workdir)}';"
          f"$s.Description='{q(desc)}';$s.Save()")
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
                       capture_output=True, text=True)
    return r.returncode == 0 and Path(lnk).exists()


def pip_install(py, target):
    subprocess.run([str(py), "-m", "pip", "install", "-q", "--disable-pip-version-check",
                    "--upgrade", "pip"], cwd=target)
    r = subprocess.run([str(py), "-m", "pip", "install", "-q", "--disable-pip-version-check",
                        "--prefer-binary", "-e", ".[dev]"], cwd=target, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    out = r.stdout + r.stderr
    if r.returncode:  # only show pip's (noisy) output when something actually went wrong
        if files_locked(out):
            fail(LOCKED_HELP)
        say(out[-3000:])
    return r.returncode == 0


LOCKED_HELP = """BRAVO's files are still in use by a running program, so they can't be replaced.
    Fix: restart the computer, then run this installer again right after you sign in.
    (Or open Task Manager, end every 'Python' / 'pythonw' / 'bravo' task, and run me again.)"""


def files_locked(text):
    return "WinError 32" in text or "being used by another process" in text \
        or "Unable to copy" in text or "Access is denied" in text


def stop_running_bravo(target):
    """Stop a running BRAVO (it locks its own files on Windows) before updating it."""
    import json
    import time
    import urllib.request
    token_file = target / "data" / "web_token"
    stopped = False
    if token_file.exists():
        req = urllib.request.Request(
            "http://127.0.0.1:8765/api/shutdown", data=b"{}", method="POST",
            headers={"X-Bravo-Key": token_file.read_text(encoding="utf-8").strip(),
                     "Content-Type": "application/json"})
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=5) as r:
                json.loads(r.read())
                stopped = True
        except Exception:  # noqa: BLE001 - not running, or an older build
            pass
    if WIN:  # anything still running from BRAVO's own Python environment
        venv = str(target / ".venv").replace("'", "''")
        ps = (f"$p = Get-Process | Where-Object {{ $_.Path -like '{venv}\\*' }}; "
              "if ($p) { $p | Stop-Process -Force; 'killed' }")
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
                           capture_output=True, text=True)
        stopped = stopped or "killed" in (r.stdout or "")
    if stopped:
        say("[ok] stopped the running BRAVO so it can be updated")
        time.sleep(2)
    return stopped


def venv_ok(py):
    return py.exists() and subprocess.run([str(py), "-c", "import sys"],
                                          capture_output=True).returncode == 0


def make_venv(cmd, venv):
    """Create the environment, repairing a half-deleted one first."""
    if venv.exists():
        shutil.rmtree(venv, ignore_errors=True)
        if venv.exists():
            fail(LOCKED_HELP)
    r = subprocess.run(cmd + ["-m", "venv", str(venv)], capture_output=True, text=True)
    if r.returncode:
        fail(LOCKED_HELP if files_locked(r.stdout + r.stderr) else
             "Couldn't create BRAVO's Python environment:\n" + (r.stdout + r.stderr)[-1500:])


def proven_python():
    """Windows: find (or install, via the Python install manager) Python 3.13/3.12."""
    for v in ("3.13", "3.12"):
        if subprocess.run(["py", f"-V:{v}", "-c", "pass"], capture_output=True).returncode == 0:
            return v
    say("... installing Python 3.13 alongside your current Python")
    subprocess.run(["py", "install", "3.13"])
    if subprocess.run(["py", "-V:3.13", "-c", "pass"], capture_output=True).returncode == 0:
        return "3.13"
    return None


def main():
    say("=" * 60)
    say(f"  BRAVO installer - build {BUILD}")
    say("=" * 60)
    if sys.version_info < (3, 10):
        fail("Python 3.10 or newer is needed. Get it from python.org (tick 'Add python.exe to PATH').")
    try:
        import sqlite3
        sqlite3.connect(":memory:").execute("create virtual table t using fts5(x)")
    except Exception:
        fail("This Python's SQLite has no FTS5 support. Install Python from python.org.")

    target = Path(ARGS[0]).expanduser() if ARGS else Path.home() / "bravo"
    target = target.resolve()
    updating = (target / "bravo" / "__init__.py").exists()
    if target.exists() and any(target.iterdir()) and not updating:
        fail(f"{target} exists and isn't a BRAVO folder. Name another folder: py install_bravo.py C:\\some\\folder")
    if updating:
        import re
        m = re.search(r"BUILD\s*=\s*(\d+)", (target / "bravo" / "__init__.py").read_text(encoding="utf-8"))
        have = int(m.group(1)) if m else 0
        if have > BUILD:
            say(f"\n[!] You already have BRAVO build {have}, which is NEWER than this file (build {BUILD}).")
            say(f"    You probably opened an old download. Look for BRAVO-install-{have}.py or higher.")
            ans = ask("    Install the older build anyway? [y/N] ").strip().lower()
            if ans not in ("y", "yes"):
                fail("Nothing changed. Run the newest BRAVO-install file instead.")
        elif have == BUILD:
            say(f"\n[i] Build {BUILD} is already installed - repairing/reinstalling it.")
        else:
            say(f"\n[i] Upgrading BRAVO: build {have} -> build {BUILD}")
    say(f"\n{'Updating' if updating else 'Installing into'}: {target}")

    if updating:
        stop_running_bravo(target)

    # 1. unpack the code (data/ and .env are never touched)
    target.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(base64.b64decode("".join(PAYLOAD.split())))) as z:
        for name in z.namelist():
            dest = target / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(z.read(name))
    say("[ok] code unpacked")

    # 2. private Python environment + packages
    venv = target / ".venv"
    py = venv / ("Scripts/python.exe" if WIN else "bin/python")
    if not venv_ok(py):
        say("... creating Python environment" + (" (repairing the old one)" if venv.exists() else ""))
        make_venv([sys.executable], venv)
    say("... installing packages (a minute or two)")
    if not pip_install(py, target):
        # Brand-new Pythons sometimes lack ready-made packages. Use a proven one instead.
        older = proven_python() if WIN else None
        if not older:
            fail("Package install failed (see above). Check your internet connection and run me again.")
        say(f"... retrying with Python {older} (best supported by BRAVO's packages)")
        make_venv(["py", f"-V:{older}"], venv)
        if not pip_install(py, target):
            fail("Package install failed twice (see above). Send a photo of this window to Claude.")
    say("[ok] packages installed")

    # 3. settings + API key
    env = target / ".env"
    fresh_env = not env.exists()
    if fresh_env:
        shutil.copy(target / ".env.example", env)
    text = env.read_text(encoding="utf-8")
    if not YES and ("ANTHROPIC_API_KEY=\n" in text or text.rstrip().endswith("ANTHROPIC_API_KEY=")):
        say("\nOptional: a Claude API key (console.anthropic.com > API Keys) for the smartest brain.")
        say("No key? Just press Enter: BRAVO can run free on this PC's graphics card")
        say("(on the phone: Brain tab > Set up free local brain). A key stays on this computer.")
        say("NOTE: nothing appears while you paste or type - that's normal, it's hidden.")
        say("      Paste with right-click (or Ctrl+V), then press Enter.")
        try:
            key = getpass.getpass("API key: ").strip()
        except (EOFError, KeyboardInterrupt):
            key = ""
        if key:
            env.write_text(text.replace("ANTHROPIC_API_KEY=", "ANTHROPIC_API_KEY=" + key, 1),
                           encoding="utf-8")
            say("[ok] key saved")
        else:
            say("[i] no Claude key - fine: set up the free brain from the phone's Brain tab")
    else:
        say("[ok] settings kept" if fresh_env is False else "[ok] settings ready")

    # 4. self-test (offline, free)
    say("... running self-tests")
    r = subprocess.run([str(py), "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=target,
                       env={**os.environ, "PYTHONUTF8": "1"}, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    last = (r.stdout.strip().splitlines() or ["?"])[-1]
    say(("[ok] " if r.returncode == 0 else "[!] ") + "tests: " + last)
    if r.returncode:
        (target / "data").mkdir(exist_ok=True)
        (target / "data" / "install-test-log.txt").write_text(r.stdout + r.stderr, encoding="utf-8")
        say("    details saved to data/install-test-log.txt")

    # 5. sandbox container (optional)
    if shutil.which("docker") and subprocess.run(["docker", "info"], capture_output=True).returncode == 0:
        say("... building the isolated sandbox (Docker)")
        b = subprocess.run(["docker", "build", "-q", "-t", "bravo-sandbox:latest", "sandbox"], cwd=target)
        say("[ok] sandbox: Docker" if b.returncode == 0 else "[!] Docker build failed; using basic sandbox")
    else:
        say("[i] Docker not running: agent code uses the basic sandbox. Install/start Docker Desktop")
        say("    and run this installer again to switch to the sealed container.")

    # 6. launchers, a Desktop icon, and a plain-English guide
    (target / "START HERE.txt").write_text(START_HERE, encoding="utf-8")
    if WIN:
        exe = r".venv\Scripts\bravo.exe"
        pyw = target / ".venv" / "Scripts" / "pythonw.exe"
        # Console launchers (kept for troubleshooting)
        for name, args in (("BRAVO Window", "web"), ("BRAVO Chat", "chat"), ("BRAVO Check", "doctor"),
                           ("BRAVO Update Now", "update"), ("BRAVO Marathon 6 hours", "marathon --hours 6")):
            (target / f"{name}.bat").write_text(
                f'@echo off\r\ntitle {name}\r\ncd /d "%~dp0"\r\nset PYTHONUTF8=1\r\n"{exe}" {args}\r\npause\r\n',
                encoding="utf-8")
        for old_name in ("BRAVO Phone.bat",):  # renamed in v0.5
            (target / old_name).unlink(missing_ok=True)
        # Invisible launchers: no black window to close by accident
        made = shortcut(target / "BRAVO.lnk", pyw, "-m bravo web", target, "Start BRAVO / open its page")
        shortcut(target / "BRAVO Stop.lnk", pyw, "-m bravo stop", target, "Stop BRAVO")
        desktop = next((d for d in (Path.home() / "OneDrive" / "Desktop", Path.home() / "Desktop")
                        if d.is_dir()), None)
        if desktop:
            (desktop / "BRAVO.bat").unlink(missing_ok=True)  # older versions
            if made:
                shutil.copy(target / "BRAVO.lnk", desktop / "BRAVO.lnk")
            else:
                (desktop / "BRAVO.bat").write_text(
                    f'@echo off\r\ncd /d "{target}"\r\nset PYTHONUTF8=1\r\nstart "" "{pyw}" -m bravo web\r\n',
                    encoding="utf-8")
            say(f"[ok] Desktop icon: BRAVO ({desktop})")
        auto = ask("\nStart BRAVO automatically whenever this PC turns on? [Y/n] ", "keep").strip().lower()
        startup = Path(os.environ.get("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs/Startup"
        if auto in ("", "y", "yes") and startup.is_dir():
            if shortcut(startup / "BRAVO.lnk", pyw, "-m bravo web --no-browser", target, "BRAVO (background)"):
                say("[ok] BRAVO will start quietly when Windows starts")
        elif auto != "keep" and (startup / "BRAVO.lnk").exists():
            (startup / "BRAVO.lnk").unlink()
        launcher = target / ("BRAVO.lnk" if made else "BRAVO Window.bat")
    else:
        for name, args in (("bravo-phone", "web"), ("bravo-chat", "chat"), ("bravo-check", "doctor")):
            f = target / f"{name}.sh"
            f.write_text(f'#!/bin/sh\ncd "$(dirname "$0")"\nexec .venv/bin/bravo {args}\n', encoding="utf-8")
            f.chmod(0o755)
        launcher = target / "bravo-phone.sh"

    say("\n" + "=" * 60)
    say(f"  BRAVO build {BUILD} is installed.")
    say("=" * 60)
    pop(f"BRAVO is now build {BUILD}. Open it on your phone - look for the new To-do tab.")
    say(f"\n  Folder: {target}   (read 'START HERE.txt' inside)")
    say("  From now on, just double-click the BRAVO icon on your Desktop." if WIN else
        f"  From now on, run: {launcher}")
    if YES:  # self-update: bring BRAVO back quietly, no browser, no window
        if WIN:
            pyw = target / ".venv" / "Scripts" / "pythonw.exe"
            subprocess.Popen([str(pyw), "-m", "bravo", "web", "--no-browser"], cwd=target,
                             creationflags=0x00000008 | 0x00000200 | 0x08000000)
        else:
            subprocess.Popen([str(target / ".venv" / "bin" / "bravo"), "web", "--no-browser"],
                             cwd=target, start_new_session=True,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        say(f"[ok] BRAVO build {BUILD} restarted")
        return
    go = ask("\nStart BRAVO now and connect your phone? [Y/n] ", "n").strip().lower()
    if go in ("", "y", "yes"):
        say("Starting BRAVO in the background: a page with a QR code will open. Scan it with your phone.")
        if WIN:
            os.startfile(str(launcher))  # noqa: S606 - opens the launcher we just wrote
        else:
            subprocess.Popen([str(launcher)], cwd=target)
            return
    if WIN:
        ask("\nYou can close this window. Press Enter...")


START_HERE = r"""BRAVO - START HERE
==================

You don't need to touch any of the files in this folder. They are BRAVO's brain.

TO USE BRAVO
  1. Double-click "BRAVO" on your Desktop (or "BRAVO" in this folder).
     BRAVO runs invisibly in the background - there is no window to keep open.
  2. A web page with a QR code opens on this computer. (Double-click the icon
     again any time to reopen that page.)
  3. Point your phone's camera at the QR code and tap the link.
     (Phone and computer must be on the same Wi-Fi.)
  4. iPhone: tap Share -> Add to Home Screen. Now BRAVO is an app on your phone.

TO STOP BRAVO
  Double-click "BRAVO Stop" in this folder. (Or just shut down the PC.)

WHILE IT RUNS
  BRAVO also carries out scheduled jobs in the background, so it can work
  while you sleep. The phone app's Brief tab shows what it did.

IF SOMETHING IS WRONG
  Double-click "BRAVO Check". It tests everything and shows what's missing.
  "BRAVO Window" runs BRAVO with a visible window, to see error messages.
  Background log: data\bravo.log
  Most common fix: your API key. Start BRAVO; if it has no working key, the
  page that opens on this computer shows a box to paste it into (it tests it too).

TO UPDATE BRAVO
  Nothing to do: BRAVO checks GitHub every 6 hours and updates itself.
  Want it right now? Double-click "BRAVO Update Now" in this folder.
  (Or run the newest BRAVO-install-<number> file; highest number = newest.)
  Your memory, reports and key are kept. Older downloads can be deleted.

WHAT THE FOLDERS ARE
  data\        BRAVO's memory, reports and workspace. Back this up.
  bravo\       the program itself
  docs\        how it works and the plan (ROADMAP.md)
  .env         your settings and API key (keep it private)
"""


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:  # show the error instead of a vanishing window
        fail(f"{type(e).__name__}: {e}")
