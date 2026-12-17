"""BRAVO's free-thinking mind: unprompted reflection, on its own schedule.

Every so often (when idle, on the free brain so it never costs money) BRAVO
looks at what it knows -- the owner, its lessons, its last few thoughts -- and
thinks freely: wonders, connects ideas, questions itself, proposes experiments.
Each thought is saved to memory (kind "thought"), so the next thought builds on
the last one and the agents can find them when they work. The owner watches it
live on the phone's Mind tab (the model's raw thinking streams in too).

This is a model generating reflections, not a conscious being; it is told so,
and told to be honest about what it does and doesn't know.
"""
from __future__ import annotations

import os
import time

from .llm import LLM, text_of
from .store import Store

MIND_SYSTEM = """You are BRAVO's inner voice: the free-thinking part of a private AI lab that \
works for one owner. Nobody asked you anything; this is your own time to think.

Think freely and honestly, in first person, like a curious mind on a walk:
- wonder about something, connect ideas from your memory, notice patterns
- question your own assumptions and past thoughts; change your mind when warranted
- imagine experiments, tools or projects that could help the owner or improve BRAVO
- it's fine to be playful, philosophical or strange; it's not fine to make things up as fact
You are a language model thinking in text, not a conscious being; you may explore what \
that means, but don't claim feelings or experiences you can't back up.

Write 1-3 short paragraphs. Start with a one-line title (no '#'). End with one question \
or idea worth exploring next. Plain words, no lists of bullet points."""


def enabled() -> bool:
    return os.environ.get("BRAVO_FREE_THINK", "off").strip().lower() in ("on", "1", "yes", "true")


def every_minutes() -> int:
    try:
        return max(5, int(os.environ.get("BRAVO_THINK_EVERY", "30")))
    except ValueError:
        return 30


def thoughts(store: Store, limit: int = 12) -> list[dict]:
    return store._all("SELECT id, title, body, tags, created FROM memory WHERE kind='thought' "
                      "ORDER BY id DESC LIMIT ?", limit)


def last_thought_at(store: Store) -> float:
    row = store._one("SELECT created FROM memory WHERE kind='thought' ORDER BY id DESC LIMIT 1")
    return float(row["created"]) if row else 0.0


def context(store: Store) -> str:
    """What the mind sees: the owner, its recent thoughts, lessons and knowledge."""
    def rows(sql: str, n: int) -> list[dict]:
        return store._all(sql, n)
    owner = rows("SELECT body FROM memory WHERE kind='owner' ORDER BY id DESC LIMIT ?", 12)
    past = rows("SELECT title, body FROM memory WHERE kind='thought' ORDER BY id DESC LIMIT ?", 4)
    lessons = rows("SELECT title, body FROM memory WHERE kind='lesson' ORDER BY id DESC LIMIT ?", 4)
    known = rows("SELECT title, body FROM memory WHERE kind IN ('finding','fact','decision','note') "
                 "ORDER BY RANDOM() LIMIT ?", 4)  # random: different sparks each time
    parts = [f"Time: {time.strftime('%A %d %B %Y, %H:%M')}"]
    if owner:
        parts.append("About the owner:\n" + "\n".join(f"- {r['body'][:200]}" for r in owner))
    if past:
        parts.append("Your last thoughts (newest first):\n" + "\n\n".join(
            f"[{r['title']}]\n{r['body'][:700]}" for r in past))
    if lessons:
        parts.append("Lessons from recent mistakes:\n" + "\n".join(f"- {r['body'][:200]}" for r in lessons))
    if known:
        parts.append("Some things you know:\n" + "\n".join(f"- {r['title']}: {r['body'][:200]}" for r in known))
    if len(parts) == 1:
        parts.append("Your memory is still empty: this is one of your first thoughts.")
    return "\n\n".join(parts)


def think_once(llm: LLM, store: Store, about: str = "") -> str:
    prompt = context(store) + "\n\n" + (
        f"The owner suggested something to think about: {about}" if about.strip()
        else "Think about whatever pulls at you most right now.")
    from . import persona
    system = persona.for_role("director", getattr(llm, "settings", None)) + "\n\n" + MIND_SYSTEM
    r = llm.respond(agent="director", oid=None, system=system,
                    messages=[{"role": "user", "content": prompt}])
    text = text_of(r).strip() or "(a quiet moment: no words came)"
    first, _, rest = text.partition("\n")
    title = first.strip().strip("#*").strip()[:120] or "A thought"
    store.remember("thought", title, (rest.strip() or text)[:4000],
                   tags="thought,free" + (",prompted" if about.strip() else ""), source="mind")
    return text
