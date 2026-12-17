import json

from bravo import sandbox
from bravo import tools as toolbox
from bravo.approvals import apply_decision
from bravo.briefing import briefing
from bravo.llm import cost_of
from bravo.orchestrator import Orchestrator, queue_approver


def ctx(settings, store, approver=None, agent="engineer", oid=None):
    return toolbox.ToolContext(settings, store, oid, agent, approver or queue_approver(store, oid))


# ------------------------------------------------------------------- memory --
def test_memory_recall_and_dedup(store):
    a = store.remember("finding", "Vector DB choice", "Qdrant chosen for hybrid search", "memory")
    b = store.remember("finding", "Vector DB choice", "Qdrant chosen for hybrid search", "memory")
    store.remember("note", "Lunch", "sandwiches")
    assert a == b
    hits = store.recall("which vector database did we choose?")
    assert hits and hits[0]["id"] == a
    assert store.recall("!!!") == []


def test_message_bus(store):
    store.send(1, "architect", "engineer", "use sqlite")
    assert [m["body"] for m in store.inbox("engineer")] == ["use sqlite"]
    assert store.inbox("engineer") == []


# ------------------------------------------------------------------ sandbox --
def test_sandbox_runs_and_times_out(tmp_path):
    ok = sandbox.run_python("print(2 + 2)", tmp_path, mode="subprocess", image="x")
    assert ok.exit_code == 0 and ok.stdout.strip() == "4"
    slow = sandbox.run_python("import time; time.sleep(5)", tmp_path, mode="subprocess", image="x", timeout=1)
    assert slow.timed_out
    assert not list(tmp_path.glob(".run_*"))


# -------------------------------------------------------------------- tools --
def test_workspace_confinement(settings, store):
    out, err = toolbox.execute(ctx(settings, store), "write_file", {"path": "../../escape.txt", "content": "x"})
    assert err and "escapes" in out
    assert not (settings.home.parent / "escape.txt").exists()


def test_gated_shell_is_queued_then_runs_on_approval(settings, store):
    out, _ = toolbox.execute(ctx(settings, store, agent="operator"), "shell",
                             {"command": "echo hello-from-shell", "reason": "smoke test"})
    assert "NOT run" in out
    [pending] = store.approvals()
    assert pending["action"] == "shell"
    result = apply_decision(settings, store, pending["id"], True)
    assert "hello-from-shell" in result
    assert store.approvals() == []


def test_denied_action_never_runs(settings, store, tmp_path):
    marker = tmp_path / "ran"
    out, _ = toolbox.execute(ctx(settings, store, approver=lambda *a: False, agent="operator"),
                             "shell", {"command": f"touch {marker}", "reason": "x"})
    assert "denied" in out and not marker.exists()


def test_propose_promote_and_use_tool(settings, store):
    c = ctx(settings, store)
    out, err = toolbox.execute(c, "propose_tool", {
        "name": "dedupe", "description": "Remove duplicate lines.",
        "code": "def dedupe(lines):\n    return list(dict.fromkeys(lines))\n",
        "test_code": "from dedupe import dedupe\nassert dedupe(['a','b','a']) == ['a','b']\n"})
    assert not err and "test exit=0" in out
    [a] = store.approvals()
    assert "promoted" in apply_decision(settings, store, a["id"], True)
    out, _ = toolbox.execute(c, "use_tool", {"name": "dedupe"})
    assert "Copied" in out
    run, _ = toolbox.execute(c, "run_python", {"code": "from dedupe import dedupe; print(dedupe([1,1,2]))"})
    assert "[1, 2]" in run


