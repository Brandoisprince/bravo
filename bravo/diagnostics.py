"""A plain-text status report the owner can copy from the phone and paste to
Claude (or anyone helping), instead of photographing screens.

Secrets are scrubbed: API keys, the web key, and anything that looks like a token.
"""
from __future__ import annotations

import os
import platform
import re
import sys
import time

from . import BUILD
from .config import Settings, has_credentials
from .store import Store

SECRET_PATTERNS = [
    re.compile(r"sk-ant-[A-Za-z0-9_\-]{6,}"),
    re.compile(r"(?i)(api[_-]?key|token|secret|password)(\s*[=:]\s*)\S+"),
    re.compile(r"#key=[A-Za-z0-9_\-]+"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
]


def scrub(text: str, extra: list[str] | None = None) -> str:
    for secret in extra or []:
        if secret:
            text = text.replace(secret, "[hidden]")
    for pat in SECRET_PATTERNS:
        text = pat.sub(lambda m: (m.group(1) + m.group(2) + "[hidden]") if m.lastindex else "[hidden]", text)
    return text


def _tail(path, n: int = 40) -> str:
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        return "\n".join(lines[-n:]) or "(empty)"
    except OSError:
        return "(none)"


def report(settings: Settings, store: Store, health_text: str = "") -> str:
    from . import sandbox, updater
    lines = [
        f"BRAVO status report · build {BUILD} · {time.strftime('%Y-%m-%d %H:%M')}",
        f"system: {platform.system()} {platform.release()} · python {platform.python_version()}"
        f" · {'frozen ' if getattr(sys, 'frozen', False) else ''}{os.cpu_count()} cores",
        f"claude key: {'saved' if has_credentials() else 'none'} · model {settings.model}"
        f" · effort {settings.effort} · budget ${settings.max_usd_per_objective:.2f}",
        f"sandbox: {sandbox.resolve_mode(settings.sandbox, settings.sandbox_image)}"
        f" · update feed: {'on' if updater.feed_url() else 'not set'}"
        f" · auto-update: {os.environ.get('BRAVO_AUTO_UPDATE', 'on')}",
        f"memory entries: {store.memory_count()} · pending approvals: {len(store.approvals())}"
        f" · spend 24h: ${store.spend(since=time.time() - 86400):.2f}",
        "",
    ]
    if health_text:
        lines += ["health check:", health_text, ""]
    from . import reach
    probs = reach.windows_checks()
    lines += ["phone reach: " + ("; ".join(p["problem"] for p in probs) if probs else "no Windows blocks found"), ""]
    lines += ["recent objectives:"]
    objs = store.objectives(8)
    lines += [f"  #{o['id']} [{o['status']}] {o['text'][:80]}"
              + (f"\n      -> {o['result'][:300]}" if o["status"] == "failed" and o["result"] else "")
              for o in objs] or ["  (none)"]
    errors = [e for e in store.audit_log(time.time() - 7 * 86400, 500)
              if e["event"].endswith(".failed")]
    if errors:
        lines += ["", "recent failures:"] + [f"  {e['event']}: {(e['detail'] or '')[:200]}" for e in errors[:8]]
    lines += ["", "--- bravo.log (last lines) ---", _tail(settings.home / "bravo.log"),
              "", "--- update.log (last lines) ---", _tail(settings.home / "update.log", 25)]
    token_file = settings.home / "web_token"
    secrets = [os.environ.get("ANTHROPIC_API_KEY", ""), os.environ.get("ANTHROPIC_AUTH_TOKEN", "")]
    if token_file.exists():
        secrets.append(token_file.read_text(encoding="utf-8").strip())
    return scrub("\n".join(lines), secrets)
