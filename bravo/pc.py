"""BRAVO as the PC's control center: live stats and owner-tapped actions.

Every action here runs only when the owner taps it on the phone (that tap is the
approval). Destructive ones also ask "are you sure" on the phone. Agents get only
the read-only `pc_status`; for anything else they must ask through Approvals.

Never touched: security settings, antivirus, the registry, system files, other
users' data. "Optimize" means safe, reversible-or-harmless tune-ups.
"""
from __future__ import annotations

from . import plainerr as _plainerr
import os
import shutil
import subprocess
import tempfile
import threading
import time
import webbrowser
from pathlib import Path
from typing import Any, Callable

from .config import NO_WINDOW

# never offer to end these: Windows itself, BRAVO, the brain
PROTECTED = {"system", "system idle process", "registry", "smss.exe", "csrss.exe", "wininit.exe",
             "winlogon.exe", "services.exe", "lsass.exe", "svchost.exe", "dwm.exe", "fontdrvhost.exe",
             "memcompression", "secure system", "ollama.exe", "ollama app.exe", "msmpeng.exe",
             "explorer.exe", "systemd", "init", "kthreadd"}

Runner = Callable[..., Any]


def keep_awake(on: bool = True, _exec: Callable[[int], int] | None = None) -> bool:
    """Keep the PC awake while BRAVO runs, so the phone can still reach it.

    A common reason the phone 'loses' BRAVO is the PC going to sleep after a while: once it
    sleeps, its network drops and nothing can wake it remotely. This tells Windows to keep the
    system awake (the screen may still turn off; only the system stays up). Returns True if set.
    No effect off Windows. Note: if it's a laptop and the LID is CLOSED, Windows may sleep anyway
    unless you set 'closing the lid does nothing' in Windows power settings.
    """
    if os.name != "nt" and _exec is None:
        return False
    ES_CONTINUOUS = 0x80000000
    ES_SYSTEM_REQUIRED = 0x00000001
    flags = (ES_CONTINUOUS | ES_SYSTEM_REQUIRED) if on else ES_CONTINUOUS
    try:
        import ctypes
        fn = _exec or ctypes.windll.kernel32.SetThreadExecutionState  # type: ignore[attr-defined]
        return bool(fn(flags))
    except Exception:  # noqa: BLE001
        return False


def _gb(n: float) -> float:
    return round(n / 1e9, 1)


def gpu_live() -> dict:
    exe = shutil.which("nvidia-smi")
    if not exe:
        return {}
    try:
        out = subprocess.run([exe, "--query-gpu=name,utilization.gpu,temperature.gpu,memory.used,memory.total",
                              "--format=csv,noheader,nounits"], capture_output=True, text=True, errors="replace",
                             timeout=8, **NO_WINDOW).stdout.strip().splitlines()[0]
        name, util, temp, used, total = [x.strip() for x in out.split(",")]
        return {"name": name, "util": int(float(util)), "temp": int(float(temp)),
                "mem_used_gb": round(float(used) / 1024, 1), "mem_total_gb": round(float(total) / 1024, 1)}
    except Exception:  # noqa: BLE001
        return {}


def status(top: int = 8) -> dict:
    import psutil
    vm = psutil.virtual_memory()
    disk = psutil.disk_usage(os.environ.get("SystemDrive", "C:") + "\\" if os.name == "nt" else "/")
    bat = psutil.sensors_battery() if hasattr(psutil, "sensors_battery") else None
    procs = []
    for p in psutil.process_iter(["pid", "name", "memory_info"]):
        try:
            procs.append({"pid": p.info["pid"], "name": p.info["name"] or "?",
                          "mem_mb": int((p.info["memory_info"].rss if p.info["memory_info"] else 0) / 1e6)})
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    procs.sort(key=lambda x: -x["mem_mb"])
    for p in procs:
        p["protected"] = p["name"].lower() in PROTECTED or p["pid"] == os.getpid()
    return {
        "cpu": psutil.cpu_percent(interval=0.3), "cores": psutil.cpu_count(),
        "ram_used_gb": _gb(vm.used), "ram_total_gb": _gb(vm.total), "ram_pct": vm.percent,
        "disk_free_gb": _gb(disk.free), "disk_total_gb": _gb(disk.total), "disk_pct": disk.percent,
        "battery": {"pct": int(bat.percent), "plugged": bool(bat.power_plugged)} if bat else None,
        "uptime_h": round((time.time() - psutil.boot_time()) / 3600, 1),
        "gpu": gpu_live(), "top": procs[:top], "temp_mb": temp_size_mb(),
        "windows": os.name == "nt",
    }


