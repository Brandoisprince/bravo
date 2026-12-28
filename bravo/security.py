"""Security watch and hardware inventory: read-only, never changes a setting.

Follows the owner's infrastructure rules (docs/BRAVO_SECURITY_ARCHITECTURE.md): every GPU
workload must be known, nothing risky may listen on the network, the firewall, antivirus and
disk encryption stay on, and new administrator accounts get noticed. BRAVO only *looks* and
reports; fixing anything is the owner's call (each finding says how).

Each check is {name, level, detail, fix}: level is "ok", "warn" (look at this), "bad"
(fix this) or "info".
"""
from __future__ import annotations

import ipaddress
import json
import os
import platform
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any, Callable

from .config import NO_WINDOW

Runner = Callable[..., Any]

# Things that should never be reachable from other machines (only from this PC itself).
RISKY_PORTS = {
    22: "SSH remote login", 23: "Telnet (unencrypted)", 2375: "Docker control (no password)",
    3389: "Remote Desktop", 5900: "VNC screen sharing", 5985: "Windows remote admin (WinRM)",
    5986: "Windows remote admin (WinRM)", 8888: "Jupyter notebook", 11434: "Ollama brain (no password)",
}
EXPECTED_GPU = ("ollama", "ollama_llama_server", "llama-server", "python", "pythonw")
MINERS = ("xmrig", "nbminer", "t-rex", "trex", "phoenixminer", "lolminer", "gminer", "nicehash",
          "ethminer", "teamredminer", "bzminer", "rigel", "excavator", "srbminer", "nanominer")


def _check(name: str, level: str, detail: str, fix: str = "") -> dict[str, str]:
    return {"name": name, "level": level, "detail": detail, "fix": "" if level in ("ok", "info") else fix}


def _out(cmd: list[str], run: Runner = subprocess.run, timeout: float = 15) -> str:
    try:
        return run(cmd, capture_output=True, text=True, errors="replace", timeout=timeout, **NO_WINDOW).stdout or ""
    except Exception:  # noqa: BLE001
        return ""


def _ps(cmd: str, run: Runner = subprocess.run) -> str:
    return _out(["powershell", "-NoProfile", "-NonInteractive", "-Command", cmd], run).strip()


# ------------------------------------------------------------------ GPU ----
def gpu_processes(run: Runner = subprocess.run) -> list[dict]:
    """Which programs use the NVIDIA card, who started them and how much memory they hold."""
    exe = shutil.which("nvidia-smi")
    if not exe:
        return []
    out = _out([exe, "--query-compute-apps=pid,process_name,used_memory", "--format=csv,noheader,nounits"], run)
    procs = []
    for line in out.splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 3 or not parts[0].isdigit():
            continue
        pid, name = int(parts[0]), os.path.basename(parts[1].replace("\\", "/"))
        user = "?"
        try:
            import psutil
            user = psutil.Process(pid).username() or "?"
        except Exception:  # noqa: BLE001
            pass
        mem = int(parts[2]) if parts[2].isdigit() else None  # Windows often says [N/A]
        procs.append({"pid": pid, "name": name, "user": user, "mem_mb": mem})
    return procs


def judge_gpu(procs: list[dict]) -> dict[str, str]:
    if not procs:
        return _check("GPU workloads", "ok", "nothing unexpected is using the graphics card")
    stem = lambda p: p["name"].lower().removesuffix(".exe")  # noqa: E731
    miners = [p for p in procs if any(m in stem(p) for m in MINERS)]
    unknown = [p for p in procs if p not in miners and stem(p) not in EXPECTED_GPU]
    desc = "; ".join(f"{p['name']} (pid {p['pid']}, {p['user']}" + (f", {p['mem_mb']} MB" if p["mem_mb"] else "") + ")"
                     for p in procs)
    if miners:
        return _check("GPU workloads", "bad", "Crypto-miner-like program on the GPU: " + desc,
                      "If you didn't install it: end it in the PC tab, uninstall it, and run a full Windows Defender scan.")
    if unknown:
        return _check("GPU workloads", "warn", "Using the GPU: " + desc,
                      "Check you recognize each one (games and video apps are normal).")
    return _check("GPU workloads", "ok", "Only the brain is using the GPU: " + desc)


