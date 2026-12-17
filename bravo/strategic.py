"""Strategic research engine: frontier scans across the fields that matter.

A scan is a normal team objective (researcher + critic + memory), so it uses the
same tools, approvals, budget and reports as any other work. "Weekly" adds a
schedule that runs while BRAVO is on. See docs/BRAVO_STRATEGIC_RESEARCH.md.
"""
from __future__ import annotations

AREAS = [
    "artificial intelligence", "robotics", "semiconductors", "biotechnology", "energy",
    "aerospace", "defense technology", "financial infrastructure", "computing", "neuroscience",
    "mathematics", "scientific research", "emerging industries",
    "geopolitical and technological competition", "unconventional software architectures",
]

SCHEDULE_NAME = "frontier-scan"
WEEK_MINUTES = 7 * 24 * 60


def scan_objective(area: str = "") -> str:
    focus = (f"Focus area: {area}." if area.strip()
             else "Pick the 3 areas from this list where something genuinely important seems to be "
                  "happening right now: " + ", ".join(AREAS) + ".")
    return (
        "Frontier scan. " + focus + " Look past the popular headlines: obscure companies, research "
        "projects, papers, patents, technical breakthroughs, unusual developments. Pick the 3 most "
        "important findings. For each, report: what happened; why it matters; the underlying "
        "technology; what most people misunderstand about it; what could happen next; what "
        "opportunity it creates for the owner; and the evidence, with links. Label every claim "
        "SOURCED (with link) or SPECULATIVE; never invent sources. Save each finding to memory as "
        "a 'discovery'. End with one contrarian take: something important few people agree with.")
