"""Morning briefing: what happened since a point in time, built from the database
(no model call needed, so it costs nothing and can't hallucinate)."""
from __future__ import annotations

import time

from .store import Store


def briefing(store: Store, hours: float = 24) -> str:
    since = time.time() - hours * 3600
    objs = [o for o in store.objectives(200) if o["updated"] >= since]
    done = [o for o in objs if o["status"] == "done"]
    other = [o for o in objs if o["status"] != "done"]
    mem = [e for e in store.audit_log(since, 1000) if e["event"] == "memory.write"]
    lessons = store._all("SELECT title FROM memory WHERE created>=? AND kind='lesson'", since)
    proposals = store._all("SELECT * FROM approvals WHERE created>=? AND action='promote_tool'", since)
    pending = store.approvals("pending")
    spend = store.spend(since=since)

    lines = [f"# BRAVO briefing — last {hours:g}h", ""]
    lines.append("## Completed work")
    lines += [f"- #{o['id']} {o['text'][:120]}  (${o['cost_usd']:.2f})" for o in done] or ["- nothing completed"]
    if other:
        lines += ["", "## Problems / unfinished"]
        lines += [f"- #{o['id']} [{o['status']}] {o['text'][:120]}" for o in other]
    lines += ["", f"## New knowledge ({len(mem)} memory entries)"]
    lines += [f"- {e['detail']}" for e in mem[:15]] or ["- none"]
    if lessons:
        lines += ["", "## Lessons recorded"] + [f"- {r['title']}" for r in lessons]
    if proposals:
        lines += ["", "## Proposed improvements (new tools)"]
        lines += [f"- #{p['id']} {p['reason'][:150]} [{p['status']}]" for p in proposals]
    lines += ["", "## Awaiting your approval"]
    lines += [f"- #{a['id']} {a['agent']} → {a['action']}: {a['payload'][:150]}" for a in pending] or ["- nothing"]
    lines += ["", f"_Model spend in window: ${spend:.2f}_"]
    return "\n".join(lines)
