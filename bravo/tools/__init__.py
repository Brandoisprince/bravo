"""Tools the agents can call. Each tool declares a JSON schema, a handler, and
whether it is *gated*: gated tools never run without the owner's approval."""
from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Protocol

from .. import sandbox
from ..config import NO_WINDOW, ROLES, Settings
from ..store import Store


class Approver(Protocol):
    def __call__(self, agent: str, action: str, payload: dict, reason: str) -> bool | None:
        """True = approved now, False = denied, None = queued for later decision."""


@dataclass
class ToolContext:
    settings: Settings
    store: Store
    oid: int | None
    agent: str
    approver: Approver

    @property
    def workspace(self) -> Path:
        d = self.settings.workspace / (f"objective-{self.oid}" if self.oid else "scratch")
        d.mkdir(parents=True, exist_ok=True)
        return d

    def confine(self, rel: str) -> Path:
        p = (self.workspace / rel).resolve()
        if not p.is_relative_to(self.workspace.resolve()):
            raise PermissionError(f"path escapes the workspace: {rel}")
        return p


from . import web as _web  # noqa: E402


@dataclass
class Tool:
    name: str
    description: str
    schema: dict
    handler: Callable[[ToolContext, dict], str]
    gated: bool = False

    def spec(self) -> dict:
        return {"name": self.name, "description": self.description, "input_schema": self.schema}


def _obj(props: dict, required: list[str]) -> dict:
    return {"type": "object", "properties": props, "required": required, "additionalProperties": False}


# ------------------------------------------------------------------ handlers ----
def memory_search(ctx: ToolContext, a: dict) -> str:
    hits = ctx.store.recall(a["query"], limit=int(a.get("limit", 5)))
    if not hits:
        return "No memories matched."
    return "\n\n".join(f"#{h['id']} [{h['kind']}] {h['title']}\n{h['body'][:1500]}" for h in hits)


def memory_write(ctx: ToolContext, a: dict) -> str:
    mid = ctx.store.remember(a.get("kind", "note"), a["title"], a["body"],
                             a.get("tags", ""), source=ctx.agent, oid=ctx.oid)
    return f"Stored as memory #{mid}."


def send_message(ctx: ToolContext, a: dict) -> str:
    to = a["to"]
    if to not in ROLES:
        return f"Unknown agent '{to}'. Valid: {', '.join(ROLES)}"
    ctx.store.send(ctx.oid, ctx.agent, to, a["body"])
    return f"Message queued for {to}; they read it when they next run."


def read_file(ctx: ToolContext, a: dict) -> str:
    p = ctx.confine(a["path"])
    if not p.is_file():
        return f"No such file: {a['path']}"
    return p.read_text(encoding="utf-8", errors="replace")[:60_000]


def write_file(ctx: ToolContext, a: dict) -> str:
    p = ctx.confine(a["path"])
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(a["content"], encoding="utf-8")
    ctx.store.audit(ctx.oid, ctx.agent, "file.write", str(p.relative_to(ctx.settings.home)))
    return f"Wrote {len(a['content'])} chars to {a['path']}."


def list_files(ctx: ToolContext, a: dict) -> str:
    root = ctx.confine(a.get("path", "."))
    if not root.exists():
        return "(empty)"
    files = [str(p.relative_to(ctx.workspace)) for p in sorted(root.rglob("*"))
             if p.is_file() and not p.name.startswith(".run_")]
    return "\n".join(files[:500]) or "(empty)"


def run_python(ctx: ToolContext, a: dict) -> str:
    mode = sandbox.resolve_mode(ctx.settings.sandbox, ctx.settings.sandbox_image)
    timeout = min(int(a.get("timeout", 60)), 300)
    res = sandbox.run_python(a["code"], ctx.workspace, mode=mode,
                             image=ctx.settings.sandbox_image, timeout=timeout)
    ctx.store.audit(ctx.oid, ctx.agent, "sandbox.run", f"mode={mode} exit={res.exit_code}")
    return res.render()


def shell(ctx: ToolContext, a: dict) -> str:
    # Only reached after approval (gated). Runs in the objective workspace.
    try:
        p = subprocess.run(a["command"], shell=True, cwd=ctx.workspace, capture_output=True,  # selfcheck: allow B1 the owner approves each exact command first
                           text=True, errors="replace", timeout=min(int(a.get("timeout", 120)), 600),
                           **NO_WINDOW)
        out = f"[exit={p.returncode}]\n{p.stdout[-12000:]}"
        return out + (f"\nstderr:\n{p.stderr[-6000:]}" if p.stderr else "")
    except subprocess.TimeoutExpired:
        return "[timeout]"


def propose_tool(ctx: ToolContext, a: dict) -> str:
    """Self-development seed: an agent writes a reusable utility plus its test.
    It lands in toolsmith/proposed/ and becomes active only once the owner approves."""
    name = "".join(c for c in a["name"] if c.isalnum() or c == "_")[:60] or "tool"
    d = ctx.settings.home / "toolsmith" / "proposed" / name
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{name}.py").write_text(a["code"], encoding="utf-8")
    (d / f"test_{name}.py").write_text(a["test_code"], encoding="utf-8")
    (d / "README.md").write_text(f"# {name}\n\n{a['description']}\n\nProposed by: {ctx.agent}\n", encoding="utf-8")
    res = sandbox.run_python(
        f"import runpy, sys; sys.path.insert(0, '.'); runpy.run_path('test_{name}.py', run_name='__main__')",
        d, mode=sandbox.resolve_mode(ctx.settings.sandbox, ctx.settings.sandbox_image),
        image=ctx.settings.sandbox_image, timeout=60)
    aid = ctx.store.request_approval(
        ctx.oid, ctx.agent, "promote_tool", {"name": name, "path": str(d), "test_exit": res.exit_code},
        reason=a["description"])
    return (f"Proposed tool '{name}' (test exit={res.exit_code}). Promotion is approval #{aid}.\n"
            + res.render())


