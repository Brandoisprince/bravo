"""Objective pipeline: plan -> execute tasks -> critic review -> consolidate -> report.

    owner objective
          |
      ARCHITECT  -- structured plan (agent, title, detail, depends_on)
          |
    for each task: AGENT runs with tools + memory + dependency outputs
          |            \\-- CRITIC reviews (pass / revise, max 1 revision)
          |
      MEMORY consolidates durable knowledge
          |
      DIRECTOR writes the deliverable report  -> data/reports/objective-N.md
"""
from __future__ import annotations

import json
import time
from typing import Callable

from . import tools as toolbox
from .agents import run_agent
from .config import Settings
from .llm import LLM, BudgetExceeded
from .store import Store

WORKERS = ["researcher", "engineer", "experimental", "operator", "critic"]

PLAN_SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "tasks": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "agent": {"type": "string", "enum": WORKERS},
                    "title": {"type": "string"},
                    "detail": {"type": "string"},
                    "depends_on": {"type": "array", "items": {"type": "integer"}},
                },
                "required": ["agent", "title", "detail", "depends_on"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["summary", "tasks"],
    "additionalProperties": False,
}

REVIEW_SCHEMA = {
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": ["pass", "revise"]},
        "issues": {"type": "array", "items": {"type": "string"}},
        "summary": {"type": "string"},
    },
    "required": ["verdict", "issues", "summary"],
    "additionalProperties": False,
}

REVIEWED = {"researcher", "engineer", "experimental", "operator"}
MAX_TASKS = 8

Log = Callable[[str], None]


def queue_approver(store: Store, oid: int | None) -> toolbox.Approver:
    """Background mode: record the request and let the agent carry on."""
    def approve(agent: str, action: str, payload: dict, reason: str) -> bool | None:
        store.request_approval(oid, agent, action, payload, reason)
        return None
    return approve


