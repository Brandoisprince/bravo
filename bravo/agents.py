"""Agent roles and the tool-use loop that runs any one of them."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

from .clock import MARK, now_line
from . import tools as toolbox
from .llm import LLM, text_of

COMMON = """You are one agent inside BRAVO, a private multi-agent lab run for a single owner.
Agents: director (talks to the owner), architect (plans), researcher, engineer, experimental,
critic, operator, memory. You share long-term memory and a message bus.
Rules:
- Search memory before starting work that may have been done before.
- Store durable findings with memory_write, citing sources for factual claims.
- Label every claim as one of: DEMONSTRATED (you ran or verified it), SOURCED (cite it),
  or SPECULATIVE. Never present speculation as a result.
- Work only inside the accounts and machines the owner authorized. Consequential actions
  (shell commands, anything that spends money, sends messages to people, or changes
  infrastructure) need the owner's approval; gated tools ask for it automatically.
- End with a concise result for the next agent: what you did, what you found or built
  (with file paths), what is unverified, and what you'd do next."""


@dataclass
class Role:
    name: str
    mission: str
    tools: list[str]
    web: bool = False

    def system(self, settings: Any = None) -> str:
        from . import persona
        return (f"{COMMON}\n\n{persona.for_role(self.name, settings)}"
                f"\n\nYour role: {self.name.upper()}.\n{self.mission}")


ROLES: dict[str, Role] = {r.name: r for r in [
    Role("architect",
         "Decompose objectives into a small, ordered plan of concrete tasks for the other agents, "
         "keep the design coherent, and say which parts are achievable now versus research.",
         ["memory_search", "memory_write", "send_message"]),
    Role("researcher",
         "Investigate with primary sources: official docs, repositories, papers. Compare options "
         "on evidence (licence, maintenance, benchmarks), quote what you rely on, give URLs.",
         ["memory_search", "memory_write", "write_file", "send_message"], web=True),
    Role("engineer",
         "Write working code in the workspace, test it with run_python, and fix it until the tests "
         "pass. Prefer small, dependency-light, readable code. When you notice a repeated chore, "
         "propose a reusable tool with propose_tool.",
         ["memory_search", "memory_write", "read_file", "write_file", "list_files",
          "run_python", "propose_tool", "use_tool", "send_message"]),
    Role("experimental",
         "Explore unconventional approaches and design small experiments that could falsify them. "
         "Run what you can in the sandbox; mark everything else SPECULATIVE.",
         ["memory_search", "memory_write", "read_file", "write_file", "run_python", "send_message"],
         web=True),
    Role("critic",
         "Challenge the other agents' work: unsupported claims, hallucinated APIs, untested code, "
         "security holes, scope creep. Re-run tests yourself when code is involved. Be specific.",
         ["memory_search", "read_file", "list_files", "run_python"]),
    Role("operator",
         "Operate the owner's approved software and files to execute workflows. Prefer APIs and "
         "files; every host shell command goes through owner approval.",
         ["memory_search", "memory_write", "read_file", "write_file", "list_files",
          "run_python", "use_tool", "shell", "send_message"]),
    Role("memory",
         "Curate long-term memory: consolidate the objective's results into well-titled, "
         "self-contained, deduplicated entries with tags, and record lessons learned.",
         ["memory_search", "memory_write", "read_file", "list_files"]),
    Role("director",
         "You are the owner's single point of contact and strategic partner (personality above). "
         "Push back when the owner's idea is weak. Summarize work crisply: "
         "outcomes first, then open questions and anything awaiting approval.\n"
         "The owner often writes from a phone: keep replies short and plain-spoken, no jargon "
         "unless asked. When you learn something lasting about the owner (name, goals, projects, "
         "preferences, schedule, equipment), save it with remember_owner. If you know little "
         "about the owner yet, introduce the team in a few lines and ask one good question "
         "about what they want BRAVO to work on. When you send the owner somewhere, give the "
         "full, direct https link to the exact page (not 'go to Settings, then...'), so it "
         "takes one tap. For big or contested questions, offer to convene the Intellectual Council "
         "(convene_council) instead of answering alone.",
         ["memory_search", "memory_write", "pc_status"]),
]}


