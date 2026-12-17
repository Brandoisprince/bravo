# BRAVO Cyber Lab: defensive security research

**Purpose:** understand how computer systems work, fail and can be made stronger. This is a
research and defense system, not an intrusion platform. The goal is not to imitate a hacker.

## What exists (build 39)

| Spec item | In BRAVO |
|---|---|
| Specialist agents | Eight lenses in `bravo/cyberlab.py`: Architect, Reverse Engineer, Vulnerability Researcher, Cryptographer, Malware Analyst, Red Team Simulator, Blue Team Engineer, Critical Reviewer (last: sorts claims into VERIFIED / THEORETICAL). One model playing roles, said plainly. |
| Security constitution | In every lens's prompt, above any request: defensive only; no attacks on anything not authorized; no deployable malware, working exploits for real software, credential theft, persistence, evasion or spreading code; no changing its own permissions; secrets kept out of reports. |
| Authorization | Owner-maintained list of test systems (Mind → Cyber Lab → Authorized test systems). Empty by default, so everything stays theoretical or sandboxed. Changes are audited. |
| Experiment record | Append-only lab notebook `data/lab/experiments.jsonl` + each report in memory, searchable. |
| Isolated environment | BRAVO's sandbox: no network, read-only, resource-capped (Docker when available). |
| Self-improvement | `bravo/selfcheck.py`: syntax-tree static-analysis rules (shell injection, eval, pickle, TLS off, unsafe yaml, os.system, mktemp, hard-coded secrets, weak hashes, non-crypto randomness). BRAVO's own code must pass it in the test suite; documented exceptions only (`# selfcheck: allow Bx <reason>`). Changes ship only through version control, tests and the signed update feed. |
| Continuous study | Marathon mode: curriculum of defensive topics, rotating; self-review; security watch; free thinking. Free brain only. |
| Benchmarks | Not yet. Next: a fixed question set with known answers (e.g. from public CWE/CAPEC descriptions) scored each build. |

## What doesn't exist, and why

- **Disposable VMs, snapshots, live malware detonation, network traffic simulation:** these
  need Hyper-V/VirtualBox on a dedicated machine with a separate network. That's a hardware and
  network change (security architecture phase 5), not something to start on a family PC that
  others use. Until then: static analysis, sandboxed synthetic code, published research.
- **Real malware samples:** not downloaded or stored by BRAVO. Analysis works from published
  reports and indicators.
- **Scanning or testing other people's systems:** never, whatever the instruction.

## Safe demos (working code, not essays)

`bravo/labkit.py` runs real detectors on data it generates itself — no real network, no real
files, no private data. Mind → Cyber Lab → tap a demo.

| Demo | Shows | Covers (from the docs) |
|---|---|---|
| Worm spread & containment | Models how malware spreads through a network (SIR epidemic maths) and how patching + segmentation collapse it from 100% to ~11% infected | Domain 3 / worm propagation |
| Data-exfiltration detector | Flags beaconing (steady C2 heartbeat), DNS tunnelling (long high-entropy subdomains) and rare high-volume destinations in synthetic traffic, each with the defensive reasoning | Module 5 / Domain 8 |

More demos (synthetic malware behaviour graph, Wi-Fi config auditor, packet-anomaly view) are
planned the same way: inert, synthetic, defensive. Live VMs and real captures wait for a
dedicated lab machine (security architecture phase 5).

## Use it

- Mind tab → 🧪 Cyber Lab → type a question → Study. Progress shows in Chat.
- Mind tab → 🏃 Marathon → 6 hours → Start. Or on the PC: double-click **BRAVO Marathon 6 hours**,
  or run `bravo marathon --hours 6` (`--stop` to end it).
