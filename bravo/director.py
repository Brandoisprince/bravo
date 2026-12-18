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


def owner_profile(store: Store) -> list[str]:
    rows = store._all("SELECT body FROM memory WHERE kind='owner' ORDER BY id DESC LIMIT 40")
    return [r["body"] for r in reversed(rows)]


def _security_text(orch: Orchestrator) -> str:
    from . import security
    return security.text(security.run_checks(orch.settings.home))


def now_line(now: float | None = None) -> str:
    """The real date and time (this PC's clock) — the model can't know it on its own."""
    from .morning import spoken_date
    lt = time.localtime(now if now is not None else time.time())
    hour = lt.tm_hour % 12 or 12
    return (f"Right now it is {spoken_date(lt)}, {lt.tm_year}, {hour}:{lt.tm_min:02d} "
            f"{'AM' if lt.tm_hour < 12 else 'PM'} (the owner's local time). Use this for any date, "
            "deadline or 'today/tomorrow' — never guess the date.")


def director_turn(orch: Orchestrator, line: str) -> str:
    """Send one owner message to the Director; it may launch objectives. Raises on API errors."""
    store = orch.store

    def remember_owner(a: dict) -> str:
        fact = " ".join(str(a["fact"]).split())[:500]
        cat = str(a.get("category") or "fact")
        if cat == "temporary":  # memory policy: short-lived, auto-deleted after 14 days
            mid = store.remember("temporary", fact[:80], fact, "owner,temporary", source="director")
            return f"Noted for now (#{mid}); it fades in 14 days."
        mid = store.remember("owner", fact[:80], f"[{cat}] {fact}", f"owner,profile,{cat}", source="director")
        return f"Saved to the owner profile as {cat} (#{mid})."

    def convene_council(a: dict) -> str:
        from .council import convene
        return convene(orch.llm, store, str(a["question"]), orch.log)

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
        "remember_owner": ({
            "name": "remember_owner",
            "description": "Save one lasting fact about the owner (who they are, goals, projects, "
                           "preferences, equipment, schedule) to their permanent profile. One short "
                           "sentence per call. Don't save secrets like passwords or keys.",
            "input_schema": {"type": "object", "properties": {
                "fact": {"type": "string"},
                "category": {"type": "string", "enum": ["preference", "ambition", "project",
                                                         "fact", "temporary"],
                             "description": "temporary = only matters for a few days"}},
                "required": ["fact"], "additionalProperties": False},
        }, remember_owner),
        "convene_council": ({
            "name": "convene_council",
            "description": "Convene the Intellectual Council (Founder, Technologist, Economist, "
                           "Historian, Philosopher, Futurist, Skeptic) to debate a big question and "
                           "return their debate plus a synthesis. Slow: use for important questions.",
            "input_schema": {"type": "object", "properties": {"question": {"type": "string"}},
                             "required": ["question"], "additionalProperties": False},
        }, convene_council),
        "system_status": ({
            "name": "system_status",
            "description": "Recent objectives, pending approvals, memory size, spend, and the "
                           "last 24h briefing.",
            "input_schema": {"type": "object", "properties": {}, "additionalProperties": False},
        }, lambda _a: status_text(store) + "\n\n" + briefing(store)),
        "security_check": ({
            "name": "security_check",
            "description": "Read-only security check of this PC: what uses the GPU and who started it, "
                           "risky open network ports, firewall, antivirus, disk encryption, new admin "
                           "accounts. Use when the owner asks if the PC/GPU/network is safe. Changes nothing.",
            "input_schema": {"type": "object", "properties": {}, "additionalProperties": False},
        }, lambda _a: _security_text(orch)),
    }
    profile = owner_profile(store)
    prompt = (("What you already know about the owner:\n" + "\n".join(f"- {f}" for f in profile)
               if profile else "You don't know anything about the owner yet.")
              + "\n\n" + now_line()
              + f"\n\nOwner's message:\n{line}")
    run = run_agent(orch.llm, orch.ctx(None, "director"), "director", prompt, extra=extra,
                    history=_history(store), max_turns=6)
    reply = run.text or "(no reply)"
    store.chat_append("user", line)
    store.chat_append("assistant", reply)
    return reply
