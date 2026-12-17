# BRAVO architecture (v0.1)

## Design choices and why

**Custom thin core rather than a big framework.** Orchestration is about 600 lines
of Python over the Claude Messages API with a manual tool loop. Reasons:

1. *Level-3 ambition needs a codebase the system can read and modify.* A small,
   self-contained core is something the Engineer can propose patches to and the
   test suite can validate; a framework's internals are not.
2. *Approval gates live inside the loop.* A manual loop can stop on any tool call
   for a human decision; that is the property we most need to trust.
3. *Frameworks remain options, not foundations.* LangGraph (MIT) is the strongest
   candidate if we need durable graph checkpoints; Letta (Apache-2.0) for
   self-editing agent memory; Browser Use (MIT) for browser control; Ollama (MIT)
   for local models. Each is a roadmap item to **evaluate against our own tests**
   (see ROADMAP), not an assumption.

**SQLite for everything (WAL mode).** One file holds objectives, tasks, the
agent message bus, memory (FTS5/BM25), approvals, audit and usage. Zero ops,
transactional, and fast enough far beyond one owner's workload. The `Store`
API isolates callers, so Postgres or a vector store can replace pieces later.

**Structured handoffs.** The Architect's plan and the Critic's verdicts use JSON
schema output (`output_config.format`), so control flow never depends on
parsing prose.

## Flow

```
owner ──chat──▶ DIRECTOR ──start_objective──▶ Orchestrator.run()
                                                │
          ┌──────────── ARCHITECT: plan (JSON, ≤8 tasks, depends_on) ◀── memory recall
          ▼
   for each task ─▶ AGENT tool loop ─▶ tools: memory · files · sandbox · web · shell(gated)
          │                │
          │                └─▶ CRITIC review (JSON verdict) ─revise─▶ AGENT (1 retry)
          ▼
   MEMORY consolidates ─▶ DIRECTOR report ─▶ data/reports/objective-N.md
```

Dependency outputs flow forward: a task's prompt includes the results of the
tasks it `depends_on`. Agents can also leave each other messages on the bus;
the recipient sees them the next time it runs.

## Model layer

`LLM.respond()` wraps every call: checks the objective's budget, calls the
model, and records tokens and cost. `AnthropicLLM` uses:

- `claude-opus-5-5` by default, overridable per role
- adaptive thinking + `output_config.effort` (default `high`)
- server-side refusal fallback (`fallbacks: "default"`), disable with `BRAVO_FALLBACKS=off`
- automatic prompt caching (`cache_control` on the request)
- Anthropic-hosted `web_search` / `web_fetch` for Researcher and Experimental

Adding OpenAI or local models = another `LLM` subclass implementing `_call`.

## Sandbox

`docker` mode: `--network none --read-only --memory 512m --cpus 1 --pids-limit 128
--security-opt no-new-privileges`, non-root user, only the objective's
workspace mounted. `subprocess` mode is a fallback with rlimits and a timeout;
it is **not** isolation, and `bravo doctor` says which mode is active.

## Self-development (seed)

`propose_tool` → the agent writes `name.py` + `test_name.py` → the test runs in
the sandbox → an approval request is queued → on approval the tool is copied
to `data/toolsmith/active/` → any agent can `use_tool` it. Nothing an agent
writes becomes shared capability without passing a test and your approval.

## Data

`data/bravo.db` (state), `data/workspace/objective-N/` (agent files),
`data/reports/` (deliverables), `data/toolsmith/{proposed,active}/`.
Back up `data/` and you have backed up BRAVO.