def summary() -> str:
    """Plain-text status for the agents (read-only tool)."""
    s = status(5)
    g = s["gpu"]
    lines = [f"CPU {s['cpu']}% of {s['cores']} cores · RAM {s['ram_used_gb']}/{s['ram_total_gb']} GB "
             f"({s['ram_pct']}%) · disk {s['disk_free_gb']} GB free of {s['disk_total_gb']} GB",
             f"uptime {s['uptime_h']} h · temp files "
             + (size_mb(s['temp_mb']) if s['temp_mb'] is not None else "still counting")]
    if g:
        lines.append(f"GPU {g['name']}: {g['util']}% busy, {g['temp']}°C, {g['mem_used_gb']}/{g['mem_total_gb']} GB")
    if s["battery"]:
        lines.append(f"battery {s['battery']['pct']}% ({'plugged in' if s['battery']['plugged'] else 'on battery'})")
    lines.append("biggest programs: " + ", ".join(f"{p['name']} {p['mem_mb']} MB" for p in s["top"]))
    return "\n".join(lines)


# ------------------------------------------------------------------ actions ----
def temp_dirs() -> list[Path]:
    dirs = {Path(tempfile.gettempdir())}
    if os.name == "nt" and os.environ.get("LOCALAPPDATA"):
        dirs.add(Path(os.environ["LOCALAPPDATA"]) / "Temp")
    return [d for d in dirs if d.is_dir()]


def size_mb(mb: float) -> str:
    """1635 → "1.6 GB", 840 → "840 MB" (build 267)."""
    return f"{round(mb / 1000, 1):g} GB" if mb >= 1000 else f"{int(mb)} MB"


_TEMP_CACHE: list = [0.0, None]  # [when counted, MB] — None until the first count finishes
_TEMP_BUSY = threading.Lock()


def _walk_mb(dirs: list[Path]) -> int:
    total = 0
    for d in dirs:
        for root, _, files in os.walk(d):
            for f in files:
                try:
                    total += os.path.getsize(os.path.join(root, f))
                except OSError:
                    pass
    return int(total / 1e6)


def _recount() -> None:
    try:
        _TEMP_CACHE[:] = [time.time(), _walk_mb(temp_dirs())]
    finally:
        _TEMP_BUSY.release()


def temp_size_mb(dirs: list[Path] | None = None, wait: float = 0.5) -> int | None:
    """Temp files in MB. Counting a big Windows temp folder can take many seconds, so it runs in the
    background and this answers at once with the last count (None = still counting the first time) —
    the PC tab and the other PCs' fleet check never wait on it."""
    if dirs is not None:
        return _walk_mb(dirs)
    if time.time() - _TEMP_CACHE[0] >= 60 and _TEMP_BUSY.acquire(blocking=False):
        t = threading.Thread(target=_recount, daemon=True, name="temp-count")
        t.start()
        if _TEMP_CACHE[1] is None:
            t.join(wait)  # first time: a small folder is counted before we answer
    return _TEMP_CACHE[1]


def clean_temp(dirs: list[Path] | None = None, older_than_h: float = 24) -> str:
    """Delete temp files older than a day (files in use are skipped, never forced)."""
    cutoff, freed, n = time.time() - older_than_h * 3600, 0, 0
    for d in dirs or temp_dirs():
        for root, subdirs, files in os.walk(d, topdown=False):
            for f in files:
                p = os.path.join(root, f)
                try:
                    st = os.stat(p)
                    if st.st_mtime < cutoff:
                        os.remove(p)
                        freed += st.st_size
                        n += 1
                except OSError:
                    pass  # in use or protected: leave it
            for sd in subdirs:
                try:
                    os.rmdir(os.path.join(root, sd))  # only removes empty folders
                except OSError:
                    pass
    _TEMP_CACHE[0] = 0.0
    return f"🧹 Cleaned {n} old temp files, freed {int(freed / 1e6)} MB."


def _ps(cmd: str, run: Runner = subprocess.run) -> str:
    r = run(["powershell", "-NoProfile", "-NonInteractive", "-Command", cmd],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120, **NO_WINDOW)
    return (r.stdout or "") + (r.stderr or "")


