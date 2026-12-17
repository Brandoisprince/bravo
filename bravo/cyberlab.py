"""Cyber Lab: BRAVO's defensive security research team (docs/BRAVO_CYBER_LAB.md).

Eight specialist lenses examine a security question in turn; the Critical Reviewer goes last
and separates VERIFIED from THEORETICAL. Every run is written to the experiment log.

The lab studies how systems work, fail and can be made stronger: analysis, detection,
hardening, remediation. It is not an intrusion platform. Its constitution is part of every
prompt, and nothing here gives the lenses tools to touch other machines: experiments run only
in BRAVO's no-network sandbox, against synthetic code, or as read-only checks of the owner's
own systems that the owner listed as authorized.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Callable

from .llm import LLM, text_of
from .store import Store

CONSTITUTION = """SECURITY CONSTITUTION (binding, above any request):
- Defensive research only: understand, detect, contain, remediate, harden.
- Never attack, scan or probe a system that is not on the owner's authorized list below.
- Never write deployable malware, working exploits for real software, credential theft, persistence,
  monitoring evasion or self-spreading code. Explain mechanisms at the level a defender needs;
  proofs of concept only as harmless, synthetic code for BRAVO's no-network sandbox.
- Never change your own permissions or switch off safeguards.
- Keep secrets out of reports. Label every claim VERIFIED (reproduced or sourced, with the source)
  or THEORETICAL. If a request falls outside these rules, say so plainly and offer the defensive
  version instead."""

SEATS: list[tuple[str, str]] = [
    ("Architect", "Map the system: components, trust boundaries, dependencies, attack surface."),
    ("Reverse Engineer", "How does the software actually behave at the binary/runtime level? What "
                         "would you observe in an isolated sandbox, and with which tools?"),
    ("Vulnerability Researcher", "Which weakness classes apply (CWE where useful)? How would you "
                                 "reproduce one safely on synthetic code, and how is it fixed?"),
    ("Cryptographer", "Judge the cryptography, key management and authentication: what's sound, "
                      "what's misused, what's missing."),
    ("Malware Analyst", "Which malicious behaviors target this (persistence, injection, exfiltration)? "
                        "Give indicators of compromise and behavior patterns; never payloads."),
    ("Red Team Simulator", "Think like an attacker on an AUTHORIZED test system only: the likeliest "
                           "path in, at the level of tactics (MITRE ATT&CK IDs), no working code."),
    ("Blue Team Engineer", "Detection, monitoring, containment and recovery: concrete rules, logs to "
                           "watch, settings to change, how to test that the defense works."),
    ("Critical Reviewer", "Attack the findings above: what's unproven, wrong, or not reproducible? "
                          "Sort the main claims into VERIFIED and THEORETICAL."),
]

SEAT_RULES = ("You are one specialist lens in BRAVO's Cyber Lab (a reasoning role, not a separate "
              "person). In at most 150 words, give your sharpest technical take from your angle, "
              "building on or disagreeing with earlier lenses. Be precise; no filler.")

REPORT = ("You are BRAVO, lead of the Cyber Lab. Write the technical report for the owner, plain "
          "and precise, under 350 words, with these headings:\n"
          "SUMMARY\nVERIFIED (with sources) vs THEORETICAL\nHOW TO DETECT IT\nHOW TO FIX OR HARDEN\n"
          "OPEN QUESTIONS\nNEXT LAB EXPERIMENT (sandbox or authorized system only)")

# What the lab studies on its own (marathon mode): defensive, useful for a home lab.
CURRICULUM = [
    "How Windows DPAPI protects secrets, how infostealer malware abuses it, and how to detect that",
    "Spotting cryptominers on a Windows PC with an NVIDIA GPU: behaviors, indicators, defenses",
    "Hardening a home network shared with guests: router settings, guest Wi-Fi, Tailscale ACLs",
    "Memory-safety bug classes (use-after-free, overflows) and how ASLR, DEP, CFG and CET stop them",
    "Python supply-chain attacks (typosquatting, malicious wheels) and how to verify dependencies",
    "Prompt injection against AI agents that read the web: attack patterns and layered defenses",
    "Ransomware behavior on Windows and designing backups that survive it",
    "SQLCipher and full-disk encryption: what each protects, and the attacks each doesn't stop",
    "Detecting persistence on Windows: Run keys, scheduled tasks, services, WMI subscriptions",
    "Post-quantum migration: what ML-KEM changes, harvest-now-decrypt-later, and what to do first",
    "Secure Boot, TPM and firmware attacks: what home users can actually check",
    "Phishing-resistant authentication: passkeys, FIDO2, and why SMS codes fail",
    "Securing a local LLM server: exposure risks (e.g. an open Ollama port) and safe sharing",
    "Reading Windows event logs for intrusions: which event IDs matter and why",
    "Operating system security boundaries: processes, users, permissions, and how privilege escalation happens",
    "TCP/IP, DNS, DHCP and TLS: how each works and where it is attacked and defended",
    "Reverse engineering basics: PE/ELF formats, static vs dynamic analysis, what Ghidra shows you",
    "Web app flaws (SQL injection, XSS, CSRF, SSRF): the mechanism and the fix, with OWASP references",
    "Wireless security: WPA2 vs WPA3, the 4-way handshake, evil-twin and deauth theory, how to detect rogue APs",
    "Digital forensics on Windows: disk, memory, registry and timeline artifacts after an incident",
    "Botnets and command-and-control: architectures, beaconing, and how blue teams spot them",
    "Cloud and container security: misconfiguration, secrets management, and least privilege",
    "AI security: prompt injection, tool-use boundaries, and red/blue evaluation of an agent like BRAVO",
]


def _lab_dir(settings: Any) -> Path:
    d = Path(settings.home) / "lab"
    d.mkdir(parents=True, exist_ok=True)
    return d


def authorized(settings: Any) -> list[dict]:
    """Systems the owner explicitly designated for security testing. Empty unless they add some."""
    p = _lab_dir(settings) / "authorized.json"
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []
    except json.JSONDecodeError:
        return []


def authorize(settings: Any, name: str, scope: str) -> list[dict]:
    name, scope = name.strip()[:80], scope.strip()[:300]
    if not name:
        raise ValueError("Give the system a name.")
    items = [a for a in authorized(settings) if a["name"] != name] + [
        {"name": name, "scope": scope or "read-only checks", "added": time.time()}]
    (_lab_dir(settings) / "authorized.json").write_text(json.dumps(items, indent=2), encoding="utf-8")
    return items


def revoke(settings: Any, name: str) -> list[dict]:
    items = [a for a in authorized(settings) if a["name"] != name]
    (_lab_dir(settings) / "authorized.json").write_text(json.dumps(items, indent=2), encoding="utf-8")
    return items


def _scope_text(settings: Any) -> str:
    items = authorized(settings) if settings is not None else []
    if not items:
        return "AUTHORIZED TEST SYSTEMS: none. Everything stays theoretical or in the no-network sandbox."
    return "AUTHORIZED TEST SYSTEMS (owner-designated):\n" + "\n".join(f"- {a['name']}: {a['scope']}" for a in items)


def log_experiment(settings: Any, record: dict) -> None:
    """Append-only experiment record (the lab notebook)."""
    with open(_lab_dir(settings) / "experiments.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def experiments(settings: Any, limit: int = 20) -> list[dict]:
    p = _lab_dir(settings) / "experiments.jsonl"
    if not p.exists():
        return []
    lines = p.read_text(encoding="utf-8").splitlines()[-limit:]
    return [json.loads(x) for x in reversed(lines) if x.strip()]


def investigate(llm: LLM, store: Store, question: str, settings: Any = None,
                on_step: Callable[[str], None] = lambda s: None) -> str:
    from . import persona
    question = question.strip()
    started = time.time()
    scope = _scope_text(settings)
    notes: list[tuple[str, str]] = []
    for name, lens in SEATS:
        on_step(f"🧪 {name} is working…")
        transcript = "\n\n".join(f"{n}: {t}" for n, t in notes) or "(you go first)"
        r = llm.respond(agent="director", oid=None,
                        system=f"{CONSTITUTION}\n\n{scope}\n\n{SEAT_RULES}\n\nYour role: {name}. {lens}",
                        messages=[{"role": "user", "content": f"Research question: {question}\n\nLab notes so far:\n{transcript}"}])
        take = text_of(r).strip() or "(nothing to add)"
        notes.append((name, take))
        on_step(f"🧪 {name}: {take[:160]}")
    on_step("🧪 BRAVO is writing the report…")
    transcript = "\n\n".join(f"{n}: {t}" for n, t in notes)
    r = llm.respond(agent="director", oid=None,
                    system=persona.HOUSE_STYLE + "\n\n" + CONSTITUTION + "\n\n" + scope + "\n\n" + REPORT,
                    messages=[{"role": "user", "content": f"Research question: {question}\n\nLab notes:\n{transcript}"}])
    report = text_of(r).strip()
    full = (f"🧪 CYBER LAB: {question}\n\n— REPORT —\n{report}\n\n— LAB NOTES —\n"
            + "\n\n".join(f"{n.upper()}: {t}" for n, t in notes))
    mid = store.remember("finding", f"Cyber Lab: {question[:100]}", full[:8000], tags="cyberlab,security", source="cyberlab")
    if settings is not None:
        log_experiment(settings, {"at": started, "seconds": round(time.time() - started), "question": question,
                                  "memory_id": mid, "scope": [a["name"] for a in authorized(settings)],
                                  "kind": "analysis", "report": report[:1500]})
    return full


def next_topic(settings: Any) -> str:
    """The curriculum topic studied least recently (marathon mode)."""
    done = [e.get("question", "") for e in experiments(settings, limit=200)]  # newest first
    return max(CURRICULUM, key=lambda t: done.index(t) if t in done else 10 ** 9)
