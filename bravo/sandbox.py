"""Execution of agent-written code.

`docker` mode: a throwaway container with no network, read-only root, an
unprivileged user and memory/CPU/pid caps; only the objective's workspace is
mounted. `subprocess` mode is the fallback when Docker is unavailable: it caps
time and memory but runs as the current user and can reach the network, so
treat it as a development convenience, not isolation.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path

from .config import NO_WINDOW

MAX_OUTPUT = 12_000


@dataclass
class RunResult:
    exit_code: int
    stdout: str
    stderr: str
    mode: str
    timed_out: bool = False

    def render(self) -> str:
        parts = [f"[mode={self.mode} exit={self.exit_code}{' TIMEOUT' if self.timed_out else ''}]"]
        if self.stdout:
            parts.append("stdout:\n" + self.stdout[-MAX_OUTPUT:])
        if self.stderr:
            parts.append("stderr:\n" + self.stderr[-MAX_OUTPUT:])
        return "\n".join(parts)


def docker_available(image: str) -> bool:
    if not shutil.which("docker"):
        return False
    try:
        r = subprocess.run(["docker", "image", "inspect", image],
                           capture_output=True, timeout=10, **NO_WINDOW)
        return r.returncode == 0
    except (subprocess.SubprocessError, OSError):
        return False


def resolve_mode(requested: str, image: str) -> str:
    if requested == "auto":
        return "docker" if docker_available(image) else "subprocess"
    return requested


def run_python(code: str, workdir: Path, *, mode: str, image: str,
               timeout: int = 60) -> RunResult:
    workdir.mkdir(parents=True, exist_ok=True)
    script = workdir / f".run_{uuid.uuid4().hex[:8]}.py"
    script.write_text(code, encoding="utf-8")
    try:
        if mode == "docker":
            cmd = [
                "docker", "run", "--rm", "--network", "none", "--read-only",
                "--tmpfs", "/tmp:size=64m", "--memory", "512m", "--cpus", "1",
                "--pids-limit", "128", "--security-opt", "no-new-privileges",
                "-v", f"{workdir.resolve()}:/work", "-w", "/work", image,
                "python", script.name,
            ]
            env = None
        else:
            cmd = [sys.executable, "-E", "-s", script.name]  # keeps workspace importable
            env = {"PATH": os.environ.get("PATH", ""), "HOME": str(workdir), "PYTHONHASHSEED": "0",
                   "PYTHONUTF8": "1",
                   # Windows needs these for Python to start at all
                   **{k: os.environ[k] for k in ("SYSTEMROOT", "TEMP", "TMP", "USERPROFILE") if k in os.environ}}
        try:
            p = subprocess.run(cmd, cwd=workdir, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=timeout, env=env,
                               preexec_fn=_limits if mode == "subprocess" and os.name == "posix" else None,
                               **NO_WINDOW)
            return RunResult(p.returncode, p.stdout, p.stderr, mode)
        except subprocess.TimeoutExpired as e:
            return RunResult(-1, _s(e.stdout), _s(e.stderr), mode, timed_out=True)
    finally:
        script.unlink(missing_ok=True)


def _s(b: bytes | str | None) -> str:
    if b is None:
        return ""
    return b.decode(errors="replace") if isinstance(b, bytes) else b


def _limits() -> None:  # runs in the child before exec
    import resource
    resource.setrlimit(resource.RLIMIT_AS, (1024 * 1024 * 1024,) * 2)
    resource.setrlimit(resource.RLIMIT_NPROC, (256, 256))
    resource.setrlimit(resource.RLIMIT_FSIZE, (100 * 1024 * 1024,) * 2)