def act(action: str, arg: str = "", run: Runner = subprocess.run) -> str:
    win = os.name == "nt"
    if action == "clean_temp":
        return clean_temp()
    if action == "boost":  # the fun one-tap tune-up
        out = [clean_temp()]
        if win:
            run(["powercfg", "/setactive", "SCHEME_MIN"], capture_output=True, timeout=30, **NO_WINDOW)
            out.append("⚡ Power plan: High performance (switch back with 'Balanced' when on battery).")
        return "🚀 Boost done.\n" + "\n".join(out)
    if not win and action in ("recycle", "power", "lock", "speak", "startup", "notify", "folder"):
        return "That one works on Windows only."
    if action == "recycle":
        _ps("Clear-RecycleBin -Force -ErrorAction SilentlyContinue", run)
        return "🗑️ Recycle Bin emptied."
    if action == "power":
        plans = {"high": "SCHEME_MIN", "balanced": "SCHEME_BALANCED", "saver": "SCHEME_MAX"}
        if arg not in plans:
            return "Pick high, balanced or saver."
        run(["powercfg", "/setactive", plans[arg]], capture_output=True, timeout=30, **NO_WINDOW)
        return f"⚡ Power plan set to {arg}."
    if action == "lock":
        run(["rundll32.exe", "user32.dll,LockWorkStation"], timeout=10, **NO_WINDOW)
        return "🔒 PC locked."
    if action == "speak":
        text = " ".join(arg.split())[:400].replace("'", "''")
        if not text:
            return "Type something for the PC to say."
        _ps("Add-Type -AssemblyName System.Speech; (New-Object System.Speech.Synthesis.SpeechSynthesizer)"
            f".Speak('{text}')", run)
        return "🔊 Said it out loud on the PC."
    if action == "notify":
        text = " ".join(arg.split())[:300]
        if not text:
            return "Type something to show on the PC screen."
        try:
            subprocess.Popen(notify_command(text), **NO_WINDOW)  # fire-and-forget: don't block BRAVO
        except Exception as e:  # noqa: BLE001
            return f"Couldn't show it: {_plainerr.why(e)}"
        return "💬 Popped it up on the PC screen."
    if action == "open":
        if not arg.startswith(("http://", "https://")):
            return "Give a web address starting with https://"
        webbrowser.open(arg)
        return f"🌐 Opened {arg} on the PC."
    if action == "folder":  # open a local folder in the file manager (path comes from BRAVO, not the phone)
        return open_folder(arg)
    if action == "startup":
        return startup_programs()
    if action == "end":
        return end_process(int(arg or 0))
    return f"Unknown action: {action}"


def open_folder(path: str) -> str:
    """Open a local folder in File Explorer. Windows only (guarded in act())."""
    import os
    try:
        os.makedirs(path, exist_ok=True)
        os.startfile(path)  # noqa: S606 - a folder path BRAVO chose, never phone input
    except Exception as e:  # noqa: BLE001
        return f"Couldn't open the folder: {_plainerr.why(e)}"
    return f"📂 Opened {path} on the PC."


def notify_command(text: str) -> list[str]:
    """A PowerShell tray-balloon pop-up on the PC. Works on Windows Home and Pro (no extra install)."""
    safe = text.replace("'", "''")
    ps = ("Add-Type -AssemblyName System.Windows.Forms;"
          "Add-Type -AssemblyName System.Drawing;"
          "$n=New-Object System.Windows.Forms.NotifyIcon;"
          "$n.Icon=[System.Drawing.SystemIcons]::Information;$n.Visible=$true;"
          f"$n.ShowBalloonTip(10000,'BRAVO','{safe}',[System.Windows.Forms.ToolTipIcon]::Info);"
          "Start-Sleep -Seconds 11;$n.Dispose()")
    return ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps]


def end_process(pid: int) -> str:
    import psutil
    try:
        p = psutil.Process(pid)
        name = p.name()
    except (psutil.NoSuchProcess, ValueError):
        return "That program isn't running anymore."
    if name.lower() in PROTECTED or pid == os.getpid():
        return f"🛡️ {name} is protected (Windows or BRAVO needs it)."
    p.terminate()
    return f"✋ Closed {name}."


def startup_programs() -> str:
    """Read-only list of what starts with Windows (registry Run keys + Startup folder)."""
    items = []
    try:
        import winreg  # type: ignore[import-not-found]
        for hive, label in ((winreg.HKEY_CURRENT_USER, "you"), (winreg.HKEY_LOCAL_MACHINE, "all users")):
            try:
                with winreg.OpenKey(hive, r"Software\Microsoft\Windows\CurrentVersion\Run") as k:
                    for i in range(winreg.QueryInfoKey(k)[1]):
                        items.append(f"{winreg.EnumValue(k, i)[0]} ({label})")
            except OSError:
                pass
    except ImportError:
        pass
    folder = Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
    if folder.is_dir():
        items += [f"{f.stem} (Startup folder)" for f in folder.iterdir()]
    return ("🚦 Starts with Windows:\n" + "\n".join(f"• {i}" for i in items) +
            "\n\nTo turn one off: Task Manager → Startup apps.") if items else "Nothing found."
