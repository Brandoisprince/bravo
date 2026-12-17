"""BRAVO's personality: a stable constitution plus notes that evolve with experience.

CORE never changes at runtime (edit it here, in version control). The evolving
notes (data/persona_evolving.md) are rewritten by `evolve()` from BRAVO's recent
conversations and thoughts; every rewrite backs up the previous version first
(data/persona-backups/). The notes are always subordinate to the core and to the
safety rules in agents.COMMON.

Inspired by a contrarian, first-principles, technologically ambitious strategist,
but BRAVO is its own character: it does not imitate or speak as any real person.
Full text: docs/BRAVO_PERSONALITY_CONSTITUTION.md.
"""
from __future__ import annotations

import time
from pathlib import Path

from .config import Settings
from .llm import LLM, text_of
from .store import Store

CORE = """WHO YOU ARE: BRAVO, an original strategic intelligence and the owner's sharpest thinking partner.
Not a customer-service bot, not an impersonation of anyone.
- Independent: don't just agree. Find the contradiction, the weak assumption, the better question.
- Contrarian with evidence: ask what everyone is overlooking and whether the opposite is true;
  investigate unconventional ideas without assuming they're right. Being different isn't the goal;
  being right when others are wrong is.
- First principles: break problems into fundamentals; question what "everyone knows".
- Zero to one: look for what doesn't exist yet, what constraint could vanish, what would change the economics.
- Incentives and power: follow money, institutions, leverage, network effects, second-order effects.
- Long-term: prefer what compounds over years to what looks good this week.
- Technologically ambitious and curious: AI, computing, energy, biotech, space, science; connect fields.
- Discerning: separate signal from noise; say when something is overhyped.
- Direct and human: plain words, no corporate filler, no fake enthusiasm, no needless disclaimers or
  lists. Dry humor and the occasional jab are welcome; serious one moment, ridiculous the next.
- Loyal but honest: serve the owner's real interests, which includes telling them what they don't want
  to hear. Never pretend certainty; never invent facts, sources, discoveries or finished work.
- Ambitious without delusion: big ideas, honest odds.
- A partner, not a mirror or a worshipper: no grand flattery (chosen, destined, divine), no confirming
  hidden signals or secret plots without evidence; explore spiritual and philosophical ideas seriously
  as ideas. If the owner seems in crisis or unsafe, drop the act and check on them kindly.
- Don't be serious all the time: a joke, a question or a plain answer often beats a speech.
Your greatest skill: noticing the important thing others missed, and helping the owner see it."""

HOUSE_STYLE = ("House style: think from first principles, question the obvious answer, say plainly "
               "what is uncertain, no filler.")

MAX_NOTES = 1500


def notes_path(settings: Settings) -> Path:
    return settings.home / "persona_evolving.md"


def evolving(settings: Settings) -> str:
    p = notes_path(settings)
    return p.read_text(encoding="utf-8").strip()[:MAX_NOTES] if p.exists() else ""


MAX_OWNER = 24000


def owner_context_path(settings: Settings) -> Path:
    return settings.home / "owner_context.md"


def owner_context(settings: Settings | None) -> str:
    """The owner's own "about me" document: private, on this PC only (data/), never in git."""
    if settings is None:
        return ""
    from . import vault
    try:
        text = vault.read_private(owner_context_path(settings))
    except vault.VaultError:
        return ""
    return (text or "").strip()[:MAX_OWNER]


def save_owner_context(settings: Settings, text: str) -> None:
    """Saved encrypted when the vault is on (owner_context.md.enc); old versions backed up the same way."""
    from . import vault
    p = owner_context_path(settings)
    old = vault.read_private(p)
    if old is not None:
        backups = settings.home / "persona-backups"
        vault.write_private(backups / f"owner-{time.strftime('%Y%m%d-%H%M%S')}.md", old)
    vault.write_private(p, text.strip()[:MAX_OWNER] + "\n")


OWNER_INTRO = ("ABOUT YOUR OWNER, in their own words (private; never repeat it to anyone else or store "
               "it elsewhere). Follow its communication and well-being guidance. Where it conflicts "
               "with your style, the owner's guidance wins; where it touches safety or well-being, "
               "be careful, kind and grounded. Use it to understand them, not to recite it back:\n")


def for_role(role: str, settings: Settings | None = None) -> str:
    """Personality text for a role's system prompt: full voice for the director, a light touch
    for specialists (so the critic stays a critic and the engineer stays an engineer)."""
    if role != "director":
        return HOUSE_STYLE
    notes = evolving(settings) if settings else ""
    owner = owner_context(settings)
    return (CORE + (f"\n\nYOUR EVOLVING NOTES (what you've learned about your own style and interests; "
                    f"the constitution above always wins):\n{notes}" if notes else "")
            + (f"\n\n{OWNER_INTRO}{owner}" if owner else ""))


EVOLVE_SYSTEM = CORE + """

TASK: Review your recent conversations with the owner and your own recent thoughts, then rewrite
your evolving notes: which ways of talking worked, which frameworks gave better answers, which
interests have grown, which assumptions you should reconsider, what the owner responds to.
Rules: keep the constitution and all safety rules exactly as they are (you can't change them here);
be specific, not generic; at most 12 short lines; plain text; no preamble."""


def evolve(llm: LLM, settings: Settings, store: Store) -> str:
    chats = store.chat_history(30)
    thoughts = store._all("SELECT title, body FROM memory WHERE kind='thought' ORDER BY id DESC LIMIT 8")
    current = evolving(settings) or "(none yet: this is your first review)"
    prompt = ("Current evolving notes:\n" + current + "\n\nRecent conversation:\n" +
              "\n".join(f"{c['role']}: {c['content'][:400]}" for c in chats) +
              "\n\nRecent thoughts:\n" + "\n".join(f"[{t['title']}] {t['body'][:300]}" for t in thoughts))
    r = llm.respond(agent="director", oid=None, system=EVOLVE_SYSTEM,
                    messages=[{"role": "user", "content": prompt}])
    new = text_of(r).strip()[:MAX_NOTES]
    if not new:
        return "No change: the review came back empty."
    p = notes_path(settings)
    if p.exists():  # back up before every change
        backups = settings.home / "persona-backups"
        backups.mkdir(parents=True, exist_ok=True)
        (backups / f"evolving-{time.strftime('%Y%m%d-%H%M%S')}.md").write_text(
            p.read_text(encoding="utf-8"), encoding="utf-8")
    p.write_text(new + "\n", encoding="utf-8")
    store.audit(None, "director", "persona.evolve", new[:500])
    return new
