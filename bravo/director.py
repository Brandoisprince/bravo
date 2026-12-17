"""One conversational turn with the Director, shared by the terminal and web UIs."""
from __future__ import annotations

import time

from .agents import run_agent
from .briefing import briefing
from .orchestrator import Orchestrator
from .store import Store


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


def _history(store: Store) -> list[dict]:
    history: list[dict] = []
    for m in store.chat_history(20):
        if history and history[-1]["role"] == m["role"]:
            history[-1]["content"] += "\n\n" + m["content"]
        else:
            history.append({"role": m["role"], "content": m["content"]})
    if history and history[0]["role"] != "user":
        history = history[1:]
    if history and history[-1]["role"] == "user":
        history.append({"role": "assistant", "content": "(no reply recorded)"})
    return history


def director_turn(orch: Orchestrator, line: str) -> str:
    """Send one owner message to the Director; it may launch objectives. Raises on API errors."""
    store = orch.store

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
    run = run_agent(orch.llm, orch.ctx(None, "director"), "director", line, extra=extra,
                    history=_history(store), max_turns=6)
    reply = run.text or "(no reply)"
    store.chat_append("user", line)
    store.chat_append("assistant", reply)
    return reply