def use_tool(ctx: ToolContext, a: dict) -> str:
    """Make an owner-approved toolsmith utility importable in this workspace."""
    active = ctx.settings.home / "toolsmith" / "active"
    names = sorted(p.name for p in active.iterdir()) if active.is_dir() else []
    name = a.get("name", "")
    if name not in names:
        if not names:
            return "No approved tools yet."
        return "Approved tools:\n" + "\n".join(
            f"- {n}: {(active / n / 'README.md').read_text(encoding="utf-8").splitlines()[2:3]}" for n in names)
    src = active / name / f"{name}.py"
    (ctx.workspace / src.name).write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
    return f"Copied {src.name} into the workspace; `import {name}` in run_python."


TOOLS: dict[str, Tool] = {t.name: t for t in [
    Tool("memory_search", "Search BRAVO's long-term memory (past findings, decisions, reports).",
         _obj({"query": {"type": "string"}, "limit": {"type": "integer"}}, ["query"]), memory_search),
    Tool("memory_write", "Store a durable finding, decision or fact in long-term memory. "
         "Write self-contained entries; record sources for claims.",
         _obj({"title": {"type": "string"}, "body": {"type": "string"},
               "kind": {"type": "string", "enum": ["finding", "decision", "fact", "note", "lesson",
                                                "discovery", "project", "temporary"]},
               "tags": {"type": "string"}}, ["title", "body"]), memory_write),
    Tool("send_message", "Leave a message for another agent on the shared bus.",
         _obj({"to": {"type": "string", "enum": list(ROLES)}, "body": {"type": "string"}},
              ["to", "body"]), send_message),
    Tool("read_file", "Read a file from this objective's workspace.",
         _obj({"path": {"type": "string"}}, ["path"]), read_file),
    Tool("write_file", "Create or overwrite a file in this objective's workspace.",
         _obj({"path": {"type": "string"}, "content": {"type": "string"}}, ["path", "content"]), write_file),
    Tool("list_files", "List files in this objective's workspace.",
         _obj({"path": {"type": "string"}}, []), list_files),
    Tool("run_python", "Run Python code in the isolated sandbox with the workspace as the working "
         "directory. Use it to test code you wrote (e.g. run pytest-style asserts). No network.",
         _obj({"code": {"type": "string"}, "timeout": {"type": "integer"}}, ["code"]), run_python),
    Tool("shell", "Run a shell command on the host in the workspace. Requires the owner's approval "
         "every time; explain why in `reason`.",
         _obj({"command": {"type": "string"}, "reason": {"type": "string"},
               "timeout": {"type": "integer"}}, ["command", "reason"]), shell, gated=True),
    Tool("propose_tool", "Propose a reusable utility for all agents: module code plus a test file "
         "that exits non-zero on failure. It is tested in the sandbox and queued for owner approval.",
         _obj({"name": {"type": "string"}, "description": {"type": "string"},
               "code": {"type": "string"}, "test_code": {"type": "string"}},
              ["name", "description", "code", "test_code"]), propose_tool),
    Tool("search_web", "Search the web (DuckDuckGo). Returns titles, links and snippets. "
         "Then use fetch_page on the best links. Cite the links you used.",
         _obj({"query": {"type": "string"}, "limit": {"type": "integer"}}, ["query"]), _web.search_web),
    Tool("fetch_page", "Read a public web page as plain text (first ~12,000 characters).",
         _obj({"url": {"type": "string"}}, ["url"]), _web.fetch_page),
    Tool("pc_status", "Read the owner's PC health: CPU, memory, disk, graphics card, battery, biggest "
         "programs. Read-only. To change anything on the PC, ask the owner (they have a PC tab).",
         _obj({}, []), lambda ctx, a: __import__("bravo.pc", fromlist=["summary"]).summary()),
    Tool("use_tool", "List owner-approved toolsmith utilities (empty name), or copy one into the "
         "workspace so run_python can import it.",
         _obj({"name": {"type": "string"}}, []), use_tool),
]}


def execute(ctx: ToolContext, name: str, args: dict) -> tuple[str, bool]:
    """Run a tool call. Returns (result_text, is_error)."""
    tool = TOOLS.get(name)
    if tool is None:
        return f"Unknown tool: {name}", True
    ctx.store.audit(ctx.oid, ctx.agent, f"tool.{name}", json.dumps(args)[:1500])
    if tool.gated:
        decision = ctx.approver(ctx.agent, name, args, args.get("reason", ""))
        if decision is None:
            return ("Queued for the owner's approval; it has NOT run. Continue without it "
                    "and mention it in your result."), False
        if decision is False:
            return "The owner denied this action. Do not retry it; find another way.", False
    try:
        return tool.handler(ctx, args), False
    except Exception as e:  # tool errors go back to the model, not up the stack
        return f"{type(e).__name__}: {e}", True


def specs(names: list[str]) -> list[dict]:
    return [TOOLS[n].spec() for n in names]
