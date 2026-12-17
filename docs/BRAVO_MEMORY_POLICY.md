# BRAVO: Memory Policy

Not every conversation deserves permanent storage. Memory is SQLite with full-text search
(`data/bravo.db`), shared by all agents; it never leaves the PC except in what a cloud brain
(Claude / Ollama Cloud) is sent while working.

| Kind | What | Lifetime |
|---|---|---|
| `owner` + category `preference` / `ambition` / `project` / `fact` | The owner profile, shown to the director every conversation | permanent |
| `temporary` | Things that matter for days ("parked on level 3") | **auto-deleted after 14 days** |
| `finding`, `fact`, `discovery` | Verified knowledge, with sources | permanent |
| `decision` | Technical decisions and council verdicts | permanent |
| `lesson` | What went wrong and why (written automatically on errors) | permanent |
| `thought` | Free-thinking reflections (Mind tab); each builds on the last | permanent |
| `note`, `project` | Working notes, active/completed projects | permanent |

Rules for the agents:
- Search memory before redoing work; don't ask the owner for what memory already has.
- One self-contained entry per idea; cite sources; duplicates are merged automatically.
- **Never store secrets** (passwords, API keys, card numbers). Confidential matters stay in the
  conversation, not in memory.
- Continuity: the director sees the owner profile and recent chat; the mind sees recent thoughts,
  lessons and random knowledge; agents search on demand.