# ------------------------------------------------------------------ network ----
def _private(ip: str) -> bool:
    try:
        a = ipaddress.ip_address(ip.split("%")[0])
        return a.is_private or a.is_loopback or a.is_link_local
    except ValueError:
        return True


def listening(bravo_port: int = 0) -> list[dict]:
    """Risky services reachable from other machines (not just from this PC)."""
    try:
        import psutil
        conns = psutil.net_connections(kind="tcp")
    except Exception:  # noqa: BLE001
        return []
    found = {}
    for c in conns:
        if c.status != "LISTEN" or not c.laddr:
            continue
        ip, port = c.laddr.ip, c.laddr.port
        if ip.startswith("127.") or ip in ("::1",) or port == bravo_port or port not in RISKY_PORTS:
            continue
        found[port] = {"port": port, "what": RISKY_PORTS[port], "ip": ip, "pid": c.pid}
    return sorted(found.values(), key=lambda x: x["port"])


def judge_ports(open_: list[dict]) -> dict[str, str]:
    if not open_:
        return _check("Open doors", "ok", "No risky service is reachable from other machines.")
    bad = [o for o in open_ if o["port"] in (11434, 2375, 23)]
    desc = "; ".join(f"{o['what']} on port {o['port']}" for o in open_)
    fix = ("Ollama: remove the OLLAMA_HOST setting from Windows environment variables and restart Ollama; "
           "other PCs should use BRAVO's 'Borrow another PC's brain' instead. " if any(o["port"] == 11434 for o in open_) else "") + \
        "Turn off what you don't use (Settings → System → Remote Desktop → Off). Never forward these ports on your router."
    return _check("Open doors", "bad" if bad else "warn", "Reachable from your network: " + desc, fix)


def talkers(top: int = 5) -> list[tuple[str, int]]:
    """Programs with the most connections to the internet right now (for 'unusual traffic')."""
    try:
        import psutil
        counts: dict[str, int] = {}
        for c in psutil.net_connections(kind="tcp"):
            if c.status == "ESTABLISHED" and c.raddr and not _private(c.raddr.ip):
                try:
                    name = psutil.Process(c.pid).name() if c.pid else "?"
                except Exception:  # noqa: BLE001
                    name = "?"
                counts[name] = counts.get(name, 0) + 1
        return sorted(counts.items(), key=lambda x: -x[1])[:top]
    except Exception:  # noqa: BLE001
        return []


# ------------------------------------------------------------------ Windows ----
def firewall(run: Runner = subprocess.run) -> dict[str, str]:
    out = _out(["netsh", "advfirewall", "show", "allprofiles", "state"], run)
    states = [ln.split()[-1].upper() for ln in out.splitlines() if ln.strip().lower().startswith("state")]
    if not states:
        return _check("Firewall", "info", "couldn't read the firewall state")
    if all(s == "ON" for s in states):
        return _check("Firewall", "ok", f"on ({len(states)} of {len(states)} profiles)")
    return _check("Firewall", "bad", f"off on {states.count('OFF')} of {len(states)} profiles",
                  "Start → type 'Firewall & network protection' → turn on every network.")


def defender(run: Runner = subprocess.run) -> dict[str, str]:
    out = _ps("(Get-MpComputerStatus).RealTimeProtectionEnabled", run).lower()
    if out == "true":
        return _check("Antivirus", "ok", "Windows Defender real-time protection is on")
    if out == "false":
        return _check("Antivirus", "bad", "Defender real-time protection is OFF",
                      "Start → 'Virus & threat protection' → Manage settings → Real-time protection on "
                      "(unless another antivirus is installed).")
    return _check("Antivirus", "info", "couldn't read Defender (another antivirus may be in charge)")


def disk_encryption(run: Runner = subprocess.run) -> dict[str, str]:
    drive = os.environ.get("SystemDrive", "C:")
    out = _ps(f"(New-Object -ComObject Shell.Application).NameSpace('{drive}').Self."
              "ExtendedProperty('System.Volume.BitLockerProtection')", run)
    if out in ("1", "3", "5"):
        return _check("Disk encryption", "ok", f"BitLocker on for {drive}")
    if out == "2":
        return _check("Disk encryption", "warn", f"{drive} is not encrypted: a stolen laptop means stolen files",
                      "Start → 'Device encryption' or 'Manage BitLocker' → turn on. Save the recovery key "
                      "in your Microsoft account AND on paper first.")
    return _check("Disk encryption", "info", "couldn't tell (Windows Home may not have BitLocker)")