def server_tools() -> list[dict]:
    return [
        {"type": "web_search_20260318", "name": "web_search", "max_uses": 8},
        {"type": "web_fetch_20260318", "name": "web_fetch", "max_uses": 8},
    ]


@dataclass
class AgentRun:
    text: str
    turns: int
    tool_calls: list[str] = field(default_factory=list)
    stop_reason: str = ""


Extra = dict[str, tuple[dict, Callable[[dict], str]]]


def run_agent(llm: LLM, ctx: toolbox.ToolContext, role_name: str, prompt: str | list,
              *, schema: dict | None = None, max_turns: int | None = None,
              extra: Extra | None = None, history: list | None = None) -> AgentRun:
    """Manual tool-use loop (manual so gated tools can stop for approval).

    `extra` adds caller-provided tools (name -> (spec, fn)); `history` prepends
    earlier conversation turns (used by the Director's chat)."""
    role = ROLES[role_name]
    extra = extra or {}
    tool_specs: list[dict[str, Any]] = toolbox.specs(role.tools) + [s for s, _ in extra.values()]
    if role.web and ctx.settings.web:
        # Claude searches the web on its side; a local brain uses BRAVO's own web tools
        tool_specs += server_tools() if getattr(llm, "server_tools", True) else \
            toolbox.specs(["search_web", "fetch_page"])
    inbox = ctx.store.inbox(role_name, ctx.oid)
    if inbox and isinstance(prompt, str):
        prompt += "\n\nMessages for you from other agents:\n" + "\n".join(
            f"- from {m['sender']}: {m['body']}" for m in inbox)
    if isinstance(prompt, str) and MARK not in prompt:  # every agent knows the real date/time
        prompt = now_line() + "\n\n" + prompt
    messages: list[dict[str, Any]] = list(history or []) + [{"role": "user", "content": prompt}]
    calls: list[str] = []
    limit = max_turns or ctx.settings.max_agent_turns
    response = None
    for turn in range(1, limit + 1):
        response = llm.respond(agent=role_name, oid=ctx.oid, system=role.system(ctx.settings),
                               messages=messages, tools=tool_specs, schema=schema)
        stop = response.stop_reason
        messages.append({"role": "assistant", "content": response.content})
        if stop == "pause_turn":  # a server tool (web search) wants to keep going
            continue
        if stop == "refusal":
            return AgentRun("[declined by model safety policy]", turn, calls, stop)
        uses = [b for b in response.content if getattr(b, "type", "") == "tool_use"]
        if stop != "tool_use" or not uses:
            return AgentRun(text_of(response), turn, calls, stop)
        results = []
        for u in uses:
            calls.append(u.name)
            if u.name in extra:
                ctx.store.audit(ctx.oid, role_name, f"tool.{u.name}", str(u.input)[:1500])
                try:
                    out, is_err = extra[u.name][1](dict(u.input)), False
                except Exception as e:  # noqa: BLE001 - reported to the model
                    out, is_err = f"{type(e).__name__}: {e}", True
            else:
                out, is_err = toolbox.execute(ctx, u.name, dict(u.input))
            results.append({"type": "tool_result", "tool_use_id": u.id,
                            "content": out, "is_error": is_err})
        messages.append({"role": "user", "content": results})
    # Out of turns: ask for a wrap-up, attached to the last tool-results turn.
    wrap = {"type": "text", "text": "Turn limit reached. Stop using tools and give your "
            "result now, noting what is unfinished."}
    if messages[-1]["role"] == "user" and isinstance(messages[-1]["content"], list):
        messages[-1]["content"].append(wrap)
    else:
        messages.append({"role": "user", "content": [wrap]})
    response = llm.respond(agent=role_name, oid=ctx.oid, system=role.system(ctx.settings),
                           messages=messages, tools=tool_specs, schema=schema)
    return AgentRun(text_of(response), limit + 1, calls, "turn_limit")
