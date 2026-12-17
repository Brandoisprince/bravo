# BRAVO

A private multi-agent AI lab. One intelligence, multiple minds, persistent memory.

This is **v0.1**, the working foundation: a small team of agents that takes a
high-level objective, plans it, does the work with real tools (code it runs in
a sandbox, web research, shared memory), reviews the results critically, and hands back a
report. Everything is logged, budgeted, and gated by your approval where it matters.

## Quick start: Windows (no Linux needed)

1. Install Python 3.12+ from python.org and tick **"Add python.exe to PATH"**.
2. Put the newest `BRAVO-install-<number>.py` anywhere (e.g. Downloads), open the folder, click the
   address bar, type `cmd`, press Enter, then run: `py BRAVO-install-<number>.py`
3. Paste your Anthropic API key when asked (typing is hidden).
4. Answer **Y** to "Start BRAVO now?". A page with a **QR code** opens.
5. Point your phone's camera at it (same Wi-Fi), tap the link, then Share → Add to Home Screen.
6. Next time: double-click **BRAVO** on your Desktop. It runs invisibly in the
   background (no window to keep open); double-click again to reopen the page.
   **BRAVO Stop** in the bravo folder stops it. Optional: auto-start with Windows.

Highest number = newest. Run a newer installer any time to update: your memory, reports and key are kept.

## Quick start: Mac/Linux

```bash
bash bravo-bootstrap.sh bravo
cd bravo
cp .env.example .env     # add your ANTHROPIC_API_KEY (or leave blank and run `ant auth login`)
make up && make venv && make test && make run
```

- `make up` builds the isolated Docker sandbox image. If Docker isn't running,
  it falls back to a weaker subprocess sandbox and tells you so.
- `make test` runs the whole pipeline offline with a scripted model: no key, no cost.
- `make run` opens a chat with the **Director**.

## The phone screen

`bravo web` (or **BRAVO Phone.bat**) serves a mobile app from your computer:
**Chat** with the Director, **Team** to run a full objective with live progress,
**Approvals** with Approve/Deny buttons, **Brief**, and **Work** (all reports).
Only devices with the link's secret key get in. `bravo web --local` = this PC only.

## Talking to it

```
you › Investigate whether we can build a better file organization system.
you › Have the engineering agent prototype a duplicate-file finder.
you › What did everyone do overnight?
```

The Director chats with you and hands real work to the team (`start_objective`).
Slash commands: `/do <objective>`, `/status`, `/brief`, `/approvals`,
`/approve N`, `/deny N`, `/memory <query>`.

From the shell:

| Command | What it does |
|---|---|
| `bravo do "objective"` | run one objective through the full pipeline |
| `bravo do --background "…"` | same, but approvals are queued instead of asked |
| `bravo brief [--hours 24]` | morning briefing: completed work, new knowledge, proposals, approvals |
| `bravo approvals` / `approve N` / `deny N` | decide on queued actions (approved ones run then) |
| `bravo schedule NAME MINUTES "objective"` | recurring objective |
| `bravo worker` | run due schedules (put it under systemd/launchd/tmux for unattended operation) |
| `bravo memory "query"` | search long-term memory |
| `bravo web` | phone screen on your home network (+ runs schedules) |
| `bravo stop` | stop a background BRAVO |
| `bravo doctor` | check credentials, API reachability, sandbox mode and hardware |

## The team

| Agent | Does | Tools |
|---|---|---|
| Director | your interface; summarizes and pushes back | memory, start_objective, status |
| Architect | turns objectives into a structured task plan | memory, messages |
| Researcher | primary-source research with citations | **web search/fetch**, memory, files |
| Engineer | writes code, tests it in the sandbox, proposes reusable tools | files, sandbox, toolsmith |
| Experimental | unconventional ideas plus falsifiable experiments | web, sandbox, files |
| Critic | reviews every worker result; can force one revision | files, sandbox |
| Operator | runs workflows on your machine | files, sandbox, **shell (approval each time)** |
| Memory | consolidates durable knowledge after each objective | memory |

Every agent can use a different model: set `BRAVO_MODEL_<ROLE>` in `.env`.

## Safety rails (on by default)

- **Approval gates:** host shell commands and tool promotions never run without your yes.
- **Spending cap:** `BRAVO_MAX_USD_PER_OBJECTIVE` (default $5). Every call is metered.
- **Sandbox:** agent code runs in a no-network, read-only, resource-capped container.
- **Workspace confinement:** file tools can't leave `data/workspace/objective-N/`.
- **Audit log:** every tool call, file write, approval and memory write is in SQLite.

## Layout

```
bravo/            the package (config, store, llm, agents, tools, orchestrator, cli)
tests/            offline test suite (scripted model and a fake API server)
sandbox/          Dockerfile for the isolated execution image
docs/             ARCHITECTURE, ROADMAP, CAPABILITIES, DEVLOG (kept current)
data/             runtime state: bravo.db, workspaces, reports, toolsmith (git-ignored)
```