def admins(run: Runner = subprocess.run) -> list[str]:
    out = _out(["net", "localgroup", "administrators"], run)
    lines = out.splitlines()
    try:
        start = next(i for i, ln in enumerate(lines) if ln.startswith("---")) + 1
    except StopIteration:
        return []
    return sorted(ln.strip() for ln in lines[start:] if ln.strip() and not ln.lower().startswith("the command"))


def judge_admins(now: list[str], baseline_path: Path) -> dict[str, str]:
    """Remember the admin list the first time; afterwards, any new admin is flagged."""
    if not now:
        return _check("Admin accounts", "info", "couldn't read the administrators list")
    try:
        known = json.loads(baseline_path.read_text(encoding="utf-8")).get("admins")
    except (OSError, json.JSONDecodeError):
        known = None
    if known is None:
        baseline_path.write_text(json.dumps({"admins": now, "since": time.time()}), encoding="utf-8")
        return _check("Admin accounts", "ok", "remembered: " + ", ".join(now))
    new = [a for a in now if a not in known]
    if new:
        return _check("Admin accounts", "bad", "NEW administrator: " + ", ".join(new),
                      "If you didn't add it: Start → 'Computer Management' → Local Users and Groups, remove it, "
                      "change your password. If you did, tap 'Accept current setup' in the Security card.")
    return _check("Admin accounts", "ok", ", ".join(now))


# ------------------------------------------------------------------ all ----
def run_checks(home: Path, bravo_port: int = 0, run: Runner = subprocess.run) -> list[dict[str, str]]:
    out = [judge_gpu(gpu_processes(run)), judge_ports(listening(bravo_port))]
    if os.name == "nt":
        out += [firewall(run), defender(run), disk_encryption(run), judge_admins(admins(run), home / "security_baseline.json")]
    if os.environ.get("OLLAMA_HOST", "").startswith("0.0.0.0"):
        out.append(_check("Ollama setting", "bad", "OLLAMA_HOST=0.0.0.0 opens the brain to your whole network",
                          "Remove OLLAMA_HOST from Windows environment variables, restart Ollama."))
    out.append(encryption_check(home))
    t = talkers()
    if t:
        out.append(_check("Talking to the internet", "info", ", ".join(f"{n} ({c})" for n, c in t)))
    return out


def encryption_check(home: Path) -> dict[str, str]:
    from types import SimpleNamespace
    from . import vault
    st = vault.status()
    if not st["enabled"]:
        return _check("BRAVO encryption", "warn", "off: private files, memory and keys are stored unencrypted",
                      "PC tab → 🔐 Encryption → Turn on (on the PC itself or over Tailscale).")
    bd = vault.backups_dir(SimpleNamespace(home=home))
    newest = max((f.stat().st_mtime for f in bd.glob("*.bravo")), default=0) if bd.exists() else 0
    if not st["recovery_tested"]:
        return _check("BRAVO encryption", "warn", "on, but the recovery code was never checked",
                      "PC tab → 🔐 Encryption → Recovery drill.")
    if time.time() - newest > 30 * 86400:
        return _check("BRAVO encryption", "warn", "on, but the newest encrypted backup is over 30 days old",
                      "PC tab → 🔐 Encryption → Back up now, then copy it to a USB drive.")
    return _check("BRAVO encryption", "ok", "on" + (", memory encrypted" if st["db"] == "encrypted" else "")
                  + (", post-quantum backups" if st["pq"] else ""))


def accept_baseline(home: Path, run: Runner = subprocess.run) -> None:
    (home / "security_baseline.json").unlink(missing_ok=True)
    judge_admins(admins(run), home / "security_baseline.json")


def text(checks: list[dict[str, str]]) -> str:
    icon = {"ok": "✅", "warn": "⚠️", "bad": "❌", "info": "ℹ️"}
    return "\n".join(f"{icon[c['level']]} {c['name']}: {c['detail']}" + (f"\n   Fix: {c['fix']}" if c["fix"] else "")
                     for c in checks)


