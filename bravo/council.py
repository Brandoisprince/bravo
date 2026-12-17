"""The Intellectual Council: seven analytical perspectives debate a question, then BRAVO
synthesizes a verdict.

Seats speak in order and each sees what was said before (so it is a debate, not
seven monologues). The Skeptic goes last and attacks the others. These are
reasoning lenses run by the same model, not separate minds, and they say so.
"""
from __future__ import annotations

from typing import Callable

from .llm import LLM, text_of
from .store import Store

SEATS: list[tuple[str, str]] = [
    ("Founder", "You look for opportunities, unconventional business models, and what could be built "
                "from zero to one. What would you start, and why now?"),
    ("Technologist", "You judge technical feasibility: what works today, what is a research problem, "
                     "what capability is missing, what the real constraints are."),
    ("Economist", "You follow incentives, capital, competition, market structure, who pays and who wins."),
    ("Historian", "You find the historical patterns and precedents; how similar bets played out before."),
    ("Philosopher", "You examine the hidden assumptions and the concepts everyone is using loosely."),
    ("Futurist", "You trace the long-term trajectory: 5-20 years out, second-order effects, what compounds."),
    ("Skeptic", "You attack the strongest claims made above: what's wrong, unproven, overhyped or "
                "self-serving. Be specific; name the weakest argument."),
]

SEAT_RULES = ("You are one seat on BRAVO's Intellectual Council: an analytical lens, not a separate "
              "person. In at most 120 words, give your sharpest take on the question from your angle. "
              "React to earlier seats where useful (agree, disagree, build). Mark guesses as guesses. "
              "No preamble, no lists unless essential.")

SYNTHESIS = ("You are BRAVO, chairing your Intellectual Council. Read the debate and give the owner "
             "the synthesis in plain words, under 250 words:\n"
             "VERDICT: the answer you'd bet on.\n"
             "WHAT MOST PEOPLE MISS: the non-obvious insight from the debate.\n"
             "STRONGEST OBJECTION: and whether it survives.\n"
             "CONFIDENCE: low / medium / high, and what would change your mind.\n"
             "NEXT STEP: one concrete move.")


def convene(llm: LLM, store: Store, question: str,
            on_step: Callable[[str], None] = lambda s: None) -> str:
    from . import persona
    question = question.strip()
    debate: list[tuple[str, str]] = []
    for name, lens in SEATS:
        on_step(f"🏛️ {name} is thinking…")
        transcript = "\n\n".join(f"{n}: {t}" for n, t in debate) or "(you speak first)"
        r = llm.respond(agent="director", oid=None,
                        system=f"{persona.HOUSE_STYLE}\n\n{SEAT_RULES}\n\nYour seat: {name}. {lens}",
                        messages=[{"role": "user", "content":
                                   f"Question: {question}\n\nDebate so far:\n{transcript}"}])
        take = text_of(r).strip() or "(no comment)"
        debate.append((name, take))
        on_step(f"🏛️ {name}: {take[:160]}")
    on_step("🏛️ BRAVO is weighing the debate…")
    transcript = "\n\n".join(f"{n}: {t}" for n, t in debate)
    r = llm.respond(agent="director", oid=None,
                    system=persona.for_role("director", getattr(llm, "settings", None)) + "\n\n" + SYNTHESIS,
                    messages=[{"role": "user", "content": f"Question: {question}\n\nDebate:\n{transcript}"}])
    verdict = text_of(r).strip()
    full = (f"🏛️ COUNCIL ON: {question}\n\n" + "\n\n".join(f"{n.upper()}: {t}" for n, t in debate)
            + f"\n\n— SYNTHESIS —\n{verdict}")
    store.remember("decision", f"Council: {question[:100]}", full[:6000], tags="council", source="council")
    return full
