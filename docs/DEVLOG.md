# Development log

## 2026-12-17 — v0.1 foundation
- Built the core: config, SQLite store (objectives, tasks, bus, memory/FTS5,
  approvals, audit, usage, schedules), Claude model layer with cost metering,
  8 agent roles, manual tool loop, orchestrator, toolsmith, CLI/REPL, briefing.
- Decision: custom thin core over LangGraph/AutoGen (see ARCHITECTURE.md).
- Bug found by tests: `python -I` dropped the workspace from sys.path, so agent
  code couldn't import its own modules. Switched to `-E -s`.
- Verified the real SDK request shape against a local fake API server.
- Not yet verified against the live API from this build environment (no key here).
- Next: run real objectives, build the eval harness (ROADMAP phase 2).
