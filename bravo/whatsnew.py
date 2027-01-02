"""'What's new?' — the last few builds in one line each, read from CHANGELOG.md (shipped with every install)."""
from __future__ import annotations

import re
from pathlib import Path

CHANGELOG = Path(__file__).resolve().parents[1] / "CHANGELOG.md"
_ASK = re.compile(r"^(?:hey |ok |okay )?(?:bravo[, ]+)?(?:what'?s new(?: in bravo| with you| today)?|what(?:'?s| has| have you)? "
                  r"changed(?: lately| recently)?|what did you (?:change|fix|improve|add)(?: lately| recently| today)?|"
                  r"any (?:updates|new features|improvements)|(?:show me )?(?:the )?(?:recent )?(?:changes|updates|"
                  r"changelog|release notes)|what(?:'?s| is) the latest(?: update| build)?)\??$")


def _one_line(entry: str) -> str:
    """'Build 189' entry → its first bullet's first sentence; old '## 95 — Title' entries → the title."""
    head, _, rest = entry.partition("\n")
    m = re.match(r"## \d+(?:[–-]\d+)? — (.+)", head)
    if m:
        return m.group(1).strip()
    lines = rest.splitlines()
    i = next((k for k, ln in enumerate(lines) if ln.startswith("- ")), None)
    bullet = lines[i][2:].strip() if i is not None else rest.strip()
    if bullet.endswith(":") and i is not None:  # "- Leads by chat:" with sub-bullets → "Leads by chat: <first one>"
        sub = next((ln.strip()[2:].strip() for ln in lines[i + 1:] if ln.strip().startswith("- ")), "")
        bullet = f"{bullet} {sub}".strip()
    bullet = re.sub(r"^Fixed(?: \(safety\))?:\s*", "Fixed: ", bullet)
    better = _lead_with_now(bullet)
    if better:
        return (better[:157] + "…") if len(better) > 160 else better.rstrip(".")
    cut = re.split(r"(?<=[.!?])\s|\s—\s", bullet, maxsplit=1)[0]
    return (cut[:157] + "…") if len(cut) > 160 else cut.rstrip(".")


_OLD = re.compile(r"went to the AI|\bcouldn'?t\b|\bwas wrongly\b|\bsaid there was\b|\banswered “|\bused to\b")


def _lead_with_now(bullet: str) -> str:
    """Build 454: an entry that opens with the OLD behaviour ("… went to the AI") said, in "what's new", that the
    feature was broken. Lead with what it does now: "“Anything I should know?” / “fill me in” → now they give …"."""
    sents = re.split(r"(?<=[.!?”)])\s+(?=[A-Z“(])", bullet)
    first = sents[0]
    dash = re.search(r"\s—\s(now\b.+)$", first)  # "… went to the AI — now they move it."
    if dash:
        first, sents = first[:dash.start()], [first[:dash.start()], dash.group(1)[:1].upper() + dash.group(1)[1:]] + sents[1:]
    if len(sents) < 2 or not _OLD.search(first):
        return ""
    now_s = next((x for x in sents[1:] if re.match(r"Now\b", x) or re.search(r"\bnow\b", x)), "")
    if not now_s:
        return ""
    body = re.sub(r"^Now[:,]?\s*", "", now_s).strip()
    body = body if re.search(r"\bnow\b", body) else "now " + body[:1].lower() + body[1:] if not body.startswith("“") else body
    m = re.match(r"(.{3,55}?): ", first)
    topic = m.group(1) + ": " if m else ""
    qs = re.findall(r"“[^”]{1,40}”", first[m.end():] if m else first)[:2]
    if not body.startswith("“"):
        body = body[:1].lower() + body[1:]
    said = " / ".join(qs)
    return f"{topic}{said} → {body}" if said else f"{topic}{body[:1].upper() + body[1:]}"


def recent(n: int = 8, path: Path | None = None) -> list[tuple[int, str]]:
    """[(build, one line), …] newest first. Never raises."""
    try:
        text = (path or CHANGELOG).read_text(encoding="utf-8")
    except Exception:  # noqa: BLE001
        return []
    out: list[tuple[int, str]] = []
    for entry in re.split(r"(?m)^(?=## )", text):
        m = re.match(r"## (?:Build )?(\d+)", entry)
        if m:
            out.append((int(m.group(1)), _one_line(entry.strip())))
    out.sort(key=lambda x: -x[0])
    return out[:n]


def answer(text: str) -> str:
    t = re.sub(r"\s+", " ", (text or "").lower().replace("’", "'").strip()).rstrip(".!")
    if not _ASK.match(t):
        return ""
    items = recent(8)
    if not items:
        return "🆕 I couldn't read my change list right now."
    lines = "\n".join(f"• {b}: {line}" for b, line in items)
    return f"🆕 The latest {len(items)} builds (newest first):\n{lines}\nThe full list is in the 📰 Brief tab → 🆕 What's new."
