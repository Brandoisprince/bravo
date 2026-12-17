"""Personality, council, memory policy, frontier scans."""
import time

from tests.test_web import no_proxy, web  # noqa: F401  (fixtures)

from bravo import council, persona, strategic
from bravo.agents import ROLES
from bravo.llm import ScriptedLLM, block_text, fake_response


def test_personality_is_in_the_real_prompts(settings):
    d = ROLES["director"].system(settings)
    assert "BRAVO, an original strategic intelligence" in d
    assert "DEMONSTRATED" in d and "approval" in d  # safety rules kept
    c = ROLES["critic"].system(settings)
    assert persona.HOUSE_STYLE in c and "WHO YOU ARE" not in c  # specialists stay specialists


def test_evolve_backs_up_and_stays_subordinate(settings, store):
    llm = ScriptedLLM(settings=settings, store=store,
                      handler=lambda **k: fake_response(block_text("- Owner likes blunt answers")))
    persona.notes_path(settings).write_text("old notes", encoding="utf-8")
    assert "blunt" in persona.evolve(llm, settings, store)
    backups = list((settings.home / "persona-backups").glob("evolving-*.md"))
    assert backups and backups[0].read_text(encoding="utf-8") == "old notes"
    d = ROLES["director"].system(settings)
    assert "blunt answers" in d and "constitution above always wins" in d


def test_council_debates_in_order_then_synthesizes(settings, store):
    seen = []

    def handler(system, messages, **k):
        seen.append(system)
        if "Your seat:" in system:
            seat = system.split("Your seat: ")[1].split(".")[0]
            return fake_response(block_text(f"{seat} take"))
        assert "Skeptic: Skeptic take" in messages[0]["content"]
        return fake_response(block_text("VERDICT: build it"))

    llm = ScriptedLLM(settings=settings, store=store, handler=handler)
    steps = []
    out = council.convene(llm, store, "Should BRAVO run on every PC in the house?", steps.append)
    assert [s.split("Your seat: ")[1].split(".")[0] for s in seen[:7]] == [n for n, _ in council.SEATS]
    assert "Historian take" in out and "VERDICT: build it" in out
    assert any("Skeptic" in s for s in steps)
    assert store.recall("council", kind="decision")


def test_memory_policy_temporary_notes_expire(store):
    store.remember("temporary", "parking", "Parked on level 3")
    store.remember("owner", "goal", "[ambition] build a lab")
    store.db.execute("UPDATE memory SET created=? WHERE kind='temporary'", (time.time() - 20 * 86400,))
    assert store.prune_temporary() == 1
    assert store.memory_count() == 1


def test_frontier_scan_objective():
    t = strategic.scan_objective()
    assert "semiconductors" in t and "SPECULATIVE" in t and "contrarian" in t
    assert "Focus area: energy" in strategic.scan_objective("energy")


def test_phone_endpoints(web):
    assert "councilbtn" in web("/") and "Frontier scan" in web("/")
    assert web("/api/research/weekly", {"on": True})["ok"]
    assert web("/api/state")["mind"]["weekly_scan"] is True
    web("/api/research/weekly", {"on": False})
    assert web("/api/state")["mind"]["weekly_scan"] is False


def test_about_me_is_private_and_used(web, settings):
    text = "I'm the owner. Don't be serious all the time. Family comes first."
    assert "Saved" in web("/api/owner", {"text": text})["message"]
    assert web("/api/owner")["text"] == text
    d = ROLES["director"].system(settings)
    assert "Family comes first" in d and "never repeat it to anyone else" in d
    assert "Family comes first" not in ROLES["engineer"].system(settings)  # only where needed
    assert persona.owner_context_path(settings).parent == settings.home  # data/: never in git
    web("/api/owner", {"text": "v2"})
    assert list((settings.home / "persona-backups").glob("owner-*.md"))  # old version backed up
