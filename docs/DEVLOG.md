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

## v0.2: phone screen + Windows
- Owner runs a Windows Dell (i7, RTX) and works from an iPhone; this Claude
  account isn't available on the PC. So: BRAVO itself must be reachable from the phone.
- Added `bravo web`: stdlib-only web app served from the PC, protected by a
  secret key in the link. One background job at a time; the page polls progress.
- Refactored the Director's chat turn into `director.py`, shared by terminal and web.
- Windows hardening: all file I/O is UTF-8 (Windows defaults to cp1252), the
  sandbox passes SYSTEMROOT/TEMP so Python can start, the console never crashes on symbols.
- New one-file installer `install_bravo.py` (Windows/Mac/Linux): unpacks, builds the
  venv, asks for the key, self-tests, builds Docker sandbox if available, makes launchers;
  re-running updates code and keeps data/.env.
- Not yet run on real Windows: first Dell install is the test.
