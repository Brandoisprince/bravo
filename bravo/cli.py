"""Command line and conversational interface.

    bravo                      chat with the Director (default)
    bravo do "<objective>"     run an objective through the full agent pipeline
    bravo status | brief | approvals | approve N | deny N
    bravo memory "<query>"     search long-term memory
    bravo schedule NAME MINUTES "<objective>"   recurring objective
    bravo worker               run due schedules in a loop (background operation)
    bravo doctor               check credentials, sandbox and hardware
    bravo web                  phone screen: open the printed link on your phone
    bravo stop                 stop BRAVO when it runs in the background
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import sys
import time
from pathlib import Path

from . import sandbox
from .approvals import apply_decision, interactive_approver
from .director import director_turn, status_text
from .briefing import briefing
from .config import Settings
from .llm import LLM, AnthropicLLM, text_of  # noqa: F401
from .orchestrator import Orchestrator, queue_approver
from .store import Store


def build(settings: Settings | None = None, llm: LLM | None = None, interactive: bool = True):
    settings = settings or Settings.from_env()
    store = Store(settings.db_path)
    from .local import pick
    llm = llm or pick(settings, store)
    factory = interactive_approver if interactive else queue_approver
    return settings, store, Orchestrator(settings, store, llm, approver_factory=factory)


# ----------------------------------------------------------------- chat REPL --
HELP = """Talk normally to the Director. It can launch objectives for the agent team.
Commands: /do <objective>  /status  /brief  /approvals  /approve N  /deny N
          /memory <query>  /help  /quit"""


def chat(settings: Settings, store: Store, orch: Orchestrator, inp=input, out=print) -> None:
    out("BRAVO online. Director speaking. (/help for commands)\n")
    while True:
        try:
            line = inp("you › ").strip()
        except (EOFError, KeyboardInterrupt):
            out("\nBye.")
            return
        if not line:
            continue
        if line.startswith("/"):
            cmd, _, arg = line[1:].partition(" ")
            if cmd in ("quit", "exit", "q"):
                return
            elif cmd == "help":
                out(HELP)
            elif cmd == "status":
                out(status_text(store))
            elif cmd == "brief":
                out(briefing(store))
            elif cmd == "approvals":
                out(approvals_text(store))
            elif cmd in ("approve", "deny") and arg.strip().isdigit():
                out(apply_decision(settings, store, int(arg), cmd == "approve"))
            elif cmd == "memory":
                out(memory_text(store, arg))
            elif cmd == "do" and arg:
                out(orch.run(arg)["report"])
            else:
                out("Unknown command. /help")
            continue
        try:
            reply = director_turn(orch, line)
        except Exception as e:  # keep the REPL alive on API errors
            out(f"[error] {type(e).__name__}: {e}")
            continue
        out(f"\nbravo › {reply}\n")


def approvals_text(store: Store) -> str:
    rows = store.approvals()
    if not rows:
        return "No pending approvals."
    return "\n".join(f"#{a['id']} [{a['agent']}] {a['action']} — {a['reason'] or ''}\n    {a['payload'][:400]}"
                     for a in rows)


def memory_text(store: Store, q: str) -> str:
    hits = store.recall(q, limit=8)
    return "\n\n".join(f"#{h['id']} [{h['kind']}] {h['title']}\n{h['body'][:600]}" for h in hits) or "No matches."


def doctor(settings: Settings) -> int:
    ok = True
    from . import BUILD
    print(f"bravo       build {BUILD}")
    print(f"python      {platform.python_version()}  ({platform.system()} {platform.machine()})")
    print(f"cpu cores   {os.cpu_count()}")
    try:
        mem_gb = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1e9
        print(f"ram         {mem_gb:.1f} GB")
    except (ValueError, OSError, AttributeError):
        pass
    du = shutil.disk_usage(settings.home)
    print(f"disk free   {du.free / 1e9:.0f} GB at {settings.home}")
    gpu = shutil.which("nvidia-smi")
    print(f"gpu         {'nvidia-smi found' if gpu else 'none detected (fine for API-hosted models)'}")
    print(f"ollama      {'found' if shutil.which('ollama') else 'not installed (local models: roadmap phase 2)'}")
    mode = sandbox.resolve_mode(settings.sandbox, settings.sandbox_image)
    print(f"sandbox     {mode}" + ("" if mode == "docker" else
                                   "  ⚠ weaker isolation; run `make up` with Docker running for containers"))
    has_key = bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"))
    print(f"credentials {'ANTHROPIC_API_KEY set' if has_key else 'no key in env (an `ant auth login` profile also works)'}")
    print(f"model       {settings.model} · effort {settings.effort} · "
          f"budget ${settings.max_usd_per_objective:.2f}/objective")
    try:
        import anthropic
        anthropic.Anthropic().models.retrieve(settings.model)
        print("api         reachable ✓")
    except Exception as e:  # noqa: BLE001
        ok = False
        print(f"api         ✗ {type(e).__name__}: {str(e)[:200]}")
    return 0 if ok else 1


def update_now(settings, check=None, download=None, launch=None, stop=None) -> int:
    """Check the GitHub feed; if newer, verify, hand over to the installer (it restarts BRAVO).

    This runs standalone, independent of the running BRAVO, so it's the escape hatch when a stuck
    BRAVO won't update itself: it stops the stuck one first (freeing file locks) then installs.
    """
    from . import BUILD, updater
    check, download = check or updater.check, download or updater.download
    launch = launch or updater.launch_installer
    if stop is None:
        from .web import stop_web
        stop = lambda: stop_web(settings)  # noqa: E731
    try:
        info = check()
    except Exception as e:  # noqa: BLE001
        print(f"Couldn't reach the update server: {e}\nCheck the internet and try again."); return 1
    if not info:
        print(f"You're up to date: build {BUILD}."); return 0
    print(f"Build {info['build']} is out (you have {BUILD}). Downloading…")
    path = download(info, settings)
    try:  # stop any stuck BRAVO so it can't lock files during the install
        print(stop())
        time.sleep(1.5)
    except Exception:  # noqa: BLE001
        pass
    launch(path, settings)
    print(f"Verified and installing in the background. BRAVO restarts by itself in a minute or two.\n"
          f"Progress log: {settings.home / 'update.log'}")
    return 0


def _restore(settings: Settings, file: str) -> int:
    """Recovery on a new (or repaired) PC: the backup file + the recovery code written on paper."""
    import getpass
    from . import vault
    code = getpass.getpass("Recovery code (letters and numbers, dashes optional; it won't show): ")
    try:
        info = vault.verify_backup(Path(file), code)
        print(f"✓ Code and backup check out: {info['files']} files"
              + (", post-quantum protected." if info["pq"] else "."))
        if input("Restore now? Your current data folder is moved aside, not deleted. [y/N] ").strip().lower() != "y":
            return 1
        print(vault.restore(Path(file), code, settings))
        return 0
    except vault.VaultError as e:
        print(f"✗ {e}")
        return 1


def _marathon(settings: Settings, a: argparse.Namespace) -> int:
    """Ask the BRAVO running on this PC to start (or stop) a marathon."""
    import urllib.request
    from .web import get_token
    body = json.dumps({"stop": True} if a.stop else {"hours": a.hours}).encode()
    req = urllib.request.Request(f"http://127.0.0.1:{a.port}/api/marathon", data=body,
                                 headers={"X-Bravo-Key": get_token(settings), "Content-Type": "application/json"})
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(req, timeout=10) as r:
            print(json.loads(r.read())["message"])
        return 0
    except Exception as e:  # noqa: BLE001
        print(f"BRAVO isn't running on this PC ({type(e).__name__}). Start it with the BRAVO icon first.")
        return 1


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="bravo", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    from . import BUILD, __version__
    p.add_argument("--version", action="version", version=f"BRAVO build {BUILD} (v{__version__})")
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("version")
    sub.add_parser("chat")
    d = sub.add_parser("do"); d.add_argument("objective", nargs="+")
    d.add_argument("--background", action="store_true", help="queue approvals instead of asking")
    sub.add_parser("status")
    b = sub.add_parser("brief"); b.add_argument("--hours", type=float, default=24)
    sub.add_parser("approvals")
    for name in ("approve", "deny"):
        x = sub.add_parser(name); x.add_argument("id", type=int)
    m = sub.add_parser("memory"); m.add_argument("query", nargs="+")
    s = sub.add_parser("schedule"); s.add_argument("name", nargs="?"); s.add_argument("minutes", type=int, nargs="?")
    s.add_argument("objective", nargs="*")
    w = sub.add_parser("worker"); w.add_argument("--once", action="store_true")
    w.add_argument("--interval", type=int, default=60)
    sub.add_parser("doctor")
    wb = sub.add_parser("web", help="phone screen: serve the BRAVO web app")
    wb.add_argument("--local", action="store_true", help="only this computer, not the home network")
    wb.add_argument("--port", type=int, default=8765)
    wb.add_argument("--no-browser", action="store_true", help="don't open the QR page on this computer")
    wb.add_argument("--wait", action="store_true", help="restarting: wait for the old BRAVO to let go of the port")
    sub.add_parser("report").add_argument("id", type=int)
    sub.add_parser("stop", help="stop a BRAVO that runs in the background")
    sub.add_parser("update", help="install the newest BRAVO build from GitHub now")
    sub.add_parser("diagnostics", help="status report to paste to Claude (secrets hidden)")
    mr = sub.add_parser("marathon", help="let BRAVO work on its own for N hours (free brain only)")
    mr.add_argument("--hours", type=float, default=6)
    mr.add_argument("--stop", action="store_true")
    mr.add_argument("--port", type=int, default=8765)
    rs = sub.add_parser("restore", help="disaster recovery: restore an encrypted backup with your recovery code")
    rs.add_argument("file")
    a = p.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):  # never crash on a console that can't show ⚠ or ›
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")

    settings = Settings.from_env()
    if a.cmd == "restore":
        return _restore(settings, a.file)
    try:  # open the keyring with this PC's protection; finishes any pending database encryption
        from . import vault
        vault.unlock(settings)
    except Exception as e:  # noqa: BLE001
        msg = (f"BRAVO's encryption keys couldn't be opened ({type(e).__name__}: {e}).\n"
               "If this is a new PC or a new Windows account: open a command window in the BRAVO folder and run\n"
               "  .venv\\Scripts\\bravo restore <backup file>\nwith your recovery code. Your data was not changed.\n")
        print("⚠ " + msg)
        try:  # BRAVO usually runs without a window: leave the reason where the owner can find it
            (settings.home / "VAULT-PROBLEM.txt").write_text(msg, encoding="utf-8")
        except OSError:
            pass
        return 2
    store = Store(settings.db_path)
    cmd = a.cmd or "chat"
    if cmd == "version":
        print(f"BRAVO build {BUILD} (v{__version__})"); return 0
    if cmd == "status":
        print(status_text(store)); return 0
    if cmd == "brief":
        print(briefing(store, a.hours)); return 0
    if cmd == "approvals":
        print(approvals_text(store)); return 0
    if cmd in ("approve", "deny"):
        print(apply_decision(settings, store, a.id, cmd == "approve")); return 0
    if cmd == "memory":
        print(memory_text(store, " ".join(a.query))); return 0
    if cmd == "report":
        o = store.objective(a.id)
        print(o["result"] if o and o["result"] else "No report."); return 0
    if cmd == "schedule":
        if a.name and a.minutes and a.objective:
            store.add_schedule(a.name, " ".join(a.objective), a.minutes)
        print(json.dumps(store.schedules(), indent=2, default=str)); return 0
    if cmd == "doctor":
        return doctor(settings)
    if cmd == "diagnostics":
        from .diagnostics import report
        print(report(settings, store)); return 0
    if cmd == "update":
        return update_now(settings)
    if cmd == "stop":
        from .web import stop_web
        print(stop_web(settings)); return 0
    if cmd == "marathon":
        return _marathon(settings, a)
    if cmd == "web":
        from .web import run_web
        run_web(settings, local=a.local, port=a.port, open_browser=not a.no_browser, wait=a.wait)
        return 0

    interactive = cmd == "chat" or (cmd == "do" and not a.background)
    settings, store, orch = build(settings, interactive=interactive and sys.stdin.isatty())
    if cmd == "do":
        res = orch.run(" ".join(a.objective))
        print("\n" + res["report"]); return 0
    if cmd == "worker":
        print("worker: running due schedules (approvals are queued; see `bravo brief`)")
        while True:
            orch.run_due()
            if a.once:
                return 0
            time.sleep(a.interval)
    chat(settings, store, orch)
    return 0


if __name__ == "__main__":
    sys.exit(main())
