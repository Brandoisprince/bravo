# Completed capabilities

Each item is covered by the test suite (`make test`) unless marked otherwise.

| Capability | Where | Test |
|---|---|---|
| Objective → structured plan (Architect, JSON schema) | orchestrator.plan | test_full_objective_pipeline |
| Multi-agent execution with dependency hand-off | orchestrator.execute | test_full_objective_pipeline |
| Critic review with forced revision | orchestrator.review | test_full_objective_pipeline |
| Shared persistent memory (FTS5, dedup) | store.remember/recall | test_memory_recall_and_dedup |
| Agent-to-agent message bus | store.send/inbox | test_message_bus |
| Sandboxed code execution with timeouts | sandbox.py | test_sandbox_runs_and_times_out |
| Workspace confinement | tools.ToolContext.confine | test_workspace_confinement |
| Human approval (live, queued, deny) | tools.execute, approvals.py | test_gated_shell_*, test_denied_* |
| Self-made tools: propose → test → approve → reuse | tools.propose_tool/use_tool | test_propose_promote_and_use_tool |
| Spending cap per objective | llm.LLM.respond | test_budget_limit_stops_objective |
| Morning briefing | briefing.py | test_briefing_reports_work_and_approvals |
| Conversational Director that launches objectives | cli.chat | test_director_chat_launches_objective |
| Real Claude API request (thinking, effort, fallbacks, web tools) | llm.AnthropicLLM | test_real_sdk_request_shape (fake server) |
| Scheduled objectives + worker | store.schedules, cli worker | manual |
| Docker sandbox mode | sandbox.py | manual (needs Docker daemon) |
| Phone web app (chat, team runs with live progress, approvals, reports) | web.py | test_web.py (3 tests) + phone screenshots |
| Native Windows install (no WSL), one-file installer, launchers | install_bravo.py | Linux-tested; Windows paths reviewed, not yet run on Windows |
| Scan-to-connect: QR code in terminal + /connect page (this PC only) | web.py | test_connect_page_*, test_terminal_qr |
| Desktop icon, start-now prompt, START HERE guide | install_bravo.py | Linux-tested |
| API key setup in the browser, live-validated, no restart | web.py /setkey, config.save_api_key | test_api_key_setup_from_computer_page |
| Background mode (no window), log file, re-launch opens page, `bravo stop` | web.py run_web/stop_web | test_scheduler_runs_due_objectives_and_stop + manual |
| Scheduled objectives run inside the server (continuous operation) | web.Jobs.start_scheduler | test_scheduler_runs_due_objectives_and_stop |
| Auto-start with Windows | install_bravo.py | not yet run on Windows |
| Owner profile memory, injected into every Director turn | director.py remember_owner | test_director_remembers_the_owner_across_turns |
| Phone starter buttons | web.py PAGE | phone screenshot |
| Self-update: feed check, SHA-256 verify, unattended install, auto-restart | updater.py, web.Updates, installer --yes | test_update.py (5) + end-to-end 9->10 here |
| Copy-status-for-Claude report with secret scrubbing | diagnostics.py, phone Brief tab | test_diagnostics.py |
