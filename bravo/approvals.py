"""Owner decisions on gated actions, including ones queued while away."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from . import tools as toolbox
from .config import Settings
from .store import Store


def interactive_approver(store: Store, oid: int | None, ask=input, out=print) -> toolbox.Approver:
    """Foreground mode: ask the owner on the terminal, right now."""
    def approve(agent: str, action: str, payload: dict, reason: str) -> bool | None:
        aid = store.request_approval(oid, agent, action, payload, reason)
        out(f"\n  ⚠ {agent} requests approval #{aid}: {action}")
        for k, v in payload.items():
            out(f"      {k}: {str(v)[:500]}")
        try:
            answer = ask("    approve? [y/N/later] ").strip().lower()
        except EOFError:
            answer = "later"
        if answer == "later":
            return None
        ok = answer in ("y", "yes")
        store.decide(aid, ok)
        return ok
    return approve


def apply_decision(settings: Settings, store: Store, aid: int, approved: bool) -> str:
    """Record a later decision; approved actions are carried out now."""
    a = store.approval(aid)
    if a is None:
        return f"No approval #{aid}."
    if a["status"] != "pending":
        return f"Approval #{aid} is already {a['status']}."
    store.decide(aid, approved)
    if not approved:
        return f"Denied #{aid}."
    payload = json.loads(a["payload"])
    if a["action"] == "shell":
        ctx = toolbox.ToolContext(settings, store, a["objective_id"], a["agent"],
                                  lambda *_: True)
        result = toolbox.shell(ctx, payload)
        store.remember("note", f"Result of approved command #{aid}",
                       f"$ {payload['command']}\n{result[:4000]}", "approval,shell",
                       source="operator", oid=a["objective_id"])
        return f"Approved #{aid} and ran it:\n{result}"
    if a["action"] == "promote_tool":
        src = Path(payload["path"])
        dst = settings.home / "toolsmith" / "active" / payload["name"]
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst)
        store.remember("decision", f"Tool promoted: {payload['name']}",
                       f"{a['reason']}\nLocation: {dst}", "toolsmith", source="owner")
        return f"Approved #{aid}: tool '{payload['name']}' promoted to {dst}"
    return f"Approved #{aid} ({a['action']})."
