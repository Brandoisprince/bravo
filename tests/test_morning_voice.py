"""The morning brief out loud: never late at night, never a spoken question, always a pop-up.

Regression for the owner's report (build 69): the PC spoke questions at ~11:30 pm with nothing on
screen and nowhere to answer.
"""
import time

from bravo import morning
from tests.test_web import web  # noqa: F401  (reuse the live-server fixture)

BRIEF = ("Good morning. Here's your brief.\n\nNothing new overnight.\n\n"
         "To chase today: 2 new leads to pitch.\n\n"
         "Question for you: What's something you believe that most people around you don't?")


def _at(hh, mm):
    lt = time.localtime()
    return time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, hh, mm, 0, 0, 0, -1))


def test_question_is_found_for_the_phone():
    assert morning.question_of(BRIEF).startswith("What's something you believe")
    assert morning.question_of("no question here") == ""


def test_spoken_version_never_asks_a_question():
    s = morning.spoken(BRIEF)
    assert "Question for you" not in s and "believe" not in s
    assert "2 new leads" in s and s.endswith("Brief tab on your phone.")
    assert len(morning.spoken(BRIEF * 20)) <= 380


def test_only_speaks_shortly_after_the_chosen_time(monkeypatch):
    monkeypatch.setenv("BRAVO_MORNING_AT", "07:30")
    monkeypatch.setenv("BRAVO_MORNING_SPEAK", "on")
    assert morning.may_speak(_at(7, 45))
    assert morning.may_speak(_at(10, 30))
    assert not morning.may_speak(_at(10, 31))
    assert not morning.may_speak(_at(23, 33))       # the owner's case: PC switched on late
    assert not morning.may_speak(_at(7, 0))
    monkeypatch.setenv("BRAVO_MORNING_SPEAK", "off")
    assert not morning.may_speak(_at(7, 45))


def _tick(settings, store, monkeypatch, can_speak):
    from bravo import pc
    from bravo.web import Jobs
    calls = []
    monkeypatch.setattr(pc, "act", lambda a, arg="", **k: calls.append((a, arg)) or "")
    monkeypatch.setattr(morning, "due", lambda st: True)
    monkeypatch.setattr(morning, "may_speak", lambda now=None: can_speak)
    Jobs(settings).morning_tick(store)
    return calls


def test_late_night_brief_is_silent(settings, store, monkeypatch):
    calls = _tick(settings, store, monkeypatch, can_speak=False)
    assert not any(a == "speak" for a, _ in calls)
    assert morning.latest(store)            # still made — readable in the Brief tab


def test_spoken_brief_pops_up_first_and_asks_nothing(settings, store, monkeypatch):
    calls = _tick(settings, store, monkeypatch, can_speak=True)
    acts = [a for a, _ in calls]
    assert "speak" in acts and "notify" in acts[:acts.index("speak")]   # pop-up before sound
    said = next(arg for a, arg in calls if a == "speak")
    assert "Question for you" not in said


def test_answer_goes_to_about_me(web, settings):
    from bravo import persona
    web("/api/morning", {"go": 1})
    assert web("/api/morning/answer", {"answer": "   "})["ok"] is False
    r = web("/api/morning/answer", {"answer": "Small builders can win with good websites."})
    assert r["ok"]
    web("/api/morning/answer", {"answer": "Second thought."})
    ctx = persona.owner_context(settings)
    assert "Small builders can win" in ctx and "Second thought." in ctx
    assert ctx.count("## My answers to BRAVO's questions") == 1
    assert "Q (" in ctx
