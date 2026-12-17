"""Command line and conversational interface.

    bravo                      chat with the Director (default)
    bravo do "<objective>"     run an objective through the full agent pipeline
    bravo status | brief | approvals | approve N | deny N
    bravo memory "<query>"     search long-term memory
    bravo schedule NAME MINUTES "<objective>"   recurring objective
    bravo worker               run due schedules in a loop (background operation)
    bravo doctor               check credentials, sandbox and hardware
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import sys
import time

from . import sandbox
from .agents import run_agent
from .approvals import apply_decision, interactive_approver
from .briefing import briefing
from .config import Settings
from .llm import LLM, AnthropicLLM, text_of  # noqa: F401
from .orchestrator import Orchestrator, queue_approver
from .store import Store


def build(settings: Settings | None = None, llm: LLM | None = None, interactive: bool = True):
    settings = settings or Settings.from_env()
    store = Store(settings.db_path)
    llm = llm or AnthropicLLM(settings, store)
    factory = interactive_approver if interactive else queue_approver
    return settings, store, Orchestrator(settings, store, llm, approver_factory=factory)


def status_text(store: Store) -> str:
    lines = ["Recent objectives:"]
    for o in store.objectives(8):
        lines.append(f"  #{o['id']} [{o['status']}] {o['text'][:90]}  ${o['cost_usd']:.2f}")
    if len(lines) == 1:
        lines.append("  (none yet)")
    pend = store.approvals()
    lines.append(f"Pending approvals: {len(pend)}" + ("  -> bravo approvals" if pend else ""))
    lines.append(f"Memory entries: {store.memory_count()} · spend last 24h: "
                 f"${store.spend(since=time.time() - 86400):.2f}")
    return "\n".join(lines)


# ----------------------------------------------------------------- chat REPL --
HELP = """Talk normally to the Director. It can launch objectives for the agent team.
Commands: /do <objective>  /status  /brief  /approvals  /approve N  /deny N
          /memory <query>  /help  /quit"""


def chat(settings: Settings, store: Store, orch: Orchestrator, inp=input, out=print) -> None:
    out("BRAVO online. Director speaking. (/help for commands)\n")
    ctx = orch.ctx(None, "director")

    def start_objective(a: dict) -> str:
        res = orch.run(a["objective"])
        return f"Objective #{res['id']} finished. Report at {res['path']}:\n\n{res['report'][:20000]}"

    extra = {
        "start_objective": ({
            "name": "start_objective",
            "description": "Hand a substantial objective to the agent team (architect plans; "
                           "researcher/engineer/etc. execute; critic reviews). Blocks until the "
                           "report is ready. Use for real work, not for chit-chat.",
            "input_schema": {"type": "object", "properties": {"objective": {"type": "string"}},
                             "required": ["objective"], "additionalProperties": False},
        }, start_objective),
        "system_status": ({
            "name": "system_status",
            "description": "Recent objectives, pending approvals, memory size, spend, and the "
                           "last 24h briefing.",
            "input_schema": {"type": "object", "properties": {}, "additionalProperties": False},
        }, lambda _a: status_text(store) + "\n\n" + briefing(store)),
    }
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
        history = []
        for m in store.chat_history(20):
            if history and history[-1]["role"] == m["role"]:
                history[-1]["content"] += "\n\n" + m["content"]
            else:
                history.append({"role": m["role"], "content": m["content"]})
        if history and history[0]["role"] != "user":
            history = history[1:]
        if history and history[-1]["role"] == "user":
            history[-1]["content"] += "\n\n(no reply recorded)"
            history.append({"role": "assistant", "content": "(no reply recorded)"})
        try:
            run = run_agent(orch.llm, ctx, "director", line, extra=extra, history=history,
                            max_turns=6)
            reply = run.text or "(no reply)"
        except Exception as e:  # keep the REPL alive on API errors
            out(f"[error] {type(e).__name__}: {e}")
            continue
        store.chat_append("user", line)
        store.chat_append("assistant", reply)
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


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="bravo", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd")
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
    sub.add_parser("report").add_argument("id", type=int)
    a = p.parse_args(argv)

    settings = Settings.from_env()
    store = Store(settings.db_path)
    cmd = a.cmd or "chat"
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