def _json(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`").split("\n", 1)[1] if "\n" in text else text
    start, end = text.find("{"), text.rfind("}")
    return json.loads(text[start:end + 1])


class Orchestrator:
    def __init__(self, settings: Settings, store: Store, llm: LLM,
                 approver_factory: Callable[[Store, int | None], toolbox.Approver] = queue_approver,
                 log: Log = print):
        self.settings, self.store, self.llm = settings, store, llm
        self.approver_factory = approver_factory
        self.log = log

    def ctx(self, oid: int | None, agent: str) -> toolbox.ToolContext:
        return toolbox.ToolContext(self.settings, self.store, oid, agent,
                                   self.approver_factory(self.store, oid))

    # ------------------------------------------------------------------ entry --
    def run(self, objective: str) -> dict:
        oid = self.store.create_objective(objective)
        self.log(f"[objective #{oid}] {objective}")
        try:
            plan = self.plan(oid, objective)
            self.execute(oid, objective, plan)
            self.consolidate(oid, objective)
            report = self.report(oid, objective)
            self.store.update_objective(oid, status="done", result=report)
        except BudgetExceeded as e:
            self.log(f"[objective #{oid}] stopped: {e}")
            report = self.report(oid, objective, stopped=str(e), allow_llm=False)
            self.store.update_objective(oid, status="over_budget", result=report)
        except Exception as e:
            self.store.update_objective(oid, status="failed", result=f"{type(e).__name__}: {e}")
            self.store.audit(oid, "system", "objective.failed", repr(e))
            raise
        path = self.settings.reports / f"objective-{oid}.md"
        path.write_text(report, encoding="utf-8")
        self.log(f"[objective #{oid}] report: {path}  (spend ${self.store.spend(oid):.2f})")
        return {"id": oid, "report": report, "path": str(path)}

    # ------------------------------------------------------------------ steps --
    def plan(self, oid: int, objective: str) -> dict:
        self.log("  architect: planning")
        prior = self.store.recall(objective, limit=5)
        prompt = (
            f"Owner's objective:\n{objective}\n\n"
            + (("Relevant memory:\n" + "\n".join(f"- #{m['id']} {m['title']}: {m['body'][:300]}"
                                                 for m in prior) + "\n\n") if prior else "")
            + f"Produce a plan of at most {MAX_TASKS} tasks for these agents: {', '.join(WORKERS)}. "
            "Each task must be doable by one agent in one session with its tools; put concrete "
            "deliverables and acceptance checks in `detail`. `depends_on` lists 0-based indexes of "
            "earlier tasks whose output it needs. Prefer few, substantial tasks. Reply with JSON only.")
        run = run_agent(self.llm, self.ctx(oid, "architect"), "architect", prompt,
                        schema=PLAN_SCHEMA, max_turns=4)
        plan = _json(run.text)
        plan["tasks"] = plan["tasks"][:MAX_TASKS]
        self.store.update_objective(oid, plan=json.dumps(plan), status="running")
        for i, t in enumerate(plan["tasks"]):
            deps = [d for d in t.get("depends_on", []) if isinstance(d, int) and 0 <= d < i]
            self.store.add_task(oid, i, t["agent"], t["title"], t["detail"], deps)
            self.log(f"    {i}. [{t['agent']}] {t['title']}")
        return plan

    def execute(self, oid: int, objective: str, plan: dict) -> None:
        tasks = self.store.tasks(oid)
        outputs: dict[int, str] = {}
        for t in tasks:
            self.store.update_task(t["id"], status="running")
            self.log(f"  {t['agent']}: {t['title']}")
            deps = "\n\n".join(f"### Output of task {d} ({tasks[d]['title']})\n{outputs.get(d, '(none)')}"
                               for d in t["depends_on"])
            base = (f"Objective: {objective}\nPlan summary: {plan.get('summary', '')}\n\n"
                    f"Your task ({t['seq']}): {t['title']}\n{t['detail']}\n\n"
                    + (f"Inputs from earlier tasks:\n{deps}\n\n" if deps else "")
                    + "Your workspace is shared with the other agents on this objective.")
            run = run_agent(self.llm, self.ctx(oid, t["agent"]), t["agent"], base)
            output, review, attempts = run.text, None, 1
            if t["agent"] in REVIEWED:
                review = self.review(oid, t, output)
                if review["verdict"] == "revise":
                    self.log(f"    critic: revise ({len(review['issues'])} issues)")
                    retry = (base + "\n\nYour previous result:\n" + output
                             + "\n\nThe critic asked for a revision:\n"
                             + "\n".join(f"- {i}" for i in review["issues"])
                             + "\n\nFix these and give your revised result.")
                    output = run_agent(self.llm, self.ctx(oid, t["agent"]), t["agent"], retry).text
                    review = self.review(oid, t, output)
                    attempts = 2
                self.log(f"    critic: {review['verdict']}")
            outputs[t["seq"]] = output
            self.store.update_task(t["id"], status="done", output=output, attempts=attempts,
                                   review=json.dumps(review) if review else None)

    def review(self, oid: int, task: dict, output: str) -> dict:
        prompt = (f"Review this {task['agent']} result.\nTask: {task['title']}\n{task['detail']}\n\n"
                  f"Result:\n{output}\n\nCheck the workspace and re-run code if relevant. "
                  "verdict=pass only if the acceptance checks are actually met. Reply with JSON only.")
        run = run_agent(self.llm, self.ctx(oid, "critic"), "critic", prompt,
                        schema=REVIEW_SCHEMA, max_turns=6)
        try:
            return _json(run.text)
        except (ValueError, json.JSONDecodeError):
            return {"verdict": "pass", "issues": [], "summary": run.text[:2000]}

    def consolidate(self, oid: int, objective: str) -> None:
        self.log("  memory: consolidating")
        digest = "\n\n".join(f"## [{t['agent']}] {t['title']}\n{(t['output'] or '')[:3000]}"
                             for t in self.store.tasks(oid))
        run_agent(self.llm, self.ctx(oid, "memory"), "memory",
                  f"Objective #{oid}: {objective}\n\nTask results:\n{digest}\n\n"
                  "Store the durable knowledge (findings, decisions, lessons) as memory entries. "
                  "Skip anything already in memory. Then list what you stored.", max_turns=8)

    def report(self, oid: int, objective: str, stopped: str | None = None,
               allow_llm: bool = True) -> str:
        tasks = self.store.tasks(oid)
        pending = [a for a in self.store.approvals() if a["objective_id"] == oid]
        body = "\n\n".join(
            f"### {t['seq']}. [{t['agent']}] {t['title']} — {t['status']}\n{t['output'] or '(no output)'}"
            + (f"\n\n> critic: {json.loads(t['review'])['verdict']} — {json.loads(t['review'])['summary']}"
               if t.get("review") else "")
            for t in tasks)
        header = (f"# Objective #{oid}\n\n{objective}\n\n"
                  f"_Generated {time.strftime('%Y-%m-%d %H:%M')} · spend ${self.store.spend(oid):.2f}_\n")
        if stopped:
            header += f"\n**Stopped early:** {stopped}\n"
        if pending:
            header += "\n**Awaiting your approval:** " + ", ".join(
                f"#{a['id']} {a['action']}" for a in pending) + "  (`bravo approvals`)\n"
        summary = ""
        if allow_llm:
            self.log("  director: writing report")
            summary = run_agent(
                self.llm, self.ctx(oid, "director"), "director",
                f"Write the owner-facing summary for objective #{oid}: {objective}\n\n"
                f"Task results:\n{body[:60000]}\n\nLead with the outcome and the deliverables "
                "(file paths), then what's verified vs not, open problems, and recommended next "
                "steps. Under 400 words.", max_turns=3).text
        return header + ("\n## Summary\n\n" + summary + "\n" if summary else "") + "\n## Task log\n\n" + body + "\n"

    # ------------------------------------------------------------- schedules --
    def run_due(self) -> list[int]:
        ran = []
        for s in self.store.due_schedules():
            self.store.bump_schedule(s["id"], s["every_minutes"])
            self.log(f"[schedule] {s['name']}")
            ran.append(self.run(s["objective"])["id"])
        return ran
