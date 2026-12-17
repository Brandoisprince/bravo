# BRAVO roadmap

Status labels: **DONE** (built and tested) · **NEXT** (designed, achievable now) ·
**RESEARCH** (achievable in principle, needs experiments) · **SPECULATIVE**.

## Phase 1: Foundation (v0.1) — DONE
Multi-agent pipeline, shared persistent memory, agent message bus, web research,
code generation with sandboxed execution, critic review loop, approval gates,
spending caps, audit log, scheduler + worker, morning briefing, conversational
Director, toolsmith (propose → test → approve → reuse). Offline test suite.

## Phase 2: Run it on real work — NEXT
Goal: find out where it actually fails before adding power.
- Run 10–20 real objectives; record failure modes in memory as `lesson` entries.
- **Eval harness:** a fixed set of objectives with checkable outcomes, scored per
  version, so every change to prompts/models/architecture is measured, not guessed.
- Per-role model routing experiments (e.g. Haiku/Sonnet for Memory and Critic
  pre-checks, Opus for Architect/Engineer), judged by the eval, cost per *completed* task.
- Parallel execution of independent tasks (the plan already has `depends_on`).
- Local models via Ollama as an `LLM` subclass, for bulk/private work (classification, embeddings).

## Phase 3: Memory at scale — NEXT/RESEARCH
- Ingestion pipeline: PDFs, docs, code repos, notes, spreadsheets → chunks + metadata.
- Hybrid retrieval: keep FTS5, add embeddings (sqlite-vec or Qdrant), rerank.
- Knowledge graph of entities/relations extracted by the Memory agent (RESEARCH:
  extraction quality on messy corpora is the open question, so measure it).
- Adaptive memory: promote / summarize / expire by usage (RESEARCH).

## Phase 4: Computer interaction — NEXT
- Browser automation (evaluate Browser Use vs. Playwright-driven tools) inside the sandbox.
- Claude computer-use toolset in a VM/container desktop, never on the host by default.
- API connectors for the owner's own services, with credentials in an OS keychain/vault.

## Phase 5: Recursive development — RESEARCH
Path to "level 3" (the system extends its own architecture through tested iterations):
1. Agents propose patches to BRAVO's own repo in a git worktree.
2. The full test suite + eval harness run in the sandbox against the patch.
3. Critic reviews the diff; you approve; it merges; rollback = `git revert`.
4. Later: dynamic agent creation (new `Role` definitions proposed like tools).
Production code is never modified without tests passing and your approval.

## Section-12 ideas: honest status
| Idea | Status | What exists / what's missing |
|---|---|---|
| Dynamic agent creation | RESEARCH | roles are data; needs proposal + eval gate like toolsmith |
| Self-organizing knowledge | RESEARCH | needs graph + periodic re-clustering; quality unproven |
| Internal simulations | RESEARCH | sandbox can run simulations; agent-built world models are SPECULATIVE |
| AI-generated interfaces | NEXT | agents can already write HTML/apps; needs a viewer |
| Distributed intelligence | NEXT | SQLite → Postgres + workers on several machines |
| Automated experimentation | NEXT | Experimental agent + eval harness = hypothesis → measure loop |
| Recursive tool creation | DONE (seed) | toolsmith; compounding gains unmeasured |
| Adaptive memory | RESEARCH | see phase 3 |
| Multimodal reasoning | NEXT | Claude reads images/PDFs; audio needs a speech model |
| Non-transformer architectures | SPECULATIVE | worth a literature survey task, not a build |

## Hardware: three configurations
The model work runs on Anthropic's API, so **v0.1 runs on any laptop**. Hardware
only matters when we add local models, large-scale ingestion, or many parallel agents.

1. **Experimental (what you have now, probably):** any modern machine, 16 GB RAM,
   Docker, 100 GB+ free SSD. Enables everything in phases 1–2.
2. **High-performance workstation:** 1× 24–32 GB VRAM GPU, 64–128 GB RAM,
   4–8 TB NVMe. Enables local embeddings/reranking over millions of chunks,
   mid-size local models for private/bulk work, and fast ingestion of large corpora.
3. **Distributed:** a GPU server (2–4 GPUs, 48 GB+ each) + NAS with 20 TB+,
   10 GbE, Postgres + vector DB as services, workers on several machines.
   Enables large local models, heavy parallel agent fleets, and continuous ingestion.

**Recommendation:** buy nothing until phase 2's eval shows a workload that needs it.

## Expansion ideas (Dec 2026)
**Spread & share**
- **Fleet / hub mode**: one BRAVO becomes the hub; other PCs in the house run BRAVO "nodes" that show
  up in the hub's PC tab (stats + actions per machine), all from one phone.
- **Shared brain**: weak laptops borrow the Dell's GPU: Ollama on the Dell listens on the network
  (`OLLAMA_HOST=0.0.0.0`) and other BRAVOs set `BRAVO_OLLAMA_URL=http://<dell>:11434`. (Works today
  by hand; next: a one-tap "use this PC's brain" button with discovery.)
- **Away from home**: reach BRAVO outside the Wi-Fi via Tailscale (private network, no open ports).
- **Demo mode**: a no-brain, scripted showcase for showing BRAVO off on any machine in 30 seconds.
- **Docker image / mini-PC appliance**: BRAVO as an always-on box.
**Smarter**
- Voice: talk to BRAVO and hear it reply (phone mic + PC speech).
- Morning brief pushed to the phone (notifications) with overnight thoughts + frontier findings.
- Persona self-evaluation: track which answers the owner liked and feed that into evolution.
- Council with real web research per seat for factual questions.