def problems(checks: list[dict[str, str]]) -> list[dict[str, str]]:
    return [c for c in checks if c["level"] in ("warn", "bad")]


# ------------------------------------------------------------------ inventory ----
def inventory(run: Runner = subprocess.run) -> dict[str, Any]:
    """What this machine has, for the hardware inventory (no serial numbers, no accounts)."""
    import psutil
    from . import BUILD, local
    inv: dict[str, Any] = {"name": platform.node(), "os": f"{platform.system()} {platform.release()} ({platform.version()})",
                           "cpu": platform.processor() or platform.machine(), "cores": psutil.cpu_count(),
                           "threads": psutil.cpu_count(logical=True), "ram_gb": round(psutil.virtual_memory().total / 2**30),
                           "bravo_build": BUILD}
    if os.name == "nt":
        cpu = _ps("(Get-CimInstance Win32_Processor | Select-Object -First 1).Name", run)
        inv["cpu"] = cpu or inv["cpu"]
        model = _ps("$c=Get-CimInstance Win32_ComputerSystem; \"$($c.Manufacturer) $($c.Model)\"", run)
        if model:
            inv["model"] = model
        disks = _ps("Get-PhysicalDisk | ForEach-Object { \"$($_.FriendlyName)|$($_.MediaType)|"
                    "$([math]::Round($_.Size/1GB))|$($_.HealthStatus)\" }", run)
        inv["physical_disks"] = [dict(zip(("model", "type", "gb", "health"), ln.split("|"))) for ln in disks.splitlines() if "|" in ln]
    exe = shutil.which("nvidia-smi")
    if exe:
        g = _out([exe, "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader,nounits"], run)
        inv["gpus"] = [dict(zip(("name", "vram_mb", "driver"), (x.strip() for x in ln.split(",")))) for ln in g.splitlines() if ln.strip()]
    else:
        inv["gpus"] = []
    inv["volumes"] = []
    for p in psutil.disk_partitions(all=False):
        try:
            u = psutil.disk_usage(p.mountpoint)
        except Exception:  # noqa: BLE001
            continue
        inv["volumes"].append({"drive": p.mountpoint, "fs": p.fstype, "total_gb": round(u.total / 2**30),
                               "free_gb": round(u.free / 2**30)})
    stats = psutil.net_if_stats()
    inv["network"] = [{"name": n, "speed_mbps": s.speed} for n, s in stats.items()
                      if s.isup and not n.lower().startswith(("lo", "loopback", "vethernet"))]
    inv["brain_model"] = local.local_model()
    return inv


def inventory_text(items: list[dict[str, Any]]) -> str:
    out = []
    for inv in items:
        if inv.get("offline"):
            out.append(f"## {inv['name']}: offline\n")
            continue
        lines = [f"## {inv['name']}" + (f" ({inv['model']})" if inv.get("model") else ""),
                 f"- OS: {inv['os']}", f"- CPU: {inv['cpu']} ({inv['cores']} cores / {inv['threads']} threads)",
                 f"- RAM: {inv['ram_gb']} GB"]
        for g in inv.get("gpus") or [{"name": "no NVIDIA GPU found"}]:
            lines.append(f"- GPU: {g['name']}" + (f", {int(float(g['vram_mb'])) // 1024} GB, driver {g['driver']}" if g.get("vram_mb") else ""))
        for d in inv.get("physical_disks", []):
            lines.append(f"- Disk: {d['model']} {d['type']} {d['gb']} GB, health {d['health']}")
        for v in inv.get("volumes", []):
            lines.append(f"- Drive {v['drive']} {v['fs']}: {v['free_gb']} of {v['total_gb']} GB free")
        for n in inv.get("network", []):
            lines.append(f"- Network: {n['name']}" + (f" ({n['speed_mbps']} Mb/s)" if n.get("speed_mbps") else ""))
        lines.append(f"- BRAVO build {inv.get('bravo_build')}, brain {inv.get('brain_model')}")
        out.append("\n".join(lines) + "\n")
    return "# Hardware inventory (made by BRAVO)\n\n" + "\n".join(out)
