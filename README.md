<p align="center"><img src="docs/img/icon.png" width="96" alt="BRAVO"></p>

<h1 align="center">BRAVO</h1>
<p align="center"><b>A private AI lab that lives on your PC and answers to your phone.</b><br>
A team of AI agents with memory, a free-thinking mind, a strategist's personality, and control of
your computer: running on your own graphics card for free, or on Claude when you want the best.</p>

<p align="center">
<img src="docs/img/brain.png" width="230" alt="Brain tab">
<img src="docs/img/pc.png" width="230" alt="PC tab">
<img src="docs/img/health.png" width="230" alt="Health check">
</p>

## Install on any computer (one line)

**Windows**: open PowerShell and paste:
```powershell
irm https://raw.githubusercontent.com/Brandoisprince/bravo/main/install.ps1 | iex
```
**Mac / Linux**:
```bash
curl -fsSL https://raw.githubusercontent.com/Brandoisprince/bravo/main/install.sh | bash
```
It installs Python if needed (Windows), sets everything up, runs its own test suite, and opens a
page with a **QR code**. Scan it with your phone (same Wi-Fi), then Share → **Add to Home Screen**.
That's it. After that, BRAVO **updates itself** from this repo.

No API key needed: on the phone, **🧠 Brain → Set up free local brain** installs
[Ollama](https://ollama.com) and the strongest open model your graphics card can run.

## What it does

| | |
|---|---|
| 💬 **Chat** | Talk to BRAVO; replies stream in word by word. **Team** hands a big objective to the agent team; **🏛️** convenes the Intellectual Council. |
| ✅ **To-do** | A task list you tick off, or tap **🤖 BRAVO do it** / **do all** to have BRAVO complete them — the answer pops on the PC screen and the task checks itself off. |
| 💰 **Money** | From a few details, BRAVO writes a finished estimate, invoice, listing/ad, proposal, client pitch, or pricing breakdown — auto-filled from your saved business info and saved as a file on the PC to open and print. Plus honest, authorized-only bug-bounty report write-ups. |
| 📇 **Leads & pipeline** | Add a business that needs a website (or your trade); BRAVO writes the pitch and tracks each lead through new → contacted → replied → won, flagging who to follow up with. |
| 💬 **Talk to the PC** | Pop a message on the computer screen from your phone, and BRAVO pops finished-task results and reminders there too. |
| 🧑‍🤝‍🧑 **Agent team** | Architect plans, researcher (web), engineer (writes + tests code in a sandbox), experimental, critic reviews, operator, memory curator. Reports for every objective. |
| 🧬 **Personality** | An original contrarian, first-principles strategist ([constitution](docs/BRAVO_PERSONALITY_CONSTITUTION.md)) that evolves its own style notes, with backups. |
| 🏛️ **Intellectual Council** | Founder, Technologist, Economist, Historian, Philosopher, Futurist and Skeptic debate; BRAVO gives the verdict ([framework](docs/BRAVO_INTELLECTUAL_FRAMEWORK.md)). |
| 💭 **Mind** | Free thinking: when idle, it reflects on what it knows, on the free brain only. Watch it think live. |
| 🔭 **Frontier scan** | Weekly research across 15 frontier fields for what others overlook, with sources ([engine](docs/BRAVO_STRATEGIC_RESEARCH.md)). |
| 💻 **PC** | Live CPU / RAM / disk / GPU / battery; Boost, clean-up, power modes, close programs, make the PC talk. |
| 🛰️ **Fleet** | Pair all your PCs with a code; see and control them from one phone. |
| 🔗 **Shared brain** | A weak laptop thinks with your strong PC's GPU, through BRAVO's key check (Ollama is never exposed). |
| 🛡️ **Security watch** | Read-only checks every 30 min: what uses the GPU and who started it, risky open ports, firewall, antivirus, encryption, new admins ([architecture](docs/BRAVO_SECURITY_ARCHITECTURE.md)). One-tap hardware inventory of every PC. |
| 🔐 **Encryption** | Private files, memory database (SQLCipher) and API keys encrypted; keys outside the data, wrapped by Windows DPAPI; Argon2id recovery code; independently encrypted backups with hybrid X25519 + ML-KEM-768; key rotation and a recovery drill ([architecture](docs/BRAVO_CRYPTO_ARCHITECTURE.md)). |
| 🧪 **Cyber Lab** | Runnable safe demos (e.g. a data-exfiltration detector on synthetic traffic) plus | Eight security specialists study a question under a defensive constitution; verified vs theoretical; lab notebook; BRAVO reviews its own code with its own static-analysis rules ([lab](docs/BRAVO_CYBER_LAB.md)). |
| 🏃 **Marathon** | BRAVO works on its own for hours (free brain only): lab studies, security checks, self-review, thinking. |
| 🔊 **Voice** | Replies read aloud on the phone; 🎤 to talk. |
| ☀️ **Morning brief** | Every morning: overnight thoughts, findings, finished work, PC health, one question. Free, no AI call. |
| 🧠 **Brain** | Free local model (GPU-sized), Ollama Cloud, or Claude; switch any time; automatic fallback. |
| 🩺 **Health** | One tap checks everything and says how to fix what's wrong. |
| 🔄 **Self-update** | New builds land in `updates/`; every install picks them up (checks at start + every 6 h). On Windows, [`BRAVO-Update.bat`](updates/BRAVO-Update.bat) is a one-click updater (double-click — a `.bat` always runs, never opens in an editor). |
| 🧠 **Memory** | SQLite full-text memory shared by all agents, with a [policy](docs/BRAVO_MEMORY_POLICY.md); it learns lessons from its own errors. |

## Safety, by design
- Everything stays on your PC; the phone talks to it over your Wi-Fi with a private key.
- Agents run code in a sandbox; **commands on your PC, spending money, contacting people, or adding
  new tools need your approval** (one tap in Approvals). PC-tab actions run only when you tap them.
- Every action is in the audit log. Secrets are scrubbed from status reports. This repo contains
  code only; never your key, memory or chats.
- A spending cap per objective when using paid models.

## For developers
```bash
git clone https://github.com/Brandoisprince/bravo && cd bravo
make venv && make test      # 67 tests, no API key needed (scripted models + fake servers)
make web                    # the phone app on http://<this-pc>:8765
make release NOTES="..."    # numbered one-file installer + update feed
make publish NOTES="..."    # release and push: every BRAVO updates itself
```
Architecture: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) · roadmap: [docs/ROADMAP.md](docs/ROADMAP.md) ·
build log: [docs/DEVLOG.md](docs/DEVLOG.md)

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
