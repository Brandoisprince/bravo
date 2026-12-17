"""Lab kit: working, safe defensive demonstrations on SYNTHETIC data only.

Answers the docs' "don't just produce essays, build working safe demonstrations." Everything
here generates its own fictional data and analyses it: no real network traffic, no real files,
no private data, nothing that touches another machine. These are detectors (blue-team), the
defensive half of the research: they show how suspicious patterns are *found*, not how to do them.

Demos:
- exfil: synthetic network flows with a planted beaconing C2 channel and a DNS-tunnel upload;
  detectors flag beaconing (regular intervals), data spikes, rare destinations and tunnel-like
  domain names, each with the reasoning a defender would use.
"""
from __future__ import annotations

import math
import random
import statistics
from dataclasses import dataclass, field


@dataclass
class Flow:
    """One fictional outbound connection (synthetic; not captured from any real network)."""
    t: float            # seconds since the window started
    dst: str            # destination host (made up)
    proto: str          # "https" / "dns" / "http"
    out_bytes: int      # bytes sent out
    query: str = ""     # for DNS: the (synthetic) name looked up


@dataclass
class Finding:
    rule: str
    severity: str       # high / medium / low
    dst: str
    detail: str
    teaches: str        # the defensive idea it demonstrates


COMMON = ["cdn.example-news.test", "api.weather.test", "maps.example.test", "mail.example.test",
          "updates.example-os.test", "chat.example.test", "video.example-stream.test"]


def _entropy(s: str) -> float:
    s = s.replace(".", "")
    if not s:
        return 0.0
    counts = {c: s.count(c) for c in set(s)}
    return -sum((n / len(s)) * math.log2(n / len(s)) for n in counts.values())


def synth_netflow(seed: int = 7, minutes: int = 60) -> list[Flow]:
    """A fictional hour of outbound traffic: ordinary browsing + two planted bad patterns."""
    r = random.Random(seed)
    flows: list[Flow] = []
    span = minutes * 60
    # 1) ordinary browsing: bursty, varied destinations, small uploads
    for _ in range(240):
        flows.append(Flow(round(r.uniform(0, span), 1), r.choice(COMMON), "https",
                          r.randint(200, 4000)))
    # 2) planted: beaconing to a command server every ~30s, tiny constant uploads
    for i in range(span // 30):
        flows.append(Flow(round(i * 30 + r.uniform(-1.5, 1.5), 1), "sync.cdn-metrics.test", "https",
                          512 + r.randint(-8, 8)))
    # 3) planted: slow data theft disguised as DNS lookups (long random subdomains)
    for i in range(60):
        label = "".join(r.choice("abcdefghijklmnopqrstuvwxyz0123456789") for _ in range(28))
        flows.append(Flow(round(r.uniform(0, span), 1), "lookup.exfil-proxy.test", "dns",
                          40 + len(label), query=f"{label}.lookup.exfil-proxy.test"))
    flows.sort(key=lambda f: f.t)
    return flows


def detect_exfil(flows: list[Flow]) -> list[Finding]:
    found: list[Finding] = []
    by_dst: dict[str, list[Flow]] = {}
    for f in flows:
        by_dst.setdefault(f.dst, []).append(f)
    total = len(flows)

    for dst, fs in by_dst.items():
        times = sorted(f.t for f in fs)
        # beaconing: many connections at a near-constant interval (classic C2 heartbeat)
        if len(times) >= 8:
            gaps = [b - a for a, b in zip(times, times[1:]) if b - a > 0]
            if gaps and statistics.mean(gaps) > 0:
                jitter = statistics.pstdev(gaps) / statistics.mean(gaps)
                if jitter < 0.15:
                    found.append(Finding("beaconing", "high", dst,
                                         f"{len(times)} connections every ~{statistics.mean(gaps):.0f}s (jitter {jitter:.0%})",
                                         "Human browsing is bursty; a steady heartbeat suggests automated command-and-control."))
        # DNS tunnelling: many lookups with long, high-entropy names under one domain
        dns = [f for f in fs if f.proto == "dns" and f.query]
        if len(dns) >= 10:
            avg_len = statistics.mean(len(f.query.split(".")[0]) for f in dns)
            avg_ent = statistics.mean(_entropy(f.query.split(".")[0]) for f in dns)
            if avg_len > 20 and avg_ent > 3.5:
                found.append(Finding("dns-tunnel", "high", dst,
                                     f"{len(dns)} DNS lookups, avg label {avg_len:.0f} chars, entropy {avg_ent:.1f}",
                                     "DNS is meant for short names; long random subdomains can smuggle data out as 'lookups'."))
        # rare destination carrying real volume
        share = len(fs) / total
        out = sum(f.out_bytes for f in fs)
        if share < 0.03 and out > 20_000 and dst not in COMMON:
            found.append(Finding("rare-destination", "medium", dst,
                                 f"only {share:.1%} of connections but {out/1000:.0f} KB sent out",
                                 "A destination you rarely talk to but send a lot to is worth a second look."))
    order = {"high": 0, "medium": 1, "low": 2}
    return sorted(found, key=lambda f: (order[f.severity], f.dst))


def exfil_demo(seed: int = 7) -> dict:
    flows = synth_netflow(seed)
    findings = detect_exfil(flows)
    return {"flows": len(flows), "destinations": len({f.dst for f in flows}), "findings": findings}


def exfil_report(seed: int = 7) -> str:
    d = exfil_demo(seed)
    lines = ["🧪 SAFE DEMO — data-exfiltration detection (synthetic data; nothing real touched)",
             f"Generated {d['flows']} fictional outbound flows across {d['destinations']} destinations, then ran "
             "blue-team detectors over them.", ""]
    if not d["findings"]:
        lines.append("No suspicious patterns — try another seed.")
    for f in d["findings"]:
        icon = "❌" if f.severity == "high" else "⚠️"
        lines += [f"{icon} {f.rule} — {f.dst}", f"   What: {f.detail}", f"   Why it matters: {f.teaches}", ""]
    lines += ["How to use this at home: these same ideas power real defenses — watch for steady",
              "'heartbeat' connections, long random DNS names, and rare destinations you send a lot to.",
              "Defences: DNS filtering, egress firewall rules, and alerting on beaconing.",
              "Limits: synthetic data and simple thresholds; real tools add baselines and allow-lists."]
    return "\n".join(lines)


DEMOS: dict[str, tuple[str, str]] = {
    "exfil": ("Data-exfiltration detector", "Find beaconing, DNS tunnelling and rare destinations in synthetic traffic"),
}


def run_demo(name: str, seed: int = 7) -> str:
    if name not in DEMOS:
        return f"Unknown demo '{name}'. Available: {', '.join(DEMOS)}"
    return {"exfil": exfil_report}[name](seed)