# ----------------------------------------------------------------- pipeline --
def test_full_objective_pipeline(settings, store, llm, team):
    orch = Orchestrator(settings, store, llm, log=lambda *_: None)
    res = orch.run("Build a slugify utility and compare it with existing libraries")
    obj = store.objective(res["id"])
    assert obj["status"] == "done"
    tasks = store.tasks(res["id"])
    assert [t["agent"] for t in tasks] == ["engineer", "researcher"]
    assert all(t["status"] == "done" for t in tasks)
    # critic asked for one revision of the first reviewed task
    assert tasks[0]["attempts"] == 2 and json.loads(tasks[0]["review"])["verdict"] == "pass"
    # engineer really wrote and ran code in the sandbox
    ws = settings.workspace / f"objective-{res['id']}"
    assert (ws / "slugify.py").exists()
    runs = [e for e in store.audit_log() if e["event"] == "sandbox.run"]
    assert runs and all("exit=0" in e["detail"] for e in runs)
    # memory consolidated, report written, spend recorded
    assert store.recall("slugify")
    assert "slugify.py built" in res["report"]
    assert (settings.reports / f"objective-{res['id']}.md").exists()
    assert obj["cost_usd"] > 0
    # researcher received the engineer's output as a dependency input
    researcher_prompt = next(c for c in llm.calls if c["agent"] == "researcher")["messages"][0]["content"]
    assert "tests ok" in researcher_prompt


def test_budget_limit_stops_objective(settings, store, llm):
    settings.max_usd_per_objective = 0.02  # each scripted call costs ~$0.008
    orch = Orchestrator(settings, store, llm, log=lambda *_: None)
    res = orch.run("Anything")
    assert store.objective(res["id"])["status"] == "over_budget"
    assert "Stopped early" in res["report"]


def test_briefing_reports_work_and_approvals(settings, store, llm):
    Orchestrator(settings, store, llm, log=lambda *_: None).run("Build slugify")
    toolbox.execute(ctx(settings, store, agent="operator"), "shell", {"command": "ls", "reason": "look"})
    text = briefing(store)
    assert "Build slugify" in text and "shell" in text


def test_cost_accounting():
    class U:
        input_tokens, output_tokens, cache_read_input_tokens, cache_creation_input_tokens = 1_000_000, 100_000, 0, 0
    assert abs(cost_of("claude-opus-5-5", U())[3] - 6.0) < 1e-9


# ---------------------------------------------------------------------- chat --
def test_director_chat_launches_objective(settings, store, team):
    from bravo.cli import chat
    from bravo.llm import ScriptedLLM, block_text, block_tool, fake_response

    def handler(agent, system, messages, tools, schema):
        if agent == "director" and any(t["name"] == "start_objective" for t in tools):
            last = messages[-1]
            if isinstance(last["content"], list):
                return fake_response(block_text("The team finished. Report is ready."))
            return fake_response(block_tool("start_objective", {"objective": "Build slugify"}))
        return team(agent, system, messages, tools, schema)

    llm = ScriptedLLM(settings=settings, store=store, handler=handler)
    orch = Orchestrator(settings, store, llm, log=lambda *_: None)
    lines = iter(["Have the engineers build a slugify tool", "/status", "/quit"])
    out = []
    chat(settings, store, orch, inp=lambda _p: next(lines), out=out.append)
    joined = "\n".join(out)
    assert "Report is ready" in joined and "[done] Build slugify" in joined
    assert store.chat_history()[-1]["role"] == "assistant"


def test_director_remembers_the_owner_across_turns(settings, store):
    from bravo.director import director_turn
    from bravo.llm import ScriptedLLM, block_text, block_tool, fake_response

    def handler(agent, system, messages, tools, schema):
        last = messages[-1]["content"]
        if isinstance(last, list):  # tool result came back
            return fake_response(block_text("Nice to meet you, Brando."))
        if "Brando" in last and "Owner's message:\nI'm Brando" in last:
            return fake_response(block_tool("remember_owner", {"fact": "Owner's name is Brando; uses a Dell with an RTX GPU."}))
        return fake_response(block_text("ok"))

    llm = ScriptedLLM(settings=settings, store=store, handler=handler)
    orch = Orchestrator(settings, store, llm, log=lambda *_: None)
    assert "Brando" in director_turn(orch, "I'm Brando and I use a Dell with an RTX")
    director_turn(orch, "what do you know about me?")
    second_prompt = llm.calls[-1]["messages"][-1]["content"]
    assert "Owner's name is Brando" in second_prompt
    assert "don't know anything" in llm.calls[0]["messages"][-1]["content"]
